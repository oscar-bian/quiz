import json
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..models import Game, Team


@require_GET
def game_state(request, game_id):
    """Get current game state for polling."""
    game = get_object_or_404(Game, id=game_id)

    data = {
        'status': game.status,
        'current_question_id': game.current_question_id,
        'current_question_order': game.current_question.order if game.current_question else None,
        'question_text': game.current_question.text if game.current_question else None,
        'question_image': game.current_question.image.url if game.current_question and game.current_question.image else None,
        'time_remaining': None,
        'correct_answer': None,
    }

    # Include timer info
    if game.current_question and game.question_started_at and game.current_question.time_limit:
        elapsed = (timezone.now() - game.question_started_at).total_seconds()
        data['time_remaining'] = max(0, game.current_question.time_limit - int(elapsed))

    # Include correct answer in reveal phase
    if game.status == Game.Status.ANSWER_REVEAL and game.current_question:
        data['correct_answer'] = game.current_question.correct_answer

    return JsonResponse(data)


@require_GET
def game_answers(request, game_id):
    """Get all answers for current question (reveal phase)."""
    game = get_object_or_404(Game, id=game_id)

    if not game.current_question:
        return JsonResponse({'answers': []})

    answers = []
    for answer in game.current_question.answers.select_related('team').all():
        answers.append({
            'id': answer.id,
            'team_name': answer.team.name,
            'text': answer.text,
            'is_correct': answer.is_correct,
            'submitted_at': answer.submitted_at.isoformat(),
        })

    return JsonResponse({'answers': answers})


@require_GET
def game_teams(request, game_id):
    """Get list of teams and scores."""
    game = get_object_or_404(Game, id=game_id)

    teams = []
    for rank, team in enumerate(game.get_scoreboard(), 1):
        teams.append({
            'id': team.id,
            'name': team.name,
            'score': team.total_score,
            'rank': rank,
        })

    return JsonResponse({'teams': teams})


@require_GET
def team_state(request, team_id):
    """Get game state from a team's perspective (for player polling)."""
    team = get_object_or_404(Team, id=team_id)
    game = team.game

    data = {
        'status': game.status,
        'current_question_id': game.current_question_id,
        'current_question_order': game.current_question.order if game.current_question else None,
        'total_questions': game.questions.count(),
        'question_text': game.current_question.text if game.current_question else None,
        'question_image': game.current_question.image.url if game.current_question and game.current_question.image else None,
        'question_type': game.current_question.question_type if game.current_question else None,
        'choices': game.current_question.choices if game.current_question and game.current_question.is_multiple_choice else [],
        'time_remaining': None,
        'has_answered': False,
        'correct_answer': None,
        'team_score': team.total_score,
    }

    if game.current_question:
        # Check if team has answered
        data['has_answered'] = game.current_question.answers.filter(team=team).exists()

        # Include timer info
        if game.question_started_at and game.current_question.time_limit:
            elapsed = (timezone.now() - game.question_started_at).total_seconds()
            data['time_remaining'] = max(0, game.current_question.time_limit - int(elapsed))

        # Include correct answer in reveal phase
        if game.status == Game.Status.ANSWER_REVEAL:
            data['correct_answer'] = game.current_question.correct_answer

    return JsonResponse(data)
