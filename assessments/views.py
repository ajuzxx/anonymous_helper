from datetime import timedelta

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.views import role_required
from config import ai

from .models import Diagnostic, Skill

QUESTIONS = {
    Skill.LOGIC: "A café receives twice as many orders after 9 am, yet the queue gets shorter. Give two explanations and a way to tell which fits.",
    Skill.CRITICAL: "A school reports that students using a study app score 20% higher. What would you check before recommending the app to every class?",
    Skill.PROBLEM: "A food bank often runs out of fresh produce on Friday but throws some away on Monday. With no extra budget, how would you diagnose and test a fix?",
    Skill.CREATIVE: "A public library wants to reach commuters who never enter its building. Design two different experiments using resources it already has.",
    Skill.DECISION: "Your team has one week to fix a recurring bug or launch a requested feature. Which would you choose, and what evidence would change your mind?",
}


class DiagnosticForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for key, question in QUESTIONS.items():
            self.fields[key] = forms.CharField(
                label=key.label,
                help_text=question,
                min_length=20,
                max_length=3000,
                widget=forms.Textarea(
                    attrs={"rows": 4, "placeholder": "Explain your reasoning…"}
                ),
            )


def evaluate(request, record):
    """Reserve a single API call. A crashed request can be retried after two minutes."""
    now = timezone.now()
    row = Diagnostic.objects.filter(pk=record.pk, result__isnull=True)
    claimed = row.filter(
        Q(evaluating_at=None) | Q(evaluating_at__lt=now - timedelta(minutes=2))
    )
    if not claimed.update(evaluating_at=now):
        return
    try:
        result = ai.diagnostic(record.responses)
    except ai.Unavailable:
        messages.warning(
            request,
            "Answers saved. Analysis is unavailable. Retry from your diagnostic.",
        )
        result = None
    row.filter(evaluating_at=now).update(result=result, evaluating_at=None)


@role_required("student", diagnostic=True)
def diagnostic(request):
    record = getattr(request.user, "diagnostic", None)
    form = DiagnosticForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if record and request.POST.get("action") == "retry":
            evaluate(request, record)
            return redirect("diagnostic")
        if not record and form.is_valid():
            responses = {
                key: {
                    "skill": key.label,
                    "question": question,
                    "answer": form.cleaned_data[key],
                }
                for key, question in QUESTIONS.items()
            }
            # Store all five responses before contacting Cohere.
            record, created = Diagnostic.objects.get_or_create(
                student=request.user, defaults={"responses": responses}
            )
            if created:
                evaluate(request, record)
            return redirect("student")
    return render(request, "diagnostic.html", {"form": form, "record": record})
