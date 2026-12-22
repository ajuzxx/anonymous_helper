from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import assign_mentor


@receiver(user_logged_in)
def handle_user_login(sender, request, user, **kwargs):
    assign_mentor(user)