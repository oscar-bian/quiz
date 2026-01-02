import uuid
from django.db import models


class QuestionSet(models.Model):
    """A reusable collection of questions that can be used across multiple games."""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.name

    def question_count(self):
        return self.questions.count()


class Game(models.Model):
    class Status(models.TextChoices):
        LOBBY = 'lobby', 'Lobby'
        ACTIVE = 'active', 'Active'
        QUESTION_DISPLAY = 'question_display', 'Question Display'
        ANSWER_REVEAL = 'answer_reveal', 'Answer Reveal'
        FINISHED = 'finished', 'Finished'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=10, unique=True)
    question_set = models.ForeignKey(
        QuestionSet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='games',
        help_text="The question set this game was created from"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.LOBBY
    )
    current_question = models.ForeignKey(
        'Question',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='current_in_games'
    )
    question_started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Game {self.code}"

    def get_next_question(self):
        if self.current_question is None:
            return self.questions.order_by('order').first()
        return self.questions.filter(order__gt=self.current_question.order).order_by('order').first()

    def get_scoreboard(self):
        return self.teams.order_by('-total_score', 'created_at')


class Team(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='teams')
    name = models.CharField(max_length=100)
    total_score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['game', 'name']

    def __str__(self):
        return f"{self.name} (Game: {self.game.code})"

    def recalculate_score(self):
        self.total_score = self.score_events.aggregate(
            total=models.Sum('points')
        )['total'] or 0
        self.save()


class Question(models.Model):
    class QuestionType(models.TextChoices):
        TEXT = 'text', 'Text Answer'
        MULTIPLE_CHOICE = 'multiple_choice', 'Multiple Choice'
        INTRO = 'intro', 'Category Intro (No Answer)'

    # Question belongs to either a Game (active) or QuestionSet (template)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='questions', null=True, blank=True)
    question_set = models.ForeignKey(QuestionSet, on_delete=models.CASCADE, related_name='questions', null=True, blank=True)
    order = models.IntegerField()
    question_type = models.CharField(
        max_length=20,
        choices=QuestionType.choices,
        default=QuestionType.TEXT
    )
    text = models.TextField(blank=True)
    correct_answer = models.TextField(blank=True)
    choices = models.JSONField(default=list, blank=True, help_text="List of choices for multiple choice questions")
    time_limit = models.IntegerField(null=True, blank=True, help_text="Time limit in seconds")
    image = models.ImageField(upload_to='questions/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['game', 'order'], name='unique_game_order', condition=models.Q(game__isnull=False)),
            models.UniqueConstraint(fields=['question_set', 'order'], name='unique_questionset_order', condition=models.Q(question_set__isnull=False)),
        ]

    def __str__(self):
        preview = self.text[:50] if self.text else f"Question {self.order}"
        if self.game:
            return f"{self.game.code} - Q{self.order}: {preview}"
        elif self.question_set:
            return f"{self.question_set.name} - Q{self.order}: {preview}"
        return f"Q{self.order}: {preview}"

    @property
    def is_multiple_choice(self):
        return self.question_type == self.QuestionType.MULTIPLE_CHOICE

    @property
    def is_intro(self):
        return self.question_type == self.QuestionType.INTRO

    @property
    def requires_answer(self):
        return self.question_type != self.QuestionType.INTRO


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='answers')
    text = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_correct = models.BooleanField(null=True, blank=True)

    class Meta:
        unique_together = ['question', 'team']

    def __str__(self):
        return f"{self.team.name}'s answer to Q{self.question.order}"


class ScoreEvent(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='score_events')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='score_events')
    points = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.team.name}: +{self.points} on Q{self.question.order}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.team.recalculate_score()

    def delete(self, *args, **kwargs):
        team = self.team
        super().delete(*args, **kwargs)
        team.recalculate_score()
