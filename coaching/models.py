from django.conf import settings
from django.db import models
from django.db.models import F, Q

from assessments.models import Skill


class State(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    STARTED = "started", "In progress"
    SUBMITTED = "submitted", "Submitted"
    REVIEW = "review", "Awaiting mentor review"
    DONE = "done", "Completed"


ACTIVE = (State.PUBLISHED, State.STARTED)
PENDING = (State.SUBMITTED, State.REVIEW)


class Assignment(models.Model):
    """One task for one student, from the mentor's draft through final approval."""

    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    # The publishing mentor and the assigned student are separate users.
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assignments"
    )
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_assignments",
    )
    title = models.CharField(max_length=140)
    question = models.TextField(max_length=4000)
    skill = models.CharField(max_length=20, choices=Skill)
    difficulty = models.CharField(
        max_length=10, choices=Difficulty, default=Difficulty.MEDIUM
    )
    objective = models.TextField("Learning objective", max_length=1000)
    criteria = models.TextField("Evaluation criteria", max_length=2000)
    instructions = models.TextField(
        "Private AI coaching instructions", blank=True, max_length=1500
    )
    max_marks = models.PositiveIntegerField("Maximum marks", default=100)
    hints_enabled = models.BooleanField("Enable AI hints", default=True)
    independent = models.BooleanField("Independent assessment", default=False)
    state = models.CharField(max_length=16, choices=State, default=State.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    revision = models.PositiveIntegerField(default=0)

    # One student and one submission per assignment. Freeze answers on submit.
    hints = models.JSONField(default=list)
    hints_used = models.PositiveSmallIntegerField(default=0)
    initial = models.TextField(blank=True)
    answer = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True)

    # The AI suggestion is private. Only a completed review releases marks and feedback.
    evaluation = models.JSONField(null=True)
    marks = models.PositiveIntegerField("Final marks", null=True)
    notes = models.TextField("Private evaluation notes", blank=True, max_length=2500)
    areas = models.TextField(
        "Recommended improvement areas", blank=True, max_length=1500
    )
    feedback = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(max_marks__gt=0, marks__lte=F("max_marks")),
                name="valid_marks",
            ),
            models.CheckConstraint(
                condition=Q(independent=False) | Q(hints_enabled=False),
                name="independent_no_hints",
            ),
            models.CheckConstraint(
                condition=Q(hints_used=0) | Q(hints_enabled=True, hints_used__lte=3),
                name="valid_hint_count",
            ),
            models.CheckConstraint(
                condition=~Q(state="done")
                | Q(marks__isnull=False, completed_at__isnull=False),
                name="requires_final_marks",
            ),
        ]

    @property
    def percent(self):
        if self.state == State.DONE:
            return round(100 * self.marks / self.max_marks, 1)

    @property
    def revealed(self):
        return self.hints[: self.hints_used]
