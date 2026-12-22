from django.test import Client, TestCase

from .models import User


class AccessTests(TestCase):
    def setUp(self):
        self.mentor = User.objects.create_user("mentor", role="mentor")
        self.password = "SeaGlass-787-bridge"

    def test_registration_allocates_only_once(self):
        self.client.post(
            "/register/",
            {
                "username": "reader",
                "password1": self.password,
                "password2": self.password,
                "role": "mentor",
                "is_staff": True,
            },
        )
        student = User.objects.get(username="reader")
        self.assertEqual(student.role, "student")
        self.assertFalse(student.is_staff)
        self.assertEqual(student.mentor, self.mentor)
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertRedirects(self.client.post("/logout/"), "/login/")
        second = User.objects.create_user("next", role="mentor")
        self.assertRedirects(
            self.client.post(
                "/login/", {"username": "reader", "password": self.password}
            ),
            "/",
            fetch_redirect_response=False,
        )
        student.refresh_from_db()
        self.assertEqual(student.mentor, self.mentor)
        newcomer = User.objects.create_user("new")
        self.client.force_login(newcomer)
        newcomer.refresh_from_db()
        self.assertEqual(newcomer.mentor, second)

    def test_validation_and_csrf(self):
        self.client.post(
            "/register/", {"username": "weak", "password1": "123", "password2": "123"}
        )
        self.assertFalse(User.objects.filter(username="weak").exists())
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/register/").status_code, 403
        )

    def test_redirects(self):
        self.assertRedirects(self.client.get("/mentor/"), "/login/?next=/mentor/")
        self.client.force_login(self.mentor)
        self.assertRedirects(self.client.get("/"), "/mentor/")
        self.assertEqual(self.client.get("/student/").status_code, 403)
        self.client.force_login(
            User.objects.create_superuser("admin", password=self.password)
        )
        self.assertRedirects(self.client.get("/"), "/admin/")
