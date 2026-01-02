from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.utils import timezone
from django.views.decorators.http import require_POST, require_GET, require_http_methods

from ..models import Game, Team, Answer
from ..forms import JoinGameForm, AnswerForm


@require_http_methods(["GET", "POST"])
def join_game(request, game_code):
    """Join page with team name form."""
    game = get_object_or_404(Game, code=game_code.upper())

    # Auto-reconnect: if player already has a team in this game, redirect them
    existing_team_id = request.session.get(f'team_{game.id}')
    if existing_team_id and request.method == 'GET':
        # Verify team still exists
        if Team.objects.filter(id=existing_team_id, game=game).exists():
            return redirect('player_play', team_id=existing_team_id)

    if request.method == 'POST':
        form = JoinGameForm(request.POST)
        if form.is_valid():
            team_name = form.cleaned_data['team_name'].strip()

            # Get or create team (allows reconnection)
            team, created = Team.objects.get_or_create(
                game=game,
                name=team_name
            )

            # Store team_id in session
            request.session[f'team_{game.id}'] = team.id

            return redirect('player_play', team_id=team.id)
    else:
        form = JoinGameForm()

    return render(request, 'quiz/player/join.html', {
        'game': game,
        'form': form,
        'teams': game.teams.all(),
    })


@require_GET
def player_play(request, team_id):
    """Main player view - shows appropriate content based on game state."""
    team = get_object_or_404(Team, id=team_id)
    game = team.game

    context = {
        'team': team,
        'game': game,
        'teams': game.get_scoreboard(),
    }

    # Check if player already submitted answer for current question
    if game.current_question:
        existing_answer = Answer.objects.filter(
            question=game.current_question,
            team=team
        ).first()
        context['existing_answer'] = existing_answer
        context['current_question'] = game.current_question
        context['question_number'] = game.current_question.order
        context['total_questions'] = game.questions.count()

        # Calculate time remaining
        if game.question_started_at and game.current_question.time_limit:
            elapsed = (timezone.now() - game.question_started_at).total_seconds()
            context['time_remaining'] = max(0, game.current_question.time_limit - int(elapsed))

        if not existing_answer and game.status == Game.Status.QUESTION_DISPLAY:
            context['form'] = AnswerForm()

        # In reveal phase, show all answers
        if game.status == Game.Status.ANSWER_REVEAL:
            context['all_answers'] = game.current_question.answers.select_related('team').all()

    return render(request, 'quiz/player/play.html', context)


@require_POST
def submit_answer(request, team_id):
    """Submit an answer to the current question."""
    team = get_object_or_404(Team, id=team_id)
    game = team.game

    if game.status != Game.Status.QUESTION_DISPLAY or not game.current_question:
        return redirect('player_play', team_id=team_id)

    # Check if time has expired
    if game.question_started_at and game.current_question.time_limit:
        elapsed = (timezone.now() - game.question_started_at).total_seconds()
        if elapsed > game.current_question.time_limit:
            return redirect('player_play', team_id=team_id)

    # Check if already answered
    if Answer.objects.filter(question=game.current_question, team=team).exists():
        return redirect('player_play', team_id=team_id)

    form = AnswerForm(request.POST)
    if form.is_valid():
        Answer.objects.create(
            question=game.current_question,
            team=team,
            text=form.cleaned_data['answer']
        )

    return redirect('player_play', team_id=team_id)
