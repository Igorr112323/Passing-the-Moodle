# -*- coding: utf-8 -*-
"""Движок бота: прохождение теста Moodle по файлу с готовыми ответами.

Без ИИ и без пароля на курс. Ответы берутся из текстового файла вида:

    Вопрос текст ...
    A) вариант
    B) вариант
    C) вариант
    ANSWER: A

Вопрос на странице теста ищется в файле по тексту (точно, затем нечётко),
а выбранные варианты сопоставляются по ТЕКСТАМ вариантов, поэтому
перемешанный порядок ответов в Moodle не мешает.
"""
import difflib
import re
import sys
import time
from html import unescape
from pathlib import Path

import requests

BASE = "https://fdo.kubsau.ru"
USER = ""
PASS = ""

HERE = Path(__file__).resolve().parent
ARGS = sys.argv


def has_flag(name):
    return name in ARGS


def arg_value(name):
    for a in ARGS:
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

s = requests.Session()
s.headers["User-Agent"] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


# ---------------------------------------------------------------- HTTP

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


# ---------------------------------------------------------------- Moodle

def login(log=print):
    s.cookies.clear()  # КАЖДЫЙ аккаунт — свежая сессия, иначе все попытки уйдут под первым логином
    r = get(BASE + "/login/index.php")
    m = re.search(r'name="logintoken" value="([^"]+)"', r.text)
    r = post(BASE + "/login/index.php",
             {"username": USER, "password": PASS, "logintoken": m.group(1) if m else ""})
    if "logintoken" in r.text:
        log("Ошибка авторизации: проверьте логин и пароль")
        return False
    log("Вход выполнен: " + r.url)
    return True


def ensure_enrolled(course_id, log=print):
    """Запись на курс (без пароля записи: курсы с ключом не поддерживаются)."""
    h = get(f"{BASE}/enrol/index.php?id={course_id}").text
    fm = re.search(r'<form[^>]*action="([^"]*enrol/index\.php[^"]*)"[^>]*>(.*?)</form>', h, re.S)
    if not fm:
        return True
    body = fm.group(2)
    txt = clean(body)
    if "Записаться" not in txt and "enrolpassword" not in body and 'name="enrol"' not in body:
        return True
    if "enrolpassword" in body:
        log("Курс требует ключ записи — программа не поддерживает такие курсы")
        return False
    data = {}
    for mm in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body):
        data[mm.group(1)] = mm.group(2)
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
    log("Не удалось записаться на курс")
    return False


def parse_quiz_stats(html):
    attempts = len(re.findall(r'<h4 class="card-title[^>]*>Попытка \d+</h4>', html))
    cards = re.findall(
        r'<h4 class="card-title[^>]*>Попытка \d+</h4>.*?<b>([\d,]+)</b> из ([\d,]+) \(<b>\d+</b>%\)',
        html, re.S)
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


# ---------------------------------------------------------------- Текст

def clean(html):
    return unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))).strip()


# латиница -> кириллица для похожих букв (3D vs 3Д, «мoдели» с латинской o и т. п.)
_FOLD = str.maketrans({"a": "а", "b": "в", "c": "с", "d": "д", "e": "е", "ё": "е",
                       "k": "к", "m": "м", "o": "о", "p": "р", "t": "т",
                       "x": "х", "y": "у"})


def norm(text):
    text = text.replace("\u00ad", "").replace("\u200b", "")  # мягкий перенос, zero-width
    text = text.lower().translate(_FOLD)
    text = re.sub(r"""[«»\"'.,:;()\[\]\-—…•·∙*]""", " ", text)  # и буллиты тоже
    text = re.sub(r"(?<=\d)\s+(?=\S)|(?<=\S)\s+(?=\d)", "", text)  # «3 D-модели» == «3D-модели»
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- Парсинг страницы теста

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
            for m in re.finditer(
                    r'<span class="answernumber">(.*?)</span>\s*<div class="flex-fill ms-1">(.*?)</div>\s*</div>',
                    block, re.S):
                q["opts"].append((clean(m.group(1)), clean(m.group(2))))
            if "_choice" in block:
                q["type"] = "multi"
            else:
                q["type"] = "single"
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*>', block):
                tag = m.group(0)
                if 'type="radio"' in tag:
                    val = re.search(r'value="(-?\d+)"', tag)
                    q["controls"].append({"name": m.group(1), "kind": "radio",
                                          "value": val.group(1) if val else ""})
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>', block):
                tag = m.group(0)
                if 'type="checkbox"' in tag:
                    q["controls"].append({"name": m.group(1), "kind": "checkbox", "value": "1"})
        elif qtype == "match":
            for m in re.finditer(
                    r'<td class="text"[^>]*>\s*<p[^>]*>(.*?)</p>.*?<select[^>]*name="(q\d+:\d+_sub\d+)"[^>]*>(.*?)</select>',
                    block, re.S):
                opts = [(v.group(1), clean(v.group(2)))
                        for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>',
                                             m.group(3), re.S)]
                q["subs"].append({"name": m.group(2), "label": clean(m.group(1)), "opts": opts})
                q["controls"].append({"name": m.group(2), "kind": "select", "value": ""})
        else:
            for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*type="text"[^>]*>', block):
                q["controls"].append({"name": m.group(1), "kind": "text", "value": ""})
                q["type"] = "short"
            for m in re.finditer(r'<textarea[^>]*name="(q\d+:\d+_answer)"[^>]*>(.*?)</textarea>',
                                 block, re.S):
                q["controls"].append({"name": m.group(1), "kind": "textarea", "value": ""})
                q["type"] = "essay"
            for m in re.finditer(r'<select[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>(.*?)</select>',
                                 block, re.S):
                opts = [(v.group(1), clean(v.group(2)))
                        for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>',
                                             m.group(2), re.S)]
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
    seqs = []
    flags = []
    submits = []
    for m in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*>', body):
        tag = m.group(0)
        name = m.group(1)
        typ = re.search(r'type="([^"]*)"', tag)
        val = re.search(r'value="([^"]*)"', tag)
        typ = typ.group(1) if typ else "text"
        v = val.group(1) if val else ""
        if re.match(r"^q\d+:\d+_:sequencecheck$", name):
            seqs.append((name, v))          # по одному на КАЖДЫЙ вопрос страницы
        elif re.match(r"^q\d+:\d+_:flagged$", name) and typ == "hidden":
            flags.append((name, v))
        elif typ == "hidden":
            hidden[name] = v
        elif typ == "submit":
            lbl = re.search(r'value="([^"]*)"', tag)
            submits.append((name, lbl.group(1) if lbl else ""))
    return hidden, seqs, flags, submits


def build_data(hidden, seqs, flags, pairs):
    """pairs — список (вопрос, решение) для ВСЕХ вопросов страницы."""
    data = [("attempt", hidden.get("attempt", "")), ("thispage", hidden.get("thispage", "")),
            ("nextpage", hidden.get("nextpage", "")), ("timeup", hidden.get("timeup", "0")),
            ("sesskey", hidden.get("sesskey", "")), ("mdlscrollto", ""),
            ("slots", hidden.get("slots", ""))]
    data.extend(seqs)
    data.extend(flags)
    for q, sel in pairs:
        if not q or sel is None:
            continue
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


# ---------------------------------------------------------------- Файл с ответами

_OPT_RE = re.compile(r"^\s*([A-Ha-hА-Еа-е])\s*[\)\.\:\-]\s*(.*)$")
_ANS_RE = re.compile(r"^\s*ANSWER\s*[\:\.\-]\s*(.+?)\s*$", re.I)
_CYR_MAP = {"А": "A", "В": "B", "С": "C", "Д": "D", "Е": "E"}


def _letter(ch):
    ch = ch.upper()
    return _CYR_MAP.get(ch, ch)


def parse_answers_text(text):
    """Разбирает текст файла с ответами в список записей.

    Каждая запись: {"text": вопрос, "opts": {буква: текст варианта},
                    "answers": [буквы], "answer_text": запасной текст}.
    """
    entries = []
    q_lines = []
    opts = {}
    order = []
    cur = None  # буква текущего варианта

    def flush(ans_raw):
        letters = [_letter(c) for c in re.findall(r"[A-Ha-hА-Еа-е]", ans_raw)]
        letters = [l for l in letters if l in opts] or letters
        entry = {
            "text": " ".join(x.strip() for x in q_lines if x.strip()),
            "opts": dict(opts),
            "answers": letters,
            "answer_text": ans_raw.strip(),
        }
        entry["norm"] = norm(entry["text"])
        entries.append(entry)

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        m_ans = _ANS_RE.match(line)
        if m_ans:
            if q_lines or opts:
                flush(m_ans.group(1))
            q_lines, opts, order, cur = [], {}, [], None
            continue
        m_opt = _OPT_RE.match(line)
        if m_opt and _letter(m_opt.group(1)) in "ABCDEFGH":
            cur = _letter(m_opt.group(1))
            if cur not in opts:
                opts[cur] = ""
                order.append(cur)
            opts[cur] = (opts[cur] + " " + m_opt.group(2)).strip()
            continue
        if cur is not None:
            opts[cur] = (opts[cur] + " " + line.strip()).strip()
        else:
            q_lines.append(line)
    return entries


def load_answers(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", "replace")
    return parse_answers_text(text)


# ---------------------------------------------------------------- Сопоставление

def _find_opt(opts, text, fallback=None):
    """Индекс варианта opts=[(буква, текст)] с текстом, похожим на text."""
    nt = norm(text)
    if not nt:
        return fallback
    for i, (_, t) in enumerate(opts):
        if norm(t) == nt:
            return i
    for i, (_, t) in enumerate(opts):
        n2 = norm(t)
        if n2 and (nt in n2 or n2 in nt):
            return i
    best, br = None, 0.0
    second = 0.0
    for i, (_, t) in enumerate(opts):
        r = difflib.SequenceMatcher(None, nt, norm(t)).ratio()
        if r > br:
            second, br, best = br, r, i
        elif r > second:
            second = r
    if br >= 0.75:
        if br - second < 0.03 and fallback is not None:
            return fallback  # два почти одинаковых варианта — верим позиции буквы
        return best
    return fallback


def find_entry(qtext, qopts, entries):
    """Лучшая запись файла: (запись, оценка). Учитывает и вопрос, и тексты вариантов —
    это различает почти одинаковые вопросы с разными ответами."""
    key = norm(qtext)
    if not key or not entries:
        return None, 0.0
    best, bs = None, 0.0
    for e in entries:
        k = e.get("norm") or norm(e["text"])
        if k == key:
            return e, 1.0
        qr = difflib.SequenceMatcher(None, key, k).ratio()
        if qr < 0.55:
            continue
        oscore = 0.5
        if qopts and e["opts"]:
            etexts = [norm(t) for t in e["opts"].values()]
            hit = 0
            for _, t in qopts:
                nt = norm(t)
                if not nt:
                    continue
                if any(nt == x or (x and (nt in x or x in nt)) for x in etexts):
                    hit += 1
            oscore = hit / len(qopts)
        score = max(0.45 * qr + 0.55 * oscore, qr if qr >= 0.92 else 0.0)
        if score > bs:
            bs, best = score, e
    return (best, bs) if bs >= 0.75 else (None, bs)


def match_answer(q, entries):
    """Решение для вопроса страницы теста из файла с ответами (или None)."""
    e, _r = find_entry(q["text"], q.get("opts"), entries)
    if not e:
        return None
    letters = e["answers"]
    texts = [e["opts"][l] for l in letters if l in e["opts"]]

    if q["type"] in ("single", "multi"):
        idxs = []
        for l in letters:
            t = e["opts"].get(l)
            if not t:
                continue
            i = _find_opt(q["opts"], t,
                          fallback=(ord(l) - 65) if (ord(l) - 65) < len(q["opts"]) else None)
            if i is not None and i not in idxs:
                idxs.append(i)
        if not idxs and e.get("answer_text"):
            i = _find_opt(q["opts"], e["answer_text"])
            if i is not None:
                idxs.append(i)
        if not idxs:
            return None
        if q["type"] == "single":
            return {"indexes": [idxs[0]]}
        return {"indexes": idxs}

    if q["type"] in ("short", "essay"):
        txt = texts[0] if texts else e.get("answer_text", "")
        txt = re.sub(r"^[A-Ha-h]\s*[\)\.\:\-]\s*", "", txt).strip()
        return {"text": txt} if txt else None

    return None


# ---------------------------------------------------------------- Прохождение теста

def finish_attempt(att, sesskey):
    post(f"{BASE}/mod/quiz/processattempt.php?cmid={QUIZ_ID}",
         {"attempt": att, "finishattempt": "1", "cmid": str(QUIZ_ID), "sesskey": sesskey})


def walk_attempt(att, sesskey, cb):
    page = 0
    report = []
    while page < 60:
        html = get(f"{BASE}/mod/quiz/attempt.php?attempt={att}&cmid={QUIZ_ID}&page={page}").text
        hidden, seqs, flags, submits = form_state(html)
        qs = parse_page(html)
        pairs = [(q, cb(q)) for q in qs]          # отвечаем на ВСЕ вопросы страницы
        for q, sel in pairs:
            report.append((q["num"], bool(sel), q["text"], sel))
        data = build_data(hidden, seqs, flags, pairs)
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


def run_test(quiz_id, answers, log=print):
    """Полный прогон теста одним аккаунтом (USER/PASS). answers — записи файла."""
    global QUIZ_ID
    results = {"ok": False, "attempt": None, "grade": None, "attempts": None,
               "best": None, "total": None, "report": [], "matched": 0}
    if not login(log):
        return results
    h = get(f"{BASE}/mod/quiz/view.php?id={quiz_id}").text
    cm = re.search(r"course/view\.php\?id=(\d+)", h)
    if cm:
        if not ensure_enrolled(cm.group(1), log):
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
    QUIZ_ID = quiz_id
    _r, attempt = start_attempt(cmid.group(1), sk.group(1))
    if not attempt:
        log("Не удалось начать попытку (проверьте доступ к тесту)")
        return results
    log(f"Попытка {attempt} создана")

    report, _url = walk_attempt(attempt, sk.group(1),
                                lambda q: match_answer(q, answers) if q else None)
    matched = sum(1 for row in report if row[1])
    if matched < len(report):
        log(f"Не найдено в файле ответов: {len(report) - matched} из {len(report)} вопросов")
    rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={quiz_id}").text
    grade = grade_from_review(rev)
    results["ok"] = True
    results["attempt"] = attempt
    results["grade"] = grade
    results["report"] = report
    results["matched"] = matched
    log("Оценка за попытку: " + grade)
    return results


def main():
    """Консольный режим: python quiz.py ответы.txt --quiz=ID --login=... --password=..."""
    global QUIZ_ID, USER, PASS
    answers_path = None
    for a in ARGS[1:]:
        if not a.startswith("--"):
            answers_path = a
    answers_path = arg_value("--answers") or answers_path
    if not answers_path:
        print("Использование: python quiz.py ответы.txt --quiz=ID --login=ЛОГИН --password=ПАРОЛЬ")
        sys.exit(1)
    entries = load_answers(answers_path)
    print(f"Загружено вопросов из файла: {len(entries)}")
    qz = arg_value("--quiz")
    if qz:
        QUIZ_ID = int(qz)
    lg = arg_value("--login")
    pw = arg_value("--password")
    if lg:
        USER = lg
    if pw:
        PASS = pw
    if not USER or not PASS:
        print("Укажите --login= и --password=")
        sys.exit(1)
    res = run_test(QUIZ_ID, entries)
    print("=" * 70)
    for num, ok, text, sel in res.get("report", []):
        print(f"Вопрос {num}: [{'ОТВЕЧЕН' if ok else 'НЕТ В ФАЙЛЕ'}] {text[:70]}")
    print("=" * 70)
    print("Оценка:", res.get("grade"))


if __name__ == "__main__":
    main()
