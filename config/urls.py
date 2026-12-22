from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path

from accounts import views as accounts
from assessments.views import diagnostic
from coaching import dashboard, views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", accounts.home, name="home"),
    path(
        "login/",
        auth.LoginView.as_view(
            template_name="auth.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("register/", accounts.register, name="register"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("diagnostic/", diagnostic, name="diagnostic"),
    path("student/", dashboard.student, name="student"),
    path("student/work/<int:pk>/", views.work, name="work"),
    path("mentor/", dashboard.mentor, name="mentor"),
    path("mentor/students/<int:pk>/", dashboard.profile, name="profile"),
    path("mentor/create/", views.create, name="create"),
    path("mentor/work/<int:pk>/", views.manage, name="manage"),
]
