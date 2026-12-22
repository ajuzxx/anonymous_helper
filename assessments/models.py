from django.conf import settings
from django.db import models


class Skill(models.TextChoices):
    LOGIC = "logic", "Logical reasoning"
    CRITICAL = "critical", "Critical thinking"
    PROBLEM = "problem", "Problem solving"
    CREATIVE = "creative", "Creativity"
    DECISION = "decision", "Decision making"


class Diagnostic(models.Model):
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    responses = models.JSONField()
    result = models.JSONField(null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    evaluating_at = models.DateTimeField(null=True)
