"""Exercise the language contract through the same API used by the mobile UI."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import create_app
from language_support import EXTRA
from test_backend import FIXTURE


class LanguageTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        directory = Path(folder.name)
        (directory / "dorm-repair.md").write_text(
            FIXTURE + "## 步骤.fr\n- Étape de test\n", encoding="utf-8")
        self.client = create_app(directory).test_client()

    def ask(self, question, **settings):
        return self.client.post("/api/ask", json={"question": question, **settings})

    def test_menu_and_validation(self):
        menu = {row["code"]: row for row in self.client.get("/api/languages").json}
        self.assertEqual(set(menu), set(EXTRA) | {"zh", "en", "de"})
        self.assertEqual({k for k, row in menu.items() if row["direction"] == "rtl"}, {"he", "ar", "ary"})
        for invalid in ([], "zz"):
            self.assertEqual(self.ask("?", reply_language=invalid).status_code, 400)

    @patch("deepseek_client.requests.post")
    def test_offline_responses_per_locale(self, network):
        for code, row in EXTRA.items():
            with self.subTest(language=code):
                for cue, status, number in (("medical_terms", "emergency", "120"), ("danger_terms", "emergency", "110")):
                    result = self.ask(row[cue][0], language=code).json
                    self.assertEqual((result["status"], result["language"]), (status, code))
                    self.assertIn(number, result["message"])
                result = self.ask(row["sensitive_labels"][0] + ": abc123", reply_language=code).json
                self.assertEqual(result["message"], row["messages"]["privacy"])
                self.assertEqual(self.ask("?", reply_language=code).json["message"], row["messages"]["unknown"])
        network.assert_not_called()

    def test_detect_and_override(self):
        for question, language in [
            ("Мой друг без сознания", "ru"), ("Où est le bureau ?", "fr"),
            ("어디에서 신청하나요?", "ko"), ("มีคนตามฉัน", "th"),
            ("איפה נרשמים?", "he"), ("用俄语回答，可以吗？", "ru"),
        ]:
            self.assertEqual(self.ask(question).json["language"], language)
        result = self.ask("My friend is unconscious", reply_language="vi").json
        self.assertEqual(result["message"], EXTRA["vi"]["messages"]["medical"])
        self.assertEqual(self.ask("mon ami était inconscient hier").json["status"], "unknown")

    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-only"})
    @patch("deepseek_client.requests.post")
    def test_regional_questions_reach_same_source(self, network):
        for tag, language, question in (
                ("pt-BR", "pt", "O ar do alojamento quebrou. Onde peço conserto?"),
                ("es-VE", "es", "El aire de la residencia no enfría. ¿A quién aviso?"),
                ("es-CL", "es", "Se echó a perder el aire acondicionado de la residencia."),
                ("ar-MA", "ary", "فين نبلغ؟ الكليم خاسر فالسكن"),
                ("fr-MA", "fr", "Comment signaler la climatisation en panne ?")):
            with self.subTest(tag=tag):
                network.return_value.status_code = 200
                payload = {"language": language, "status": "answer", "items": [{"source_id": "dorm-repair"}]}
                network.return_value.json.return_value = {"choices": [
                    {"finish_reason": "stop", "message": {"content": json.dumps(payload)}}]}
                result = self.ask(question, language=tag).json
                self.assertEqual(result["language"], language)
                self.assertEqual(result["items"][0]["source"]["id"], "dorm-repair")

    def test_arabic_choice_and_amazigh_library_term(self):
        from retrieval import load_entries, retrieve
        self.assertEqual(self.ask("bghit nswl", language="ar-MA").json["language"], "ary")
        self.assertEqual(self.ask("فين نسول", reply_language="ar-MA").json["language"], "ar")
        self.assertEqual(self.ask("ما كيتنفسش", reply_language="ary-MA").json["status"], "emergency")
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "library-borrowing.md").write_text(FIXTURE, encoding="utf-8")
            found, _ = retrieve(load_entries(path), "ⵜⴰⵙⴷⵍⵉⵙⵜ")
            self.assertEqual([entry.id for entry in found], ["library-borrowing"])

    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": ""})
    def test_each_new_language_finds_same_dorm_source(self):
        for code, row in EXTRA.items():
            with self.subTest(language=code):
                # A grounded match reaches the key check; a miss returns unknown.
                self.assertEqual(self.ask(row["dorm_aliases"][0], language=code).status_code, 503)

    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-only"})
    @patch("deepseek_client.requests.post")
    def test_french_question_to_checklist(self, network):
        network.return_value.status_code = 200
        payload = {"status": "answer", "language": "fr", "items": [{"source_id": "dorm-repair"}]}
        network.return_value.json.return_value = {"choices": [
            {"finish_reason": "stop", "message": {"content": json.dumps(payload)}}]}
        result = self.ask("Comment signaler la climatisation en panne ?").json
        self.assertEqual(result["language"], "fr")
        item = result["items"][0]
        self.assertEqual(item["steps"], ["Étape de test"])
        self.assertEqual(item["original_fields"], ["title"])
        self.assertEqual(item["source"]["id"], "dorm-repair")
