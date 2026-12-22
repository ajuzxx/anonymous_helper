from django.contrib import messages
from django.db.models import F
from django.utils import timezone

from config import ai

from .models import Assignment, State


def students_for(mentor):
    """The same rule powers the student list and the assignment dropdown."""
    return mentor.students.filter(role="student", is_superuser=False, is_active=True)


def assigned(mentor):
    return mentor.created_assignments.filter(
        student__in=students_for(mentor)
    ).select_related("student")


class StaleAction(Exception):
    pass


def update(item, **changes):
    """Save only if the revision still matches the one we read.

    Two clicks can arrive together. The database checks the revision and
    increments it in one query, so only the first request can succeed.
    """
    changed = Assignment.objects.filter(pk=item.pk, revision=item.revision).update(
        revision=F("revision") + 1, **changes
    )
    if not changed:
        raise StaleAction
    # Keep this request on its own revision even if another tab saves again.
    item.revision += 1
    for field, value in changes.items():
        setattr(item, field, value)


def generate(request, item, operation):
    # Reserve this revision before waiting on the network. No database lock
    # is held while Cohere is thinking.
    update(item)
    try:
        if operation == "hints":
            update(item, hints=ai.hints(item))
        elif operation == "evaluate":
            update(item, evaluation=ai.evaluate(item), state=State.REVIEW)
        elif operation == "feedback":
            update(item, feedback=ai.feedback(item))
    except ai.Unavailable:
        if operation == "evaluate" and request.user.role == "student":
            messages.warning(
                request,
                "AI analysis is unavailable. Your mentor can review the saved answer.",
            )
        else:
            messages.warning(
                request,
                "Work saved. AI is unavailable or returned an invalid response. You can retry later.",
            )


def submit(request, item, answer):
    update(item, answer=answer, state=State.SUBMITTED, submitted_at=timezone.now())
    generate(request, item, "evaluate")


def save_attempt(item, answer, reveal):
    changes = {"state": State.STARTED, "answer": answer}
    if reveal:
        if not item.hints_enabled or item.hints_used >= len(item.hints):
            raise StaleAction
        if not item.hints_used:
            changes["initial"] = answer
        changes["hints_used"] = item.hints_used + 1
    update(item, **changes)


PRACTICE = {
    "logic": "List your premises. Test whether a counterexample breaks the conclusion.",
    "critical": "Name the strongest piece of evidence and one alternative explanation for it.",
    "problem": "Identify the main constraint and a small experiment that could confirm it.",
    "creative": "Sketch two alternatives that use different resources. Test the more surprising one.",
    "decision": "Rank your trade-offs and explain what new evidence would reverse your choice.",
}


def prepare_feedback(request, item, data, manual):
    # A structured fallback keeps private free text out of the student channel.
    fallback = "Standard practice tip · " + PRACTICE[item.skill] if manual else ""
    update(item, **data, feedback=fallback, state=State.REVIEW)
    if not manual:
        generate(request, item, "feedback")
