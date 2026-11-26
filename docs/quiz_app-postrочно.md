# quiz_app.py — построчный разбор (476 строк)

Файл интерфейса (GUI) внутри QuizBot.exe. Код ниже — восстановленный исходник, байткод которого совпадает с оригиналом; текст строк приведён дословно, комментарии — разбор.


## Строки 1–27 · Импорты и цветовая палитра

| № | Строка кода | Что делает |
|---:|---|---|
| 1 | `import ctypes` | WinAPI через ctypes: DPI, раскладка клавиатуры, иконка. |
| 2 | `import json` | Чтение/запись settings.json. |
| 3 | `import platform` | platform.machine() — разрядность ОС для строки статуса. |
| 4 | `import queue` | Очередь для передачи событий из рабочего потока в GUI-поток. |
| 5 | `import re` | Регулярки: разбор ссылки, процентов оценки, строк с паролями. |
| 6 | `import struct` | struct.calcsize('P') — разрядность самого процесса. |
| 7 | `import sys` | sys.platform / sys.frozen / sys.executable / sys._MEIPASS. |
| 8 | `import threading` | threading.Thread — прохождение тестов вне GUI-потока. |
| 9 | `import tkinter as tk` | Весь интерфейс на tkinter (алиас tk). |
| 10 | `from pathlib import Path` | Path — работа с путями к settings.json и иконке. |
| 11 | `from tkinter import filedialog, messagebox, ttk` | Диалог выбора файла, messagebox и темы ttk. |
| 13 | `import quiz as engine` | Ключевая строка: движок quiz.py подключается как engine. Весь «интеллект» — там. |
| 15 | `APP_TITLE = "Moodle"` | Заголовок окна — просто «Moodle» (маскировка под обычный клиент). |
| 16 | `BG = "#0b1220"` | BG — фон окна, тёмно-синий #0b1220. |
| 17 | `CARD = "#141d2e"` | CARD — фон карточек/кнопок второго уровня. |
| 18 | `INPUT = "#1e2a3d"` | INPUT — фон полей ввода и таблицы. |
| 19 | `BORDER = "#2e3d57"` | BORDER — цвет рамок. |
| 20 | `TEXT = "#e8eef7"` | TEXT — основной цвет текста. |
| 21 | `MUTED = "#8ba1bd"` | MUTED — приглушённый текст (подписи, статус). |
| 22 | `ACCENT = "#4f7cff"` | ACCENT — синий акцент главной кнопки. |
| 23 | `ACCENT_HOVER = "#6f97ff"` | ACCENT_HOVER — акцент при наведении. |
| 24 | `ACCENT_DARK = "#3a63cc"` | ACCENT_DARK — акцент при нажатии. |
| 25 | `SUCCESS = "#3ddc97"` | SUCCESS — зелёный для успешных строк таблицы. |
| 26 | `WARN = "#ffb454"` | WARN — оранжевый: «в работе» / есть ошибки. |
| 27 | `ERROR = "#ff6b6b"` | ERROR — красный: фатальные ошибки. |

## Строки 30–42 · setup_dpi() — DPI-awareness в Windows + вызов

| № | Строка кода | Что делает |
|---:|---|---|
| 30 | `def setup_dpi():` | Функция делает процесс DPI-aware, иначе на HiDPI текст мылится. |
| 31 | `if sys.platform != "win32":` | На не-Windows делать нечего. |
| 32 | `return` | Ранний выход (return None). |
| 33 | `try:` | Пробуем современный API Windows 8.1+. |
| 34 | `ctypes.windll.shcore.SetProcessDpiAwareness(1)` | shcore.SetProcessDpiAwareness(1) = PROCESS_SYSTEM_DPI_AWARE. |
| 35 | `except Exception:` | Если shcore нет (старая Windows) — любое исключение глотаем. |
| 36 | `try:` | Вложенная попытка на старый API. |
| 37 | `ctypes.windll.user32.SetProcessDPIAware()` | user32.SetProcessDPIAware() — Vista/7 вариант. |
| 38 | `except Exception:` | Тоже может не быть. |
| 39 | `pass` | Молча продолжаем: DPI — косметика, не критично. |
| 42 | `setup_dpi()` | Вызывается сразу при импорте модуля, до создания окна. |

## Строки 45–48 · app_dir() — где лежит программа

| № | Строка кода | Что делает |
|---:|---|---|
| 45 | `def app_dir():` | Каталог, куда писать settings.json. |
| 46 | `if getattr(sys, "frozen", False):` | sys.frozen=True ставит PyInstaller: значит мы внутри .exe. |
| 47 | `return Path(sys.executable).resolve().parent` | В exe — папка рядом с самим QuizBot.exe (не временная распаковка!). |
| 48 | `return Path(__file__).resolve().parent` | При запуске из исходников — папка скрипта. |

## Строки 51–66 · find_icon() — поиск иконки окна

| № | Строка кода | Что делает |
|---:|---|---|
| 51 | `def find_icon():` | Ищет main.ico для иконки окна. |
| 52 | `candidates = []` | Список кандидатов, проверяются по порядку. |
| 53 | `if getattr(sys, "frozen", False):` | Только для собранного exe. |
| 54 | `candidates.append(Path(sys.executable).resolve().parent / "main.ico")` | Кандидат №1: main.ico рядом с exe (пользователь может подменить). |
| 55 | `try:` | Кандидат №2: внутри распаковки PyInstaller. |
| 56 | `candidates.append(Path(sys._MEIPASS) / "main.ico")` | sys._MEIPASS — временный каталог _MEIxxxxxx, куда распакован ресурс. |
| 57 | `except Exception:` | Атрибута может не быть. |
| 58 | `pass` | Игнорируем. |
| 59 | `candidates.append(Path(__file__).resolve().parent / "main.ico")` | Кандидат №3: рядом с .py (для запуска из исходников). |
| 60 | `for c in candidates:` | Перебор кандидатов. |
| 61 | `try:` | exists() может бросить (права, битый путь). |
| 62 | `if c.exists():` | Первый существующий файл выигрывает. |
| 63 | `return str(c)` | Возвращаем строку — iconbitmap хочет str. |
| 64 | `except Exception:` | Любая ошибка — просто пробуем следующий. |
| 65 | `pass` | Продолжаем цикл. |
| 66 | `return None` | Ничего не нашли — иконки не будет. |

## Строки 69–76 · system_bits() и путь к настройкам

| № | Строка кода | Что делает |
|---:|---|---|
| 69 | `def system_bits():` | Разрядность процесса (32/64) для строки статуса. |
| 70 | `try:` | calcsize может не поддержать формат — страхуемся. |
| 71 | `return struct.calcsize("P") * 8` | sizeof(void*) * 8 → 64 в этой сборке. |
| 72 | `except Exception:` | На ошибка. |
| 73 | `return 0` | 0 как «неизвестно». |
| 76 | `SETTINGS_FILE = app_dir() / "settings.json"` | SETTINGS_FILE = <папка exe>/settings.json. Единственное постоянное хранилище GUI. |

## Строки 79–92 · load_settings() / save_token() — хранение токена ИИ

| № | Строка кода | Что делает |
|---:|---|---|
| 79 | `def load_settings():` | Читает настройки. |
| 80 | `try:` | Файла может не быть / быть битым. |
| 81 | `return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))` | json.loads содержимого в UTF-8. |
| 82 | `except Exception:` | Любое исключение. |
| 83 | `return {}` | Возвращаем пустой словарь — приложение стартует «с нуля». |
| 86 | `def save_token(token):` | Сохраняет токен DeepSeek на диск. |
| 87 | `try:` | Ничего не должно упасть при закрытии окна. |
| 88 | `data = load_settings()` | Читаем текущие настройки, чтобы не потерять другие ключи. |
| 89 | `data["token"] = token` | Пишем токен ОТКРЫТЫМ ТЕКСТОМ в поле token. |
| 90 | `SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")` | json с ensure_ascii=False, indent=1 → человекочитаемый settings.json. |
| 91 | `except Exception:` | Диск может быть недоступен (Program Files, антивирус). |
| 92 | `pass` | Молча игнорируем. |

## Строки 95–109 · set_english_layout() — принудительная английская раскладка

| № | Строка кода | Что делает |
|---:|---|---|
| 95 | `_layout_hkl = None` | Кэш дескриптора раскладки (HKL), чтобы не грузить её каждый раз. |
| 98 | `def set_english_layout():` | Переключает раскладку на английскую (США). |
| 99 | `global _layout_hkl` | global — функция меняет модульную переменную. |
| 100 | `if sys.platform != "win32":` | Только Windows. |
| 101 | `return` | Иначе выход. |
| 102 | `try:` | Любая ошибка WinAPI не должна ломать ввод. |
| 103 | `user32 = ctypes.windll.user32` | Берём user32.dll. |
| 104 | `if _layout_hkl is None:` | Если ещё не загружали раскладку. |
| 105 | `_layout_hkl = user32.LoadKeyboardLayoutW("00000409", 0)` | LoadKeyboardLayoutW('00000409', 0) — en-US, KLF_NOTELLSHELL не задан. |
| 106 | `if _layout_hkl:` | Если дескриптор получен. |
| 107 | `user32.ActivateKeyboardLayout(_layout_hkl, 0)` | ActivateKeyboardLayout — меняет раскладку АКТИВНОГО окна пользователя. |
| 108 | `except Exception:` | Ошибка. |
| 109 | `pass` | Игнорируем. |

## Строки 112–131 · parse_credentials() — разбор файла с логинами/паролями

| № | Строка кода | Что делает |
|---:|---|---|
| 112 | `def parse_credentials(lines):` | Превращает строки файла в список пар (логин, пароль). |
| 113 | `accounts = []` | Аккумулятор результата. |
| 114 | `for raw in lines:` | Построчно. |
| 115 | `line = raw.strip()` | Убираем пробелы по краям. |
| 116 | `if not line or line.startswith("#"):` | Пустые строки и комментарии '#' пропускаем. |
| 117 | `continue` | continue. |
| 118 | `parts = re.split(r"[\t;,]+", line)` | Основной разделитель: табуляция, ';' или ',' (CSV-подобный формат). |
| 119 | `if len(parts) < 2:` | Если не разделилось на две части. |
| 120 | `parts = re.split(r"\s+", line)` | Пробуем просто пробелы (логин пароль). |
| 121 | `if len(parts) < 2:` | Всё ещё меньше двух полей. |
| 122 | `continue` | Строка негодная — пропускаем. |
| 123 | `login = parts[0].strip().strip('"').strip("'")` | Логин: обрезаем пробелы и кавычки обоих видов. |
| 124 | `password = parts[1].strip().strip('"').strip("'")` | Пароль: то же самое. |
| 125 | `low = line.lower()` | Нижний регистр для проверки заголовка. |
| 126 | `if re.match(r"^(логин\|login\|user\|username)\b", low) and re.search(r"(пароль\|password\|pass)", low):` | Эвристика: строка начинается с «логин/login/user/username» И содержит «пароль/password/pass» — значит это шапка таблицы. |
| 127 | `continue` | Шапку выбрасываем. |
| 128 | `if not login or not password:` | Пустой логин или пароль не годится. |
| 129 | `continue` | Пропуск. |
| 130 | `accounts.append((login, password))` | Годная пара добавляется кортежем. |
| 131 | `return accounts` | Возвращаем список пар. |

## Строки 134–191 · QuizApp.__init__() — окно, состояние, темы ttk

| № | Строка кода | Что делает |
|---:|---|---|
| 134 | `class QuizApp:` | Единственный класс приложения — окно и вся логика UI. |
| 135 | `def __init__(self, root):` | Конструктор принимает корневой Tk. |
| 136 | `self.root = root` | Сохраняем ссылку на окно. |
| 137 | `self.root.title(APP_TITLE)` | Заголовок «Moodle». |
| 138 | `self.root.configure(bg=BG)` | Тёмный фон окна. |
| 139 | `self.root.geometry("760x760")` | Стартовый размер 760×760. |
| 140 | `self.root.minsize(640, 640)` | Минимум 640×640, чтобы таблица не схлопывалась. |
| 142 | `self.q = queue.Queue()` | Очередь событий: поток кладёт, GUI забирает. |
| 143 | `self.running = False` | Флаг «идёт прохождение» — защита от двойного запуска. |
| 144 | `self.accounts = []` | Список пар (логин, пароль) из файла. |
| 145 | `self.iids = []` | Параллельный список id строк таблицы (iid) — связь аккаунт↔строка. |
| 147 | `self.var_link = tk.StringVar()` | Поле «Ссылка на тест». |
| 148 | `self.var_token = tk.StringVar()` | Поле «Токен ИИ». |
| 149 | `self.var_course = tk.StringVar()` | Поле «Пароль на курс» (ключ записи Moodle). |
| 151 | `saved = load_settings()` | Читаем settings.json. |
| 152 | `self.var_token.set(saved.get("token", ""))` | Подставляем сохранённый токен в поле (пароль-masked). |
| 154 | `icon_path = find_icon()` | Ищем иконку. |
| 155 | `if icon_path:` | Если нашли. |
| 156 | `try:` | Установка иконки может упасть на битом .ico. |
| 157 | `self.root.iconbitmap(default=icon_path)` | default= — иконка для окна и всех его дочерних. |
| 158 | `except Exception:` | Ошибка. |
| 159 | `pass` | Игнорируем. |
| 161 | `style = ttk.Style(root)` | Объект тем ttk, привязанный к окну. |
| 162 | `try:` | Тема может отсутствовать. |
| 163 | `style.theme_use("clam")` | 'clam' — единственная тема, которую можно раскрасить вручную. |
| 164 | `except Exception:` | Ошибка. |
| 165 | `pass` | Остаётся тема по умолчанию. |
| 166 | `style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",` | Стиль главной кнопки: синий фон, белый текст. |
| 167 | `font=("Segoe UI", 12, "bold"), padding=(18, 12), borderwidth=0,` | Шрифт Segoe UI 12 bold, внутренние отступы 18×12, без рамки. |
| 168 | `focusthickness=0)` | focusthickness=0 — убираем пунктир фокуса. |
| 169 | `style.map("Accent.TButton",` | Состояния кнопки: наведение/нажатие/выключена. |
| 170 | `background=[("active", ACCENT_HOVER), ("pressed", ACCENT_DARK),` | active → ACCENT_HOVER, pressed → ACCENT_DARK. |
| 171 | `("disabled", "#3a4a66")],` | disabled → серо-синий #3a4a66. |
| 172 | `foreground=[("disabled", "#9fb2cc")])` | Текст выключенной кнопки — #9fb2cc. |
| 173 | `style.configure("Secondary.TButton", background=CARD, foreground=TEXT,` | Вторичная кнопка («Загрузить файл»): фон CARD, текст TEXT. |
| 174 | `font=("Segoe UI", 10, "bold"), padding=(14, 10), borderwidth=1,` | Segoe UI 10 bold, отступы 14×10, рамка 1 px. |
| 175 | `bordercolor=BORDER)` | Цвет рамки BORDER. |
| 176 | `style.map("Secondary.TButton",` | Состояния вторичной кнопки. |
| 177 | `background=[("active", "#1c2a41")],` | Наведение — чуть светлее. |
| 178 | `foreground=[("disabled", "#9fb2cc")])` | Выключена — приглушённый текст. |
| 179 | `style.configure("Treeview", background=INPUT, fieldbackground=INPUT, foreground=TEXT,` | Таблица результатов: фон INPUT, высота строки 28. |
| 180 | `rowheight=28, borderwidth=0, font=("Segoe UI", 10))` | rowheight=28, borderwidth=0, шрифт Segoe UI 10. |
| 181 | `style.configure("Treeview.Heading", background=CARD, foreground=MUTED,` | Заголовки столбцов: фон CARD, текст MUTED. |
| 182 | `font=("Segoe UI", 10, "bold"), borderwidth=0, relief="flat")` | Segoe UI 10 bold, без рамки, relief=flat. |
| 183 | `style.map("Treeview.Heading", background=[("active", "#1c2a41")])` | Подсветка заголовка при наведении. |
| 184 | `style.map("Treeview", background=[("selected", "#1c2a41")],` | Цвета выделенной строки. |
| 185 | `foreground=[("selected", TEXT)])` | Текст выделенной строки — TEXT. |
| 186 | `style.configure("Vertical.TScrollbar", background="#2e3d57", troughcolor=BG,` | Скроллбар в тон фона. |
| 187 | `bordercolor=BG, arrowcolor="#cbd5e1")` | troughcolor/arrowcolor — жёлоб и стрелки. |
| 189 | `self._build_ui()` | Строим интерфейс. |
| 190 | `self._setup_paste()` | Навешиваем вставку/хоткеи на все поля. |
| 191 | `self.root.after(200, set_english_layout)` | Через 200 мс (когда окно появится) включаем английскую раскладку. |

## Строки 193–207 · _label() и _entry() — фабрики виджетов

| № | Строка кода | Что делает |
|---:|---|---|
| 193 | `def _label(self, parent, text, size=10, color=MUTED, bold=False, pady=(0, 4)):` | Фабрика подписей; значения по умолчанию: size=10, color=MUTED, bold=False, pady=(0,4). |
| 194 | `w = tk.Label(parent, text=text, bg=parent["bg"], fg=color,` | Label наследует фон родителя через parent['bg']. |
| 195 | `font=("Segoe UI", size, "bold" if bold else "normal"), anchor="w")` | Шрифт Segoe UI нужного размера, 'bold' если bold=True, выравнивание по левому краю. |
| 196 | `w.pack(fill=tk.X, pady=pady)` | Растягиваем по горизонтали. |
| 197 | `return w` | Возвращаем виджет (иногда нужен вызывающему). |
| 199 | `def _entry(self, parent, var, secret=False, on_enter=None):` | Фабрика полей ввода; secret=False, on_enter=None. |
| 200 | `e = tk.Entry(parent, textvariable=var, bg=INPUT, fg=TEXT, insertbackground=TEXT,` | Entry с переменной, цветами фона/текста/курсора. |
| 201 | `relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDER,` | Плоский стиль, bd=0, рамка подсветки 1 px цвета BORDER. |
| 202 | `highlightcolor=ACCENT, font=("Segoe UI", 12),` | При фокусе рамка становится ACCENT, шрифт 12. |
| 203 | `show="•" if secret else "")` | show='•' для паролей и токена — маска ввода. |
| 204 | `e.pack(fill=tk.X, ipady=9, pady=(0, 14))` | Внутренняя высота ipady=9, отступ снизу 14. |
| 205 | `if on_enter:` | Если задан обработчик Enter. |
| 206 | `e.bind("<Return>", on_enter)` | Enter в поле запускает прохождение (on_run). |
| 207 | `return e` | Возвращаем Entry. |

## Строки 209–270 · _build_ui() — вся разметка окна

| № | Строка кода | Что делает |
|---:|---|---|
| 209 | `def _build_ui(self):` | Собирает все элементы окна. |
| 210 | `root = self.root` | Локальная ссылка на окно. |
| 211 | `root.grid_rowconfigure(0, weight=1)` | Строка 0 растягивается по вертикали. |
| 212 | `root.grid_columnconfigure(0, weight=1)` | Столбец 0 растягивается по горизонтали. |
| 214 | `pad = tk.Frame(root, bg=BG)` | Контейнер-подложка с отступами. |
| 215 | `pad.grid(row=0, column=0, sticky="nsew", padx=26, pady=22)` | grid: row=0, col=0, sticky=nsew, padx=26, pady=22. |
| 216 | `pad.grid_columnconfigure(0, weight=1)` | Внутри всё тянется по ширине. |
| 218 | `self._label(pad, "Ссылка на тест", bold=True)` | Подпись «Ссылка на тест» жирным. |
| 219 | `self._entry(pad, self.var_link, on_enter=self.on_run)` | Поле ссылки; Enter → on_run. |
| 221 | `self._label(pad, "Токен ИИ", bold=True)` | Подпись «Токен ИИ». |
| 222 | `self._entry(pad, self.var_token, secret=True, on_enter=self.on_run)` | Поле токена, скрытое точками; Enter → on_run. |
| 223 | `tk.Label(pad, text="ключ sk-... с platform.deepseek.com", bg=BG, fg=MUTED,` | Мелкая подсказка про ключ. |
| 224 | `font=("Segoe UI", 9), anchor="w").pack(fill=tk.X, pady=(0, 14))` | Текст: «ключ sk-... с platform.deepseek.com», шрифт 9, слева. |
| 226 | `self._label(pad, "Пароль на курс", bold=True)` | Подпись «Пароль на курс». |
| 227 | `self._entry(pad, self.var_course, secret=True, on_enter=self.on_run)` | Скрытое поле ключа записи на курс; Enter → on_run. |
| 228 | `tk.Label(pad, text="", bg=BG, fg=MUTED,` | Пустая подпись-распорка (text=''). |
| 229 | `font=("Segoe UI", 9), anchor="w").pack(fill=tk.X, pady=(0, 14))` | Тот же мелкий шрифт — фактически пустая строка для отступа. |
| 231 | `self.btn_load = ttk.Button(pad, text="Загрузить файл", style="Secondary.TButton",` | Кнопка «Загрузить файл» вторичным стилем. |
| 232 | `command=self.on_load)` | Обработчик on_load. |
| 233 | `self.btn_load.pack(fill=tk.X, pady=(2, 12))` | Растянуть, отступ (2,12). |
| 235 | `self.btn = ttk.Button(pad, text="Пройти тест", style="Accent.TButton",` | Главная кнопка «Пройти тест» акцентным стилем. |
| 236 | `command=self.on_run)` | Обработчик on_run. |
| 237 | `self.btn.pack(fill=tk.X, pady=(0, 16))` | Растянуть, отступ (0,16). |
| 239 | `self._label(pad, "РЕЗУЛЬТАТЫ", bold=True, size=10, color=MUTED, pady=(4, 6))` | Заголовок раздела «РЕЗУЛЬТАТЫ». |
| 240 | `frame = tk.Frame(pad, bg=BG)` | Рамка для таблицы и скроллбара. |
| 241 | `frame.pack(fill=tk.BOTH, expand=True)` | Занимает всё оставшееся место (expand=True). |
| 242 | `frame.grid_rowconfigure(0, weight=1)` | Строка таблицы тянется. |
| 243 | `frame.grid_columnconfigure(0, weight=1)` | Столбец таблицы тянется. |
| 245 | `cols = ("login", "password", "grade", "status")` | Четыре колонки: логин, пароль, оценка, статус. |
| 246 | `self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")` | Treeview только с заголовками (show='headings'), выделение одной строки. |
| 247 | `headings = {"login": "Логин", "password": "Пароль", "grade": "Оценка", "status": "Статус"}` | Русские заголовки колонок. |
| 248 | `widths = {"login": 150, "password": 140, "grade": 170, "status": 200}` | Ширины колонок в пикселях. |
| 249 | `for c in cols:` | По каждой колонке. |
| 250 | `self.tree.heading(c, text=headings[c])` | Ставим текст заголовка. |
| 251 | `self.tree.column(c, width=widths[c], anchor="w", stretch=True)` | Ширина, выравнивание влево, stretch=True. |
| 252 | `self.tree.tag_configure("run", foreground=WARN)` | Тег 'run' — оранжевый (в работе). |
| 253 | `self.tree.tag_configure("ok", foreground=SUCCESS)` | Тег 'ok' — зелёный. |
| 254 | `self.tree.tag_configure("bad", foreground=ERROR)` | Тег 'bad' — красный. |
| 256 | `vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)` | Вертикальный скроллбар, управляет tree.yview. |
| 257 | `self.tree.configure(yscrollcommand=vsb.set)` | Обратная связь: таблица двигает скроллбар. |
| 258 | `self.tree.grid(row=0, column=0, sticky="nsew")` | Таблица в grid (0,0), тянется во все стороны. |
| 259 | `vsb.grid(row=0, column=1, sticky="ns")` | Скроллбар в (0,1), тянется по вертикали. |
| 261 | `try:` | Определяем разрядность ОС. |
| 262 | `os_bits = "64" if platform.machine().endswith("64") else "32"` | platform.machine().endswith('64') → '64' иначе '32'. |
| 263 | `except Exception:` | Ошибка (экзотическая платформа). |
| 264 | `os_bits = "?"` | Ставим '?'. |
| 265 | `self.lbl_status = tk.Label(pad,` | Создаём строку статуса внизу окна. |
| 266 | `text=f"ОС: {os_bits}-бит \| приложение: {system_bits()}-бит \| Загрузите файл с логинами и паролями.",` | Текст: «ОС: 64-бит | приложение: 64-бит | Загрузите файл с логинами и паролями.» |
| 267 | `bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w")` | Цвета и шрифт подписи, выравнивание слева. |
| 268 | `self.lbl_status.pack(fill=tk.X, pady=(10, 0))` | Прижимаем к низу с отступом 10. |
| 270 | `self.root.after(100, self._poll)` | Запускаем насос очереди: каждые 100 мс. |

## Строки 272–287 · _iter_entries() и _paste_into() — обход полей и вставка

| № | Строка кода | Что делает |
|---:|---|---|
| 272 | `def _iter_entries(self, parent):` | Генератор: рекурсивно обходит все виджеты окна. |
| 273 | `for w in parent.winfo_children():` | Дети текущего контейнера. |
| 274 | `yield w` | Отдаём сам виджет. |
| 275 | `yield from self._iter_entries(w)` | И все его вложенные виджеты (yield from). |
| 277 | `def _paste_into(self, widget):` | Вставка из буфера обмена в конкретное поле. |
| 278 | `try:` | Буфер может быть пуст или содержать не текст. |
| 279 | `text = self.root.clipboard_get()` | clipboard_get() — системный буфер через Tk. |
| 280 | `except tk.TclError:` | TclError: в буфере нет текста/картинка. |
| 281 | `return "break"` | return 'break' — блокируем стандартную обработку Tk. |
| 282 | `try:` | Пробуем удалить выделенный фрагмент. |
| 283 | `widget.delete("sel.first", "sel.last")` | delete('sel.first','sel.last') — как обычная вставка поверх выделения. |
| 284 | `except tk.TclError:` | Нет выделения → TclError. |
| 285 | `pass` | Это нормально, идём дальше. |
| 286 | `widget.insert(tk.INSERT, text)` | Вставляем текст в позицию курсора. |
| 287 | `return "break"` | 'break' — чтобы Tk не вставил текст второй раз. |

## Строки 289–308 · _setup_paste() и _key_press() — контекстное меню и хоткеи

| № | Строка кода | Что делает |
|---:|---|---|
| 289 | `def _setup_paste(self):` | Навешивает меню и хоткеи на все Entry. |
| 290 | `for w in self._iter_entries(self.root):` | Обход всех виджетов окна. |
| 291 | `if not isinstance(w, tk.Entry):` | Интересуют только поля ввода. |
| 292 | `continue` | Остальные пропускаем. |
| 293 | `menu = tk.Menu(self.root, tearoff=0, bg=CARD, fg=TEXT,` | Своё контекстное меню в тёмных цветах. |
| 294 | `activebackground=ACCENT, activeforeground="#ffffff")` | Подсветка пункта акцентом, белый текст. |
| 295 | `menu.add_command(label="Вставить", command=lambda ww=w: self._paste_into(ww))` | Пункт «Вставить»; lambda с ww=w фиксирует текущее поле (иначе все пункты вставляли бы в последнее). |
| 296 | `w.bind("<Button-3>", lambda e, ww=w, mm=menu: (mm.tk_popup(e.x_root, e.y_root), "break")[1])` | ПКМ: tk_popup в координатах курсора; кортеж (...,'break')[1] возвращает 'break'. |
| 297 | `w.bind("<KeyPress>", self._key_press)` | Каждое нажатие клавиши идёт в _key_press (ручной Ctrl+V). |
| 298 | `w.bind("<FocusIn>", lambda e: set_english_layout())` | При получении фокуса полем — снова английская раскладка. |
| 300 | `def _key_press(self, event):` | Ручная обработка хоткеев вставки (работает и в русской раскладке). |
| 301 | `ctrl = bool(event.state & 0x4) or bool(event.state & 0x200000)` | Ctrl = бит 0x4 (Windows) или 0x200000 (macOS/некоторые сборки). |
| 302 | `shift = bool(event.state & 0x1)` | Shift = бит 0x1. |
| 303 | `keycode = event.keycode` | Физический код клавиши (не зависит от раскладки). |
| 304 | `if ctrl and keycode == 86:` | Ctrl + клавиша V (keycode 86). |
| 305 | `return self._paste_into(event.widget)` | Вставляем сами и глушим событие. |
| 306 | `if shift and keycode == 45:` | Shift + Insert (keycode 45). |
| 307 | `return self._paste_into(event.widget)` | То же самое. |
| 308 | `return None` | Иначе отдаём событие Tk. |

## Строки 310–346 · on_load() — загрузка файла аккаунтов в таблицу

| № | Строка кода | Что делает |
|---:|---|---|
| 310 | `def on_load(self):` | Кнопка «Загрузить файл». |
| 311 | `if self.running:` | Во время работы загрузка запрещена. |
| 312 | `return` | Выход. |
| 313 | `path = filedialog.askopenfilename(` | Системный диалог выбора файла. |
| 314 | `title="Выберите файл с логинами и паролями",` | Заголовок диалога. |
| 315 | `filetypes=[("Текстовые файлы", "*.txt *.csv"), ("Все файлы", "*.*")])` | Фильтры: *.txt *.csv и все файлы. |
| 316 | `if not path:` | Пользователь нажал «Отмена». |
| 317 | `return` | Выход. |
| 318 | `try:` | Дальше — чтение и разбор, всё в try. |
| 319 | `raw = open(path, "rb").read()` | Читаем байты (кодировка заранее неизвестна). Файл не закрывается явно — утечка дескриптора до сборщика мусора. |
| 320 | `lines = None` | Признак «текст ещё не декодирован». |
| 321 | `for enc in ("utf-8-sig", "utf-8", "cp1251"):` | Пробуем UTF-8 с BOM, чистый UTF-8, затем cp1251 (типично для Windows-Блокнота). |
| 322 | `try:` | Ошибка декодирования ожидаема. |
| 323 | `lines = raw.decode(enc).splitlines()` | Успешно декодировали и разбили на строки. |
| 324 | `break` | Выходим из цикла кодировок. |
| 325 | `except UnicodeDecodeError:` | Эта кодировка не подошла. |
| 326 | `continue` | Пробуем следующую. |
| 327 | `if lines is None:` | Ни одна не подошла. |
| 328 | `lines = raw.decode("utf-8", "replace").splitlines()` | Декодируем с заменой битых байтов (errors='replace') — данные могут исказиться. |
| 329 | `accounts = parse_credentials(lines)` | Разбираем строки в пары логин/пароль. |
| 330 | `except Exception as exc:` | Любая ошибка чтения/разбора. |
| 331 | `messagebox.showerror(APP_TITLE, f"Не удалось прочитать файл:\n{exc}")` | Показываем messagebox с текстом исключения. |
| 332 | `return` | Выход без изменения таблицы. |
| 333 | `if not accounts:` | Пар не найдено. |
| 334 | `messagebox.showwarning(APP_TITLE,` | Предупреждение. |
| 335 | `"В файле не найдено ни одной пары логин/пароль.\n"` | Первая половина текста (неявная склейка строк). |
| 336 | `"Формат: каждая строка — логин;пароль")` | Вторая половина: «Формат: каждая строка — логин;пароль». |
| 337 | `return` | Выход. |
| 338 | `self.accounts = accounts` | Сохраняем аккаунты в состояние окна. |
| 339 | `self.tree.delete(*self.tree.get_children())` | Очищаем таблицу: delete(*get_children()). |
| 340 | `self.iids = []` | Обнуляем список iid. |
| 341 | `for login, password in accounts:` | По каждой паре. |
| 342 | `iid = self.tree.insert("", tk.END,` | Добавляем строку в конец таблицы. |
| 343 | `values=(login, password, "—", "ожидает"))` | Значения: логин, пароль ОТКРЫТО, оценка «—», статус «ожидает». |
| 344 | `self.iids.append(iid)` | Запоминаем id строки в том же порядке. |
| 345 | `self.lbl_status.configure(text=f"Готово к запуску: {len(accounts)} аккаунтов.",` | Статус: «Готово к запуску: N аккаунтов.» |
| 346 | `fg=MUTED)` | Цвет — приглушённый. |

## Строки 348–368 · _poll() — насос очереди «поток → GUI»

| № | Строка кода | Что делает |
|---:|---|---|
| 348 | `def _poll(self):` | Насос очереди, вызывается каждые 100 мс через after(). |
| 349 | `try:` | Пустая очередь — нормальное завершение. |
| 350 | `while True:` | Выбираем все накопившиеся события. |
| 351 | `kind, payload = self.q.get_nowait()` | Каждое событие — (тип, полезная нагрузка). |
| 352 | `if kind == "row":` | Обновление строки таблицы. |
| 353 | `iid, values, tag = payload` | Распаковка: id строки, значения, тег цвета. |
| 354 | `self.tree.item(iid, values=values, tags=(tag,))` | Обновляем строку и её цвет. |
| 355 | `elif kind == "status":` | Обновление строки статуса. |
| 356 | `self.lbl_status.configure(text=payload[0], fg=payload[1])` | payload[0] — текст, payload[1] — цвет. |
| 357 | `elif kind == "done":` | Работа завершена. |
| 358 | `self.running = False` | Снимаем блокировку. |
| 359 | `self.btn.configure(state="normal")` | Включаем главную кнопку. |
| 360 | `self.btn_load.configure(state="normal")` | Включаем кнопку загрузки. |
| 361 | `elif kind == "error":` | Фатальная ошибка в потоке. |
| 362 | `self.running = False` | Снимаем блокировку. |
| 363 | `self.btn.configure(state="normal")` | Включаем кнопки. |
| 364 | `self.btn_load.configure(state="normal")` | Обе кнопки снова активны. |
| 365 | `self.lbl_status.configure(text="Ошибка: " + payload, fg=ERROR)` | Красный статус «Ошибка: <текст исключения>». |
| 366 | `except queue.Empty:` | Очередь пуста — штатный выход из while True. |
| 367 | `pass` | Ничего не делаем. |
| 368 | `self.root.after(100, self._poll)` | Перепланируем себя через 100 мс — вечный цикл опроса. |

## Строки 370–404 · on_run() — валидация ввода и запуск рабочего потока

| № | Строка кода | Что делает |
|---:|---|---|
| 370 | `def on_run(self, _event=None):` | Запуск прохождения; _event=None позволяет вызывать и по Enter. |
| 371 | `if self.running:` | Уже работает — второй запуск игнорируем. |
| 372 | `return` | Выход. |
| 373 | `link = self.var_link.get().strip()` | Ссылка на тест (обрезанная). |
| 374 | `token = self.var_token.get().strip()` | Токен DeepSeek. |
| 375 | `course = self.var_course.get().strip()` | Ключ записи на курс. |
| 376 | `save_token(token)` | Токен сразу сохраняется на диск (даже если запуск потом не состоится). |
| 378 | `m = re.search(r"id=(\d+)", link)` | Из ссылки вытаскиваем id=NNN (cmid теста). |
| 379 | `if not m:` | Не нашли id. |
| 380 | `messagebox.showerror(APP_TITLE,` | Ошибка. |
| 381 | `"Укажите ссылку на тест вида .../mod/quiz/view.php?id=491639")` | Подсказка с образцом ссылки (в примере id=491639 — тот же, что зашит в quiz.py). |
| 382 | `return` | Выход. |
| 383 | `if not token:` | Токен не введён. |
| 384 | `messagebox.showwarning(APP_TITLE,` | Предупреждение. |
| 385 | `"Токен ИИ не задан.\n\nБот не сможет отвечать на вопросы.\n"` | «Токен ИИ не задан… Бот не сможет отвечать…» |
| 386 | `"Вставьте ключ sk-... с platform.deepseek.com")` | «Вставьте ключ sk-... с platform.deepseek.com». |
| 387 | `return` | Без токена запуск запрещён. |
| 388 | `if not self.accounts:` | Файл аккаунтов не загружен. |
| 389 | `messagebox.showwarning(APP_TITLE, "Сначала загрузите файл с логинами и паролями.")` | Предупреждение «Сначала загрузите файл…». |
| 390 | `return` | Выход. |
| 391 | `quiz_id = int(m.group(1))` | id теста как число. |
| 393 | `self.running = True` | Ставим флаг работы. |
| 394 | `self.btn.configure(state="disabled")` | Гасим главную кнопку. |
| 395 | `self.btn_load.configure(state="disabled")` | Гасим кнопку загрузки. |
| 396 | `self.lbl_status.configure(text="Работаю...", fg=MUTED)` | Статус «Работаю...». |
| 397 | `for iid in self.iids:` | Сбрасываем все строки таблицы. |
| 398 | `self.tree.item(iid, values=(self.tree.set(iid, "login"),` | Значения: логин из самой таблицы. |
| 399 | `self.tree.set(iid, "password"),` | Пароль из таблицы. |
| 400 | `"—", "ожидает"), tags=())` | Оценка «—», статус «ожидает», теги очищены. |
| 402 | `t = threading.Thread(target=self._worker,` | Создаём daemon-поток с _worker. |
| 403 | `args=(quiz_id, token, course), daemon=True)` | Аргументы: quiz_id, токен, ключ курса. daemon=True — поток умрёт вместе с окном. |
| 404 | `t.start()` | Стартуем; GUI остаётся отзывчивым. |

## Строки 406–411 · on_close() — сохранение токена при закрытии

| № | Строка кода | Что делает |
|---:|---|---|
| 406 | `def on_close(self):` | Обработчик закрытия окна (WM_DELETE_WINDOW). |
| 407 | `try:` | Сохраняем токен, но не даём упасть. |
| 408 | `save_token(self.var_token.get().strip())` | Берём текущее значение поля токена. |
| 409 | `except Exception:` | Ошибка (например, диск только для чтения). |
| 410 | `pass` | Игнорируем. |
| 411 | `self.root.destroy()` | Закрываем окно; daemon-поток будет убит, даже если тест не дописан. |

## Строки 413–465 · _worker() — главный цикл: аккаунт за аккаунтом

| № | Строка кода | Что делает |
|---:|---|---|
| 413 | `def _worker(self, quiz_id, token, course):` | Рабочий поток: последовательно проходит тест каждым аккаунтом. |
| 414 | `ok_count = 0` | Счётчик успешных. |
| 415 | `bad_count = 0` | Счётчик проблемных. |
| 416 | `stopped = False` | Флаг досрочной остановки (проблема с DeepSeek). |
| 417 | `try:` | Весь цикл под try — любое исключение уйдёт в GUI. |
| 418 | `for i, (login, password) in enumerate(self.accounts):` | enumerate даёт индекс i, параллельный self.iids. |
| 419 | `iid = self.iids[i]` | id строки таблицы для этого аккаунта. |
| 420 | `self.q.put(("row", (iid, (login, password, "—", "в работе"), "run")))` | Событие: строка «в работе», оранжевый тег 'run'. |
| 421 | `logs = []` | Сюда движок пишет лог (log=logs.append). |
| 422 | `engine.USER = login` | Логин передаётся в движок через ГЛОБАЛЬНУЮ переменную engine.USER. |
| 423 | `engine.PASS = password` | Пароль — через engine.PASS. Не потокобезопасно, но аккаунты идут по очереди. |
| 424 | `res = engine.run_test(quiz_id, token=token, use_ai=True,` | Главный вызов движка: run_test(quiz_id, token=..., use_ai=True, |
| 425 | `course_key=course, log=logs.append, use_kb=False)` | course_key=..., log=logs.append, use_kb=False) — база знаний в GUI ОТКЛЮЧЕНА, каждый аккаунт проходит тест «с нуля», ответы даёт только ИИ. |
| 426 | `grade = res.get("grade") or ""` | Строка оценки, например «8,00 из 10,00 (80%)». |
| 427 | `pct = None` | Процент пока неизвестен. |
| 428 | `m = re.search(r"\((\d+)\s*%\)", grade)` | Ищем «(NN%)» в строке оценки. |
| 429 | `if m:` | Нашли. |
| 430 | `pct = int(m.group(1))` | pct = целое число процентов. |
| 431 | `ai_err = getattr(engine, "AI_LAST_ERROR", "")` | Читаем последнюю ошибку ИИ из движка (getattr с дефолтом ''). |
| 432 | `skipped = sum(1 for r in res.get("report", []) if len(r) >= 2 and not r[1])` | Считаем пропущенные вопросы: в отчёте len(r)>=2 и not r[1] (нет ответа). |
| 433 | `if ai_err and ("402" in ai_err or "401" in ai_err or "Insufficient" in ai_err):` | Если ошибка содержит 402/401/Insufficient — считаем, что дело в балансе/ключе. Из-за бага в quiz.py:434 сюда почти никогда не попадаем. |
| 434 | `bad_count += 1` | Плюс один к проблемным. |
| 435 | `reason = ("DeepSeek: нет средств" if ("402" in ai_err or "Insufficient" in ai_err)` | 402 или Insufficient → «DeepSeek: нет средств». |
| 436 | `else "DeepSeek: неверный ключ")` | Иначе → «DeepSeek: неверный ключ». |
| 437 | `self.q.put(("row", (iid, (login, password, grade or "—", reason), "bad")))` | Строку помечаем красным, оценку показываем если есть. |
| 438 | `stopped = True` | Ставим флаг остановки. |
| 439 | `break` | break — остальные аккаунты не тратим. |
| 440 | `if res.get("ok") and pct is not None and pct > 0:` | Успех: движок отработал и процент > 0. |
| 441 | `ok_count += 1` | Плюс один к успешным. |
| 442 | `label = "Готово" if skipped == 0 else f"Готово ({skipped} пропущено)"` | Подпись: «Готово» или «Готово (N пропущено)». |
| 443 | `self.q.put(("row", (iid, (login, password, grade, label), "ok")))` | Зелёная строка с оценкой. |
| 444 | `elif res.get("ok") and pct is not None and pct == 0:` | Отработал, но 0% — ответы не засчитаны. |
| 445 | `bad_count += 1` | Плюс один к проблемным. |
| 446 | `reason = "нет ответов ИИ" if ai_err else "0% — ответы не засчитаны"` | Если была ошибка ИИ — «нет ответов ИИ», иначе «0% — ответы не засчитаны». |
| 447 | `self.q.put(("row", (iid, (login, password, grade, reason), "bad")))` | Красная строка. |
| 448 | `else:` | Все прочие случаи (движок вернул ok=False). |
| 449 | `bad_count += 1` | Плюс один к проблемным. |
| 450 | `reason = "нет ответов ИИ" if ai_err else next(` | Причина: ошибка ИИ, иначе ищем в логах первую строку с «Ошиб»/«Не удалось». |
| 451 | `(l for l in logs if "Ошиб" in l or "Не удалось" in l),` | Генератор по логам с фильтром по подстрокам. |
| 452 | `logs[-1] if logs else "неизвестная ошибка")` | Если таких нет — последний лог или «неизвестная ошибка». |
| 453 | `self.q.put(("row", (iid, (login, password, "—", reason), "bad")))` | Красная строка без оценки. |
| 454 | `except Exception as exc:` | Любое исключение (сеть, NameError из движка, битый HTML). |
| 455 | `self.q.put(("error", f"{type(exc).__name__}: {exc}"))` | В GUI уходит событие error с типом и текстом исключения. |
| 456 | `return` | Выходим из потока: остальные аккаунты не обрабатываются. |
| 457 | `if stopped:` | Если остановились досрочно. |
| 458 | `self.q.put(("status",` | Событие статуса. |
| 459 | `("Остановлено: проблема с DeepSeek (баланс или ключ). Остальные аккаунты пропущены.",` | «Остановлено: проблема с DeepSeek (баланс или ключ)…» |
| 460 | `ERROR)))` | Красным (ERROR). |
| 461 | `else:` | Иначе — обычный итог. |
| 462 | `self.q.put(("status",` | Событие статуса. |
| 463 | `(f"Готово: {ok_count} успешно, {bad_count} с ошибками",` | «Готово: X успешно, Y с ошибками». |
| 464 | `SUCCESS if bad_count == 0 else WARN)))` | Зелёный, если ошибок нет, иначе оранжевый. |
| 465 | `self.q.put(("done", None))` | Событие 'done' — GUI разблокирует кнопки. |

## Строки 468–476 · main() — точка входа

| № | Строка кода | Что делает |
|---:|---|---|
| 468 | `def main():` | Точка входа GUI. |
| 469 | `root = tk.Tk()` | Создаём корневое окно Tk. |
| 470 | `app = QuizApp(root)` | Создаём приложение (в конструкторе строится весь UI). |
| 471 | `root.protocol("WM_DELETE_WINDOW", app.on_close)` | Перехватываем закрытие окна, чтобы сохранить токен. |
| 472 | `root.mainloop()` | Главный цикл Tk. |
| 475 | `if __name__ == "__main__":` | Стандартная проверка запуска как скрипта. |
| 476 | `main()` | Запуск. В exe PyInstaller выполняет quiz_app как __main__. |
