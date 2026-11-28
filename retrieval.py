"""One Markdown file per procedure. Sections use '## 名称' headings.

Required publication metadata: 核验状态 (已核验), 事项名称, 适用范围,
来源 (public document title), 更新日期 (ISO date). Optional: 来源链接,
有效至, 学校别称. Use a school name or a value in GENERAL_SCOPES for 适用范围.
别称/搜索词 and 学校别称 accept one entry per line or | separators.
Reviewed translations use parallel sections, e.g. '## 步骤.en'.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import re
from urllib.parse import urlsplit
from language_support import TOPIC_TERMS, fold


LOCAL_ZONE = timezone(timedelta(hours=8))
GENERAL_SCOPES = {"园区共享", "海南省通用", "全国通用", "指定保险方案"}
FIELDS = {
    "title": "事项名称", "audience": "适用对象", "materials": "材料",
    "location": "地点", "hours": "时间", "steps": "步骤", "fee": "费用",
    "notes": "注意事项", "department": "联系部门",
}
LIST_FIELDS = {"materials", "steps", "notes"}


def normalize(value):
    return fold(value)


def matches(term, question):
    term = normalize(term)
    if re.fullmatch(r"[a-zäöüß0-9 '\-]+", term):
        return bool(re.search(r"(?<![a-zäöüß0-9])" + re.escape(term) + r"(?![a-zäöüß0-9])", question))
    return bool(term and term in question)


def split_terms(value):
    return [s.strip() for s in re.split(r"[|,，、;；\n]", value) if s.strip()]


def sections(content):
    result = {}
    pieces = re.split(r"^## (.+?)\s*$", content, flags=re.MULTILINE)
    for heading, block in zip(pieces[1::2], pieces[2::2]):
        lines = [re.sub(r"^(?:[-*]|\d+[.)、])\s*", "", line.strip())
                 for line in block.splitlines() if line.strip()]
        value = "\n".join(lines)
        if heading in result:
            raise ValueError("duplicate Markdown section")
        result[heading] = "" if "[待填写]" in value or "待核验" in value else value
    return result


@dataclass
class Entry:
    id: str
    data: dict
    expires: date

    def source(self):
        return {"id": self.id, "file": f"knowledge/{self.id}.md",
                "title": self.data["来源"], "updated": self.data["更新日期"],
                "scope": self.data["适用范围"], "url": self.data.get("来源链接") or None}

    def item(self, language):
        result = {"source_id": self.id}
        for key, heading in FIELDS.items():
            original = self.data.get(heading, "")
            value = original
            if original and language != "zh":
                value = self.data.get(f"{heading}.{language}") or original
            result[key] = value.splitlines() if key in LIST_FIELDS else value or None
        return result


def load_entries(folder):
    entries = []
    for path in sorted(folder.glob("*.md")):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", path.stem):
            continue
        data = sections(path.read_text(encoding="utf-8-sig"))
        if data.get("核验状态") != "已核验":
            continue
        if not all(data.get(k) for k in ("事项名称", "来源", "适用范围", "更新日期")):
            continue
        try:
            updated = date.fromisoformat(data["更新日期"])
            expires = date.fromisoformat(data["有效至"]) if data.get("有效至") else date.max
            url = urlsplit(data.get("来源链接", ""))
            if url.geturl() and (url.scheme not in {"http", "https"} or not url.hostname or url.username):
                continue
        except ValueError:
            continue
        if updated <= datetime.now(LOCAL_ZONE).date():
            entries.append(Entry(path.stem, data, expires))
    return entries


def retrieve(entries, question, school=""):
    today = datetime.now(LOCAL_ZONE).date()
    active = [entry for entry in entries if entry.expires >= today]
    query = normalize(question)
    schools = set()
    for entry in active:
        scope = entry.data["适用范围"]
        aliases = [scope, *split_terms(entry.data.get("学校别称", ""))]
        if scope in GENERAL_SCOPES:
            continue
        for alias in aliases:
            name = normalize(alias)
            if school:
                identified = name == normalize(school)
            else:
                identified = re.search(
                    r"(?:我是|我来自|我在|就读于|i study at |i attend |i.m (?:a student at |from )|"
                    r"ich studiere an (?:der |dem )?)" + re.escape(name), query)
            if identified:
                schools.add(scope)
                break

    ranked = []
    missing_school = False
    for entry in active:
        data = entry.data
        terms = [data["事项名称"], *split_terms(data.get("别称/搜索词", ""))]
        topic = data.get("检索主题") or entry.id
        terms.extend(TOPIC_TERMS.get(topic, ()))
        terms.extend(v for k, v in data.items() if k.startswith("事项名称.") and v)
        score = max((len(term) for term in terms if matches(term, query)), default=0)
        if not score:
            continue
        if data["适用范围"] not in GENERAL_SCOPES:
            if not school and len(schools) != 1:
                missing_school = True
                continue
            if schools != {data["适用范围"]}:
                continue
        ranked.append((score, entry))
    ranked.sort(key=lambda pair: -pair[0])
    return [entry for _, entry in ranked[:3]], missing_school
