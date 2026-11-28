"""Local responses run before retrieval, quotas and external requests."""

from collections import deque
from datetime import datetime
import hashlib
import hmac
import math
import re
import secrets
from threading import Lock
import time

from retrieval import LOCAL_ZONE
from language_support import EXTRA, PRIVATE_VALUE, extra_emergency, fold


MESSAGES = {
    "medical": ("请立即拨打 120 呼叫急救。", "Call 120 now for an ambulance.", "Rufen Sie jetzt den Rettungsdienst unter 120."),
    "danger": ("请立即拨打 110 报警。", "Call 110 now for police assistance.", "Rufen Sie jetzt die Polizei unter 110 an."),
    "both": ("请立即拨打 120 呼叫急救，并拨打 110 报警。", "Call 120 for an ambulance and 110 for police now.", "Rufen Sie jetzt 120 für den Rettungsdienst und 110 für die Polizei."),
    "privacy": ("请删去敏感信息，仅描述要办的事项。", "Please remove sensitive details and describe only the procedure.", "Bitte entfernen Sie sensible Angaben und beschreiben Sie nur Ihr Anliegen."),
    "unknown": ("现有资料不足，负责部门待核实。请查看所属学院发布的最新办事通知。", "The available sources do not cover this. The responsible office is unconfirmed. Check your college’s latest notice.", "Dazu fehlen bestätigte Angaben zur zuständigen Stelle. Bitte prüfen Sie die aktuellen Mitteilungen Ihrer Hochschule."),
    "school": ("请说明你所属的学校，再查询这个事项。", "Which school do you attend?", "An welcher Hochschule studieren Sie?"),
    "document": ("你指的是学生证、校园卡，还是其他证件？", "Do you mean a student ID, campus card or another document?", "Meinen Sie den Studierendenausweis, die Campuskarte oder ein anderes Dokument?"),
    "answer": ("请按下方已核验的清单办理。", "Follow the verified checklist below.", "Folgen Sie der geprüften Checkliste unten."),
    "partial": ("现有资料只覆盖部分问题。请查看下方清单，未列明的事项仍待核实。", "The checklist covers only the verified part of your question. Other details still need confirmation.", "Die Checkliste deckt nur den bestätigten Teil Ihrer Frage ab. Weitere Angaben sind noch zu klären."),
    "original": ("部分字段保留来源原文。", "Some fields are shown in the source’s original language.", "Einige Angaben werden in der Originalsprache der Quelle angezeigt."),
    "busy": ("问答服务暂时不可用，请稍后再试。", "The service is temporarily unavailable. Please try again later.", "Der Dienst ist vorübergehend nicht verfügbar. Bitte versuchen Sie es später erneut."),
    "limit": ("已达到调用上限，请稍后再试。", "The request limit has been reached. Please try again later.", "Das Anfragelimit ist erreicht. Bitte versuchen Sie es später erneut."),
    "input": ("请提交有效问题，最多 500 个字符。", "Please submit a valid question of up to 500 characters.", "Bitte geben Sie eine gültige Frage mit höchstens 500 Zeichen ein."),
    "language": ("请选择语言列表中的一种语言。", "Please choose a language from the list.", "Bitte wählen Sie eine Sprache aus der Liste."),
}


def message(code, language):
    if language in EXTRA:
        texts = EXTRA[language]["messages"]
        if code == "both":
            return texts["medical"].rstrip(".។။") + " / " + texts["danger"]
        return texts[code]
    return MESSAGES[code][("zh", "en", "de").index(language)]


MEDICAL = re.compile(r"急救|急病|晕倒|昏倒|昏迷|失去意识|呼吸困难|喘不过气|大出血|流血不止|受伤|救护车|"
                     r"unconscious|passed out|can.t breathe|cannot breathe|bleeding|injured|badly hurt|is hurt|collapsed|ambulance|"
                     r"bewusstlos|keine luft|atemnot|verletzt|stark blutet|rettungswagen")
DANGER = re.compile(r"被跟踪|有人跟踪|有人追我|威胁我|被袭击|被打|有人打我|持刀|人身危险|救命|"
                    r"being followed|following me|threatening me|attack(?:ing|ed) me|being attacked|"
                    r"verfolgt mich|werde verfolgt|bedroht mich|greift mich an")
ADMIN = re.compile(r"昨天|上周|此前|已经康复|伤好了|事后|报销|理赔|yesterday|last week|reimburse|insurance claim|gestern|letzte woche|erstattung")
CURRENT = re.compile(r"现在|正在|刚刚|突然|目前|立即|仍然|还在|right now|\bnow\b|still|just collapsed|jetzt|gerade|immer noch")
SENSITIVE = re.compile(
    r"(?<!\d)(?:\d[\s-]?){12,18}[\dx](?!\d)|\b[a-z]{1,2}\d{7,9}\b|"
    r"(?:护照号(?:码)?|身份证号(?:码)?|银行卡号|验证码|密码|passport\s*(?:no\.?|number)|"
    r"passnummer|reisepassnummer|password|verification code|passwort|prüfcode)"
    r"\s*(?:(?:是|为|is\b|ist\b|[:=#])\s*\S+|[a-z0-9-]*\d[a-z0-9-]{2,})", re.I)


def local_status(text):
    text = fold(text)
    medical = danger = False
    # A new administrative question can follow a description of a past injury.
    for clause in re.split(r"[。！？!?;；\n]|\bbut\b|但是|[，,]\s*不过|\baber\b|"
                           r"[，,]\s*(?=(?:现在|目前)(?:只)?(?:想问|想咨询|要咨询))", text):
        if not ADMIN.search(clause) or CURRENT.search(clause):
            medical |= bool(MEDICAL.search(clause))
            danger |= bool(DANGER.search(clause))
            extra_medical, extra_danger = extra_emergency(clause)
            medical |= extra_medical
            danger |= extra_danger
    if medical or danger:
        return "emergency", "both" if medical and danger else "medical" if medical else "danger"
    if SENSITIVE.search(text) or PRIVATE_VALUE.search(text):
        return "privacy", "privacy"
    return None


class CallBudget:
    """Single process. Charge attempts before dispatch, including upstream failures."""

    def __init__(self, minute=5, daily=100):
        self.minute = minute
        self.daily = daily
        self.recent = {}
        self.day = None
        self.used = 0
        self.secret = secrets.token_bytes(32)
        self.lock = Lock()

    def reserve(self, address):
        key = hmac.digest(self.secret, address.encode(), hashlib.sha256)
        with self.lock:
            now = time.monotonic()
            local = datetime.now(LOCAL_ZONE)
            if self.day != local.date():
                self.day, self.used = local.date(), 0
            if self.used >= self.daily:
                return 86400 - (local.hour * 3600 + local.minute * 60 + local.second)
            for addr, times in list(self.recent.items()):
                while times and now - times[0] >= 60:
                    times.popleft()
                if not times:
                    del self.recent[addr]
            times = self.recent.setdefault(key, deque())
            if len(times) >= self.minute:
                return max(1, math.ceil(60 - (now - times[0])))
            self.used += 1
            times.append(now)
            return 0
