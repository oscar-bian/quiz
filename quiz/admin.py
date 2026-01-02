from django.contrib import admin
from .models import Game, Team, Question, Answer, ScoreEvent


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    fields = ['order', 'text', 'correct_answer', 'time_limit', 'image']


class TeamInline(admin.TabularInline):
    model = Team
    extra = 0
    readonly_fields = ['total_score', 'created_at']


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ['code', 'status', 'created_at', 'team_count', 'question_count']
    list_filter = ['status', 'created_at']
    search_fields = ['code']
    readonly_fields = ['id', 'created_at']
    inlines = [QuestionInline, TeamInline]

    def team_count(self, obj):
        return obj.teams.count()
    team_count.short_description = 'Teams'

    def question_count(self, obj):
        return obj.questions.count()
    question_count.short_description = 'Questions'


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ['name', 'game', 'total_score', 'created_at']
    list_filter = ['game']
    search_fields = ['name', 'game__code']
    readonly_fields = ['total_score', 'created_at']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['game', 'order', 'text_preview', 'time_limit', 'has_image']
    list_filter = ['game']
    search_fields = ['text', 'game__code']
    readonly_fields = ['created_at']

    def text_preview(self, obj):
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Question'

    def has_image(self, obj):
        return bool(obj.image)
    has_image.boolean = True
    has_image.short_description = 'Image'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['team', 'question', 'text_preview', 'is_correct', 'submitted_at']
    list_filter = ['is_correct', 'question__game']
    search_fields = ['text', 'team__name']
    readonly_fields = ['submitted_at']

    def text_preview(self, obj):
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Answer'


@admin.register(ScoreEvent)
class ScoreEventAdmin(admin.ModelAdmin):
    list_display = ['team', 'question', 'points', 'created_at']
    list_filter = ['team__game', 'team']
    readonly_fields = ['created_at']
