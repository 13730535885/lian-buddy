"""Call the model once, then bind each returned checklist to a local source."""

import json
import os

import requests

from retrieval import FIELDS
from safeguards import message


ENDPOINT = "https://api.deepseek.com/chat/completions"
CONTRACT = """
本接口会用已核验的本地原文或已审校译文填充清单字段。遵循上面的 JSON 结构，
选择真正能回答提问的条目，不改变其 source_id。仅咨询渠道已知也可返回 partial。
不要仅凭检索命中就返回 answer。针对复合问题，只要有一个所问事项缺少依据就选 partial。
若是 partial，可额外给出 gap 字段，其值仅摘录用户问题中尚未解答的连续短语。
明确需要追问时在 clarify 状态加上 clarify_kind，值为 school 或 document。
"""


class UpstreamError(Exception):
    def __init__(self, diagnostic, http_status=502):
        super().__init__(diagnostic)
        self.http_status = http_status


def compose(payload, entries, question, language):
    if not isinstance(payload, dict) or payload.get("language") != language:
        raise ValueError("invalid language or envelope")
    status = payload.get("status")
    items = payload.get("items")
    if not isinstance(items, list) or len(items) > len(entries):
        raise ValueError("invalid items")
    result = {"status": status, "language": language, "items": []}
    if status in ("unknown", "clarify") and not items:
        code = "unknown" if status == "unknown" else payload.get("clarify_kind")
        if code not in ("unknown", "school", "document"):
            raise ValueError("invalid clarification")
        result["message"] = message(code, language)
        if status == "clarify":
            result["clarify_kind"] = code
        return result
    if status not in ("answer", "partial") or not items:
        raise ValueError("unsupported result")

    available = {entry.id: entry for entry in entries}
    original_language = False
    for candidate in items:
        if not isinstance(candidate, dict) or not isinstance(candidate.get("source_id"), str):
            raise ValueError("missing source")
        entry = available.pop(candidate["source_id"], None)
        if not entry:
            raise ValueError("unknown or repeated source")
        item = entry.item(language)
        item["original_fields"] = [key for key, heading in FIELDS.items()
                                   if language != "zh" and entry.data.get(heading)
                                   and not entry.data.get(f"{heading}.{language}")]
        item["source"] = entry.source()
        result["items"].append(item)
        original_language |= bool(item["original_fields"])
    result["message"] = message(status, language)
    gap = payload.get("gap")
    if status == "partial" and isinstance(gap, str) and 1 <= len(gap) <= 100 and gap in question:
        result["unanswered"] = gap
    if original_language:
        result["message"] += " " + message("original", language)
    return result


def configured_key():
    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not key:
        raise UpstreamError("本地 Key 为空。请复制完整密钥。", 503)
    if key.startswith(("$env:", "DEEPSEEK_API_KEY=", "Bearer ", "Read-Host ")):
        raise UpstreamError("复制的内容包含命令、变量名或请求头。请仅复制密钥本身。", 503)
    if any(mark in key for mark in ("***", "•••", "…", "...")):
        raise UpstreamError("复制的内容含有遮盖或省略符。请使用创建时保存的完整密钥。", 503)
    if "\n" in key or "\r" in key:
        raise UpstreamError("复制的内容包含多行。请只选择密钥所在的一行。", 503)
    if any(char.isspace() for char in key):
        raise UpstreamError("密钥中间含有空白。请检查是否连同说明文字一起复制。", 503)
    if not key.isprintable():
        raise UpstreamError("输入含不可见的控制字符。请从密钥来源直接复制。", 503)
    if not key.isascii():
        raise UpstreamError("输入含非 ASCII 字符。请检查是否复制了中文说明或全角标点。", 503)
    return key


def ask_deepseek(prompt, entries, question, language, school):
    key = configured_key()
    context = {"question": question, "reply_language": language, "school": school,
               "entries": [{"source": e.source(), "checklist": e.item(language)} for e in entries]}
    body = {
        "model": (os.getenv("DEEPSEEK_MODEL") or "").strip() or "deepseek-flash",
        "messages": [
            {"role": "system", "content": prompt + "\n" + CONTRACT},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
        "max_tokens": 1800,
        "stream": False,
    }
    try:
        response = requests.post(
            ENDPOINT, headers={"Authorization": "Bearer " + key},
            json=body, timeout=(4, 25), allow_redirects=False,
        )
    except requests.Timeout:
        raise UpstreamError("请求超时。请稍后再试。", 504) from None
    except requests.exceptions.ProxyError:
        raise UpstreamError("代理连接失败。请检查当前终端的网络代理设置。") from None
    except requests.exceptions.SSLError:
        raise UpstreamError("TLS 握手或证书验证失败。请检查系统时间和网络证书配置。") from None
    except requests.RequestException:
        raise UpstreamError("网络请求未完成。请检查当前终端能否访问 api.deepseek.com。") from None

    status = response.status_code
    if status != 200:
        hint = {
            400: "请核对模型名和请求参数。", 401: "认证失败，请核对当前终端的 Key。",
            402: "请在 DeepSeek 开放平台查看可用余额。", 403: "访问被拒绝，请核对账户权限。",
            404: "请核对接口路径和模型名。", 422: "请核对模型名和请求参数。",
            429: "请求受限，请稍后重试。",
        }.get(status, "请稍后重试。" if status >= 500 else "请核对接口配置。")
        raise UpstreamError(f"上游 HTTP {status}。{hint}", 503 if status in (401, 402, 403, 429, 503) else 502)

    try:
        choice = response.json()["choices"][0]
        if choice["finish_reason"] != "stop":
            raise UpstreamError("上游 HTTP 200，但模型未正常完成输出。")
        content = choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise UpstreamError("上游 HTTP 200，但响应缺少可读取的对话结果。") from None
    if not isinstance(content, str) or not content.strip():
        raise UpstreamError("上游 HTTP 200，但模型回复为空。可以再试一次。")
    try:
        payload = json.loads(content)
    except ValueError:
        raise UpstreamError("上游 HTTP 200，但模型回复不是有效的 JSON。") from None
    try:
        return compose(payload, entries, question, language)
    except (ValueError, TypeError):
        raise UpstreamError("上游 HTTP 200，但回复未通过项目的语言、状态或来源校验。") from None
