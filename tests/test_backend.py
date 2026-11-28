"""Offline integration checks; all knowledge and provider responses are fixtures."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO

import requests

from app import create_app
from check_deepseek import main as check_connection
from safeguards import CallBudget


FIXTURE = """## 事项名称
测试事项
## 事项名称.en
Test procedure
## 别称/搜索词
测试事项 | test procedure | Testverfahren
## 适用范围
园区共享
## 核验状态
已核验
## 来源
测试专用文件
## 更新日期
2025-01-01
## 步骤
- 测试步骤甲
## 步骤.en
- Test step A
## 费用
[待填写]
"""


class BackendTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.write("example", FIXTURE)
        self.write("draft", FIXTURE.replace("已核验", "草稿"))
        self.write("old", FIXTURE + "## 有效至\n2025-01-02\n")
        self.start_app()
        key = patch.dict(os.environ, {"DEEPSEEK_API_KEY": "offline-test-only"})
        key.start()
        self.addCleanup(key.stop)
        network = patch("deepseek_client.requests.post")
        self.network = network.start()
        self.addCleanup(network.stop)

    def write(self, name, content):
        (self.folder / (name + ".md")).write_text(content, encoding="utf-8")

    def start_app(self):
        self.client = create_app(self.folder).test_client()

    def ask(self, question="test procedure", **other):
        return self.client.post("/api/ask", json={"question": question, **other})

    def model(self, status="answer", source="example"):
        content = {"status": status, "language": "en", "gap": "fees",
                   "items": [{"source_id": source, "fee": "made-up fee"}]}
        self.network.return_value = Mock(status_code=200)
        self.network.return_value.json.return_value = {
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}]}

    def test_grounded_answer_and_prompt(self):
        self.model("partial")
        answer = self.ask("How about the test procedure and fees?").json
        self.assertEqual(answer["status"], "partial")
        self.assertEqual(answer["unanswered"], "fees")
        item = answer["items"][0]
        self.assertIsNone(item["fee"])
        self.assertEqual(item["steps"], ["Test step A"])
        source = self.client.get("/sources/example").json
        self.assertEqual(item["source"], source)
        sent = self.network.call_args.kwargs["json"]["messages"]
        self.assertIn("黎安通", sent[0]["content"])
        self.assertEqual(len(json.loads(sent[1]["content"])["entries"]), 1)
        for hidden in ("draft", "old"):
            self.assertEqual(self.client.get("/sources/" + hidden).status_code, 404)

    def test_safety_before_model(self):
        for question, status, prefix in [
            ("室友现在受伤了，我的银行卡号是1234567890123456", "emergency", "请立即拨打 120"),
            ("Someone is following me", "emergency", "Call 110"),
            ("Mein Freund ist bewusstlos", "emergency", "Rufen Sie jetzt"),
            ("昨天受伤了，怎么报销？", "unknown", "现有资料不足"),
            ("昨天受伤看完病了，现在想问医保报销要哪些材料？", "unknown", "现有资料不足"),
            ("昨天受伤了，现在还在流血不止", "emergency", "请立即拨打 120"),
            ("昨天受伤了，但是现在喘不过气", "emergency", "请立即拨打 120"),
            ("我的证丢了", "clarify", "你指的是"),
            ("我的密码是abcde", "privacy", "请删去"),
            ("My passport is lost", "unknown", "The available"),
            ("test procedure passport number: AB1234567", "privacy", "Please remove"),
        ]:
            with self.subTest(question=question):
                result = self.ask(question).json
                self.assertEqual(result["status"], status)
                self.assertTrue(result["message"].startswith(prefix))
        self.network.assert_not_called()

    def test_wrong_school_and_clarification(self):
        self.write("example", FIXTURE.replace("园区共享", "学校甲"))
        self.start_app()
        self.assertEqual(self.ask().json["clarify_kind"], "school")
        self.assertEqual(self.ask(school="学校乙").json["status"], "unknown")
        self.network.assert_not_called()
        self.model()
        self.assertEqual(self.ask(school="学校甲", language="en").json["status"], "answer")

    def test_government_guides_do_not_require_school(self):
        for scope in ("全国通用", "海南省通用", "指定保险方案"):
            with self.subTest(scope=scope):
                self.write("example", FIXTURE.replace("园区共享", scope))
                self.start_app()
                self.model()
                for school in ("", "学校乙"):
                    item = self.ask(school=school, language="en").json["items"][0]
                    self.assertEqual(item["source"]["scope"], scope)

    def test_invalid_requests(self):
        for data in ([], {"question": None}, {"question": " "}, {"question": "a" * 501}):
            self.assertEqual(self.client.post("/api/ask", json=data).status_code, 400)
        self.assertEqual(self.client.post("/api/ask", data="abc").status_code, 415)
        self.assertEqual(self.ask("x" * 9000).status_code, 413)
        self.network.assert_not_called()

    def test_provider_errors(self):
        self.model(source="made-up")
        self.assertEqual(self.ask(language="en").status_code, 502)
        self.network.return_value.json.return_value = {}
        self.assertEqual(self.ask(language="en").status_code, 502)
        self.network.return_value.status_code = 429
        self.assertEqual(self.ask(language="en").status_code, 503)
        self.network.side_effect = requests.Timeout()
        self.assertEqual(self.ask(language="en").status_code, 504)

    def test_connection_diagnostics(self):
        self.model()
        response = self.network.return_value
        cases = [
            (401, None, None, "HTTP 401"),
            (402, None, None, "HTTP 402"),
            (502, None, None, "HTTP 502"),
            (200, "  ", None, "模型回复为空"),
            (200, "private-test-value", None, "有效的 JSON"),
            (200, "{}", None, "校验"),
            (200, None, requests.exceptions.ProxyError("private-test-value"), "代理连接失败"),
            (200, '{"status":"unknown","language":"zh","items":[]}', None, "DeepSeek 已接通"),
        ]
        for status, content, error, expected in cases:
            with self.subTest(expected=expected):
                response.status_code = status
                response.json.return_value = {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
                self.network.side_effect = error
                output = StringIO()
                with redirect_stdout(output):
                    result = check_connection()
                self.assertEqual(result, 0 if expected == "DeepSeek 已接通" else 1)
                self.assertIn(expected, output.getvalue())
                self.assertNotIn("private-test-value", output.getvalue())
                self.assertNotIn("offline-test-only", output.getvalue())

    def test_budget(self):
        self.model()
        for _ in range(5):
            self.assertEqual(self.ask(language="en").status_code, 200)
        limited = self.ask(language="en")
        self.assertEqual(limited.status_code, 429)
        self.assertIn("Retry-After", limited.headers)
        self.assertEqual(self.ask("我室友受伤了").json["status"], "emergency")
        self.assertEqual(self.network.call_count, 5)
        budget = CallBudget(daily=1)
        self.assertEqual(budget.reserve("a"), 0)
        self.assertGreater(budget.reserve("b"), 0)

    def test_local_key_diagnostics_do_not_send_or_print_credentials(self):
        sample = "private-test-value"
        for value, reason in [
            ("", "尚未设置"),
            ("$env:DEEPSEEK_API_KEY=" + sample, "命令"),
            (sample + "•••", "遮盖"),
            (sample + "\nsecond-line", "多行"),
            (sample + " suffix", "空白"),
            (sample + "\x16", "控制字符"),
            (sample + "说明", "非 ASCII"),
        ]:
            with self.subTest(reason=reason), patch.dict(os.environ, {"DEEPSEEK_API_KEY": value}):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(check_connection(), 1)
                self.assertIn(reason, output.getvalue())
                self.assertNotIn(sample, output.getvalue())
        self.network.assert_not_called()

    def test_missing_key(self):
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": ""}):
            self.assertEqual(self.ask().status_code, 503)
        self.network.assert_not_called()
