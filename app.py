import os
from datetime import datetime
from pathlib import Path
import re

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request
from waitress import serve

from deepseek_client import UpstreamError, ask_deepseek
from retrieval import LOCAL_ZONE, load_entries, normalize, retrieve
from safeguards import CallBudget, local_status, message
from language_support import EXTRA, LANGUAGES, detect_language, language_code


ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def reply(status, code, language, http=200, **extra):
    return jsonify(status=status, language=language, message=message(code, language),
                   items=[], **extra), http


def create_app(knowledge_dir=None):
    app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 8192
    app.json.ensure_ascii = False
    entries = load_entries(knowledge_dir or ROOT / "knowledge")
    prompt = (ROOT / "prompts/system.md").read_text(encoding="utf-8")
    budget = CallBudget()

    @app.after_request
    def response_headers(response):
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(413)
    def too_large(_):
        return reply("error", "input", "zh", 413)

    @app.get("/")
    def index():
        if (ROOT / "static/index.html").is_file():
            return app.send_static_file("index.html")
        return jsonify(service="黎安通 Li'an Buddy", endpoint="POST /api/ask")

    @app.get("/sources/<source_id>")
    def source(source_id):
        today = datetime.now(LOCAL_ZONE).date()
        for entry in entries:
            if entry.id == source_id and entry.expires >= today:
                return jsonify(entry.source())
        abort(404)

    @app.get("/api/languages")
    def languages():
        return jsonify([{"code": code, **info, "topics": EXTRA.get(code, {}).get("topics", {})}
                        for code, info in LANGUAGES.items()])

    @app.post("/api/ask")
    def ask():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return reply("error", "input", "zh", 400 if request.is_json else 415)
        lang = language_code(data.get("language", "zh"))
        question = data.get("question")
        school = data.get("school", "")
        chosen = language_code(data.get("reply_language"))
        if not lang or (data.get("reply_language") is not None and not chosen):
            return reply("error", "language", "zh", 400)
        lang = chosen or lang
        if (not isinstance(question, str) or not question.strip() or len(question) > 500
                or not isinstance(school, str) or len(school) > 100):
            return reply("error", "input", lang, 400)
        question, school = question.strip(), school.strip()
        # Reject ill-formed Unicode before sending strings to a JSON encoder.
        try:
            (question + school).encode("utf-8")
        except UnicodeEncodeError:
            return reply("error", "input", lang, 400)
        text = normalize(question)
        lang = chosen or detect_language(text, lang)
        immediate = local_status(text)
        if immediate:
            return reply(*immediate, lang)
        if school and local_status(normalize(school)):
            return reply("privacy", "privacy", lang)
        if re.search(r"(?:(?:我的)?证(?:件)?(?:丢了|丢失)|lost my (?:id|card)|ausweis verloren)[？?。.!！]*$", text) and not re.search(
                r"学生证|身份证|护照|student id|campus card|studierendenausweis|reisepass|personalausweis", text):
            return reply("clarify", "document", lang, clarify_kind="document")
        relevant, needs_school = retrieve(entries, question, school)
        if not relevant:
            if needs_school:
                return reply("clarify", "school", lang, clarify_kind="school")
            return reply("unknown", "unknown", lang)
        if not os.environ.get("DEEPSEEK_API_KEY", "").strip():
            return reply("error", "busy", lang, 503)
        # Only trust the actual peer. Reverse proxies may share a bucket.
        wait = budget.reserve(request.remote_addr or "local")
        if wait:
            response, http = reply("error", "limit", lang, 429)
            response.headers["Retry-After"] = str(wait)
            return response, http
        try:
            result = ask_deepseek(prompt, relevant, question, lang, school)
        except UpstreamError as exc:
            return reply("error", "busy", lang, exc.http_status)
        if needs_school and result["items"]:
            result["status"] = "partial"
            result["message"] = message("partial", lang) + " " + message("school", lang)
            result["clarify_kind"] = "school"
        return jsonify(result)

    return app


if __name__ == "__main__":
    serve(create_app(), host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8080")),
          threads=4, max_request_body_size=16384, log_socket_errors=False)
