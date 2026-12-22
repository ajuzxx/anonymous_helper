from unittest.mock import patch

from django.test import TestCase, override_settings

from accounts.models import User
from config import ai

from .models import Diagnostic, Skill


class DiagnosticTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user("learner")
        self.client.force_login(self.student)
        self.answers = {
            key: f"Test the constraints for {key} with an experiment."
            for key in Skill.values
        }

    @patch("config.ai.diagnostic")
    def test_gate_save_retry_cache(self, evaluate):
        self.assertRedirects(self.client.get("/student/"), "/diagnostic/")
        self.assertRedirects(self.client.get("/student/work/12/"), "/diagnostic/")
        self.assertNotContains(self.client.get("/diagnostic/"), "Reveal next")
        self.client.post("/diagnostic/", {"logic": "short"})
        self.assertFalse(Diagnostic.objects.exists())
        evaluate.side_effect = ai.Unavailable
        self.assertRedirects(
            self.client.post("/diagnostic/", self.answers), "/student/"
        )
        record = Diagnostic.objects.get()
        self.assertEqual(len(record.responses), 5)
        self.assertIsNone(record.result)
        evaluate.side_effect = None
        evaluate.return_value = {key: 70 for key in Skill.values} | {
            "summary": "Good work"
        }
        self.client.post("/diagnostic/", {"action": "retry"})
        self.client.post("/diagnostic/", {"action": "retry"})
        self.assertContains(self.client.get("/diagnostic/"), "Good work")
        self.assertContains(self.client.get("/student/"), "baseline")
        self.assertEqual(evaluate.call_count, 2)

    @override_settings(COHERE_API_KEY="")
    def test_missing_key(self):
        with self.assertRaises(ai.Unavailable):
            ai.diagnostic({})

    @override_settings(COHERE_API_KEY="test-only")
    @patch("cohere.ClientV2")
    def test_invalid_provider_response(self, client):
        import json

        chat = client.return_value.chat
        valid = dict.fromkeys(
            ("summary", "strengths", "weaknesses", "improvements", "evidence"), "test"
        )
        for skill in Skill.values:
            for criterion in ai.RUBRIC:
                valid[f"{skill}_{criterion}"] = 18
        for data in (
            "garbage",
            "{}",
            json.dumps(valid | {"logic_evidence": 26}),
            json.dumps(valid | {"critical_constraints": True}),
            json.dumps(valid | {"summary": []}),
        ):
            chat.return_value.message.content.__getitem__.return_value.text = data
            with self.assertRaises(ai.Unavailable):
                ai.diagnostic(self.answers)
        chat.return_value.message.content.__getitem__.return_value.text = json.dumps(
            valid
        )
        result = ai.diagnostic(self.answers)
        self.assertEqual(result["logic"], 72)
        self.assertEqual(len(result["breakdown"]), 5)
        chat.side_effect = TimeoutError
        with self.assertRaises(ai.Unavailable):
            ai.diagnostic(self.answers)
