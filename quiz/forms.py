from django import forms
from .models import Question, Team, QuestionSet


class QuestionForm(forms.ModelForm):
    # Extra field for entering choices as comma-separated text
    choices_text = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 2,
            'placeholder': 'Enter choices, one per line (for multiple choice questions)'
        }),
        help_text='Enter each choice on a new line'
    )

    class Meta:
        model = Question
        fields = ['question_type', 'text', 'correct_answer', 'choices_text', 'time_limit', 'image']
        widgets = {
            'question_type': forms.Select(attrs={
                'class': 'question-type-select'
            }),
            'text': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Enter your question...'
            }),
            'correct_answer': forms.TextInput(attrs={
                'placeholder': 'Correct answer (for host reference)'
            }),
            'time_limit': forms.NumberInput(attrs={
                'placeholder': 'Time limit in seconds (optional)',
                'min': 5,
                'max': 300
            }),
        }

    def clean_choices_text(self):
        choices_text = self.cleaned_data.get('choices_text', '')
        question_type = self.cleaned_data.get('question_type')

        if question_type == Question.QuestionType.MULTIPLE_CHOICE:
            # Parse choices from text (one per line)
            choices = [c.strip() for c in choices_text.strip().split('\n') if c.strip()]
            if len(choices) < 2:
                raise forms.ValidationError('Multiple choice questions need at least 2 choices')
            return choices
        return []

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.choices = self.cleaned_data.get('choices_text', [])
        if commit:
            instance.save()
        return instance


class JoinGameForm(forms.Form):
    team_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter team name',
            'autofocus': True,
            'autocomplete': 'off'
        })
    )


class AnswerForm(forms.Form):
    answer = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 2,
            'placeholder': 'Type your answer...',
            'autofocus': True,
            'autocomplete': 'off'
        })
    )


class MultipleChoiceAnswerForm(forms.Form):
    choice = forms.ChoiceField(
        widget=forms.RadioSelect,
        choices=[]
    )

    def __init__(self, choices=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if choices:
            self.fields['choice'].choices = [(c, c) for c in choices]


class QuestionSetForm(forms.ModelForm):
    class Meta:
        model = QuestionSet
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'e.g., NYE 2025 Trivia',
                'autofocus': True
            }),
            'description': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Optional description...'
            }),
        }
