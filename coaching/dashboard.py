from statistics import mean

from django.db.models import Count
from django.shortcuts import get_object_or_404, render

from accounts.views import mentor_only, student_only
from assessments.models import Skill

from .models import ACTIVE, PENDING, State
from .services import assigned, students_for


def average(items):
    return round(mean(item.percent for item in items), 1) if items else None


def progress(person, items):
    """Completion counts published work. Marks count only approved reviews."""
    items = list(items)
    visible = [a for a in items if a.state != State.DRAFT]
    done = sorted(
        (a for a in visible if a.state == State.DONE), key=lambda a: a.completed_at
    )
    practice = [a for a in done if not a.independent]
    independent = [a for a in done if a.independent]
    assisted = [a for a in practice if a.hints_used]
    hints = [a for a in visible if a.submitted_at and a.hints_enabled]
    hints.sort(key=lambda a: a.submitted_at)
    record = getattr(person, "diagnostic", None)
    scores = record.result if record else None
    skills = [
        {
            "name": key.label,
            "baseline": scores[key] if scores else None,
            "practice": average([a for a in practice if a.skill == key]),
            "independent": average([a for a in independent if a.skill == key]),
        }
        for key in Skill
    ]
    # None becomes a gap in the chart. A missing mark is different from zero.
    charts = {
        "labels": Skill.labels,
        "baseline": [scores[k] for k in Skill] if scores else [],
        "titles": [a.title for a in done],
        "practice": [None if a.independent else a.percent for a in done],
        "independent": [a.percent if a.independent else None for a in done],
        "hint_titles": [a.title for a in hints],
        "hints": [a.hints_used for a in hints],
    }
    return {
        "person": person,
        "items": items,
        "record": record,
        "skills": skills,
        "charts": charts,
        "active": sum(a.state in ACTIVE for a in visible),
        "pending": sum(a.state in PENDING for a in visible),
        "completed": len(done),
        "total": len(visible),
        "completion": round(100 * len(done) / len(visible)) if visible else None,
        "average": average(done),
        "assisted": average(assisted),
        "independent": average(independent),
        "recent": list(reversed(done[-3:])),
    }


@student_only
def student(request):
    return render(
        request,
        "dashboard.html",
        progress(request.user, request.user.assignments.exclude(state=State.DRAFT)),
    )


@mentor_only
def profile(request, pk):
    person = get_object_or_404(students_for(request.user), pk=pk)
    return render(
        request,
        "dashboard.html",
        progress(person, assigned(request.user).filter(student=person)),
    )


@mentor_only
def mentor(request):
    items = assigned(request.user)
    students = (
        students_for(request.user).select_related("diagnostic").order_by("username")
    )
    counts = dict(items.order_by().values_list("state").annotate(count=Count("pk")))
    return render(
        request,
        "mentor.html",
        {
            "students": students,
            "active": sum(counts.get(k, 0) for k in ACTIVE),
            "pending": sum(counts.get(k, 0) for k in PENDING),
            "completed": counts.get(State.DONE, 0),
            "recent": items.exclude(submitted_at=None).order_by("-submitted_at")[:8],
            "drafts": items.filter(state=State.DRAFT),
            "queue": items.filter(state__in=PENDING).order_by("submitted_at"),
        },
    )
