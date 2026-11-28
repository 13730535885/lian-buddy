import { starters, ui } from "./interface.js";

const $ = id => document.getElementById(id);
const topicIds = ["freshman-registration", "residence-permit", "medical-reimbursement",
  "student-id", "shared-course-selection", "dorm-repair", "library-borrowing"];
const fieldIds = ["audience", "materials", "location", "hours", "steps", "fee", "notes", "department"];
const locale = new Map([
  ["zh", {name: "中文", name_zh: "中文", name_en: "Chinese"}],
  ["en", {name: "English", name_zh: "英语", name_en: "English"}],
  ["de", {name: "Deutsch", name_zh: "德语", name_en: "German"}]
]);
const regionNames = {
  pt: "巴西 Brasil Brazil", es: "智利 Chile 委内瑞拉 Venezuela", fr: "摩洛哥 Maroc Morocco",
  ar: "摩洛哥 المغرب Morocco", ary: "Darija 摩洛哥 المغرب Morocco"
};
const topicIcons = ["school", "e-passport", "first-aid-kit", "id", "books", "tool", "book"];
const browserCode = navigator.language.toLowerCase().split("-")[0];
let interfaceCode = Object.hasOwn(ui, browserCode) ? browserCode : "en";
let defaultLanguage = browserCode;
let selected = "";
let active = false;
let catalogFailed = false;
let lastForm = null;
let retryContext = null;

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function scriptDirection(code) {
  return locale.get(code)?.direction || "ltr";
}

function markLanguage(el, code) {
  el.lang = code;
  el.dir = scriptDirection(code);
}

function count(value) {
  return Array.from(value).length;
}

function icon(index) {
  const el = node("span", null, "glyph topic-icon");
  el.setAttribute("aria-hidden", "true");
  el.style.setProperty("--icon", "url(/static/icons/" + topicIcons[index] + ".svg)");
  return el;
}

function redraw() {
  const t = ui[interfaceCode];
  const lang = selected || (locale.has(defaultLanguage) ? defaultLanguage : interfaceCode);
  const words = starters[lang] || starters.en;
  document.documentElement.lang = interfaceCode;
  document.documentElement.dir = scriptDirection(lang);
  const mappings = {campus:"campus",guide:"guide","ask-label":"ask","send-label":"send",
    restart:"restart","topics-label":"topics","help-title":"help",medical:"medical",police:"police",
    privacy:"privacy","picker-title":"picker","ui-label":"interface","reply-label":"replies"};
  for (const [id, key] of Object.entries(mappings)) $(id).textContent = t[key];
  const chatting = $("conversation").childElementCount > 0;
  $("welcome").textContent = chatting ? t.chat : words[0];
  markLanguage($("welcome"), chatting ? interfaceCode : lang);
  $("active-language").textContent = locale.get(lang)?.name || lang;
  $("languages").setAttribute("aria-label", t.picker + " · " + $("active-language").textContent);
  $("ui-language").value = interfaceCode;
  $("close-picker").setAttribute("aria-label", t.close);
  $("filter").placeholder = t.search;
  const topics = $("suggestions");
  topics.replaceChildren();
  const groups = t.topicGroups.map(label => {
    const group = node("section", null, "topic-group");
    group.append(node("h3", label));
    topics.append(group);
    return group;
  });
  topicIds.forEach((id, i) => {
    const title = ui[lang]?.titles[i] || locale.get(lang)?.topics?.[id] || ui.en.titles[i];
    const example = ui[lang]?.examples[i] || title + ". " + words[1];
    if (id === "dorm-repair") $("question").placeholder = example;
    const btn = node("button", null, "topic");
    btn.type = "button";
    btn.disabled = active;
    markLanguage(btn, lang);
    const arrow = node("span", "→", "arrow");
    arrow.setAttribute("aria-hidden", "true");
    btn.append(icon(i), node("span", title), arrow);
    btn.title = example;
    btn.addEventListener("click", () => {
      $("question").value = example;
      updateCount();
      $("question").focus();
    });
    groups[[0, 1, 3].includes(i) ? 0 : 1].append(btn);
  });
}

function updateCount() {
  const length = count($("question").value);
  $("counter").textContent = length + " / 500";
  $("question").setAttribute("aria-invalid", String(length > 500));
}

function choices() {
  const list = $("choices");
  const t = ui[interfaceCode];
  const query = $("filter").value.trim().toLowerCase();
  list.replaceChildren();
  function option(code, label) {
    const btn = node("button", label);
    btn.type = "button";
    btn.dir = "auto";
    btn.setAttribute("aria-pressed", String(code === selected));
    btn.addEventListener("click", () => {
      selected = code;
      redraw();
      $("picker").close();
    });
    list.append(btn);
  }
  if (!query) option("", t.auto);
  for (const [code, info] of locale) {
    const keys = [code, info.name, info.name_zh, info.name_en, regionNames[code], ...(info.regional_tags || [])];
    if (keys.join(" ").toLowerCase().includes(query)) option(code, info.name);
  }
  if (!list.childElementCount) list.append(node("p", t.none));
  if (catalogFailed) list.append(node("p", t.noMenu));
}

function link(label, href) {
  const a = node("a", label);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function checklist(item, target, t, lang) {
  const original = new Set(item.original_fields || []);
  const heading = node("h3", item.title);
  if (original.has("title")) {
    heading.lang = "zh";
    heading.append(node("small", " · " + t.original));
  }
  target.append(heading);
  const dl = node("dl");
  fieldIds.forEach((key, index) => {
    const value = item[key];
    const label = node("dt", t.fields[index] + (original.has(key) ? " · " + t.original : ""));
    const dd = node("dd");
    dd.dir = "auto";
    let hasValue = Boolean(value);
    if (Array.isArray(value)) {
      hasValue = value.length > 0;
      const list = node(key === "steps" ? "ol" : "ul");
      for (const line of value) list.append(node("li", line));
      if (hasValue) dd.append(list);
    } else if (hasValue) dd.textContent = value;
    if (!hasValue) dd.textContent = t.missing;
    dd.lang = hasValue ? (original.has(key) ? "zh" : lang) : interfaceCode;
    dl.append(label, dd);
  });
  target.append(dl);
  const src = item.source;
  if (!src) return;
  const details = node("details", null, "source");
  const summary = node("summary", t.source + " · " + src.title);
  const date = node("time", src.updated);
  date.dateTime = src.updated;
  summary.append(" ", date);
  details.append(summary);
  for (const [key, label] of [["file",t.file], ["updated",t.update], ["scope",t.scope]]) {
    details.append(node("p", label + " · " + src[key]));
  }
  if (src.url && /^https?:\/\//i.test(src.url)) details.append(link(t.public, src.url), node("br"));
  details.append(link(t.record, "/sources/" + encodeURIComponent(src.id)));
  target.append(details);
}

// Entries displayed in the page live only until refresh or "new question".
function clarify(box, kind, context, t) {
  const form = node("form", null, "clarify");
  const label = node("label", kind === "school" ? t.school : t.document);
  const input = node("input");
  input.dir = "auto";
  input.required = true;
  input.autocomplete = "off";
  label.append(input);
  const submit = node("button", t.confirm);
  form.append(label, submit);
  form.addEventListener("submit", event => {
    event.preventDefault();
    const value = input.value.trim();
    if (!value || active) return;
    if (sensitive(value)) {
      input.value = "";
      $("notice").textContent = t.sensitive;
      return;
    }
    const next = {...context};
    if (kind === "school") next.school = value;
    else next.question += " (" + value + ")";
    if (count(next.school || "") > 100 || count(next.question) > 500) {
      $("notice").textContent = t.clarification;
      return;
    }
    send(next, value);
  });
  box.append(form);
  lastForm = form;
}

function sensitive(text) {
  const normalized = text.normalize("NFKC");
  return /(?:\d[\s-]?){12,18}[\dxX]|\b[A-Za-z]{1,2}\d{7,9}\b/.test(normalized)
    || /(?:密码|验证码|银行卡号|护照号|身份证号|password|verification code|passwort|passport number)\s*(?:[:：=#]|是|为)\s*\S/i.test(normalized);
}

function setBusy(on) {
  active = on;
  $("composer").classList.toggle("is-loading", on);
  $("send").disabled = on;
  $("restart").disabled = on;
  $("languages").disabled = on;
  $("question").readOnly = on;
  for (const button of $("suggestions").querySelectorAll("button")) button.disabled = on;
}

async function send(context, displayed) {
  if (active) return;
  const t = ui[interfaceCode];
  if (lastForm) lastForm.remove();
  lastForm = null;
  retryContext = null;
  setBusy(true);
  $("notice").textContent = t.loading;
  $("question").value = "";
  updateCount();
  const log = $("conversation");
  const start = new AbortController();
  const timeout = setTimeout(() => start.abort(), 40000);
  try {
    const response = await fetch("/api/ask", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify(context), signal:start.signal, cache:"no-store"});
    const result = await response.json();
    if (typeof result.message !== "string" || !Array.isArray(result.items)) throw new Error();
    if (!["privacy","emergency"].includes(result.status)) {
      const bubble = node("p", displayed, "question-bubble");
      bubble.dir = "auto";
      log.append(bubble);
    }
    const box = node("article", null, "answer-block " + result.status);
    box.lang = interfaceCode;
    const msg = node("p", result.message);
    markLanguage(msg, result.language);
    box.append(msg);
    if (result.status === "emergency") {
      for (const number of ["120","110"]) {
        if (result.message.includes(number)) {
          const phone = node("a", number, "emergency-number");
          phone.href = "tel:" + number;
          box.append(phone);
        }
      }
    }
    if (result.unanswered) box.append(node("p", t.gap + " · " + result.unanswered));
    for (const item of result.items) checklist(item, box, t, result.language);
    if (["school","document"].includes(result.clarify_kind)) clarify(box, result.clarify_kind, context, t);
    if (!response.ok) {
      const after = response.headers.get("Retry-After");
      if (after && /^\d+$/.test(after)) box.append(node("p", after + " " + t.wait));
      // Restore a draft only on a failed request. Resubmission is always manual.
      $("question").value = context.question;
      retryContext = context;
      updateCount();
    }
    log.append(box);
    document.body.classList.add("has-chat");
    $("restart").hidden = false;
    $("welcome").textContent = t.chat;
    markLanguage($("welcome"), interfaceCode);
    $("notice").textContent = "";
    log.scrollTop += box.getBoundingClientRect().top - log.getBoundingClientRect().top - 12;
    if (log.getBoundingClientRect().top < 0) log.scrollIntoView({block:"start"});
  } catch {
    $("notice").textContent = t.failed;
    $("question").value = context.question;
    retryContext = context;
    updateCount();
  } finally {
    clearTimeout(timeout);
    setBusy(false);
  }
}

$("composer").addEventListener("submit", event => {
  event.preventDefault();
  const question = $("question").value.trim();
  const t = ui[interfaceCode];
  if (!question || count(question) > 500) {
    $("notice").textContent = t.invalid;
    return;
  }
  if (sensitive(question)) {
    $("notice").textContent = t.sensitive;
    return;
  }
  const context = {question, language:locale.has(defaultLanguage) ? defaultLanguage : interfaceCode};
  if (retryContext?.question === question && retryContext.school) context.school = retryContext.school;
  if (selected) context.reply_language = selected;
  send(context, question);
});
$("question").addEventListener("input", updateCount);
$("restart").addEventListener("click", () => {
  $("conversation").replaceChildren();
  lastForm = null;
  retryContext = null;
  document.body.classList.remove("has-chat");
  $("question").value = "";
  $("notice").textContent = "";
  $("restart").hidden = true;
  updateCount();
  redraw();
  $("question").focus();
});
$("languages").addEventListener("click", () => {
  $("filter").value = "";
  choices();
  $("picker").showModal();
});
$("close-picker").addEventListener("click", () => $("picker").close());
$("filter").addEventListener("input", choices);
$("ui-language").addEventListener("change", () => {
  interfaceCode = $("ui-language").value;
  defaultLanguage = interfaceCode;
  redraw();
  choices();
});
redraw();
try {
  const response = await fetch("/api/languages");
  if (!response.ok) throw new Error();
  for (const info of await response.json()) locale.set(info.code, info);
  redraw();
} catch {
  catalogFailed = true;
}
if ($("picker").open) choices();

