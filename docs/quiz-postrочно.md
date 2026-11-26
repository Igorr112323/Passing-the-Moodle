# quiz.py — построчный разбор (786 строк)

Движок внутри QuizBot.exe: вход в Moodle, парсинг вопросов, ответы DeepSeek, отправка формы. Код приведён дословно из восстановленного исходника (байткод совпадает с оригиналом).


## Строки 1–50 · Импорты, константы, HTTP-сессия

| № | Строка кода | Что делает |
|---:|---|---|
| 1 | `import difflib` | difflib — нечёткое сравнение текста вопроса с базой знаний. |
| 2 | `import json` | json — база знаний quiz_kb.json. |
| 3 | `import os` | os импортирован, но НИГДЕ не используется (мёртвый импорт). |
| 4 | `import re` | re — весь парсинг HTML сделан регулярками, без BeautifulSoup. |
| 5 | `import sys` | sys — argv, stdout, exit. |
| 6 | `import time` | time.sleep(2) между повторами запросов. |
| 7 | `from html import unescape` | unescape — HTML-сущности (&amp;, &#x2192;) в текст. |
| 8 | `from pathlib import Path` | Path — пути к базе знаний и дампу вопросов. |
| 10 | `import requests` | requests — единственная сетевая библиотека. |
| 12 | `BASE = "https://fdo.kubsau.ru"` | BASE — жёстко зашитый адрес Moodle Кубанского ГАУ (фдо.kubsau.ru). |
| 13 | `USER = ""` | USER — логин; в exe его подставляет GUI (engine.USER = login). |
| 14 | `PASS = ""` | PASS — пароль; аналогично подставляется GUI. |
| 15 | `DEEPSEEK_KEY = ""` | DEEPSEEK_KEY — ключ ИИ; в exe приходит из поля «Токен ИИ». |
| 16 | `AI_LAST_ERROR = ""` | AI_LAST_ERROR — последняя ошибка ИИ; GUI читает её после прогона. |
| 17 | `DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"` | Эндпоинт DeepSeek Chat Completions. |
| 18 | `DEEPSEEK_MODEL = "deepseek-chat"` | Модель deepseek-chat (V3), не reasoner. |
| 20 | `HERE = Path(__file__).resolve().parent` | HERE — папка модуля. В exe это временный каталог _MEIPASS, который удаляется при выходе. |
| 21 | `KB_FILE = HERE / "quiz_kb.json"` | KB_FILE — quiz_kb.json рядом с модулем (в exe — во временной папке). |
| 23 | `ARGS = sys.argv` | ARGS — аргументы командной строки (для консольного режима). |
| 26 | `def has_flag(name):` | Есть ли флаг в argv. |
| 27 | `return name in ARGS` | Простая проверка вхождения. |
| 30 | `def arg_value(name):` | Читает значение вида --quiz=123. |
| 31 | `for a in ARGS:` | Перебор аргументов. |
| 32 | `if a.startswith(name + "="):` | Ищем префикс 'имя='. |
| 33 | `return a.split("=", 1)[1]` | Берём часть после первого '='. |
| 34 | `return None` | Не нашли — None. |
| 37 | `MODE_AI = False` | Режим «ИИ отвечает» (CLI). |
| 38 | `MODE_AUTO = False` | Режим «отвечать только из базы знаний» (CLI). |
| 39 | `MODE_ANSWERS = False` | Режим «собрать правильные ответы» (CLI). |
| 40 | `MODE_TEACH = False` | Режим «обучение»: N пустых попыток ради сбора ответов. |
| 41 | `TEACH_N = 3` | Сколько попыток делать в режиме обучения. |
| 42 | `QUIZ_ID = 491639` | QUIZ_ID по умолчанию 491639 — конкретный тест, «зашитый» автором. |
| 44 | `try:` | Консоль Windows может быть в cp866. |
| 45 | `sys.stdout.reconfigure(encoding="utf-8")` | Переключаем stdout на UTF-8, чтобы русские тексты не падали. |
| 46 | `except Exception:` | В exe stdout может отсутствовать (оконное приложение). |
| 47 | `pass` | Игнорируем. |
| 49 | `s = requests.Session()` | Одна сессия на весь процесс: cookie MoodleSession сохраняется между запросами. |
| 50 | `s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"` | User-Agent под Chrome 124 на Windows 10 — маскировка под обычный браузер. |

## Строки 26–34 · has_flag() / arg_value() — разбор аргументов CLI

| № | Строка кода | Что делает |
|---:|---|---|
| 26 | `def has_flag(name):` | Есть ли флаг в argv. |
| 27 | `return name in ARGS` | Простая проверка вхождения. |
| 30 | `def arg_value(name):` | Читает значение вида --quiz=123. |
| 31 | `for a in ARGS:` | Перебор аргументов. |
| 32 | `if a.startswith(name + "="):` | Ищем префикс 'имя='. |
| 33 | `return a.split("=", 1)[1]` | Берём часть после первого '='. |
| 34 | `return None` | Не нашли — None. |

## Строки 53–69 · get() / post() — HTTP с ретраями

| № | Строка кода | Что делает |
|---:|---|---|
| 53 | `def get(url, **kw):` | GET с повторами; **kw пробрасывается в requests. |
| 54 | `kw.setdefault("timeout", 60)` | Таймаут по умолчанию 60 с. |
| 55 | `for _ in range(5):` | До 5 попыток. |
| 56 | `try:` | Сетевые ошибки ожидаемы. |
| 57 | `return s.get(url, **kw)` | Успех — сразу возвращаем Response. |
| 58 | `except requests.RequestException:` | Любая ошибка requests (таймаут, DNS, обрыв). |
| 59 | `time.sleep(2)` | Пауза 2 с и повтор. |
| 60 | `return s.get(url, timeout=120, **kw)` | Последняя, шестая попытка с таймаутом 120 с; её исключение уже не ловится. |
| 63 | `def post(url, data):` | POST формы (данные как application/x-www-form-urlencoded). |
| 64 | `for _ in range(5):` | До 5 попыток. |
| 65 | `try:` | Сетевые ошибки. |
| 66 | `return s.post(url, data=data, timeout=60)` | data — список пар или словарь. |
| 67 | `except requests.RequestException:` | Ошибка requests. |
| 68 | `time.sleep(2)` | Пауза 2 с. |
| 69 | `return s.post(url, data=data, timeout=120)` | Финальная попытка со 120-секундным таймаутом. |

## Строки 72–80 · login() — вход в Moodle

| № | Строка кода | Что делает |
|---:|---|---|
| 72 | `def login(log=print):` | Вход в Moodle; log — функция логирования (в GUI это logs.append). |
| 73 | `r = get(BASE + "/login/index.php")` | GET страницы входа — нужна cookie и logintoken. |
| 74 | `m = re.search(r'name="logintoken" value="([^"]+)"', r.text)` | Вытаскиваем CSRF-токен logintoken. |
| 75 | `r = post(BASE + "/login/index.php", {"username": USER, "password": PASS, "logintoken": m.group(1) if m else ""})` | POST логина/пароля/токена. Пароль уходит только на fdo.kubsau.ru. |
| 76 | `if "logintoken" in r.text:` | Эвристика: если в ответе снова есть logintoken — вход не удался. |
| 77 | `log("Ошибка авторизации: проверьте логин и пароль")` | Сообщение об ошибке авторизации. |
| 78 | `return False` | False — дальше не идём. |
| 79 | `log("Вход выполнен: " + r.url)` | Логируем итоговый URL (после редиректа). |
| 80 | `return True` | True — сессия авторизована. |

## Строки 83–112 · ensure_enrolled() — самозапись на курс по ключу

| № | Строка кода | Что делает |
|---:|---|---|
| 83 | `def ensure_enrolled(course_id, course_key="", log=print):` | Проверяет/выполняет запись на курс; course_key — пароль записи. |
| 84 | `h = get(f"{BASE}/enrol/index.php?id={course_id}").text` | Открываем страницу записи на курс. |
| 85 | `fm = re.search(r'<form[^>]*action="([^"]*enrol/index\.php[^"]*)"[^>]*>(.*?)</form>', h, re.S)` | Ищем форму записи (action содержит enrol/index.php), re.S — точка ловит перевод строки. |
| 86 | `if not fm:` | Формы нет. |
| 87 | `return True` | Значит уже записан — True. |
| 88 | `body = fm.group(2)` | Тело формы. |
| 89 | `txt = clean(body)` | Текст формы без тегов. |
| 90 | `if "Записаться" not in txt and "enrolpassword" not in body and 'name="enrol"' not in body:` | Нет ни «Записаться», ни поля пароля, ни кнопки enrol — записываться не нужно. |
| 91 | `return True` | True. |
| 92 | `data = {}` | Собираем поля формы. |
| 93 | `for mm in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body):` | Все input с name и value (скрытые поля id, sesskey и т. п.). |
| 94 | `data[mm.group(1)] = mm.group(2)` | Кладём в словарь. |
| 95 | `if "enrolpassword" in body and "enrolpassword" not in data:` | Форма требует пароль записи, но поля нет в списке. |
| 96 | `data["enrolpassword"] = course_key or ""` | Подставляем ключ курса из GUI (или пустую строку). |
| 97 | `btn = re.search(r'<button[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body)` | Ищем кнопку отправки (button name=… value=…). |
| 98 | `if not btn:` | Не нашли button. |
| 99 | `btn = re.search(r'<input[^>]*type="submit"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', body)` | Пробуем input type=submit. |
| 100 | `action = fm.group(1)` | Адрес отправки формы. |
| 101 | `if not action.startswith("http"):` | Относительный адрес. |
| 102 | `action = BASE + action` | Достраиваем домен. |
| 103 | `if btn:` | Если кнопка найдена. |
| 104 | `data[btn.group(1)] = btn.group(2)` | Добавляем её name=value — Moodle ждёт именно это поле. |
| 105 | `log("Записываюсь на курс...")` | Лог «Записываюсь на курс...». |
| 106 | `post(action, data)` | Отправляем форму записи. |
| 107 | `h2 = get(f"{BASE}/enrol/index.php?id={course_id}").text` | Повторно открываем страницу курса. |
| 108 | `if not re.search(r'<form[^>]*action="[^"]*enrol/index\.php[^"]*"[^>]*>', h2):` | Формы записи больше нет — значит записались. |
| 109 | `log("Запись на курс успешна")` | Лог успеха. |
| 110 | `return True` | True. |
| 111 | `log("Не удалось записаться на курс (возможно, нужен ключ записи)")` | Иначе сообщение, что, вероятно, нужен ключ записи. |
| 112 | `return False` | False — прогон этого аккаунта прекращается. |

## Строки 115–133 · parse_quiz_stats() — сколько попыток и лучшая оценка

| № | Строка кода | Что делает |
|---:|---|---|
| 115 | `def parse_quiz_stats(html):` | Считает попытки и лучшую оценку со страницы теста. |
| 116 | `attempts = len(re.findall(r'<h4 class="card-title[^>]*>Попытка \d+</h4>', html))` | Количество карточек «Попытка N». |
| 117 | `cards = re.findall(r'<h4 class="card-title[^>]*>Попытка \d+</h4>.*?<b>([\d,]+)</b> из ([\d,]+) \(<b>\d+</b>%\)', html, re.S)` | Из каждой карточки берём балл и максимум (русский формат с запятой). |
| 118 | `best = None` | Лучший балл пока неизвестен. |
| 119 | `total = None` | Максимум неизвестен. |
| 120 | `for g, t in cards:` | По всем карточкам. |
| 121 | `try:` | Запятая как десятичный разделитель. |
| 122 | `gv = float(g.replace(",", "."))` | float после замены ',' на '.'. |
| 123 | `except ValueError:` | Не число. |
| 124 | `continue` | Пропускаем карточку. |
| 125 | `if best is None or gv > best:` | Ищем максимум. |
| 126 | `best = gv` | Запоминаем лучший балл. |
| 127 | `total = t` | И соответствующий максимум. |
| 128 | `if best is not None:` | Нашли хоть одну карточку. |
| 129 | `return {"attempts": attempts, "best": ("%.2f" % best).replace(".", ","), "total": total}` | Возвращаем attempts/best/total, балл форматируем обратно с запятой. |
| 130 | `m = re.search(r"Высшая оценка:\s*([\d,]+)\s*/\s*([\d,]+)", clean(html))` | Запасной вариант: строка «Высшая оценка: X / Y» в очищенном тексте. |
| 131 | `if m:` | Нашли. |
| 132 | `return {"attempts": attempts, "best": m.group(1), "total": m.group(2)}` | Возвращаем как есть (строками). |
| 133 | `return {"attempts": attempts, "best": None, "total": None}` | Ничего не нашли — только количество попыток. |

## Строки 136–142 · clean() / norm() — очистка HTML и нормализация текста

| № | Строка кода | Что делает |
|---:|---|---|
| 136 | `def clean(html):` | HTML → plain text. |
| 137 | `return unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))).strip()` | Сначала теги в пробелы, потом схлопываем пробелы, потом unescape и strip. |
| 140 | `def norm(text):` | Нормализация текста для сравнения вопросов/ответов. |
| 141 | `text = re.sub(r"""[«»\"'.,:;()\[\]\-—]""", " ", text.lower())` | lower() и удаление кавычек, скобок, точек, запятых, тире (включая « » и —). |
| 142 | `return re.sub(r"\s+", " ", text).strip()` | Схлопываем пробелы и обрезаем — получаем «отпечаток» строки. |

## Строки 145–192 · parse_page() — HTML страницы → структура вопросов

| № | Строка кода | Что делает |
|---:|---|---|
| 145 | `def parse_page(html):` | Главный парсер: страница попытки/обзора → список вопросов. |
| 146 | `questions = []` | Аккумулятор. |
| 147 | `for block in re.split(r'class="que ', html)[1:]:` | Режем HTML по 'class="que ' — каждый блок это один вопрос; [1:] отбрасывает шапку. |
| 148 | `qtype = block.split()[0].strip() if block.split() else "unknown"` | Первое слово блока — тип вопроса Moodle (multichoice, match, shortanswer…). |
| 149 | `num = re.search(r'<span class="qno">(\d+)</span>', block)` | Номер вопроса из <span class="qno">. |
| 150 | `qt = re.search(r'<div class="qtext"[^>]*>(.*?)</div>', block, re.S)` | Текст вопроса из <div class="qtext">. |
| 151 | `if not qt:` | Нет текста — блок не вопрос. |
| 152 | `continue` | Пропускаем. |
| 153 | `q = {"type": qtype, "num": num.group(1) if num else "?", "text": clean(qt.group(1)),` | Словарь вопроса: тип, номер (или '?'), очищенный текст. |
| 154 | `"opts": [], "subs": [], "right": "", "controls": []}` | opts — варианты, subs — подвопросы (match/gap), right — правильный ответ из обзора, controls — реальные input/select. |
| 155 | `if qtype == "multichoice":` | Ветвь «выбор одного/нескольких». |
| 156 | `for m in re.finditer(r'<span class="answernumber">(.*?)</span>\s*<div class="flex-fill ms-1">(.*?)</div>\s*</div>', block, re.S):` | Пары «буква варианта» + «текст варианта» (вёрстка Boost: answernumber + flex-fill ms-1). |
| 157 | `q["opts"].append((clean(m.group(1)), clean(m.group(2))))` | Сохраняем очищенную пару. |
| 158 | `if "_choice" in block:` | Если в блоке есть имена _choiceN — это чекбоксы. |
| 159 | `q["type"] = "multi"` | Тип 'multi' (несколько ответов). |
| 160 | `else:` | Иначе радиокнопки. |
| 161 | `q["type"] = "single"` | Тип 'single'. |
| 162 | `for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*>', block):` | Ищем radio-input с именем qNNN:M_answer. |
| 163 | `tag = m.group(0)` | Весь тег целиком. |
| 164 | `if 'type="radio"' in tag:` | Только radio. |
| 165 | `val = re.search(r'value="(-?\d+)"', tag)` | value — индекс варианта в Moodle (может быть отрицательным). |
| 166 | `q["controls"].append({"name": m.group(1), "kind": "radio", "value": val.group(1) if val else ""})` | control: имя поля, вид radio, значение. |
| 167 | `for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>', block):` | Ищем checkbox-input с именем qNNN:M_choiceK. |
| 168 | `tag = m.group(0)` | Тег целиком. |
| 169 | `if 'type="checkbox"' in tag:` | Только checkbox. |
| 170 | `q["controls"].append({"name": m.group(1), "kind": "checkbox", "value": "1"})` | control: kind=checkbox, value='1' (Moodle ждёт 1). |
| 171 | `elif qtype == "match":` | Ветвь «сопоставление» (match). |
| 172 | `for m in re.finditer(r'<td class="text"[^>]*>\s*<p[^>]*>(.*?)</p>.*?<select[^>]*name="(q\d+:\d+_sub\d+)"[^>]*>(.*?)</select>', block, re.S):` | Строка таблицы: текст элемента + select qNNN:M_subK со списком option. |
| 173 | `opts = [(v.group(1), clean(v.group(2))) for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', m.group(3), re.S)]` | Варианты select: (value, текст). |
| 174 | `q["subs"].append({"name": m.group(2), "label": clean(m.group(1)), "opts": opts})` | Подвопрос: имя поля, подпись элемента, варианты. |
| 175 | `q["controls"].append({"name": m.group(2), "kind": "select", "value": ""})` | control kind=select — сюда пойдёт выбранный value. |
| 176 | `else:` | Все остальные типы. |
| 177 | `for m in re.finditer(r'<input[^>]*name="(q\d+:\d+_answer)"[^>]*type="text"[^>]*>', block):` | Текстовое поле ввода (shortanswer/numerical). |
| 178 | `q["controls"].append({"name": m.group(1), "kind": "text", "value": ""})` | control kind=text. |
| 179 | `q["type"] = "short"` | Тип 'short' — ответ строкой. |
| 180 | `for m in re.finditer(r'<textarea[^>]*name="(q\d+:\d+_answer)"[^>]*>(.*?)</textarea>', block, re.S):` | textarea — эссе. |
| 181 | `q["controls"].append({"name": m.group(1), "kind": "textarea", "value": ""})` | control kind=textarea. |
| 182 | `q["type"] = "essay"` | Тип 'essay'. |
| 183 | `for m in re.finditer(r'<select[^>]*name="(q\d+:\d+_choice\d+)"[^>]*>(.*?)</select>', block, re.S):` | select с именем _choiceK — «вставь слово в пропуск» (ddwtos/gapselect). |
| 184 | `opts = [(v.group(1), clean(v.group(2))) for v in re.finditer(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', m.group(2), re.S)]` | Варианты пропуска. |
| 185 | `q["subs"].append({"name": m.group(1), "label": "", "opts": opts})` | Подвопрос без подписи (label=''). |
| 186 | `q["controls"].append({"name": m.group(1), "kind": "select", "value": ""})` | control kind=select. |
| 187 | `q["type"] = "gap"` | Тип 'gap'. |
| 188 | `rg = re.search(r'<div class="rightanswer">(.*?)</div>', block, re.S)` | Ищем блок «Правильный ответ» — он есть только на странице обзора. |
| 189 | `if rg:` | Нашли. |
| 190 | `q["right"] = clean(rg.group(1))` | Сохраняем очищенный правильный ответ — основа для обучения базы. |
| 191 | `questions.append(q)` | Вопрос готов. |
| 192 | `return questions` | Возвращаем список вопросов страницы. |

## Строки 195–218 · form_state() — скрытые поля формы Moodle

| № | Строка кода | Что делает |
|---:|---|---|
| 195 | `def form_state(html):` | Собирает служебные поля формы processattempt.php. |
| 196 | `fm = re.search(r'<form[^>]*processattempt[^>]*>(.*?)</form>', html, re.S)` | Ищем форму отправки попытки. |
| 197 | `body = fm.group(1) if fm else html` | Если формы нет — работаем по всему HTML. |
| 198 | `hidden = {}` | Скрытые поля (attempt, sesskey, slots, thispage, nextpage…). |
| 199 | `seq = None` | Поле :sequencecheck — защита Moodle от повторной отправки. |
| 200 | `flag = None` | Поле :flagged — «отметить вопрос». |
| 201 | `submits = []` | Кнопки submit (next/finishattempt) с их подписями. |
| 202 | `for m in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*>', body):` | Все input формы. |
| 203 | `tag = m.group(0)` | Тег целиком. |
| 204 | `name = m.group(1)` | Имя поля. |
| 205 | `typ = re.search(r'type="([^"]*)"', tag)` | Тип поля. |
| 206 | `val = re.search(r'value="([^"]*)"', tag)` | Значение. |
| 207 | `typ = typ.group(1) if typ else "text"` | Тип по умолчанию 'text'. |
| 208 | `v = val.group(1) if val else ""` | Значение по умолчанию ''. |
| 209 | `if re.match(r"^q\d+:\d+_:sequencecheck$", name):` | Служебное поле sequencecheck. |
| 210 | `seq = (name, v)` | Запоминаем пару (имя, значение) — обязательно вернуть серверу. |
| 211 | `elif re.match(r"^q\d+:\d+_:flagged$", name) and typ == "hidden":` | Скрытое поле flagged. |
| 212 | `flag = (name, v)` | Тоже возвращаем как есть. |
| 213 | `elif typ == "hidden":` | Прочие скрытые поля. |
| 214 | `hidden[name] = v` | Копируем в словарь. |
| 215 | `elif typ == "submit":` | Кнопки отправки. |
| 216 | `lbl = re.search(r'value="([^"]*)"', tag)` | Подпись кнопки (value). |
| 217 | `submits.append((name, lbl.group(1) if lbl else ""))` | Сохраняем (имя, подпись) — по имени потом ищем 'next'/'finishattempt'. |
| 218 | `return hidden, seq, flag, submits` | Возвращаем всё четыре объекта. |

## Строки 221–223 · base_name() — мёртвая функция

| № | Строка кода | Что делает |
|---:|---|---|
| 221 | `def base_name(name):` | Выделяет префикс qNNN:M из имени поля. |
| 222 | `m = re.match(r"(q\d+:\d+)", name)` | Регулярка. |
| 223 | `return m.group(1) if m else None` | Возвращает префикс или None. ФУНКЦИЯ НИГДЕ НЕ ВЫЗЫВАЕТСЯ — мёртвый код. |

## Строки 226–251 · build_data() — сборка POST-тела ответа

| № | Строка кода | Что делает |
|---:|---|---|
| 226 | `def build_data(hidden, seq, flag, q, sel):` | Собирает тело POST: служебные поля + выбранные ответы. |
| 227 | `data = [("attempt", hidden.get("attempt", "")), ("thispage", hidden.get("thispage", "")),` | attempt и thispage из скрытых полей. |
| 228 | `("nextpage", hidden.get("nextpage", "")), ("timeup", hidden.get("timeup", "0")),` | nextpage и timeup (по умолчанию '0'). |
| 229 | `("sesskey", hidden.get("sesskey", "")), ("mdlscrollto", ""), ("slots", hidden.get("slots", ""))]` | sesskey (CSRF), mdlscrollto='' и slots. |
| 230 | `if seq:` | Если есть sequencecheck. |
| 231 | `data.append(seq)` | Добавляем его. |
| 232 | `if flag:` | Если есть flagged. |
| 233 | `data.append(flag)` | Добавляем и его. |
| 234 | `if q and sel is not None:` | Ответы добавляем только если есть вопрос и решение (sel). |
| 235 | `for c in q["controls"]:` | По всем элементам управления вопроса. |
| 236 | `if c["kind"] == "radio":` | Радиокнопка. |
| 237 | `if int(c["value"]) in sel["indexes"]:` | value radio — это индекс варианта; сверяем со списком выбранных индексов. |
| 238 | `data.append((c["name"], c["value"]))` | Отправляем имя поля и его value. |
| 239 | `elif c["kind"] == "checkbox":` | Чекбокс. |
| 240 | `idx = int(re.search(r"_choice(\d+)$", c["name"]).group(1))` | Из имени _choiceK вытаскиваем K. |
| 241 | `if idx in sel["indexes"]:` | Если K выбран. |
| 242 | `data.append((c["name"], "1"))` | Отправляем имя=1. |
| 243 | `elif c["kind"] == "select":` | Выпадающий список (match/gap). |
| 244 | `sub_idx = int(re.search(r"_(?:sub\|choice)(\d+)$", c["name"]).group(1))` | Из имени _subK/_choiceK достаём K. |
| 245 | `val = sel.get("subs", {}).get(sub_idx)` | Берём выбранное значение для этого подвопроса. |
| 246 | `if val is not None:` | Если значение есть. |
| 247 | `data.append((c["name"], str(val)))` | Отправляем как строку. |
| 248 | `elif c["kind"] in ("text", "textarea"):` | Текстовое поле или эссе. |
| 249 | `if sel.get("text"):` | Если ИИ/база дали текст. |
| 250 | `data.append((c["name"], sel["text"]))` | Отправляем его. |
| 251 | `return data` | Готовое тело запроса (список пар — допускает повторяющиеся имена). |

## Строки 254–264 · load_kb() / save_kb() — база знаний на диске

| № | Строка кода | Что делает |
|---:|---|---|
| 254 | `def load_kb():` | Читает базу знаний. |
| 255 | `if KB_FILE.exists():` | Файл существует. |
| 256 | `try:` | Может быть битым. |
| 257 | `return json.loads(KB_FILE.read_text(encoding="utf-8"))` | json из UTF-8. |
| 258 | `except Exception:` | Ошибка чтения/разбора. |
| 259 | `return {}` | Пустая база. |
| 260 | `return {}` | Файла нет — пустая база. |
| 263 | `def save_kb(kb):` | Пишет базу знаний на диск. |
| 264 | `KB_FILE.write_text(json.dumps(kb, ensure_ascii=False, indent=1), encoding="utf-8")` | ensure_ascii=False — русский текст читается глазами; indent=1. |

## Строки 267–300 · learn() — извлечение правильных ответов из обзора

| № | Строка кода | Что делает |
|---:|---|---|
| 267 | `def learn(questions, kb):` | «Обучение»: переносит правильные ответы из обзора в базу. |
| 268 | `for q in questions:` | По всем вопросам страницы обзора. |
| 269 | `if not q["right"]:` | Нет правильного ответа — учить нечему. |
| 270 | `continue` | Пропуск. |
| 271 | `rgt = re.sub(r"^Правильн\w+ ответ\w*:\s*", "", q["right"])` | Убираем префикс «Правильный ответ:» / «Правильные ответы:». |
| 272 | `rn = norm(rgt)` | Нормализованный отпечаток ответа. |
| 273 | `if q["type"] == "match":` | Для сопоставления — отдельная логика. |
| 274 | `pairs = []` | Список пар «элемент -> вариант». |
| 275 | `for label, ans in re.findall(r"([^,]+?)\s*(?:&#x2192;\|→\|->)\s*([^,]+)", rgt):` | Разбираем стрелки в трёх написаниях: HTML-сущность, → и ->. |
| 276 | `pairs.append(f"{clean(label)} -> {clean(ans)}")` | Сохраняем пару в нормальном виде. |
| 277 | `if pairs:` | Хоть одна пара есть. |
| 278 | `qn = norm(q["text"])` | Ключ базы — нормализованный текст вопроса. |
| 279 | `if qn:` | Ключ непустой. |
| 280 | `old = kb.get(qn, {})` | Старая запись (чтобы сохранить счётчик). |
| 281 | `kb[qn] = {"text": q["text"], "type": "match", "answers": pairs, "seen": old.get("seen", 0) + 1}` | Пишем запись: текст, тип match, пары, seen+1 (сколько раз встречался). |
| 282 | `continue` | Для match дальше не идём. |
| 283 | `cand = [p.strip() for p in rgt.split(",")]` | Для остальных: кандидаты — ответ, разрезанный по запятым. |
| 284 | `corr = []` | Сюда соберём тексты правильных вариантов. |
| 285 | `for _, t in q["opts"]:` | По всем вариантам вопроса. |
| 286 | `nt = norm(t)` | Нормализованный текст варианта. |
| 287 | `if nt and any(nt == norm(c) for c in cand):` | Точное совпадение с одним из кандидатов. |
| 288 | `corr.append(t)` | Вариант признан правильным. |
| 289 | `if not corr:` | Точных совпадений нет — ослабляем критерий. |
| 290 | `for _, t in q["opts"]:` | Снова по вариантам. |
| 291 | `nt = norm(t)` | Отпечаток варианта. |
| 292 | `if nt and rn and nt in rn:` | Вариант является подстрокой правильного ответа. |
| 293 | `corr.append(t)` | Тоже считаем правильным. |
| 294 | `if not corr and rgt:` | Всё ещё пусто, но ответ есть. |
| 295 | `corr = [rgt]` | Кладём сам текст ответа (для shortanswer). |
| 296 | `qn = norm(q["text"])` | Ключ базы. |
| 297 | `if qn:` | Непустой. |
| 298 | `old = kb.get(qn, {})` | Старая запись. |
| 299 | `kb[qn] = {"text": q["text"], "type": q["type"], "answers": corr, "seen": old.get("seen", 0) + 1}` | Сохраняем запись с типом вопроса и счётчиком seen. |
| 300 | `return kb` | Возвращаем ту же (изменённую) базу. |

## Строки 303–314 · lookup() — нечёткий поиск вопроса в базе

| № | Строка кода | Что делает |
|---:|---|---|
| 303 | `def lookup(qtext, kb):` | Ищет вопрос в базе: сначала точно, потом нечётко. |
| 304 | `qn = norm(qtext)` | Отпечаток текста вопроса. |
| 305 | `if qn in kb:` | Точное совпадение ключа. |
| 306 | `return kb[qn]` | Сразу возвращаем запись. |
| 307 | `best = None` | Лучший кандидат. |
| 308 | `br = 0.0` | Лучший коэффициент похожести. |
| 309 | `for k, v in kb.items():` | Перебор всей базы (линейно, O(N) на каждый вопрос). |
| 310 | `r = difflib.SequenceMatcher(None, qn, k).ratio()` | SequenceMatcher.ratio() — похожесть строк 0..1. |
| 311 | `if r > br:` | Нашли более похожий. |
| 312 | `br = r` | Обновляем рекорд. |
| 313 | `best = v` | Запоминаем запись. |
| 314 | `return best if br >= 0.82 else None` | Порог 0.82: ниже — считаем, что вопрос другой. |

## Строки 317–348 · from_kb() — ответ из базы знаний

| № | Строка кода | Что делает |
|---:|---|---|
| 317 | `def from_kb(q, kb):` | Даёт готовый ответ из базы знаний (без ИИ). |
| 318 | `ent = lookup(q["text"], kb)` | Ищем запись. |
| 319 | `if not ent:` | Нет записи. |
| 320 | `return None` | None — придётся спрашивать ИИ. |
| 321 | `if q["type"] in ("single", "multi"):` | Вопрос с выбором. |
| 322 | `want = [norm(a) for a in ent["answers"]]` | Нормализованные правильные ответы из базы. |
| 323 | `exact = [i for i, (_, t) in enumerate(q["opts"]) if norm(t) and any(norm(t) == w for w in want)]` | Индексы вариантов, совпавших ТОЧНО. |
| 324 | `if exact:` | Есть точные совпадения. |
| 325 | `return {"indexes": exact}` | Возвращаем их. |
| 326 | `return {"indexes": [i for i, (_, t) in enumerate(q["opts"]) if norm(t) and any(norm(t) in w for w in want)]}` | Иначе — мягкое совпадение по подстроке (риск ложных срабатываний). |
| 327 | `if q["type"] == "match":` | Сопоставление. |
| 328 | `pairs = {}` | Словарь «элемент → ответ». |
| 329 | `for p in ent["answers"]:` | По сохранённым парам. |
| 330 | `parts = re.split(r"\s*->\s*", p)` | Режем по стрелке. |
| 331 | `if len(parts) == 2:` | Ровно две части. |
| 332 | `pairs[norm(parts[0])] = parts[1]` | Ключ — нормализованный элемент. |
| 333 | `subs = {}` | Результат: номер подвопроса → value варианта. |
| 334 | `for si, sub in enumerate(q["subs"]):` | По подвопросам текущего вопроса. |
| 335 | `ans = pairs.get(norm(sub["label"]))` | Ищем ответ по подписи элемента. |
| 336 | `if ans:` | Ответ известен. |
| 337 | `for v, t in sub["opts"]:` | Ищем вариант с таким текстом. |
| 338 | `if norm(t) == norm(ans):` | Точное совпадение нормализованных строк. |
| 339 | `subs[si] = int(v)` | Ставим value варианта. |
| 340 | `break` | Нашли — выходим. |
| 341 | `else:` | for-else: совпадения не было. |
| 342 | `subs[si] = 1` | Ставим 1 — фактически угадывание. |
| 343 | `if subs:` | Хоть что-то заполнили. |
| 344 | `return {"subs": subs}` | Возвращаем подстановки. |
| 345 | `return None` | Пусто — None. |
| 346 | `if ent["answers"]:` | Для текстовых вопросов: есть сохранённый ответ. |
| 347 | `return {"text": ent["answers"][0]}` | Возвращаем первую строку ответа. |
| 348 | `return None` | Иначе None. |

## Строки 351–363 · AI_VOTES и _ai_call() — запрос к DeepSeek

| № | Строка кода | Что делает |
|---:|---|---|
| 351 | `AI_VOTES = 3` | AI_VOTES=3 — на КАЖДЫЙ вопрос делается три платных запроса к DeepSeek. |
| 354 | `def _ai_call(user, temp):` | Один запрос к DeepSeek; temp — температура выборки. |
| 355 | `resp = requests.post(DEEPSEEK_URL,` | POST на api.deepseek.com (единственный внешний адрес кроме Moodle). |
| 356 | `headers={"Authorization": "Bearer " + DEEPSEEK_KEY, "Content-Type": "application/json"},` | Authorization: Bearer <ключ пользователя>, Content-Type: application/json. |
| 357 | `json={"model": DEEPSEEK_MODEL,` | Модель deepseek-chat. |
| 358 | `"messages": [{"role": "system", "content": "Ты помогаешь с тестом по дисциплине «Введение в профессиональную деятельность» (тракторы и сельскохозяйственные машины). Отвечай строго в запрошенном формате, без пояснений."},` | Системный промпт: тест по «Введению в профессиональную деятельность» (тракторы и сельхозмашины) — предмет зашит в код. |
| 359 | `{"role": "user", "content": user}],` | Пользовательское сообщение — текст вопроса и варианты (логины/пароли сюда НЕ попадают). |
| 360 | `"temperature": temp, "max_tokens": 700},` | temperature из аргумента, max_tokens=700. |
| 361 | `timeout=90)` | Таймаут 90 с. |
| 362 | `resp.raise_for_status()` | raise_for_status() — 401/402/429 превращаются в HTTPError. |
| 363 | `return resp.json()["choices"][0]["message"]["content"].strip()` | Достаём текст ответа модели и обрезаем пробелы. |

## Строки 366–387 · _build_user_prompt() — промпт под каждый тип вопроса

| № | Строка кода | Что делает |
|---:|---|---|
| 366 | `def _build_user_prompt(q):` | Собирает текст запроса под конкретный тип вопроса. |
| 367 | `letters = "abcdefgh"` | Буквы вариантов a…h (максимум 8). |
| 368 | `if q["type"] in ("single", "multi"):` | Выбор одного/нескольких. |
| 369 | `opts = "\n".join(f"{letters[i] if i < len(letters) else i + 1}. {t}" for i, (_, t) in enumerate(q["opts"]))` | Нумерованный список вариантов; если вариантов больше 8 — вместо буквы номер. |
| 370 | `return (f"Тест по дисциплине «Введение в профессиональную деятельность» (тракторы и сельскохозяйственные машины).\nВопрос: "` | Начало промпта: предмет + «Вопрос:». |
| 371 | `f"{q['text']}\nВарианты:\n{opts}\n"` | Подстановка текста вопроса и списка вариантов. |
| 372 | `"Выбери правильный вариант (варианты) для этого теста. Ответь буквами через запятую (например: a или a, c). Только буквы.")` | Требование ответить только буквами через запятую. |
| 374 | `if q["type"] == "match":` | Сопоставление. |
| 375 | `lines = "\n".join(f"- {sub['label']}" for sub in q["subs"])` | Список элементов «- подпись». |
| 376 | `allopts = q["subs"][0]["opts"] if q["subs"] else []` | Варианты берём из первого подвопроса (в Moodle они общие). |
| 377 | `opts = ", ".join(t for _, t in allopts)` | Перечисляем варианты через запятую. |
| 378 | `return (f"Сопоставь каждый элемент с одним из вариантов.\nЭлементы:\n{lines}\nВарианты: "` | Промпт: элементы и варианты. |
| 379 | `f"{opts}\nОтветь строками в формате '<элемент> -> <вариант>', используя точные названия.")` | Требование ответить строками «<элемент> -> <вариант>». |
| 380 | `if q["type"] == "gap":` | Пропуски в тексте (gap). |
| 381 | `parts = []` | Список строк «N: (варианты)». |
| 382 | `for gi, sub in enumerate(q["subs"]):` | По каждому пропуску. |
| 383 | `opts = ", ".join(t for _, t in sub["opts"])` | Варианты этого пропуска. |
| 384 | `parts.append(f"{gi + 1}: ({opts})")` | Строка «1: (слово1, слово2, …)». |
| 385 | `return (f"Текст: {q['text']}\nДля каждого пропуска выбери слово.\nПропуски:\n" + "\n".join(parts)` | Промпт с текстом и пропусками. |
| 386 | `+ "\nОтветь строками в формате '1: <слово>'.")` | Требование ответить «1: <слово>». |
| 387 | `return f"Вопрос: {q['text']}\nДай точный краткий ответ одним словом или короткой фразой. Только ответ."` | Все прочие типы: просим краткий ответ одной фразой. |

## Строки 390–415 · _vote() — голосование по трём ответам ИИ

| № | Строка кода | Что делает |
|---:|---|---|
| 390 | `def _vote(q, parsed):` | Сводит три ответа ИИ к одному. |
| 391 | `from collections import Counter` | Counter импортируется локально. |
| 392 | `if q["type"] == "single":` | Одиночный выбор. |
| 393 | `c = Counter(tuple(p["indexes"]) for p in parsed)` | Считаем голоса за кортежи индексов. |
| 394 | `return {"indexes": list(c.most_common(1)[0][0])}` | Берём самый частый вариант (при равенстве — первый встреченный). |
| 395 | `if q["type"] == "multi":` | Множественный выбор. |
| 396 | `c = Counter()` | Счётчик по отдельным индексам. |
| 397 | `for p in parsed:` | По всем ответам ИИ. |
| 398 | `c.update(p["indexes"])` | Каждый индекс получает голос. |
| 399 | `if not c:` | Голосов нет. |
| 400 | `return None` | None. |
| 401 | `need = max(2, len(parsed) // 2 + 1)` | Порог: не меньше 2 и не меньше половины+1 (строгое большинство). |
| 402 | `res = [i for i, cnt in c.items() if cnt >= need]` | Индексы, набравшие порог. |
| 403 | `if not res:` | Никто не набрал. |
| 404 | `return {"indexes": list(c.most_common(1)[0][0])}` | Берём просто самый популярный индекс. |
| 405 | `return {"indexes": res}` | Возвращаем набравшие порог. |
| 406 | `if q["type"] in ("match", "gap"):` | Сопоставление и пропуски. |
| 407 | `subs = {}` | Собираем голоса по каждому подвопросу. |
| 408 | `for p in parsed:` | По ответам ИИ. |
| 409 | `for k, v in p.get("subs", {}).items():` | По подстановкам ответа. |
| 410 | `subs.setdefault(k, []).append(v)` | Копим список значений для подвопроса k. |
| 411 | `out = {}` | Итог. |
| 412 | `for k, vals in subs.items():` | По каждому подвопросу. |
| 413 | `out[k] = Counter(vals).most_common(1)[0][0]` | Самое частое значение. |
| 414 | `return {"subs": out}` | Возвращаем подстановки. |
| 415 | `return parsed[0]` | Текстовый вопрос — берём первый ответ без голосования. |

## Строки 418–443 · ai_ask() — три запроса + разбор + голосование

| № | Строка кода | Что делает |
|---:|---|---|
| 418 | `def ai_ask(q):` | Полный цикл «спросить ИИ» для одного вопроса. |
| 419 | `global AI_LAST_ERROR` | global — функция пишет модульную ошибку. |
| 420 | `AI_LAST_ERROR = ""` | Сбрасываем прошлую ошибку. |
| 421 | `if not DEEPSEEK_KEY:` | Ключ не задан. |
| 422 | `AI_LAST_ERROR = "не задан токен ИИ"` | Фиксируем причину для GUI. |
| 423 | `return None` | None. |
| 424 | `user = _build_user_prompt(q)` | Строим промпт. |
| 425 | `texts = []` | Сюда соберём три текстовых ответа. |
| 426 | `for _ in range(AI_VOTES):` | Три итерации (AI_VOTES). |
| 427 | `try:` | Сеть/HTTP могут упасть. |
| 428 | `texts.append(_ai_call(user, 0.4))` | Запрос с temperature=0.4; результат в список. |
| 429 | `except requests.HTTPError:` | Отдельная обработка HTTP-ошибок (401/402/429). |
| 430 | `try:` | Пробуем достать сообщение об ошибке из тела ответа. |
| 431 | `msg = resp.json().get("error", {}).get("message", "")` | БАГ: переменная resp здесь не определена (она локальная в _ai_call) → NameError. |
| 432 | `except Exception:` | NameError глушится этим except. |
| 433 | `msg = ""` | msg становится пустым. |
| 434 | `AI_LAST_ERROR = f"DeepSeek HTTP {resp.status_code}: {msg}"` | БАГ: снова обращение к resp → NameError уже НЕ ловится и вылетает наружу. Из-за этого AI_LAST_ERROR никогда не получает текст «HTTP 402/401». |
| 435 | `return None` | Формально «вернуть None» — до этой строки дело не доходит. |
| 436 | `except Exception as exc:` | Прочие ошибки (таймаут, DNS, JSON). |
| 437 | `AI_LAST_ERROR = f"DeepSeek: {type(exc).__name__}: {exc}"` | Здесь AI_LAST_ERROR заполняется корректно: «DeepSeek: <Тип>: <текст>». |
| 438 | `return None` | Вопрос остаётся без ответа. |
| 439 | `parsed = [ai_parse(q, t) for t in texts]` | Разбираем каждый текстовый ответ в структуру. |
| 440 | `parsed = [p for p in parsed if p is not None]` | Отбрасываем None. |
| 441 | `if not parsed:` | Ничего не разобрали. |
| 442 | `return None` | None. |
| 443 | `return _vote(q, parsed)` | Голосование по разобранным ответам. |

## Строки 446–505 · ai_parse() — текст ИИ → индексы/подстановки

| № | Строка кода | Что делает |
|---:|---|---|
| 446 | `def ai_parse(q, text):` | Текст ИИ → индексы вариантов / подстановки / текст. |
| 447 | `if q["type"] == "single":` | Одиночный выбор. |
| 448 | `m = re.search(r"\b([a-h])\b", text.lower())` | Ищем одиночную букву a–h как отдельное слово. |
| 449 | `if m:` | Нашли букву. |
| 450 | `return {"indexes": [ord(m.group(1)) - 97]}` | ord(буква) - 97 → индекс варианта. |
| 451 | `for i, (_, t) in enumerate(q["opts"]):` | Буквы нет — ищем вариант, текст которого встречается в ответе. |
| 452 | `if norm(t) and norm(t) in norm(text):` | Нормализованный вариант является подстрокой ответа. |
| 453 | `return {"indexes": [i]}` | Возвращаем этот индекс. |
| 454 | `for i, (_, t) in enumerate(q["opts"]):` | Ещё мягче: сравниваем по отдельным словам. |
| 455 | `if norm(t) and any(w in norm(t) for w in re.findall(r"\w+", norm(text))):` | Любое слово ответа содержится в тексте варианта. |
| 456 | `return {"indexes": [i]}` | Возвращаем индекс (высокий риск ошибки). |
| 457 | `return {"indexes": [0]}` | КРАЙНИЙ FALLBACK: просто первый вариант — то есть угадывание. |
| 458 | `if q["type"] == "multi":` | Множественный выбор. |
| 459 | `found = []` | Найденные индексы. |
| 460 | `for ch in re.findall(r"\b([a-h])\b", text.lower()):` | Все буквы a–h в ответе. |
| 461 | `idx = ord(ch) - 97` | Буква → индекс. |
| 462 | `if idx < len(q["opts"]) and idx not in found:` | Индекс существует и ещё не добавлен. |
| 463 | `found.append(idx)` | Добавляем. |
| 464 | `if found:` | Что-то нашли. |
| 465 | `return {"indexes": found}` | Возвращаем список. |
| 466 | `hit = []` | Иначе ищем по текстам вариантов. |
| 467 | `for i, (_, t) in enumerate(q["opts"]):` | По вариантам. |
| 468 | `if norm(t) and norm(t) in norm(text):` | Текст варианта встречается в ответе. |
| 469 | `hit.append(i)` | Копим индекс. |
| 470 | `if hit:` | Нашли. |
| 471 | `return {"indexes": hit}` | Возвращаем. |
| 472 | `return {"indexes": [0]}` | Опять fallback на первый вариант. |
| 473 | `if q["type"] == "match":` | Сопоставление. |
| 474 | `pairs = {}` | Пары «элемент → ответ» из текста ИИ. |
| 475 | `for label, ans in re.findall(r"([^,\n]+?)\s*(?:->\|→\|&#x2192;)\s*([^,\n]+)", text):` | Ищем стрелки ->, →, &#x2192; между частями без запятых. |
| 476 | `pairs[norm(label)] = ans` | Ключ — нормализованный элемент. |
| 477 | `subs = {}` | Итоговые подстановки. |
| 478 | `for si, sub in enumerate(q["subs"]):` | По подвопросам. |
| 479 | `ans = pairs.get(norm(sub["label"]))` | Ответ ИИ для этого элемента. |
| 480 | `if ans:` | Ответ есть. |
| 481 | `for v, t in sub["opts"]:` | Перебор вариантов. |
| 482 | `if norm(t) == norm(ans) or norm(ans) in norm(t) or norm(t) in norm(ans):` | Три критерия: равенство, ответ внутри варианта, вариант внутри ответа. |
| 483 | `subs[si] = int(v)` | Ставим value. |
| 484 | `break` | Выход из перебора. |
| 485 | `else:` | Совпадения не было. |
| 486 | `subs[si] = 1` | Ставим 1 (угадывание). |
| 487 | `else:` | Ответа ИИ для элемента нет. |
| 488 | `subs[si] = 1` | Тоже 1. |
| 489 | `return {"subs": subs}` | Возвращаем подстановки. |
| 490 | `if q["type"] == "gap":` | Пропуски. |
| 491 | `picks = {}` | Итог: номер пропуска → value. |
| 492 | `for gi, ans in re.findall(r"(\d+)\s*[:.)-]\s*([^,;\n]+)", text):` | Ищем «N: слово» / «N) слово» / «N. слово». |
| 493 | `idx = int(gi) - 1` | Номер пропуска в 0-базу. |
| 494 | `if idx < len(q["subs"]):` | Пропуск существует. |
| 495 | `for v, t in q["subs"][idx]["opts"]:` | Варианты этого пропуска. |
| 496 | `if norm(t) == norm(ans) or norm(ans) in norm(t):` | Равенство или ответ внутри варианта. |
| 497 | `picks[idx] = int(v)` | Ставим value. |
| 498 | `break` | Выход. |
| 499 | `else:` | Не нашли. |
| 500 | `picks[idx] = 1` | Ставим 1. |
| 501 | `for gi in range(len(q["subs"])):` | По всем пропускам. |
| 502 | `picks.setdefault(gi, 1)` | Незаполненные — значением 1 (лишь бы что-то отправить). |
| 503 | `return {"subs": picks}` | Возвращаем. |
| 504 | `text = text.splitlines()[0].strip() if text else ""` | Текстовый вопрос: берём первую строку ответа ИИ. |
| 505 | `return {"text": text} if text else None` | Возвращаем {'text': …} или None. |

## Строки 508–510 · finish_attempt() — досрочное завершение попытки

| № | Строка кода | Что делает |
|---:|---|---|
| 508 | `def finish_attempt(att, sesskey):` | Досрочно завершает попытку (кнопка «Завершить попытку»). |
| 509 | `post(f"{BASE}/mod/quiz/processattempt.php?cmid={QUIZ_ID}",` | POST processattempt.php с cmid текущего теста. |
| 510 | `{"attempt": att, "finishattempt": "1", "cmid": str(QUIZ_ID), "sesskey": sesskey})` | finishattempt=1, attempt, cmid, sesskey — Moodle закрывает попытку. |

## Строки 513–536 · walk_attempt() — проход по страницам попытки

| № | Строка кода | Что делает |
|---:|---|---|
| 513 | `def walk_attempt(att, sesskey, cb):` | Идёт по страницам попытки, на каждой вызывает cb(q) за ответом. |
| 514 | `page = 0` | Номер страницы Moodle. |
| 515 | `report = []` | Отчёт: (номер, отвечен?, текст, решение). |
| 516 | `while page < 60:` | Ограничение 60 страниц — защита от бесконечного цикла. |
| 517 | `html = get(f"{BASE}/mod/quiz/attempt.php?attempt={att}&cmid={QUIZ_ID}&page={page}").text` | GET страницы попытки. |
| 518 | `hidden, seq, flag, submits = form_state(html)` | Служебные поля формы. |
| 519 | `qs = parse_page(html)` | Вопросы страницы. |
| 520 | `q = qs[0] if qs else None` | ВАЖНО: берётся только ПЕРВЫЙ вопрос страницы. Если Moodle показывает несколько — остальные останутся без ответа. |
| 521 | `sel = cb(q) if q else None` | cb — колбэк: база знаний, ИИ или None. |
| 522 | `report.append((q["num"] if q else "?", bool(sel), q["text"] if q else "?", sel))` | Запись в отчёт (её потом читает GUI для счёта пропусков). |
| 523 | `data = build_data(hidden, seq, flag, q, sel)` | Собираем POST-тело. |
| 524 | `if any(n == "finishattempt" for n, _ in submits):` | Есть кнопка «завершить попытку» — это последняя страница. |
| 525 | `data.append(("finishattempt", "1"))` | Добавляем finishattempt=1. |
| 526 | `elif any(n == "next" for n, _ in submits):` | Иначе есть кнопка «next». |
| 527 | `btn = [x for x in submits if x[0] == "next"][0]` | Берём первую кнопку с именем next. |
| 528 | `data.append(("next", btn[1]))` | Добавляем next=<подпись> — Moodle понимает, что это переход вперёд. |
| 529 | `resp = post(f"{BASE}/mod/quiz/processattempt.php?cmid={QUIZ_ID}", data)` | Отправляем ответы. |
| 530 | `if "review" in resp.url:` | Если сервер увёл на review — попытка закрыта. |
| 531 | `return report, resp.url` | Возвращаем отчёт и URL обзора. |
| 532 | `if "summary" in resp.url or hidden.get("nextpage") == "-1":` | Страница summary или nextpage=-1 — конец теста. |
| 533 | `finish_attempt(att, sesskey)` | Явно завершаем попытку. |
| 534 | `return report, f"{BASE}/mod/quiz/review.php?attempt={att}&cmid={QUIZ_ID}"` | Возвращаем отчёт и ссылку на обзор. |
| 535 | `page += 1` | Иначе следующая страница. |
| 536 | `return report, ""` | Вышли по лимиту 60 страниц — URL пустой. |

## Строки 539–547 · grade_from_review() — оценка из страницы обзора

| № | Строка кода | Что делает |
|---:|---|---|
| 539 | `def grade_from_review(html):` | Достаёт итоговую оценку со страницы обзора. |
| 540 | `c = clean(html)` | Убираем теги. |
| 541 | `m = re.search(r"Оценка\s*([\d,]+)\s*из\s*([\d,]+)\s*\(\s*(\d+)\s*%", c)` | Ищем «Оценка X из Y (Z%». |
| 542 | `if m:` | Нашли. |
| 543 | `return f"{m.group(1)} из {m.group(2)} ({m.group(3)}%)"` | Формируем строку «X из Y (Z%)» — именно её GUI парсит на проценты. |
| 544 | `m = re.search(r"Балл\w*\s*([\d,]+)\s*/\s*([\d,]+)", c)` | Запасной шаблон «Балл… X / Y». |
| 545 | `if m:` | Нашли. |
| 546 | `return f"{m.group(1)} из {m.group(2)}"` | Строка «X из Y» без процентов (GUI тогда не сможет посчитать pct). |
| 547 | `return "?"` | Не нашли — '?'. |

## Строки 550–564 · print_questions() — текстовый дамп вопросов

| № | Строка кода | Что делает |
|---:|---|---|
| 550 | `def print_questions(questions):` | Текстовый дамп вопросов (консольный режим). |
| 551 | `lines = []` | Строки вывода. |
| 552 | `for q in questions:` | По вопросам. |
| 553 | `lines.append(f"Вопрос {q['num']} [{q['type']}]: {q['text']}")` | Шапка: номер, тип, текст. |
| 554 | `if q["opts"]:` | Есть варианты. |
| 555 | `for letter, text in q["opts"]:` | По вариантам. |
| 556 | `lines.append(f"   {letter} {text}")` | Строка «   a. текст». |
| 557 | `if q["subs"]:` | Есть подвопросы. |
| 558 | `for sub in q["subs"]:` | По подвопросам. |
| 559 | `if sub["label"]:` | С подписью (match). |
| 560 | `lines.append(f"   {sub['label']} -> " + " \| ".join(t for _, t in sub["opts"]))` | «   элемент -> вариант1 | вариант2 | …». |
| 561 | `if q["right"]:` | Известен правильный ответ. |
| 562 | `lines.append(f"   >>> ПРАВИЛЬНО: {q['right']}")` | Строка «   >>> ПРАВИЛЬНО: …». |
| 563 | `lines.append("")` | Пустая строка-разделитель. |
| 564 | `return "\n".join(lines).rstrip()` | Склеиваем и убираем хвостовые переводы строк. |

## Строки 567–594 · start_attempt() — создание попытки (+ preflight-форма)

| № | Строка кода | Что делает |
|---:|---|---|
| 567 | `def start_attempt(cmid, sesskey):` | Создаёт новую попытку. |
| 568 | `r = post(f"{BASE}/mod/quiz/startattempt.php", {"cmid": cmid, "sesskey": sesskey})` | POST startattempt.php с cmid и sesskey. |
| 569 | `m = re.search(r"attempt=(\d+)", r.url)` | Обычно сервер сразу редиректит на attempt.php?attempt=NNN. |
| 570 | `if m:` | Нашли номер попытки. |
| 571 | `return r, m.group(1)` | Возвращаем (Response, номер). |
| 572 | `if "_qf__mod_quiz_form_preflight_check_form" in r.text:` | Иначе Moodle показал форму подтверждения (preflight) — например, «попытка будет ограничена по времени». |
| 573 | `i = r.text.find("mod_quiz_preflight_form")` | Ищем якорь формы. |
| 574 | `if i == -1:` | Не нашли по короткому имени. |
| 575 | `i = r.text.find("_qf__mod_quiz_form_preflight_check_form")` | Ищем по служебному имени формы. |
| 576 | `if i != -1:` | Нашли якорь. |
| 577 | `j = r.text.rfind("<form", 0, i)` | Ищем начало формы ДО якоря. |
| 578 | `k = r.text.find("</form>", i)` | И конец формы ПОСЛЕ якоря. |
| 579 | `if j != -1 and k != -1:` | Обе границы найдены. |
| 580 | `tag = r.text[j:k]` | Вырезаем HTML формы (без закрывающего тега). |
| 581 | `action = re.search(r'action="([^"]*)"', tag)` | Адрес отправки. |
| 582 | `data = {}` | Поля формы. |
| 583 | `for mm in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', tag):` | Все input с name/value. |
| 584 | `data[mm.group(1)] = mm.group(2)` | Копируем. |
| 585 | `if "submitbutton" not in data:` | Кнопки подтверждения нет в списке. |
| 586 | `data["submitbutton"] = "Начать попытку"` | Добавляем submitbutton='Начать попытку' (русская локаль Moodle). |
| 587 | `act = action.group(1) if action else f"{BASE}/mod/quiz/startattempt.php"` | Адрес из формы или дефолтный startattempt.php. |
| 588 | `if not act.startswith("http"):` | Относительный адрес. |
| 589 | `act = BASE + act` | Достраиваем домен. |
| 590 | `r = post(act, data)` | Подтверждаем начало попытки. |
| 591 | `m = re.search(r"attempt=(\d+)", r.url)` | Снова ищем номер попытки в URL. |
| 592 | `if m:` | Получилось. |
| 593 | `return r, m.group(1)` | Возвращаем номер. |
| 594 | `return r, None` | Не получилось — (Response, None). |

## Строки 597–657 · run_test() — публичная функция для GUI: один аккаунт = один тест

| № | Строка кода | Что делает |
|---:|---|---|
| 597 | `def run_test(quiz_id, token="", use_ai=True, course_key="", log=print, use_kb=True):` | ПУБЛИЧНАЯ ФУНКЦИЯ для GUI: полностью прогоняет тест одним аккаунтом. |
| 598 | `global DEEPSEEK_KEY, AI_LAST_ERROR, QUIZ_ID` | global — функция меняет ключ ИИ, ошибку и id теста на уровне модуля. |
| 599 | `DEEPSEEK_KEY = token` | Ключ из GUI попадает в модульную переменную. |
| 600 | `AI_LAST_ERROR = ""` | Сброс ошибки. |
| 601 | `results = {"ok": False, "attempt": None, "grade": None, "attempts": None,` | Заготовка результата: ok/attempt/grade/attempts. |
| 602 | `"best": None, "total": None, "report": []}` | best/total/report. |
| 603 | `if not login(log):` | Логинимся под USER/PASS, которые выставил GUI. |
| 604 | `return results` | Не вошли — возвращаем ok=False. |
| 605 | `h = get(f"{BASE}/mod/quiz/view.php?id={quiz_id}").text` | Открываем страницу теста. |
| 606 | `cm = re.search(r"course/view\.php\?id=(\d+)", h)` | Из неё узнаём id курса. |
| 607 | `if cm:` | Курс найден. |
| 608 | `if not ensure_enrolled(cm.group(1), course_key, log):` | Пробуем записаться (с ключом из GUI). |
| 609 | `return results` | Не записались — прекращаем. |
| 610 | `sk = re.search(r'name="sesskey" value="([^"]+)"', h)` | CSRF-ключ sesskey. |
| 611 | `cmid = re.search(r'name="cmid" value="(\d+)"', h)` | cmid — id модуля теста. |
| 612 | `if not sk:` | sesskey не найден (страница не та). |
| 613 | `h = get(f"{BASE}/mod/quiz/view.php?id={quiz_id}").text` | Повторно открываем страницу теста. |
| 614 | `sk = re.search(r'name="sesskey" value="([^"]+)"', h)` | Снова ищем sesskey. |
| 615 | `cmid = re.search(r'name="cmid" value="(\d+)"', h)` | Снова ищем cmid. |
| 616 | `if not sk or not cmid:` | Чего-то не хватает. |
| 617 | `log("Не удалось получить страницу теста (проверьте ссылку)")` | Лог «проверьте ссылку». |
| 618 | `return results` | Возврат ok=False. |
| 619 | `stats = parse_quiz_stats(h)` | Статистика прошлых попыток. |
| 620 | `results["attempts"] = stats["attempts"]` | Кладём число попыток в результат. |
| 621 | `results["best"] = stats["best"]` | Лучший балл. |
| 622 | `results["total"] = stats["total"]` | Максимум. |
| 623 | `if stats["attempts"]:` | Попытки уже были. |
| 624 | `log(f"Попыток на тесте: {stats['attempts']}, высшая оценка: {stats['best']} из {stats['total']}")` | Логуем их (GUI покажет это только в списке logs). |
| 625 | `kb = load_kb() if use_kb else {}` | База знаний: в GUI use_kb=False, поэтому здесь всегда {}. |
| 626 | `QUIZ_ID = quiz_id` | QUIZ_ID = переданный id (его используют finish_attempt/walk_attempt). |
| 627 | `r, attempt = start_attempt(cmid.group(1), sk.group(1))` | Создаём попытку. |
| 628 | `if not attempt:` | Не создали. |
| 629 | `log("Не удалось начать попытку (проверьте доступ к тесту)")` | Лог «проверьте доступ к тесту». |
| 630 | `return results` | Возврат ok=False. |
| 631 | `log(f"Попытка {attempt} создана")` | Лог «Попытка N создана». |
| 633 | `def cb(q):` | Колбэк выбора ответа для каждого вопроса. |
| 634 | `if use_kb:` | Сначала база знаний (если разрешена). |
| 635 | `sel = from_kb(q, kb)` | Пробуем найти готовый ответ. |
| 636 | `if sel:` | Нашли. |
| 637 | `return sel` | Отдаём его — ИИ не тратится. |
| 638 | `if use_ai and DEEPSEEK_KEY:` | Иначе ИИ, если разрешён и есть ключ. |
| 639 | `return ai_ask(q)` | Три запроса к DeepSeek и голосование. |
| 640 | `return None` | Иначе вопрос пропускается (None). |
| 642 | `report, url = walk_attempt(attempt, sk.group(1), cb)` | Проходим все страницы попытки. |
| 643 | `if AI_LAST_ERROR:` | Если ИИ сообщал об ошибке. |
| 644 | `log("ИИ не смог ответить: " + AI_LAST_ERROR)` | Пишем её в лог (в GUI этот лог виден только как причина в таблице). |
| 645 | `rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={quiz_id}").text` | Открываем страницу обзора попытки. |
| 646 | `grade = grade_from_review(rev)` | Достаём оценку строкой. |
| 647 | `if use_kb:` | Если база знаний разрешена. |
| 648 | `learn(parse_page(rev), kb)` | Учимся на правильных ответах обзора. |
| 649 | `save_kb(kb)` | Сохраняем базу на диск. |
| 650 | `results["ok"] = True` | ok=True — попытка доведена до конца (даже если ответы не засчитаны). |
| 651 | `results["attempt"] = attempt` | Номер попытки. |
| 652 | `results["grade"] = grade` | Строка оценки. |
| 653 | `results["report"] = report` | Отчёт по вопросам. |
| 654 | `log("Оценка за попытку: " + grade)` | Лог оценки. |
| 655 | `if use_kb:` | Если база использовалась. |
| 656 | `log(f"База знаний: {len(kb)} вопросов -> {KB_FILE.name}")` | Лог размера базы. |
| 657 | `return results` | Возвращаем результат в GUI. |

## Строки 660–786 · main() — консольные режимы --teach / --ai / --auto / --answers

| № | Строка кода | Что делает |
|---:|---|---|
| 660 | `def main():` | Консольная точка входа (в exe НЕ вызывается — GUI запускает run_test). |
| 661 | `global MODE_AI, MODE_AUTO, MODE_ANSWERS, MODE_TEACH, TEACH_N, QUIZ_ID` | global — режимы и id теста меняются на уровне модуля. |
| 662 | `MODE_AI = has_flag("--ai")` | --ai: отвечать силами ИИ. |
| 663 | `MODE_AUTO = has_flag("--auto")` | --auto: отвечать только из базы. |
| 664 | `MODE_ANSWERS = has_flag("--answers")` | --answers: собрать правильные ответы. |
| 665 | `MODE_TEACH = has_flag("--teach")` | --teach: серия пустых попыток для обучения базы. |
| 666 | `if MODE_TEACH:` | Режим обучения. |
| 667 | `i = ARGS.index("--teach")` | Позиция флага в argv. |
| 668 | `if i + 1 < len(ARGS) and ARGS[i + 1].isdigit():` | Если следующий аргумент — число. |
| 669 | `TEACH_N = int(ARGS[i + 1])` | Это количество попыток TEACH_N. |
| 670 | `qz = arg_value("--quiz")` | --quiz=NNN. |
| 671 | `if qz:` | Задан. |
| 672 | `QUIZ_ID = int(qz)` | Переопределяем QUIZ_ID. |
| 673 | `if not login():` | Логин под USER/PASS (в скрипте они пустые — их надо вписать в код). |
| 674 | `sys.exit(1)` | Не вошли — exit(1). |
| 676 | `h = get(f"{BASE}/mod/quiz/view.php?id={QUIZ_ID}").text` | Страница теста. |
| 677 | `cm = re.search(r"course/view\.php\?id=(\d+)", h)` | id курса. |
| 678 | `if cm:` | Курс найден. |
| 679 | `if not ensure_enrolled(cm.group(1), arg_value("--key") or ""):` | Запись на курс с ключом из --key=. |
| 680 | `sys.exit(1)` | Не записались — exit(1). |
| 681 | `sk = re.search(r'name="sesskey" value="([^"]+)"', h)` | sesskey. |
| 682 | `cm = re.search(r'name="cmid" value="(\d+)"', h)` | cmid (переменная cm переиспользуется). |
| 683 | `if not sk or not cm:` | Чего-то нет. |
| 684 | `print("Не удалось получить страницу теста (id=" + str(QUIZ_ID) + ")")` | Сообщение с id теста. |
| 685 | `sys.exit(1)` | exit(1). |
| 686 | `sesskey = sk.group(1)` | sesskey строкой. |
| 687 | `cmid = cm.group(1)` | cmid строкой. |
| 689 | `kb = load_kb()` | Загружаем базу знаний. |
| 691 | `if MODE_AI and not DEEPSEEK_KEY:` | Режим ИИ без ключа. |
| 692 | `print("Не задан ключ DeepSeek. Вставьте ключ в quiz.py в поле DEEPSEEK_KEY")` | Подсказка вписать ключ в quiz.py. |
| 693 | `print("или укажите переменную окружения DEEPSEEK_API_KEY.")` | Подсказка про переменную окружения DEEPSEEK_API_KEY — ОБМАН: код её нигде не читает. |
| 694 | `print("Получить ключ: https://platform.deepseek.com (API keys).")` | Где взять ключ. |
| 695 | `sys.exit(1)` | exit(1). |
| 697 | `if MODE_TEACH:` | Режим обучения. |
| 698 | `before = len(kb)` | Размер базы до обучения. |
| 699 | `for n in range(1, TEACH_N + 1):` | N попыток подряд. |
| 700 | `r, att = start_attempt(cmid, sesskey)` | Создаём попытку. |
| 701 | `if not att:` | Не создали. |
| 702 | `print(f"Не удалось начать попытку {n}")` | Сообщение. |
| 703 | `continue` | Следующая итерация. |
| 704 | `att = mm.group(1)` | БАГ: att = mm.group(1) — переменная mm нигде не определена → NameError. Режим --teach падает на первой же попытке (строка избыточна: att уже получен на 700). |
| 705 | `finish_attempt(att, sesskey)` | Сразу завершаем пустую попытку. |
| 706 | `rev = get(f"{BASE}/mod/quiz/review.php?attempt={att}&cmid={QUIZ_ID}").text` | Открываем обзор — там видны правильные ответы. |
| 707 | `learned = learn(parse_page(rev), kb)` | Учим базу. |
| 708 | `new = [q for q in learned.values() if q["seen"] == 1]` | Новые вопросы — те, у кого seen==1. |
| 709 | `print(f"Обучение {n}: попытка {att}, новых вопросов в базе: {len(new)}")` | Отчёт по итерации обучения. |
| 710 | `for q in new:` | По новым вопросам. |
| 711 | `print(f"   {q['text'][:70]} -> {q['answers']}")` | Печатаем первые 70 символов вопроса и ответы. |
| 712 | `save_kb(kb)` | Сохраняем базу. |
| 713 | `print("======================================================================")` | Разделитель из 70 знаков '='. |
| 714 | `print(f"База знаний: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")` | Итог: сколько вопросов стало. |
| 715 | `sys.exit(0)` | exit(0). |
| 717 | `r, attempt = start_attempt(cmid, sesskey)` | Обычный путь: создаём попытку. |
| 718 | `if not attempt:` | Не создали. |
| 719 | `print("Не удалось начать попытку")` | Сообщение. |
| 720 | `sys.exit(1)` | exit(1). |
| 721 | `print(f"Попытка {attempt} создана (тест id={QUIZ_ID})")` | Номер попытки и id теста. |
| 723 | `if MODE_AI:` | Режим --ai. |
| 724 | `def cb(q):` | Колбэк возвращает пару (решение, источник). |
| 725 | `got = from_kb(q, kb)` | Сначала база. |
| 726 | `if got:` | Нашли. |
| 727 | `return got, "база"` | Источник 'база'. |
| 728 | `got = ai_ask(q)` | Иначе ИИ. |
| 729 | `if got:` | Ответил. |
| 730 | `return got, "ИИ"` | Источник 'ИИ'. |
| 731 | `return None, "нет"` | Ничего — (None, 'нет'). |
| 733 | `report, url = walk_attempt(attempt, sesskey, lambda q: cb(q)[0] if q else None)` | walk_attempt ждёт только решение, поэтому lambda берёт элемент [0]. |
| 734 | `srcs = []` | srcs=[] создаётся и НИКОГДА не используется — задумка «показать источник ответа» не доделана. |
| 735 | `print("======================================================================")` | Разделитель. |
| 736 | `for num, ok, text, sel in report:` | По записям отчёта. |
| 737 | `print(f"Вопрос {num}: [{'ОТВЕЧЕН' if ok else 'ПРОПУЩЕН'}] {text[:65]}")` | Печать: «Вопрос N: [ОТВЕЧЕН/ПРОПУЩЕН] первые 65 символов». |
| 738 | `rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text` | Страница обзора. |
| 739 | `print("======================================================================")` | Разделитель. |
| 740 | `print("Оценка:", grade_from_review(rev))` | Итоговая оценка. |
| 741 | `before = len(kb)` | Размер базы до. |
| 742 | `learn(parse_page(rev), kb)` | Учимся на обзоре. |
| 743 | `save_kb(kb)` | Сохраняем. |
| 744 | `print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")` | Отчёт о пополнении базы. |
| 745 | `sys.exit(0)` | exit(0). |
| 747 | `if MODE_AUTO:` | Режим --auto (только база, без ИИ). |
| 748 | `def cb(q):` | Колбэк. |
| 749 | `return from_kb(q, kb)` | Ответ строго из базы (или None). |
| 750 | `report, url = walk_attempt(attempt, sesskey, cb)` | Проходим попытку. |
| 751 | `print("======================================================================")` | Разделитель. |
| 752 | `for num, ok, text, sel in report:` | По отчёту. |
| 753 | `print(f"Вопрос {num}: [{'ОТВЕЧЕН' if ok else 'НЕТ В БАЗЕ'}] {text[:70]}")` | «ОТВЕЧЕН» или «НЕТ В БАЗЕ», первые 70 символов. |
| 754 | `rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text` | Обзор. |
| 755 | `print("======================================================================")` | Разделитель. |
| 756 | `print("Оценка:", grade_from_review(rev))` | Оценка. |
| 757 | `before = len(kb)` | Размер базы до. |
| 758 | `learn(parse_page(rev), kb)` | Обучение. |
| 759 | `save_kb(kb)` | Сохранение. |
| 760 | `print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")` | Отчёт о базе. |
| 761 | `sys.exit(0)` | exit(0). |
| 763 | `html0 = get(f"{BASE}/mod/quiz/attempt.php?attempt={attempt}&cmid={QUIZ_ID}&page=0").text` | Режим по умолчанию: просто собрать вопросы (попытка остаётся открытой). |
| 764 | `questions = parse_page(html0)` | Парсим первую страницу. |
| 765 | `if MODE_ANSWERS:` | Флаг --answers. |
| 766 | `finish_attempt(attempt, sesskey)` | Завершаем попытку, чтобы Moodle показал правильные ответы. |
| 767 | `rev = get(f"{BASE}/mod/quiz/review.php?attempt={attempt}&cmid={QUIZ_ID}").text` | Открываем обзор. |
| 768 | `questions = parse_page(rev)` | Парсим уже обзор (с полем right). |
| 769 | `before = len(kb)` | Размер базы до. |
| 770 | `learn(questions, kb)` | Учим базу. |
| 771 | `save_kb(kb)` | Сохраняем. |
| 772 | `print(f"База знаний пополнена: {len(kb)} вопросов (было {before}) -> {KB_FILE.name}")` | Отчёт. |
| 773 | `else:` | Иначе попытку не трогаем. |
| 774 | `print("Вопросы собраны (попытка осталась открытой). Для ответов из обзора используйте --answers")` | Пояснение про --answers. |
| 776 | `out = print_questions(questions)` | Готовим текстовый дамп. |
| 777 | `print("======================================================================")` | Разделитель. |
| 778 | `print(out)` | Печатаем вопросы в консоль. |
| 779 | `txt = HERE / f"questions_{attempt}.txt"` | Имя файла questions_<номер попытки>.txt в папке модуля. |
| 780 | `txt.write_text(out + "\n", encoding="utf-8")` | Пишем дамп в UTF-8. |
| 781 | `print("======================================================================")` | Разделитель. |
| 782 | `print(f"Сохранено в {txt.name}")` | Сообщение, куда сохранено. |
| 785 | `if __name__ == "__main__":` | Запуск как скрипта. |
| 786 | `main()` | Вызов main(). В собранном exe эта ветка не выполняется — точкой входа является quiz_app.py. |
