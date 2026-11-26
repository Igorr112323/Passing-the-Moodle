import difflib
import json
import os
import re
import sys
import time
from html import unescape
from pathlib import Path

import requests

BASE = "https://fdo.kubsau.ru"
USER = ""
PASS = ""
DEEPSEEK_KEY = ""
AI_LAST_ERROR = ""
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"

HERE = Path(__file__).resolve().parent
KB_FILE = HERE / "quiz_kb.json"

ARGS = sys.argv


def has_flag(name):
    return name in ARGS


def arg_value(name):
    for a in ARGS:
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


MODE_AI = False
MODE_AUTO = False
MODE_ANSWERS = False
MODE_TEACH = False
TEACH_N = 3
QUIZ_ID = 491639

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def get(url, **kw):
    kw.setdefault("timeout", 60)
    for _ in range(5):
        try:
            return s.get(url, **kw)
        except requests.RequestException:
            time.sleep(2)
    return s.get(url, timeout=120, **kw)


def post(url, data):
    for _ in range(5):
        try:
            return s.post(url, data=data, timeout=60)
        except requests.RequestException:
            time.sleep(2)
    return s.post(url, data=data, timeout=120)


def login(log=print):
    r = get(BASE + "/login/index.php")
    m = re.search(r'name="logintoken" value="([^"]+)"', r.text)
    r = post(BASE + "/login/index.php", {"username": USER, "password": PASS, "logintoken": m.group(1) if m else ""})
    if "logintoken" in r.text:
        log("Ошибка авторизации: проверьте логин и пароль")
        return False
    log("Вход выполнен: " + r.url)
    return True


def ensure_enrolled(course_id, course_key="", log=print):
    h = get(f"{BASE}/enrol/index.php?id={course_id}").text
    fm = re.search(r'<form[^>]*action="([^"]*enrol/index\.php[^"]*)"[^>]*>(.*?)</form>', h, re.S)
    if not fm:
        return True
    body = fm.group(2)
    txt = clean(body)
    if "Записаться" not in txt and "enrolpassword" not in body and 'name="enrol"' not in body:
        return True
    data = {}
    for mm in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body):
        data[mm.group(1)] = mm.group(2)
    if "enrolpassword" in body and "enrolpassword" not in data:
        data["enrolpassword"] = course_key or ""
    btn = re.search(r'<button[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body)
    if not btn:
        btn = re.search(r'<input[^>]*type="submit"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body)
    action = fm.group(1)
    if not action.startswith("http"):
        action = BASE + action
    if btn:
        data[btn.group(1)] = btn.group(2)
    log("Записываюсь на курс...")
    post(action, data)
    h2 = get(f"{BASE}/enrol/index.php?id={course_id}").text
    if not re.search(r'<form[^>]*action="[^"]*enrol/index\.php[^"]*"[^>]*>', h2):
        log("Запись на курс успешна")
        return True
    log("Не удалось записаться на курс (возможно, нужен ключ записи)")
    return False


def parse_quiz_stats(html):
    attempts = len(re.findall(r'<h4 class="card-title[^>]*>Попытка \d+</h4>', html))
    cards = re.findall(r'<h4 class="card-title[^>]*>Попытка \d+</h4>.*?<b>([\d,]+)</b> из ([\d,]+) \(<b>\d+</b>%\)', html, re.S)
    best = None
    total = None
    for g, t in cards:
        try:
            gv = float(g.replace(",", "."))
        except ValueError:
            continue
        if best is None or gv > best:
            best = gv
            total = t
    if best is not None:
        return {"attempts": attempts, "best": ("%.2f" % best).replace(".", ","), "total": total}
    m = re.search(r"Высшая оценка:\s*([\d,]+)\s*/\s*([\d,]+)", clean(html))
    if m:
        return {"attempts": attempts, "best": m.group(1), "total": m.group(2)}
    return {"attempts": attempts, "best": None, "total": None}


def clean(html):
    return unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))).strip()


def norm(text):
    text = re.sub(r"""[«»\"'.,:;()\[\]\-—]""", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def parse_page(html):
    questions = []
    for block in re.split(r'class="que ', html)[1:]:
        qtype = block.split()[0].strip() if block.split() else "unknown"
        num = re.search(r'<span class="qno">(\d+)</span>', block)
        qt = re.search(r'<div class="qtext"[^>]*>(.*?)</div>', block, re.S)
        if not qt:
            continue
        q = {"type": qtype, "num": num.group(1) if num else "?", "text": clean(qt.group(1)),
             "opts": [], "subs": [], "right": "", "controls": []}
        if qtype == "multichoice":
            for m in re.finditer(r'<span class="answernumber">(.*?)</span>\s*<div class="flex-fill ms-1">(.*?)</div>\s*</div>', block, re.S):
                q["opts"].append((clean(m.group(1)), clean(m.group(2))))
            if "_choice" in block:
                q["type"] = "multi"
            else:
                q["type"] = "single"
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*>', block):
                tag = m.group(0)
                if 'type="radio"' in tag:
                    val = re.search(r'value="(-?\d+)"', tag)
                    q["controls"].append({"name": m.group(1), "kind": "radio", "value": val.group(1) if val else ""})
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>', block):
                tag = m.group(0)
                if 'type="checkbox"' in tag:
                    q["controls"].append({"name": m.group(1), "kind": "checkbox", "value": "1"})
        elif qtype == "match":
            for m in re.finditer(r'<td class="text"[^>]*>\s*<p[^>]*>(.*?)</p>.*?<select[^>]*name="(q\d+:\d+_sub\d+)"[^>]*>(.*?)</select>', block, re.S):
                opts = [(v.group(1), clean(v.group(2))) for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', m.group(3), re.S)]
                q["subs"].append({"name": m.group(2), "label": clean(m.group(1)), "opts": opts})
                q["controls"].append({"name": m.group(2), "kind": "select", "value": ""})
        else:
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*type="text"[^>]*>', block):
                q["controls"].append({"name": m.group(1), "kind": "text", "value": ""})
                q["type"] = "short"
            for m in re.finditer(r'<textarea[^>]*name="(q\d+:\d+_answer)"[^>]*>(.*?)</textarea>', block, re.S):
                q["controls"].append({"name": m.group(1), "kind": "textarea", "value": ""})
                q["type"] = "essay"
            for m in re.finditer(r'<select[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>(.*?)</select>', block, re.S):
                opts = [(v.group(1), clean(v.group(2))) for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', m.group(2), re.S)]
                q["subs"].append({"name": m.group(1), "label": "", "opts": opts})
                q["controls"].append({"name": m.group(1), "kind": "select", "value": ""})
                q["type"] = "gap"
        rg = re.search(r'<div class="rightanswer">(.*?)</div>', block, re.S)
        if rg:
            q["right"] = clean(rg.group(1))
        questions.append(q)
    return questions


def form_state(html):
    fm = re.search(r'<form[^>]*processattempt[^>]*>(.*?)</form>', html, re.S)
    body = fm.group(1) if fm else html
    hidden = {}
    seq = None
    flag = None
    submits = []
    for m in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*>', body):
        tag = m.group(0)
        name = m.group(1)
        typ = re.search(r'type="([^"]*)"', tag)
        val = re.search(r'value="([^"]*)"', tag)
        typ = typ.group(1) if typ else "text"
        v = val.group(1) if val else ""
        if re.match(r"^q\d+:\d+_:sequencecheck$", name):
            seq = (name, v)
        elif re.match(r"^q\d+:\d+_:flagged$", name) and typ == "hidden":
            flag = (name, v)
        elif typ == "hidden":
            hidden[name] = v
        elif typ == "submit":
            lbl = re.search(r'value="([^"]*)"', tag)
            submits.append((name, lbl.group(1) if lbl else ""))
    return hidden, seq, flag, submits


def base_name(name):
    m = re.match(r"(q\d+:\d+)", name)
    return m.group(1) if m else None


def build_data(hidden, seq, flag, q, sel):
    data = [("attempt", hidden.get("attempt", "")), ("thispage", hidden.get("thispage", "")),
            ("nextpage", hidden.get("nextpage", "")), ("timeup", hidden.get("timeup", "0")),
            ("sesskey", hidden.get("sesskey", "")), ("mdlscrollto", ""), ("slots", hidden.get("slots", ""))]
    if seq:
        data.append(seq)
    if flag:
        data.append(flag)
    if q and sel is not None:
        for c in q["controls"]:
            if c["kind"] == "radio":
                if int(c["value"]) in sel["indexes"]:
                    data.append((c["name"], c["value"]))
            elif c["kind"] == "checkbox":
                idx = int(re.search(r"_choice(\d+)$", c["name"]).group(1))
                if idx in sel["indexes"]:
                    data.append((c["name"], "1"))
            elif c["kind"] == "select":
                sub_idx = int(re.search(r"_(?:sub|choice)(\d+)$", c["name"]).group(1))
                val = sel.get("subs", {}).get(sub_idx)
                if val is not None:
                    data.append((c["name"], str(val)))
            elif c["kind"] in ("text", "textarea"):
                if sel.get("text"):
                    data.append((c["name"], sel["text"]))
    return data


def load_kb():
    if KB_FILE.exists():
        try:
            return json.loads(KB_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_kb(kb):
    KB_FILE.write_text(json.dumps(kb, ensure_ascii=False, indent=1), encoding="utf-8")


def learn(questions, kb):
    for q in questions:
        if not q["right"]:
            continue
        rgt = re.sub(r"^Правильн\w+ ответ\w*:\s*", "", q["right"])
        rn = norm(rgt)
        if q["type"] == "match":
            pairs = []
            for label, ans in re.findall(r"([^,]+?)\s*(?:&#x2192;|→|->)\s*([^,]+)", rgt):
                pairs.append(f"{clean(label)} -> {clean(ans)}")
            if pairs:
                qn = norm(q["text"])
                if qn:
                    old = kb.get(qn, {})
                    kb[qn] = {"text": q["text"], "type": "match", "answers": pairs, "seen": old.get("seen", 0) + 1}
            continue
        cand = [p.strip() for p in rgt.split(",")]
        corr = []
        for _, t in q["opts"]:
            nt = norm(t)
            if nt and any(nt == norm(c) for c in cand):
                corr.append(t)
        if not corr:
            for _, t in q["opts"]:
                nt = norm(t)
                if nt and rn and nt in rn:
                    corr.append(t)
        if not corr and rgt:
            corr = [rgt]
        qn = norm(q["text"])
        if qn:
            old = kb.get(qn, {})
            kb[qn] = {"text": q["text"], "type": q["type"], "answers": corr, "seen": old.get("seen", 0) + 1}
    return kb


def lookup(qtext, kb):
    qn = norm(qtext)
    if qn in kb:
        return kb[qn]
    best = None
    br = 0.0
    for k, v in kb.items():
        r = difflib.SequenceMatcher(None, qn, k).ratio()
        if r > br:
            br = r
            best = v
    return best if br >= 0.82 else None


def from_kb(q, kb):
    ent = lookup(q["text"], kb)
    if not ent:
        return None
    if q["type"] in ("single", "multi"):
        want = [norm(a) for a in ent["answers"]]
        exact = [i for i, (_, t) in enumerate(q["opts"]) if norm(t) and any(norm(t) == w for w in want)]
        if exact:
            return {"indexes": exact}
        return {"indexes": [i for i, (_, t) in enumerate(q["opts"]) if norm(t) and any(norm(t) in w for w in want)]}
    if q["type"] == "match":
        pairs = {}
        for p in ent["answers"]:
            parts = re.split(r"\s*->\s*", p)
            if len(parts) == 2:
                pairs[norm(parts[0])] = parts[1]
        subs = {}
        for si, sub in enumerate(q["subs"]):
            ans = pairs.get(norm(sub["label"]))
            if ans:
                for v, t in sub["opts"]:
                    if norm(t) == norm(ans):
                        subs[si] = int(v)
                        break
                else:
                    subs[si] = 1
        if subs:
            return {"subs": subs}
        return None
    if ent["answers"]:
        return {"text": ent["answers"][0]}
    return None


AI_VOTES = 3


def _ai_call(user, temp):
    resp = requests.post(DEEPSEEK_URL,
                         headers={"Authorization": "Bearer " + DEEPSEEK_KEY, "Content-Type": "application/json"},
                         json={"model": DEEPSEEK_MODEL,
                               "messages": [{"role": "system", "content": "Ты помогаешь с тестом по дисциплине «Введение в профессиональную деятельность» (тракторы и сельскохозяйственные машины). Отвечай строго в запрошенном формате, без пояснений."},
                                            {"role": "user", "content": user}],
                               "temperature": temp, "max_tokens": 700},
                         timeout=90)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _build_user_prompt(q):
    letters = "abcdefgh"
    if q["type"] in ("single", "multi"):
        opts = "\n".join(f"{letters[i] if i < len(letters) else i + 1}. {t}" for i, (_, t) in enumerate(q["opts"]))
        return (f"Тест по дисциплине «Введение в профессиональную деятельность» (тракторы и сельскохозяйственные машины).\nВопрос: "
                f"{q['text']}\nВарианты:\n{opts}\n"
                "Выбери правильный вариант (варианты) для этого теста. Ответь буквами через запятую (например: a или a, c). Только буквы.")

    if q["type"] == "match":
        lines = "\n".join(f"- {sub['label']}" for sub in q["subs"])
        allopts = q["subs"][0]["opts"] if q["subs"] else []
        opts = ", ".join(t for _, t in allopts)
        return (f"Сопоставь каждый элемент с одним из вариантов.\nЭлементы:\n{lines}\nВарианты: "
                f"{opts}\nОтветь строками в формате '<элемент> -> <вариант>', используя точные названия.")
    if q["type"] == "gap":
        parts = []
        for gi, sub in enumerate(q["subs"]):
            opts = ", ".join(t for _, t in sub["opts"])
            parts.append(f"{gi + 1}: ({opts})")
        return (f"Текст: {q['text']}\nДля каждого пропуска выбери слово.\nПропуски:\n" + "\n".join(parts)
                + "\nОтветь строками в формате '1: <слово>'.")
    return f"Вопрос: {q['text']}\nДай точный краткий ответ одним словом или короткой фразой. Только ответ."


def _vote(q, parsed):
    from collections import Counter
    if q["type"] == "single":
        c = Counter(tuple(p["indexes"]) for p in parsed)
        return {"indexes": list(c.most_common(1)[0][0])}
    if q["type"] == "multi":
        c = Counter()
        for p in parsed:
            c.update(p["indexes"])
        if not c:
            return None
        need = max(2, len(parsed) // 2 + 1)
        res = [i for i, cnt in c.items() if cnt >= need]
        if not res:
            return {"indexes": list(c.most_common(1)[0][0])}
        return {"indexes": res}
    if q["type"] in ("match", "gap"):
        subs = {}
        for p in parsed:
            for k, v in p.get("subs", {}).items():
                subs.setdefault(k, []).append(v)
        out = {}
        for k, vals in subs.items():
            out[k] = Counter(vals).most_common(1)[0][0]
        return {"subs": out}
    return parsed[0]


def ai_ask(q):
    global AI_LAST_ERROR
    AI_LAST_ERROR = ""
    if not DEEPSEEK_KEY:
        AI_LAST_ERROR = "не задан токен ИИ"
        return None
    user = _build_user_prompt(q)
    texts = []
    for _ in range(AI_VOTES):
        try:
            texts.append(_ai_call(user, 0.4))
        except requests.HTTPError:
            try:
                msg = resp.json().get("error", {}).get("message", "")
            except Exception:
                msg = ""
            AI_LAST_ERROR = f"DeepSeek HTTP {resp.status_code}: {msg}"
            return None
        except Exception as exc:
            AI_LAST_ERROR = f"DeepSeek: {type(exc).__name__}: {exc}"
            return None
    parsed = [ai_parse(q, t) for t in texts]
    parsed = [p for p in parsed if p is not None]
    if not parsed:
        return None
    return _vote(q, parsed)


def ai_parse(q, text):
    if q["type"] == "single":
        m = re.search(r"\b([a-h])\b", text.lower())
        if m:
            return {"indexes": [ord(m.group(1)) - 97]}
        for i, (_, t) in enumerate(q["opts"]):
            if norm(t) and norm(t) in norm(text):
                return {"indexes": [i]}
        for i, (_, t) in enumerate(q["opts"]):
            if norm(t) and any(w in norm(t) for w in re.findall(r"\w+", norm(text))):
                return {"indexes": [i]}
        return {"indexes": [0]}
    if q["type"] == "multi":
        found = []
        for ch in re.findall(r"\b([a-h])\b", text.lower()):
            idx = ord(ch) - 97
            if idx < len(q["opts"]) and idx not in found:
                found.append(idx)
        if found:
            return {"indexes": found}
        hit = []
        for i, (_, t) in enumerate(q["opts"]):
            if norm(t) and norm(t) in norm(text):
                hit.append(i)
        if hit:
            return {"indexes": hit}
        return {"indexes": [0]}
    if q["type"] == "match":
        pairs = {}
        for label, ans in re.findall(r"([^,\n]+?)\s*(?:->|→|&#x2192;)\s*([^,\n]+)", text):
            pairs[norm(label)] = ans
        subs = {}
        for si, sub in enumerate(q["subs"]):
            ans = pairs.get(norm(sub["label"]))
            if ans:
                for v, t in sub["opts"]:
                    if norm(t) == norm(ans) or norm(ans) in norm(t) or norm(t) in norm(ans):
                        subs[si] = int(v)
                        break
                else:
                    subs[si] = 1
            else:
                subs[si] = 1
        return {"subs": subs}
    if q["type"] == "gap":
        picks = {}
        for gi, ans in re.findall(r"(\d+)\s*[:.)-]\s*([^,;\n]+)", text):
            idx = int(gi) - 1
            if idx < len(q["subs"]):
                for v, t in q["subs"][idx]["opts"]:
                    if norm(t) == norm(ans) or norm(ans) in norm(t):
                        picks[idx] = int(v)
                        break
                else:
                    picks[idx] = 1
        for gi in range(len(q["subs"])):
            picks.setdefault(gi, 1)
        return {"subs": picks}
    text = text.splitlines()[0].strip() if text else ""
    return {"text": text} if text else None


def finish_attempt(att, sesskey):
    post(f"{BASE}/mod/quiz/processattempt.php?cmid={QUIZ_ID}",
         {"attempt": att, "finishattempt": "1", "cmid": str(QUIZ_ID), "sesskey": sesskey})


def walk_attempt(att, sesskey, cb):
    page = 0
    report = []
    while page < 60:
        html = get(f"{BASE}/mod/quiz/attempt.php?attempt={att}&cmid={QUIZ_ID}&page={page}").text
        hidden, seq, flag, submits = form_state(html)
        qs = parse_page(html)
        q = qs[0] if qs else None
        sel = cb(q) if q else None
        report.append((q["num"] if q else "?", bool(sel), q["text"] if q else "?", sel))
        data = build_data(hidden, seq, flag, q, sel)
        if any(n == "finishattempt" for n, _ in submits):
            data.append(("finishattempt", "1"))
        elif any(n == "next" for n, _ in submits):
            btn = [x for x in submits if x[0] == "next"][0]
            data.append(("next", btn[1]))
        resp = post(f"{BASE}/mod/quiz/processattempt.php?cmid={QUIZ_ID}", data)
        if "review" in resp.url:
            return report, resp.url
        if "summary" in resp.url or hidden.get("nextpage") == "-1":
            finish_attempt(att, sesskey)
            return report, f"{BASE}/mod/quiz/review.php?attempt={att}&cmid={QUIZ_ID}"
        page += 1
    return report, ""


def grade_from_review(html):
    c = clean(html)
    m = re.search(r"Оценка\s*([\d,]+)\s*из\s*([\d,]+)\s*\(\s*(\d+)\s*%", c)
    if m:
        return f"{m.group(1)} из {m.group(2)} ({m.group(3)}%)"
    m = re.search(r"Балл\w*\s*([\d,]+)\s*/\s*([\d,]+)", c)
    if m:
        return f"{m.group(1)} из {m.group(2)}"
    return "?"


def print_questions(questions):
    lines = []
    for q in questions:
        lines.append(f"Вопрос {q['num']} [{q['type']}]: {q['text']}")
        if q["opts"]:
            for letter, text in q["opts"]:
                lines.append(f"   {letter} {text}")
        if q["subs"]:
            for sub in q["subs"]:
                if sub["label"]:
                    lines.append(f"   {sub['label']} -> " + " | ".join(t for _, t in sub["opts"]))
        if q["right"]:
            lines.append(f"   >>> ПРАВИЛЬНО: {q['right']}")
        lines.append("")
    return "\n".join(lines).rstrip()


def start_attempt(cmid, sesskey):
    r = post(f"{BASE}/mod/quiz/startattempt.php", {"cmid": cmid, "sesskey": sesskey})
    m = re.search(r"attempt=(\d+)", r.url)
    if m:
        return r, m.group(1)
    if "_qf__mod_quiz_form_preflight_check_form" in r.text:
        i = r.text.find("mod_quiz_preflight_form")
        if i == -1:
            i = r.text.find("_qf__mod_quiz_form_preflight_check_form")
        if i != -1:
            j = r.text.rfind("<form", 0, i)
            k = r.text.find("</form>", i)
            if j != -1 and k != -1:
                tag = r.text[j:k]
                action = re.search(r'action="([^"]*)"', tag)
                data = {}
                for mm in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', tag):
                    data[mm.group(1)] = mm.group(2)
                if "submitbutton" not in data:
                    data["submitbutton"] = "Начать попытку"
                act = action.group(1) if action else f"{BASE}/mod/quiz/startattempt.php"
                if not act.startswith("http"):
                    act = BASE + act
                r = post(act, data)
                m = re.search(r"attempt=(\d+)", r.url)
                if m:
                    return r, m.group(1)
    return r, None


def run_test(quiz_id, token="", use_ai=True, course_key="", log=print, use_kb=True):
    global DEEPSEEK_KEY, AI_LAST_ERROR, QUIZ_ID
    DEEPSEEK_KEY = token
    AI_LAST_ERROR = ""
    results = {"ok": False, "attempt": None, "grade": None, "attempts": None,
               "best": None, "total": None, "report": []}
    if not login(log):
        return results
    h = get(f"{BASE}/mod/quiz/view.php?id={quiz_id}").text
    cm = re.search(r"course/view\.php\?id=(\d+)", h)
    if cm:
        if not ensure_enrolled(cm.group(1), course_key, log):
            return results
    sk = re.search(r'name="sesskey" value="([^"]+)"', h)
    cmid = re.search(r'name="cmid" value="(\d+)"', h)
    if not sk:
        h = get(f"{BASE}/mod/quiz/view.php?id={quiz_id}").text
        sk = re.search(r'name="sesskey" value="([^"]+)"', h)
        cmid = re.search(r'name="cmid" value="(\d+)"', h)
    if not sk or not cmid:
        log("Не удалось получить страницу теста (проверьте ссылку)")
        return results
    stats = parse_quiz_stats(h)
    results["attempts"] = stats["attempts"]
    results["best"] = stats["best"]
    results["total"] = stats["total"]
    if stats["attempts"]:
        log(f"Попыток на тесте: {stats['attempts']}, высшая оценка: {stats['best']} из {stats['total']}")
    kb = load_kb() if use_kb else {}
    QUIZ_ID = quiz_id
    r, attempt = start_attempt(cmid.group(1), sk.group(1))
    if not attempt:
        log("Не удалось начать попытку (проверьте доступ к тесту)")
        return results
    log(f"Попытка {attempt} создана")

    def cb(q):
        if use_kb:
            sel = from_kb(q, kb)
            if sel:
                return sel
        if use_ai and DEEPSEEK_KEY:
            return ai_ask(q)
        return None

    report, url = walk_attempt(attempt, sk.group(1), cb)
    if AI_LAST_ERROR:
        log("ИИ не смог ответить: " + AI_LAST_ERROR)
    rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={quiz_id}").text
    grade = grade_from_review(rev)
    if use_kb:
        learn(parse_page(rev), kb)
        save_kb(kb)
    results["ok"] = True
    results["attempt"] = attempt
    results["grade"] = grade
    results["report"] = report
    log("Оценка за попытку: " + grade)
    if use_kb:
        log(f"База знаний: {len(kb)} вопросов -> {KB_FILE.name}")
    return results


def main():
    global MODE_AI, MODE_AUTO, MODE_ANSWERS, MODE_TEACH, TEACH_N, QUIZ_ID
    MODE_AI = has_flag("--ai")
    MODE_AUTO = has_flag("--auto")
    MODE_ANSWERS = has_flag("--answers")
    MODE_TEACH = has_flag("--teach")
    if MODE_TEACH:
        i = ARGS.index("--teach")
        if i + 1 < len(ARGS) and ARGS[i + 1].isdigit():
            TEACH_N = int(ARGS[i + 1])
    qz = arg_value("--quiz")
    if qz:
        QUIZ_ID = int(qz)
    if not login():
        sys.exit(1)

    h = get(f"{BASE}/mod/quiz/view.php?id={QUIZ_ID}").text
    cm = re.search(r"course/view\.php\?id=(\d+)", h)
    if cm:
        if not ensure_enrolled(cm.group(1), arg_value("--key") or ""):
            sys.exit(1)
    sk = re.search(r'name="sesskey" value="([^"]+)"', h)
    cm = re.search(r'name="cmid" value="(\d+)"', h)
    if not sk or not cm:
        print("Не удалось получить страницу теста (id=" + str(QUIZ_ID) + ")")
        sys.exit(1)
    sesskey = sk.group(1)
    cmid = cm.group(1)

    kb = load_kb()

    if MODE_AI and not DEEPSEEK_KEY:
        print("Не задан ключ DeepSeek. Вставьте ключ в quiz.py в поле DEEPSEEK_KEY")
        print("или укажите переменную окружения DEEPSEEK_API_KEY.")
        print("Получить ключ: https://platform.deepseek.com (API keys).")
        sys.exit(1)

    if MODE_TEACH:
        before = len(kb)
        for n in range(1, TEACH_N + 1):
            r, att = start_attempt(cmid, sesskey)
            if not att:
                print(f"Не удалось начать попытку {n}")
                continue
            att = mm.group(1)
            finish_attempt(att, sesskey)
            rev = get(f"{BASE}/mod/quiz/review.php?attempt={att}&cmid={QUIZ_ID}").text
            learned = learn(parse_page(rev), kb)
            new = [q for q in learned.values() if q["seen"] == 1]
            print(f"Обучение {n}: попытка {att}, новых вопросов в базе: {len(new)}")
            for q in new:
                print(f"   {q['text'][:70]} -> {q['answers']}")
        save_kb(kb)
        print("======================================================================")
        print(f"База знаний: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")
        sys.exit(0)

    r, attempt = start_attempt(cmid, sesskey)
    if not attempt:
        print("Не удалось начать попытку")
        sys.exit(1)
    print(f"Попытка {attempt} создана (тест id={QUIZ_ID})")

    if MODE_AI:
        def cb(q):
            got = from_kb(q, kb)
            if got:
                return got, "база"
            got = ai_ask(q)
            if got:
                return got, "ИИ"
            return None, "нет"

        report, url = walk_attempt(attempt, sesskey, lambda q: cb(q)[0] if q else None)
        srcs = []
        print("======================================================================")
        for num, ok, text, sel in report:
            print(f"Вопрос {num}: [{'ОТВЕЧЕН' if ok else 'ПРОПУЩЕН'}] {text[:65]}")
        rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text
        print("======================================================================")
        print("Оценка:", grade_from_review(rev))
        before = len(kb)
        learn(parse_page(rev), kb)
        save_kb(kb)
        print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")
        sys.exit(0)

    if MODE_AUTO:
        def cb(q):
            return from_kb(q, kb)
        report, url = walk_attempt(attempt, sesskey, cb)
        print("======================================================================")
        for num, ok, text, sel in report:
            print(f"Вопрос {num}: [{'ОТВЕЧЕН' if ok else 'НЕТ В БАЗЕ'}] {text[:70]}")
        rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text
        print("======================================================================")
        print("Оценка:", grade_from_review(rev))
        before = len(kb)
        learn(parse_page(rev), kb)
        save_kb(kb)
        print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")
        sys.exit(0)

    html0 = get(f"{BASE}/mod/quiz/attempt.php?attempt={attempt}&cmid={QUIZ_ID}&page=0").text
    questions = parse_page(html0)
    if MODE_ANSWERS:
        finish_attempt(attempt, sesskey)
        rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text
        questions = parse_page(rev)
        before = len(kb)
        learn(questions, kb)
        save_kb(kb)
        print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")
    else:
        print("Вопросы собраны (попытка осталась открытой). Для ответов из обзора используйте --answers")

    out = print_questions(questions)
    print("======================================================================")
    print(out)
    txt = HERE / f"questions_{attempt}.txt"
    txt.write_text(out + "\n", encoding="utf-8")
    print("======================================================================")
    print(f"Сохранено в {txt.name}")


if __name__ == "__main__":
    main()
