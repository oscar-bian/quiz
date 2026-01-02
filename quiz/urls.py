from django.urls import path
from .views import host, player, api

urlpatterns = [
    # Host views
    path('host/', host.host_dashboard, name='host_dashboard'),
    path('host/create/', host.create_game, name='create_game'),
    path('host/game/<uuid:game_id>/setup/', host.host_setup, name='host_setup'),
    path('host/game/<uuid:game_id>/add-question/', host.add_question, name='add_question'),
    path('host/game/<uuid:game_id>/delete-question/<int:question_id>/', host.delete_question, name='delete_question'),
    path('host/game/<uuid:game_id>/start/', host.start_game, name='start_game'),
    path('host/game/<uuid:game_id>/play/', host.host_play, name='host_play'),
    path('host/game/<uuid:game_id>/show-question/', host.show_question, name='show_question'),
    path('host/game/<uuid:game_id>/reveal-answer/', host.reveal_answer, name='reveal_answer'),
    path('host/game/<uuid:game_id>/mark-correct/<int:answer_id>/', host.mark_correct, name='mark_correct'),
    path('host/game/<uuid:game_id>/award-point/<int:team_id>/', host.award_point, name='award_point'),
    path('host/game/<uuid:game_id>/remove-point/<int:team_id>/', host.remove_point, name='remove_point'),
    path('host/game/<uuid:game_id>/end/', host.end_game, name='end_game'),
    path('host/game/<uuid:game_id>/reset/', host.reset_game, name='reset_game'),

    # Question Set management
    path('manage/question-sets/', host.question_sets_list, name='question_sets_list'),
    path('manage/question-sets/create/', host.create_question_set, name='create_question_set'),
    path('manage/question-sets/<int:question_set_id>/', host.edit_question_set, name='edit_question_set'),
    path('manage/question-sets/<int:question_set_id>/update/', host.update_question_set, name='update_question_set'),
    path('manage/question-sets/<int:question_set_id>/delete/', host.delete_question_set, name='delete_question_set'),
    path('manage/question-sets/<int:question_set_id>/add-question/', host.add_question_to_set, name='add_question_to_set'),
    path('manage/question-sets/<int:question_set_id>/delete-question/<int:question_id>/', host.delete_question_from_set, name='delete_question_from_set'),
    path('manage/question-sets/<int:question_set_id>/edit-question/<int:question_id>/', host.edit_question_in_set, name='edit_question_in_set'),
    path('manage/question-sets/<int:question_set_id>/update-question/<int:question_id>/', host.update_question_in_set, name='update_question_in_set'),
    path('manage/question-sets/<int:question_set_id>/move-question/<int:question_id>/<str:direction>/', host.move_question_in_set, name='move_question_in_set'),

    # Player views
    path('join/<str:game_code>/', player.join_game, name='join_game'),
    path('play/<int:team_id>/', player.player_play, name='player_play'),
    path('play/<int:team_id>/answer/', player.submit_answer, name='submit_answer'),

    # API endpoints for polling
    path('api/game/<uuid:game_id>/state/', api.game_state, name='api_game_state'),
    path('api/game/<uuid:game_id>/answers/', api.game_answers, name='api_game_answers'),
    path('api/game/<uuid:game_id>/teams/', api.game_teams, name='api_game_teams'),
    path('api/team/<int:team_id>/state/', api.team_state, name='api_team_state'),
]
