from functools import wraps

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .models import User


class Registration(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = Registration(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "auth.html", {"form": form, "register": True})


@login_required
def home(request):
    if request.user.is_superuser:
        return redirect("admin:index")
    return redirect("mentor" if request.user.role == User.Role.MENTOR else "student")


def role_required(role, *, diagnostic=False):
    """Run these checks before opening a page. Only the diagnostic can skip its own gate."""

    def decorate(view):
        @login_required
        @wraps(view)
        def guarded(request, *args, **kwargs):
            user = request.user
            if user.is_superuser:
                return redirect("admin:index")
            if user.role != role:
                raise PermissionDenied
            if (
                role == User.Role.STUDENT
                and not diagnostic
                and not hasattr(user, "diagnostic")
            ):
                return redirect("diagnostic")
            return view(request, *args, **kwargs)

        return guarded

    return decorate


mentor_only = role_required(User.Role.MENTOR)
student_only = role_required(User.Role.STUDENT)
