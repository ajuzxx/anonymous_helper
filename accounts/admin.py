from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "id",
        "username",
        "email",
        "role",
        "mentor",
        "is_active",
    )

    list_filter = ("role", "is_active")

    fieldsets = UserAdmin.fieldsets + (
        ("Coaching Details", {
            "fields": ("role", "mentor")
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Coaching Details", {
            "fields": ("role", "mentor")
        }),
    )