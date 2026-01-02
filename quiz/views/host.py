import io
import base64
import random
import string
import socket
import qrcode
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_GET

from ..models import Game, Question, Answer, ScoreEvent, Team, QuestionSet
from ..forms import QuestionForm, QuestionSetForm


def generate_game_code():
    """Generate a short unique game code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))


def get_local_ip():
    """Get the local IP address for QR code generation."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


def generate_qr_code(url):
    """Generate a QR code as base64-encoded image."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode()


@require_GET
def host_dashboard(request):
    """Host dashboard - show existing games and create new game button."""
    games = Game.objects.order_by('-created_at')[:10]
    question_sets = QuestionSet.objects.all()
    return render(request, 'quiz/host/dashboard.html', {
        'games': games,
        'question_sets': question_sets,
    })


@require_POST
def create_game(request):
    """Create a new game, optionally from a question set."""
    code = generate_game_code()
    while Game.objects.filter(code=code).exists():
        code = generate_game_code()

    question_set_id = request.POST.get('question_set_id')
    question_set = None

    if question_set_id:
        question_set = get_object_or_404(QuestionSet, id=question_set_id)

    game = Game.objects.create(code=code, question_set=question_set)

    # Copy questions from question set to game
    if question_set:
        for q in question_set.questions.all():
            Question.objects.create(
                game=game,
                order=q.order,
                question_type=q.question_type,
                text=q.text,
                correct_answer=q.correct_answer,
                choices=q.choices,
                time_limit=q.time_limit,
                image=q.image,
            )

    return redirect('host_setup', game_id=game.id)


@require_GET
def host_setup(request, game_id):
    """Game setup page - add questions, show QR code."""
    game = get_object_or_404(Game, id=game_id)
    questions = game.questions.all()
    teams = game.teams.all()

    local_ip = get_local_ip()
    join_url = f"http://{local_ip}:8000/join/{game.code}/"
    qr_code = generate_qr_code(join_url)

    return render(request, 'quiz/host/setup.html', {
        'game': game,
        'questions': questions,
        'teams': teams,
        'join_url': join_url,
        'qr_code': qr_code,
        'form': QuestionForm(),
    })


@require_POST
def add_question(request, game_id):
    """Add a question to the game."""
    game = get_object_or_404(Game, id=game_id)
    form = QuestionForm(request.POST, request.FILES)

    if form.is_valid():
        question = form.save(commit=False)
        question.game = game
        question.order = game.questions.count() + 1
        question.save()

    return redirect('host_setup', game_id=game.id)


@require_POST
def delete_question(request, game_id, question_id):
    """Delete a question from the game."""
    game = get_object_or_404(Game, id=game_id)
    question = get_object_or_404(Question, id=question_id, game=game)
    deleted_order = question.order
    question.delete()

    # Reorder remaining questions
    for q in game.questions.filter(order__gt=deleted_order):
        q.order -= 1
        q.save()

    return redirect('host_setup', game_id=game.id)


@require_POST
def start_game(request, game_id):
    """Start the game from lobby."""
    game = get_object_or_404(Game, id=game_id)

    if game.teams.count() == 0:
        return redirect('host_setup', game_id=game.id)

    if game.questions.count() == 0:
        return redirect('host_setup', game_id=game.id)

    game.status = Game.Status.ACTIVE
    game.save()

    return redirect('host_play', game_id=game.id)


@require_GET
def host_play(request, game_id):
    """Main host control panel during game."""
    game = get_object_or_404(Game, id=game_id)

    context = {
        'game': game,
        'teams': game.get_scoreboard(),
        'questions': game.questions.all(),
        'current_question': game.current_question,
        'total_questions': game.questions.count(),
    }

    if game.current_question:
        context['answers'] = game.current_question.answers.select_related('team').all()
        context['question_number'] = game.current_question.order

        # Calculate time remaining if timer is active
        if game.question_started_at and game.current_question.time_limit:
            elapsed = (timezone.now() - game.question_started_at).total_seconds()
            context['time_remaining'] = max(0, game.current_question.time_limit - int(elapsed))

    return render(request, 'quiz/host/play.html', context)


@require_POST
def show_question(request, game_id):
    """Advance to the next question."""
    game = get_object_or_404(Game, id=game_id)
    next_question = game.get_next_question()

    if next_question:
        game.current_question = next_question
        game.status = Game.Status.QUESTION_DISPLAY
        game.question_started_at = timezone.now()
        game.save()

    return redirect('host_play', game_id=game.id)


@require_POST
def reveal_answer(request, game_id):
    """Reveal answers for current question."""
    game = get_object_or_404(Game, id=game_id)
    game.status = Game.Status.ANSWER_REVEAL
    game.save()

    return redirect('host_play', game_id=game.id)


@require_POST
def mark_correct(request, game_id, answer_id):
    """Toggle answer correctness and award/remove point."""
    game = get_object_or_404(Game, id=game_id)
    answer = get_object_or_404(Answer, id=answer_id, question__game=game)

    # Toggle correctness
    was_correct = answer.is_correct
    answer.is_correct = not answer.is_correct if answer.is_correct is not None else True
    answer.save()

    # Award or remove point based on new state
    if answer.is_correct:
        # Award a point if not already awarded for this answer
        ScoreEvent.objects.get_or_create(
            team=answer.team,
            question=answer.question,
            defaults={'points': 1}
        )
    else:
        # Remove the point if it was marked incorrect
        ScoreEvent.objects.filter(
            team=answer.team,
            question=answer.question
        ).delete()

    return redirect('host_play', game_id=game.id)


@require_POST
def award_point(request, game_id, team_id):
    """Award a point to a team for the current question."""
    game = get_object_or_404(Game, id=game_id)
    team = get_object_or_404(Team, id=team_id, game=game)

    if game.current_question:
        ScoreEvent.objects.create(
            team=team,
            question=game.current_question,
            points=1
        )

    return redirect('host_play', game_id=game.id)


@require_POST
def remove_point(request, game_id, team_id):
    """Remove a point from a team for the current question."""
    game = get_object_or_404(Game, id=game_id)
    team = get_object_or_404(Team, id=team_id, game=game)

    if game.current_question:
        score_event = ScoreEvent.objects.filter(
            team=team,
            question=game.current_question
        ).first()
        if score_event:
            score_event.delete()

    return redirect('host_play', game_id=game.id)


@require_POST
def end_game(request, game_id):
    """End the game."""
    game = get_object_or_404(Game, id=game_id)
    game.status = Game.Status.FINISHED
    game.save()

    return redirect('host_play', game_id=game.id)


@require_POST
def reset_game(request, game_id):
    """Reset the game to lobby state."""
    game = get_object_or_404(Game, id=game_id)

    # Clear all answers and score events
    Answer.objects.filter(question__game=game).delete()
    ScoreEvent.objects.filter(question__game=game).delete()

    # Reset team scores
    game.teams.update(total_score=0)

    # Reset game state
    game.status = Game.Status.LOBBY
    game.current_question = None
    game.question_started_at = None
    game.save()

    return redirect('host_setup', game_id=game.id)


# ============ Question Set Management ============

@require_GET
def question_sets_list(request):
    """List all question sets."""
    question_sets = QuestionSet.objects.all()
    return render(request, 'quiz/admin/question_sets.html', {
        'question_sets': question_sets,
        'form': QuestionSetForm(),
    })


@require_POST
def create_question_set(request):
    """Create a new question set."""
    form = QuestionSetForm(request.POST)
    if form.is_valid():
        question_set = form.save()
        return redirect('edit_question_set', question_set_id=question_set.id)
    return redirect('question_sets_list')


@require_GET
def edit_question_set(request, question_set_id):
    """Edit a question set - add/remove questions."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    return render(request, 'quiz/admin/edit_question_set.html', {
        'question_set': question_set,
        'questions': question_set.questions.all(),
        'form': QuestionForm(),
        'set_form': QuestionSetForm(instance=question_set),
    })


@require_POST
def update_question_set(request, question_set_id):
    """Update question set details."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    form = QuestionSetForm(request.POST, instance=question_set)
    if form.is_valid():
        form.save()
    return redirect('edit_question_set', question_set_id=question_set.id)


@require_POST
def delete_question_set(request, question_set_id):
    """Delete a question set."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    question_set.delete()
    return redirect('question_sets_list')


@require_POST
def add_question_to_set(request, question_set_id):
    """Add a question to a question set."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    form = QuestionForm(request.POST, request.FILES)

    if form.is_valid():
        question = form.save(commit=False)
        question.question_set = question_set
        question.order = question_set.questions.count() + 1
        question.save()

    return redirect('edit_question_set', question_set_id=question_set.id)


@require_POST
def delete_question_from_set(request, question_set_id, question_id):
    """Delete a question from a question set."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    question = get_object_or_404(Question, id=question_id, question_set=question_set)
    deleted_order = question.order
    question.delete()

    # Reorder remaining questions
    for q in question_set.questions.filter(order__gt=deleted_order):
        q.order -= 1
        q.save()

    return redirect('edit_question_set', question_set_id=question_set.id)


@require_GET
def edit_question_in_set(request, question_set_id, question_id):
    """Edit a question in a question set."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    question = get_object_or_404(Question, id=question_id, question_set=question_set)

    # Pre-populate choices_text from choices list
    initial = {}
    if question.choices:
        initial['choices_text'] = '\n'.join(question.choices)

    form = QuestionForm(instance=question, initial=initial)

    return render(request, 'quiz/admin/edit_question.html', {
        'question_set': question_set,
        'question': question,
        'form': form,
    })


@require_POST
def update_question_in_set(request, question_set_id, question_id):
    """Update a question in a question set."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    question = get_object_or_404(Question, id=question_id, question_set=question_set)

    form = QuestionForm(request.POST, request.FILES, instance=question)
    if form.is_valid():
        form.save()

    return redirect('edit_question_set', question_set_id=question_set.id)


@require_POST
def move_question_in_set(request, question_set_id, question_id, direction):
    """Move a question up or down in the order."""
    question_set = get_object_or_404(QuestionSet, id=question_set_id)
    question = get_object_or_404(Question, id=question_id, question_set=question_set)

    if direction == 'up' and question.order > 1:
        # Swap with the question above
        other = question_set.questions.filter(order=question.order - 1).first()
        if other:
            old_order = question.order
            new_order = other.order
            # Use temporary order to avoid unique constraint violation
            Question.objects.filter(id=question.id).update(order=0)
            Question.objects.filter(id=other.id).update(order=old_order)
            Question.objects.filter(id=question.id).update(order=new_order)
    elif direction == 'down':
        # Swap with the question below
        other = question_set.questions.filter(order=question.order + 1).first()
        if other:
            old_order = question.order
            new_order = other.order
            # Use temporary order to avoid unique constraint violation
            Question.objects.filter(id=question.id).update(order=0)
            Question.objects.filter(id=other.id).update(order=old_order)
            Question.objects.filter(id=question.id).update(order=new_order)

    return redirect('edit_question_set', question_set_id=question_set.id)
