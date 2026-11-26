import ctypes
import json
import platform
import queue
import re
import struct
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import quiz as engine

APP_TITLE = "Moodle"
BG = "#0b1220"
CARD = "#141d2e"
INPUT = "#1e2a3d"
BORDER = "#2e3d57"
TEXT = "#e8eef7"
MUTED = "#8ba1bd"
ACCENT = "#4f7cff"
ACCENT_HOVER = "#6f97ff"
ACCENT_DARK = "#3a63cc"
SUCCESS = "#3ddc97"
WARN = "#ffb454"
ERROR = "#ff6b6b"


def setup_dpi():
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


setup_dpi()


def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def find_icon():
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "main.ico")
        try:
            candidates.append(Path(sys._MEIPASS) / "main.ico")
        except Exception:
            pass
    candidates.append(Path(__file__).resolve().parent / "main.ico")
    for c in candidates:
        try:
            if c.exists():
                return str(c)
        except Exception:
            pass
    return None


def system_bits():
    try:
        return struct.calcsize("P") * 8
    except Exception:
        return 0


SETTINGS_FILE = app_dir() / "settings.json"


def load_settings():
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_token(token):
    try:
        data = load_settings()
        data["token"] = token
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


_layout_hkl = None


def set_english_layout():
    global _layout_hkl
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        if _layout_hkl is None:
            _layout_hkl = user32.LoadKeyboardLayoutW("00000409", 0)
        if _layout_hkl:
            user32.ActivateKeyboardLayout(_layout_hkl, 0)
    except Exception:
        pass


def parse_credentials(lines):
    accounts = []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = re.split(r"[\t;,]+", line)
        if len(parts) < 2:
            parts = re.split(r"\s+", line)
        if len(parts) < 2:
            continue
        login = parts[0].strip().strip('"').strip("'")
        password = parts[1].strip().strip('"').strip("'")
        low = line.lower()
        if re.match(r"^(логин|login|user|username)\b", low) and re.search(r"(пароль|password|pass)", low):
            continue
        if not login or not password:
            continue
        accounts.append((login, password))
    return accounts


class QuizApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(bg=BG)
        self.root.geometry("760x760")
        self.root.minsize(640, 640)

        self.q = queue.Queue()
        self.running = False
        self.accounts = []
        self.iids = []

        self.var_link = tk.StringVar()
        self.var_token = tk.StringVar()
        self.var_course = tk.StringVar()

        saved = load_settings()
        self.var_token.set(saved.get("token", ""))

        icon_path = find_icon()
        if icon_path:
            try:
                self.root.iconbitmap(default=icon_path)
            except Exception:
                pass

        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                        font=("Segoe UI", 12, "bold"), padding=(18, 12), borderwidth=0,
                        focusthickness=0)
        style.map("Accent.TButton",
                  background=[("active", ACCENT_HOVER), ("pressed", ACCENT_DARK),
                              ("disabled", "#3a4a66")],
                  foreground=[("disabled", "#9fb2cc")])
        style.configure("Secondary.TButton", background=CARD, foreground=TEXT,
                        font=("Segoe UI", 10, "bold"), padding=(14, 10), borderwidth=1,
                        bordercolor=BORDER)
        style.map("Secondary.TButton",
                  background=[("active", "#1c2a41")],
                  foreground=[("disabled", "#9fb2cc")])
        style.configure("Treeview", background=INPUT, fieldbackground=INPUT, foreground=TEXT,
                        rowheight=28, borderwidth=0, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=CARD, foreground=MUTED,
                        font=("Segoe UI", 10, "bold"), borderwidth=0, relief="flat")
        style.map("Treeview.Heading", background=[("active", "#1c2a41")])
        style.map("Treeview", background=[("selected", "#1c2a41")],
                  foreground=[("selected", TEXT)])
        style.configure("Vertical.TScrollbar", background="#2e3d57", troughcolor=BG,
                        bordercolor=BG, arrowcolor="#cbd5e1")

        self._build_ui()
        self._setup_paste()
        self.root.after(200, set_english_layout)

    def _label(self, parent, text, size=10, color=MUTED, bold=False, pady=(0, 4)):
        w = tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                     font=("Segoe UI", size, "bold" if bold else "normal"), anchor="w")
        w.pack(fill=tk.X, pady=pady)
        return w

    def _entry(self, parent, var, secret=False, on_enter=None):
        e = tk.Entry(parent, textvariable=var, bg=INPUT, fg=TEXT, insertbackground=TEXT,
                     relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDER,
                     highlightcolor=ACCENT, font=("Segoe UI", 12),
                     show="•" if secret else "")
        e.pack(fill=tk.X, ipady=9, pady=(0, 14))
        if on_enter:
            e.bind("<Return>", on_enter)
        return e

    def _build_ui(self):
        root = self.root
        root.grid_rowconfigure(0, weight=1)
        root.grid_columnconfigure(0, weight=1)

        pad = tk.Frame(root, bg=BG)
        pad.grid(row=0, column=0, sticky="nsew", padx=26, pady=22)
        pad.grid_columnconfigure(0, weight=1)

        self._label(pad, "Ссылка на тест", bold=True)
        self._entry(pad, self.var_link, on_enter=self.on_run)

        self._label(pad, "Токен ИИ", bold=True)
        self._entry(pad, self.var_token, secret=True, on_enter=self.on_run)
        tk.Label(pad, text="ключ sk-... с platform.deepseek.com", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9), anchor="w").pack(fill=tk.X, pady=(0, 14))

        self._label(pad, "Пароль на курс", bold=True)
        self._entry(pad, self.var_course, secret=True, on_enter=self.on_run)
        tk.Label(pad, text="", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9), anchor="w").pack(fill=tk.X, pady=(0, 14))

        self.btn_load = ttk.Button(pad, text="Загрузить файл", style="Secondary.TButton",
                                   command=self.on_load)
        self.btn_load.pack(fill=tk.X, pady=(2, 12))

        self.btn = ttk.Button(pad, text="Пройти тест", style="Accent.TButton",
                              command=self.on_run)
        self.btn.pack(fill=tk.X, pady=(0, 16))

        self._label(pad, "РЕЗУЛЬТАТЫ", bold=True, size=10, color=MUTED, pady=(4, 6))
        frame = tk.Frame(pad, bg=BG)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        cols = ("login", "password", "grade", "status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        headings = {"login": "Логин", "password": "Пароль", "grade": "Оценка", "status": "Статус"}
        widths = {"login": 150, "password": 140, "grade": 170, "status": 200}
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(c, width=widths[c], anchor="w", stretch=True)
        self.tree.tag_configure("run", foreground=WARN)
        self.tree.tag_configure("ok", foreground=SUCCESS)
        self.tree.tag_configure("bad", foreground=ERROR)

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        try:
            os_bits = "64" if platform.machine().endswith("64") else "32"
        except Exception:
            os_bits = "?"
        self.lbl_status = tk.Label(pad,
                                   text=f"ОС: {os_bits}-бит | приложение: {system_bits()}-бит | Загрузите файл с логинами и паролями.",
                                   bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        self.lbl_status.pack(fill=tk.X, pady=(10, 0))

        self.root.after(100, self._poll)

    def _iter_entries(self, parent):
        for w in parent.winfo_children():
            yield w
            yield from self._iter_entries(w)

    def _paste_into(self, widget):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return "break"
        try:
            widget.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        widget.insert(tk.INSERT, text)
        return "break"

    def _setup_paste(self):
        for w in self._iter_entries(self.root):
            if not isinstance(w, tk.Entry):
                continue
            menu = tk.Menu(self.root, tearoff=0, bg=CARD, fg=TEXT,
                           activebackground=ACCENT, activeforeground="#ffffff")
            menu.add_command(label="Вставить", command=lambda ww=w: self._paste_into(ww))
            w.bind("<Button-3>", lambda e, ww=w, mm=menu: (mm.tk_popup(e.x_root, e.y_root), "break")[1])
            w.bind("<KeyPress>", self._key_press)
            w.bind("<FocusIn>", lambda e: set_english_layout())

    def _key_press(self, event):
        ctrl = bool(event.state & 0x4) or bool(event.state & 0x200000)
        shift = bool(event.state & 0x1)
        keycode = event.keycode
        if ctrl and keycode == 86:
            return self._paste_into(event.widget)
        if shift and keycode == 45:
            return self._paste_into(event.widget)
        return None

    def on_load(self):
        if self.running:
            return
        path = filedialog.askopenfilename(
            title="Выберите файл с логинами и паролями",
            filetypes=[("Текстовые файлы", "*.txt *.csv"), ("Все файлы", "*.*")])
        if not path:
            return
        try:
            raw = open(path, "rb").read()
            lines = None
            for enc in ("utf-8-sig", "utf-8", "cp1251"):
                try:
                    lines = raw.decode(enc).splitlines()
                    break
                except UnicodeDecodeError:
                    continue
            if lines is None:
                lines = raw.decode("utf-8", "replace").splitlines()
            accounts = parse_credentials(lines)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Не удалось прочитать файл:\n{exc}")
            return
        if not accounts:
            messagebox.showwarning(APP_TITLE,
                                   "В файле не найдено ни одной пары логин/пароль.\n"
                                   "Формат: каждая строка — логин;пароль")
            return
        self.accounts = accounts
        self.tree.delete(*self.tree.get_children())
        self.iids = []
        for login, password in accounts:
            iid = self.tree.insert("", tk.END,
                                   values=(login, password, "—", "ожидает"))
            self.iids.append(iid)
        self.lbl_status.configure(text=f"Готово к запуску: {len(accounts)} аккаунтов.",
                                  fg=MUTED)

    def _poll(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "row":
                    iid, values, tag = payload
                    self.tree.item(iid, values=values, tags=(tag,))
                elif kind == "status":
                    self.lbl_status.configure(text=payload[0], fg=payload[1])
                elif kind == "done":
                    self.running = False
                    self.btn.configure(state="normal")
                    self.btn_load.configure(state="normal")
                elif kind == "error":
                    self.running = False
                    self.btn.configure(state="normal")
                    self.btn_load.configure(state="normal")
                    self.lbl_status.configure(text="Ошибка: " + payload, fg=ERROR)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def on_run(self, _event=None):
        if self.running:
            return
        link = self.var_link.get().strip()
        token = self.var_token.get().strip()
        course = self.var_course.get().strip()
        save_token(token)

        m = re.search(r"id=(\d+)", link)
        if not m:
            messagebox.showerror(APP_TITLE,
                                 "Укажите ссылку на тест вида .../mod/quiz/view.php?id=491639")
            return
        if not token:
            messagebox.showwarning(APP_TITLE,
                                   "Токен ИИ не задан.\n\nБот не сможет отвечать на вопросы.\n"
                                   "Вставьте ключ sk-... с platform.deepseek.com")
            return
        if not self.accounts:
            messagebox.showwarning(APP_TITLE, "Сначала загрузите файл с логинами и паролями.")
            return
        quiz_id = int(m.group(1))

        self.running = True
        self.btn.configure(state="disabled")
        self.btn_load.configure(state="disabled")
        self.lbl_status.configure(text="Работаю...", fg=MUTED)
        for iid in self.iids:
            self.tree.item(iid, values=(self.tree.set(iid, "login"),
                                        self.tree.set(iid, "password"),
                                        "—", "ожидает"), tags=())

        t = threading.Thread(target=self._worker,
                             args=(quiz_id, token, course), daemon=True)
        t.start()

    def on_close(self):
        try:
            save_token(self.var_token.get().strip())
        except Exception:
            pass
        self.root.destroy()

    def _worker(self, quiz_id, token, course):
        ok_count = 0
        bad_count = 0
        stopped = False
        try:
            for i, (login, password) in enumerate(self.accounts):
                iid = self.iids[i]
                self.q.put(("row", (iid, (login, password, "—", "в работе"), "run")))
                logs = []
                engine.USER = login
                engine.PASS = password
                res = engine.run_test(quiz_id, token=token, use_ai=True,
                                      course_key=course, log=logs.append, use_kb=False)
                grade = res.get("grade") or ""
                pct = None
                m = re.search(r"\((\d+)\s*%\)", grade)
                if m:
                    pct = int(m.group(1))
                ai_err = getattr(engine, "AI_LAST_ERROR", "")
                skipped = sum(1 for r in res.get("report", []) if len(r) >= 2 and not r[1])
                if ai_err and ("402" in ai_err or "401" in ai_err or "Insufficient" in ai_err):
                    bad_count += 1
                    reason = ("DeepSeek: нет средств" if ("402" in ai_err or "Insufficient" in ai_err)
                              else "DeepSeek: неверный ключ")
                    self.q.put(("row", (iid, (login, password, grade or "—", reason), "bad")))
                    stopped = True
                    break
                if res.get("ok") and pct is not None and pct > 0:
                    ok_count += 1
                    label = "Готово" if skipped == 0 else f"Готово ({skipped} пропущено)"
                    self.q.put(("row", (iid, (login, password, grade, label), "ok")))
                elif res.get("ok") and pct is not None and pct == 0:
                    bad_count += 1
                    reason = "нет ответов ИИ" if ai_err else "0% — ответы не засчитаны"
                    self.q.put(("row", (iid, (login, password, grade, reason), "bad")))
                else:
                    bad_count += 1
                    reason = "нет ответов ИИ" if ai_err else next(
                        (l for l in logs if "Ошиб" in l or "Не удалось" in l),
                        logs[-1] if logs else "неизвестная ошибка")
                    self.q.put(("row", (iid, (login, password, "—", reason), "bad")))
        except Exception as exc:
            self.q.put(("error", f"{type(exc).__name__}: {exc}"))
            return
        if stopped:
            self.q.put(("status",
                        ("Остановлено: проблема с DeepSeek (баланс или ключ). Остальные аккаунты пропущены.",
                         ERROR)))
        else:
            self.q.put(("status",
                        (f"Готово: {ok_count} успешно, {bad_count} с ошибками",
                         SUCCESS if bad_count == 0 else WARN)))
        self.q.put(("done", None))


def main():
    root = tk.Tk()
    app = QuizApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
