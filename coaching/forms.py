import re

from django import forms

from .models import Assignment, State
from .services import students_for


def normalized(text):
    """Ignore capitalization, spacing and punctuation when comparing questions."""
    return " ".join(re.findall(r"\w+", text.casefold()))


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = (
            "student",
            "title",
            "skill",
            "difficulty",
            "question",
            "objective",
            "criteria",
            "instructions",
            "max_marks",
            "independent",
            "hints_enabled",
        )
        labels = {"skill": "Target thinking skill"}
        help_texts = {
            "independent": "Use a new scenario. Match the difficulty and criteria of a previous task for this skill. Hints will be off.",
            "instructions": "Used to guide hint generation. Keep personal details out of the coaching materials.",
        }
        widgets = {
            key: forms.Textarea(attrs={"rows": 3})
            for key in ("question", "objective", "criteria", "instructions")
        }

    def __init__(self, mentor, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = students_for(mentor)
        self.fields["max_marks"].widget.attrs["min"] = 1

    def clean(self):
        data = super().clean()
        if data.get("max_marks") == 0:
            self.add_error("max_marks", "Enter at least one mark.")
        if data.get("independent"):
            data["hints_enabled"] = False
            if not self.errors:
                self.check_independent_work(data)
        return data

    def check_independent_work(self, data):
        previous = data["student"].assignments.exclude(state=State.DRAFT)
        question = normalized(data["question"])
        for old_question in previous.values_list("question", flat=True):
            if normalized(old_question) == question:
                self.add_error("question", "Use a fresh question for independent work.")
                break

        # The first assessment for a skill may have no earlier work to compare.
        practice = previous.filter(skill=data["skill"], independent=False)
        if not practice.exists():
            return
        for assignment in practice.filter(difficulty=data["difficulty"]):
            if normalized(assignment.criteria) == normalized(data["criteria"]):
                return
        self.add_error(
            "criteria",
            "Match the difficulty and evaluation criteria of a practice assignment for this skill.",
        )


class HintForm(forms.Form):
    first = forms.CharField(
        label="1 · Reflective question",
        max_length=700,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    second = forms.CharField(
        label="2 · Overlooked perspective",
        max_length=700,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    third = forms.CharField(
        label="3 · Structured approach",
        max_length=700,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def clean(self):
        data = super().clean()
        if len(data) == 3 and len(set(data.values())) != 3:
            raise forms.ValidationError("Provide three distinct hints.")
        return data


class AnswerForm(forms.Form):
    answer = forms.CharField(
        label="Your answer",
        max_length=8000,
        widget=forms.Textarea(
            attrs={"rows": 11, "placeholder": "Walk through your thinking…"}
        ),
    )

    def __init__(self, *args, first_hint=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.first_hint = first_hint

    def clean_answer(self):
        text = self.cleaned_data["answer"]
        unique_words = set(normalized(text).split())
        if self.first_hint and (len(text) < 40 or len(unique_words) < 6):
            raise forms.ValidationError(
                "Explain your first approach in at least 40 characters and six distinct words."
            )
        return text


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ("marks", "notes", "areas")
        widgets = {key: forms.Textarea(attrs={"rows": 3}) for key in ("notes", "areas")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["marks"].max_value = self.instance.max_marks
        self.fields["marks"].widget.attrs["max"] = self.instance.max_marks
        self.fields["areas"].required = True

    def clean_marks(self):
        marks = self.cleaned_data["marks"]
        if marks > self.instance.max_marks:
            raise forms.ValidationError(f"Maximum is {self.instance.max_marks}.")
        return marks
