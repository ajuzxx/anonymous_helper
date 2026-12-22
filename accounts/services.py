from django.db.models import Count, Q

from .models import User


def assign_mentor(student):

    if student.is_superuser or student.role != User.Role.STUDENT:
        return None

    if student.mentor_id is not None:
        return student.mentor

    mentor = (
        User.objects.filter(
            role=User.Role.MENTOR,
            is_active=True,
            is_superuser=False
        )
        .annotate(
            student_count=Count(
                "students",
                filter=Q(
                    students__role=User.Role.STUDENT,
                    students__is_superuser=False,
                    students__is_active=True
                )
            )
        )
        .order_by("student_count", "id")
        .first()
    )

    if mentor:
        student.mentor = mentor
        student.save(update_fields=["mentor"])

    return mentor