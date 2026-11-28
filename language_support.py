"""Offline language selection, localized responses and procedure search terms."""

import json
from pathlib import Path
import re
import unicodedata


EXTRA = json.loads((Path(__file__).parent / "locales/extended.json").read_text(encoding="utf-8"))
BASE = {
    "zh": ("中文", "中文", "Chinese"), "en": ("English", "英语", "English"),
    "de": ("Deutsch", "德语", "German"),
}
LANGUAGES = {code: {"name": name, "name_zh": zh, "name_en": en, "direction": "ltr"}
             for code, (name, zh, en) in BASE.items()}
LANGUAGES.update({code: {key: row[key] for key in ("name", "name_zh", "name_en", "direction")}
                  for code, row in EXTRA.items()})
REGIONAL_TAGS = {}
for code, row in EXTRA.items():
    if row.get("regional_tags"):
        LANGUAGES[code]["regional_tags"] = row["regional_tags"]
        REGIONAL_TAGS.update({tag.lower(): code for tag in row["regional_tags"]})


def language_code(value):
    if isinstance(value, str):
        tag = value.lower()
        return tag if tag in LANGUAGES else REGIONAL_TAGS.get(tag)
    return None

TOPIC_TERMS = {}
for row in EXTRA.values():
    for topic, term in row["topics"].items():
        TOPIC_TERMS.setdefault(topic, set()).add(term)
    TOPIC_TERMS["dorm-repair"].update(row["dorm_aliases"])
    for topic, terms in row.get("topic_aliases", {}).items():
        TOPIC_TERMS.setdefault(topic, set()).update(terms)

# IRCAM uses ⵜⴰⵙⴷⵍⵉⵙⵜ for bibliothèque. Accept this input in any interface.
TOPIC_TERMS["library-borrowing"].add("ⵜⴰⵙⴷⵍⵉⵙⵜ")


def fold(value):
    return unicodedata.normalize("NFKC", value).casefold().translate(
        str.maketrans({"’": "'", "‘": "'", "ʻ": "'", "ʼ": "'"}))


def term_in(term, text):
    term = fold(term)
    # These scripts usually omit spaces between words.
    if re.search(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\uac00-\ud7af]", term):
        return term in text
    return bool(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text))


SCRIPT = {
    "th": r"[\u0e01-\u0e5b]", "lo": r"[\u0e81-\u0edf]", "km": r"[\u1780-\u17ff]",
    "my": r"[\u1000-\u109f]", "ko": r"[\uac00-\ud7af\u1100-\u11ff]",
    "he": r"[\u05d0-\u05ea]", "am": r"[\u1200-\u135a]",
}
BASE_CUES = {
    "de": ("ich", "mein", "wir", "ist", "eine", "wie", "kann", "wo", "hilfe", "bitte",
           "jemand", "verletzt", "wohnheim", "bibliothek", "ausweis", "kurswahl", "bewusstlos"),
    "en": ("my", "where", "how", "the", "can", "need", "help", "injured", "hurt", "ambulance",
           "someone", "dorm", "passport", "card", "course", "registration", "unconscious"),
}


def detect_language(text, interface):
    text = fold(text)
    for code, row in LANGUAGES.items():
        if ("用" + row["name_zh"] in text or "用" + row["name_zh"].replace("语", "文") in text
                or re.search(r"\bin " + re.escape(row["name_en"].lower()) + r"\b", text)):
            return code
    for code, phrase in (("de", "auf deutsch"), ("en", "auf englisch"), ("zh", "auf chinesisch"), ("zh", "用汉语")):
        if phrase in text:
            return code
    for code, pattern in SCRIPT.items():
        if re.search(pattern, text):
            return code
    scores = {code: sum(term_in(term, text) for term in cues) for code, cues in BASE_CUES.items()}
    for code, row in EXTRA.items():
        cues = set(row["signals"] + row["medical_terms"] + row["danger_terms"]
                   + row["dorm_aliases"] + list(row["topics"].values()))
        for aliases in row.get("topic_aliases", {}).values():
            cues.update(aliases)
        scores[code] = sum(term_in(term, text) for term in cues)
    if re.search(r"[\u0621-\u064a]", text):
        scores = {code: scores[code] for code in ("ar", "ary")}
        if not any(scores.values()):
            return interface if interface in scores else "ar"
    if re.search(r"[\u4e00-\u9fff]", text):
        scores["zh"] = 2
    best = max(scores.values())
    tied = [code for code, score in scores.items() if score == best]
    if best:
        if interface in tied:
            return interface
        # Shared Spanish loan phrases also occur in Guarani and Quechua.
        return "es" if "es" in tied else tied[0]
    return interface


def extra_emergency(clause):
    def found(key):
        return any(term_in(term, clause) for row in EXTRA.values() for term in row[key])

    if found("past_terms") and not found("now_terms"):
        return False, False
    return found("medical_terms"), found("danger_terms")


PRIVATE_VALUE = re.compile(
    "(?:" + "|".join(re.escape(fold(term)) for row in EXTRA.values() for term in row["sensitive_labels"])
    + r")\s*(?:[:=#]\s*\S+|\s+[a-z\d-]*\d[a-z\d-]{2,})"
)
