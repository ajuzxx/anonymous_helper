"""Handle assignment forms. Dashboard pages live in dashboard.py."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import mentor_only, student_only

from .forms import AnswerForm, AssignmentForm, HintForm, ReviewForm
from .models import ACTIVE, PENDING, State
from .services import (
    StaleAction,
    assigned,
    generate,
    prepare_feedback,
    save_attempt,
    submit,
    update,
)


def check_revision(request, item):
    """A form opened before the latest save must not overwrite that save."""
    if request.POST.get("revision") != str(item.revision):
        raise StaleAction


def show_latest(request):
    messages.warning(
        request, "This action is no longer available. Check the latest saved version."
    )
    return redirect(request.path)


@mentor_only
def create(request):
    initial = {"student": request.GET.get("student")}
    form = AssignmentForm(request.user, request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        # The mentor comes from the logged-in user, never from a form field.
        item = form.save(commit=False)
        item.mentor = request.user
        if not item.hints_enabled:
            item.state = State.PUBLISHED
        item.save()
        if item.hints_enabled:
            generate(request, item, "hints")
        return redirect("manage", item.pk)
    return render(request, "create.html", {"form": form})


def handle_draft(request, item, hint_form):
    """Only the mentor can publish a draft, with three hints or with none."""
    action = request.POST.get("action")
    if action == "generate":
        generate(request, item, "hints")
    elif action == "disable":
        update(item, hints=[], hints_enabled=False, state=State.PUBLISHED)
    elif action == "publish":
        if hint_form.is_valid():
            hints = list(hint_form.cleaned_data.values())
            update(item, hints=hints, state=State.PUBLISHED)
    else:
        raise StaleAction


def handle_review(request, item, review):
    """Preparing a preview and releasing it are separate mentor actions."""
    action = request.POST.get("action")
    if action == "retry" and not item.evaluation and not item.feedback:
        generate(request, item, "evaluate")
    elif action in ("feedback", "manual") and not item.feedback:
        if review.is_valid():
            prepare_feedback(
                request, item, review.cleaned_data, manual=action == "manual"
            )
    elif action == "approve" and item.feedback and item.marks is not None:
        update(item, state=State.DONE, completed_at=timezone.now())
    elif action == "revise" and item.feedback:
        update(item, feedback="")
    else:
        raise StaleAction


@mentor_only
def manage(request, pk):
    # Limit the query before looking up the ID, even if someone changes the URL.
    item = get_object_or_404(assigned(request.user), pk=pk)
    action = request.POST.get("action")
    initial_hints = dict(zip(HintForm.base_fields, item.hints))
    hint_form = HintForm(
        request.POST if action == "publish" else None, initial=initial_hints
    )
    review_data = request.POST if action in ("feedback", "manual") else None
    review = ReviewForm(review_data, instance=item)

    if request.method == "POST":
        try:
            check_revision(request, item)
            if item.state == State.DRAFT:
                handle_draft(request, item, hint_form)
            elif item.state in PENDING:
                handle_review(request, item, review)
            else:
                raise StaleAction
        except StaleAction:
            return show_latest(request)

        # Redirect after a successful save so refreshing the page is safe.
        if not hint_form.errors and not review.errors:
            return redirect("manage", item.pk)

    return render(
        request,
        "manage.html",
        {
            "item": item,
            "hint_form": hint_form,
            "review": review,
            "pending": item.state in PENDING,
        },
    )


@student_only
def work(request, pk):
    visible = request.user.assignments.exclude(state=State.DRAFT)
    item = get_object_or_404(visible, pk=pk)
    action = request.POST.get("action")
    form = AnswerForm(
        request.POST or None,
        initial={"answer": item.answer},
        first_hint=action == "hint" and item.hints_used == 0,
    )

    if request.method == "POST" and form.is_valid():
        if item.state not in ACTIVE or action not in ("save", "hint", "submit"):
            return show_latest(request)
        try:
            check_revision(request, item)
            answer = form.cleaned_data["answer"]
            if action == "submit":
                submit(request, item, answer)
                messages.success(request, "Answer submitted for mentor review.")
            else:
                save_attempt(item, answer, reveal=action == "hint")
                messages.success(
                    request, "Attempt saved." if action == "hint" else "Draft saved."
                )
        except StaleAction:
            return show_latest(request)
        return redirect("work", item.pk)

    return render(
        request,
        "work.html",
        {"item": item, "form": form, "active": item.state in ACTIVE},
    )
