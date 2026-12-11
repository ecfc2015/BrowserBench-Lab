# -*- coding: utf-8 -*-
"""BrowserBench Lab v1.0.0 — Standalone Zero-Admin Isolated Multi-Browser Benchmark Studio.

Author: Mahmud Hamam (Hamam Tech)
License: MIT
Repo: https://github.com/ecfc2015/BrowserBench-Lab
Support: https://hamamstudios.itch.io/browserbench-lab
"""
from __future__ import annotations

import ctypes
import datetime
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_VERSION = "1.0.2"
GITHUB_URL = "https://github.com/ecfc2015/BrowserBench-Lab"
SUPPORT_URL = "https://hamamstudios.itch.io/browserbench-lab"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def resource_base():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = resource_base()
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.catalog import (
    DEFAULT_STANDARD_SITES,
    STRESS_TAB_URLS,
    detect_installed_browsers,
    summarize_records,
    validate_https_url,
)
from core.chart_export import (
    build_full_markdown_report,
    build_markdown_table,
    export_chart_png,
    export_csv,
    export_json,
)
from core.locales import tr

# Pure Light "Rexora" Studio Color System (Hamam Tech Signature Palette)
C_BG = "#F1F5F9"
C_PANEL = "#FFFFFF"
C_CARD = "#F8FAFC"
C_CARD_ALT = "#E2E8F0"
C_BORDER = "#CBD5E1"
C_TEXT = "#0F172A"
C_MUTED = "#475569"
C_GREEN = "#059669"
C_GREEN_H = "#047857"
C_CYAN = "#0284C7"
C_ORANGE = "#D97706"
C_PURPLE = "#7C3AED"
C_RED = "#DC2626"
C_PINK = "#DB2777"

DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "BrowserBenchLab")
VENV_DIR = os.path.join(DATA_DIR, "venv")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")


def find_python_for_runner():
    """Return the best Python interpreter that has Playwright (venv first, then system Python)."""
    venv_py = os.path.join(VENV_DIR, "Scripts", "python.exe")
    candidates = [venv_py]
    if not getattr(sys, "frozen", False):
        candidates.append(sys.executable)
    for exe in ("python", "py"):
        p = shutil.which(exe)
        if p:
            candidates.append(p)
    local_py_root = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python")
    if os.path.isdir(local_py_root):
        try:
            for d in sorted(os.listdir(local_py_root), reverse=True):
                cand = os.path.join(local_py_root, d, "python.exe")
                if os.path.isfile(cand) and cand not in candidates:
                    candidates.append(cand)
        except Exception:
            pass
    for py in candidates:
        if not py or not os.path.isfile(py):
            continue
        try:
            r = subprocess.run(
                [py, "-c", "import playwright"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=8, creationflags=NOWIN,
            )
            if r.returncode == 0:
                return py, True
        except Exception:
            pass
    for py in candidates:
        if py and os.path.isfile(py):
            return py, False
    return None, False


class BrowserBenchApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.lang = "en"
        self.custom_browsers = []
        self.detected = []
        self.browser_vars = {}
        self.records = []
        self.summary = []
        self.winners = {}
        self.bench_meta = {}
        self.is_running = False
        self.stop_file = ""
        self.worker_proc = None
        self.ui_queue = queue.Queue()
        self.pw_ready = False
        self.runner_py = None

        self._load_config()
        self._configure_window()
        self._configure_styles()
        self._build_ui()
        self._scan_browsers()
        self._check_engine_async()

        if "--lang" in sys.argv:
            try:
                self.lang = sys.argv[sys.argv.index("--lang") + 1]
            except Exception:
                pass
        if "--load-json" in sys.argv:
            try:
                idx = sys.argv.index("--load-json")
                self._load_existing_results(sys.argv[idx + 1])
            except Exception:
                pass

        self.root.after(120, self._pump_queue)

    def _load_config(self):
        try:
            if os.path.isfile(CONFIG_PATH):
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                self.lang = cfg.get("lang", "en")
                self.custom_browsers = cfg.get("custom_browsers", [])
        except Exception:
            pass

    def _save_config(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump({"lang": self.lang, "custom_browsers": self.custom_browsers}, f, indent=2)
        except Exception:
            pass

    def _configure_window(self):
        self.root.title(f"BrowserBench Lab v{APP_VERSION} — Isolated Multi-Browser Benchmark Studio")
        self.root.configure(bg=C_BG)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = min(1320, max(1060, sw - 60))
        h = min(820, max(690, sh - 80))
        self.root.geometry(f"{w}x{h}+20+16")
        self.root.minsize(1020, 660)

    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Lab.Treeview",
            background="#FFFFFF",
            foreground=C_TEXT,
            fieldbackground="#FFFFFF",
            bordercolor=C_BORDER,
            rowheight=28,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Lab.Treeview.Heading",
            background="#EFF6FF",
            foreground="#1E40AF",
            relief="flat",
            font=("Segoe UI", 8, "bold"),
        )
        style.map("Lab.Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", "#0F172A")])
        style.configure("Lab.Horizontal.TProgressbar", troughcolor="#E2E8F0", background=C_GREEN, bordercolor=C_BORDER, lightcolor=C_GREEN, darkcolor=C_GREEN)

    def _t(self, key: str) -> str:
        return tr(self.lang, key)

    def _make_btn(self, parent, text, cmd, bg=C_CARD_ALT, fg=C_TEXT, hover=None, bold=True, pad=(12, 7)):
        b = tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, activebackground=hover or bg, activeforeground=fg,
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold" if bold else "normal"),
            padx=pad[0], pady=pad[1],
        )
        return b

    def _build_ui(self):
        # --- Header ---
        hdr = tk.Frame(self.root, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        hdr.pack(fill="x", padx=14, pady=(12, 8))

        left_h = tk.Frame(hdr, bg=C_PANEL)
        left_h.pack(side="left", padx=16, pady=12)

        title_row = tk.Frame(left_h, bg=C_PANEL)
        title_row.pack(anchor="w")
        tk.Label(title_row, text="BrowserBench", bg=C_PANEL, fg=C_TEXT, font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Label(title_row, text=" Lab", bg=C_PANEL, fg=C_GREEN, font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Label(title_row, text=f"  v{APP_VERSION}", bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 10, "bold")).pack(side="left", pady=(5, 0))

        self.lbl_sub = tk.Label(left_h, text=self._t("app_subtitle"), bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 9))
        self.lbl_sub.pack(anchor="w", pady=(2, 0))

        right_h = tk.Frame(hdr, bg=C_PANEL)
        right_h.pack(side="right", padx=14, pady=12)

        self.lbl_safe = tk.Label(
            right_h, text="  " + self._t("badge_safe") + "  ",
            bg="#ECFDF5", fg="#047857", font=("Segoe UI", 8, "bold"),
            highlightbackground="#10B981", highlightthickness=1, pady=4,
        )
        self.lbl_safe.pack(side="left", padx=(0, 10))

        self.lang_var = tk.StringVar(value={"en": "English", "ar": "العربية", "tr": "Türkçe"}.get(self.lang, "English"))
        lang_cb = ttk.Combobox(right_h, textvariable=self.lang_var, values=["English", "العربية", "Türkçe"], state="readonly", width=9)
        lang_cb.pack(side="left", padx=(0, 8))
        lang_cb.bind("<<ComboboxSelected>>", self._on_lang_change)

        self.btn_support = self._make_btn(
            right_h, "❤  " + self._t("btn_support") + " / Pro",
            lambda: webbrowser.open(SUPPORT_URL),
            bg="#E11D48", fg="#FFFFFF", hover="#BE123C", pad=(12, 6),
        )
        self.btn_support.pack(side="left")

        # --- Main Two-Column Body ---
        body = tk.Frame(self.root, bg=C_BG)
        body.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        # Left Column (Config & Browser Picker)
        left_col = tk.Frame(body, bg=C_BG, width=326)
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        # Card 1: Browsers
        c_br = tk.Frame(left_col, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        c_br.pack(fill="both", expand=True, pady=(0, 8))

        br_hdr = tk.Frame(c_br, bg=C_PANEL)
        br_hdr.pack(fill="x", padx=10, pady=(8, 4))
        self.lbl_sec_browsers = tk.Label(br_hdr, text=self._t("sec_browsers"), bg=C_PANEL, fg=C_CYAN, font=("Segoe UI", 9, "bold"))
        self.lbl_sec_browsers.pack(side="left")

        # Scrollable browser checkbox list
        list_wrap = tk.Frame(c_br, bg=C_PANEL)
        list_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 2))
        self.br_canvas = tk.Canvas(list_wrap, bg=C_PANEL, highlightthickness=0, height=240)
        br_sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.br_canvas.yview)
        self.br_inner = tk.Frame(self.br_canvas, bg=C_PANEL)
        self.br_inner.bind("<Configure>", lambda e: self.br_canvas.configure(scrollregion=self.br_canvas.bbox("all")))
        self.br_canvas.create_window((0, 0), window=self.br_inner, anchor="nw", width=290)
        self.br_canvas.configure(yscrollcommand=br_sb.set)
        self.br_canvas.pack(side="left", fill="both", expand=True)
        br_sb.pack(side="right", fill="y")

        br_actions = tk.Frame(c_br, bg=C_PANEL)
        br_actions.pack(fill="x", padx=12, pady=(4, 10))
        self.btn_custom = self._make_btn(br_actions, self._t("btn_add_custom"), self._add_custom_browser, bg="#EFF6FF", fg="#1D4ED8", hover="#DBEAFE", pad=(10, 5))
        self.btn_custom.pack(side="left")
        self.btn_rescan = self._make_btn(br_actions, self._t("btn_rescan"), self._scan_browsers, bg="#F1F5F9", fg="#334155", hover="#E2E8F0", pad=(10, 5))
        self.btn_rescan.pack(side="right")

        # Card 2: Mode & Controls
        c_mode = tk.Frame(left_col, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        c_mode.pack(fill="x")

        self.lbl_sec_mode = tk.Label(c_mode, text=self._t("sec_mode"), bg=C_PANEL, fg=C_CYAN, font=("Segoe UI", 10, "bold"))
        self.lbl_sec_mode.pack(anchor="w", padx=12, pady=(10, 6))

        self.bench_type_var = tk.StringVar(value="standard")
        mode_row = tk.Frame(c_mode, bg=C_PANEL)
        mode_row.pack(fill="x", padx=12, pady=(0, 6))
        self.rb_std = tk.Radiobutton(
            mode_row, text=self._t("mode_standard"), variable=self.bench_type_var, value="standard",
            bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, activeforeground=C_GREEN,
            font=("Segoe UI", 9, "bold"), command=self._toggle_mode_controls,
        )
        self.rb_std.pack(anchor="w")
        self.rb_stress = tk.Radiobutton(
            mode_row, text=self._t("mode_stress"), variable=self.bench_type_var, value="stress",
            bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, activeforeground=C_ORANGE,
            font=("Segoe UI", 9, "bold"), command=self._toggle_mode_controls,
        )
        self.rb_stress.pack(anchor="w")

        # Options row
        opt_row = tk.Frame(c_mode, bg=C_PANEL)
        opt_row.pack(fill="x", padx=12, pady=(2, 6))
        self.lbl_reps = tk.Label(opt_row, text=self._t("lbl_reps"), bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 9))
        self.lbl_reps.pack(side="left")
        self.reps_var = tk.IntVar(value=3)
        tk.Spinbox(opt_row, from_=1, to=5, textvariable=self.reps_var, width=4, bg=C_CARD_ALT, fg=C_TEXT, buttonbackground=C_BORDER, relief="flat").pack(side="left", padx=(6, 14))

        self.cold_var = tk.BooleanVar(value=True)
        self.warm_var = tk.BooleanVar(value=True)
        self.cb_cold = tk.Checkbutton(opt_row, text=self._t("lbl_cold"), variable=self.cold_var, bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, font=("Segoe UI", 8))
        self.cb_cold.pack(side="left", padx=(0, 6))
        self.cb_warm = tk.Checkbutton(opt_row, text=self._t("lbl_warm"), variable=self.warm_var, bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, font=("Segoe UI", 8))
        self.cb_warm.pack(side="left")

        # Multi-tab stress selector (shown when stress mode selected)
        self.stress_row = tk.Frame(c_mode, bg=C_PANEL)
        self.lbl_tabs = tk.Label(self.stress_row, text=self._t("lbl_tabs"), bg=C_PANEL, fg=C_ORANGE, font=("Segoe UI", 9, "bold"))
        self.lbl_tabs.pack(side="left")
        self.tabs_var = tk.IntVar(value=10)
        for n in (5, 10, 15):
            tk.Radiobutton(
                self.stress_row, text=f"{n} Tabs", variable=self.tabs_var, value=n,
                bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, font=("Segoe UI", 8, "bold"),
            ).pack(side="left", padx=6)

        # Standard site targets
        self.sites_frame = tk.Frame(c_mode, bg=C_PANEL)
        self.sites_frame.pack(fill="x", padx=12, pady=(2, 6))
        self.site_vars = {}
        site_chk_row = tk.Frame(self.sites_frame, bg=C_PANEL)
        site_chk_row.pack(fill="x")
        for label, url in DEFAULT_STANDARD_SITES:
            v = tk.BooleanVar(value=True)
            self.site_vars[(label, url)] = v
            tk.Checkbutton(site_chk_row, text=label, variable=v, bg=C_PANEL, fg=C_TEXT, selectcolor=C_CARD_ALT, activebackground=C_PANEL, font=("Segoe UI", 9)).pack(side="left", padx=(0, 12))

        self.lbl_custom_url = tk.Label(self.sites_frame, text=self._t("lbl_custom_url"), bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 8))
        self.lbl_custom_url.pack(anchor="w", pady=(4, 2))
        self.custom_url_var = tk.StringVar(value="")
        tk.Entry(self.sites_frame, textvariable=self.custom_url_var, bg=C_CARD_ALT, fg=C_TEXT, insertbackground=C_TEXT, relief="flat", font=("Segoe UI", 9)).pack(fill="x", ipady=4)

        # Engine status + Primary Run/Stop buttons
        self.lbl_engine = tk.Label(c_mode, text="Checking isolated Playwright engine...", bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 8))
        self.lbl_engine.pack(anchor="w", padx=12, pady=(6, 4))

        run_row = tk.Frame(c_mode, bg=C_PANEL)
        run_row.pack(fill="x", padx=12, pady=(2, 12))
        self.btn_start = self._make_btn(run_row, "▶  " + self._t("btn_start"), self._start_benchmark, bg=C_GREEN, fg="#FFFFFF", hover=C_GREEN_H, pad=(14, 9))
        self.btn_start.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.btn_stop = self._make_btn(run_row, "■  " + self._t("btn_stop"), self._stop_benchmark, bg="#FEE2E2", fg="#991B1B", pad=(12, 9))
        self.btn_stop.configure(state="disabled")
        self.btn_stop.pack(side="left")

        self.btn_setup = self._make_btn(c_mode, "⚙  " + self._t("btn_setup"), self._setup_playwright, bg="#DBEAFE", fg="#1E40AF", pad=(10, 6))
        self.btn_setup.pack(fill="x", padx=12, pady=(0, 10))

        # --- Right Column (KPI Cards, Results Table, Export Bar, Live Log) ---
        right_col = tk.Frame(body, bg=C_BG)
        right_col.pack(side="left", fill="both", expand=True)

        # KPI Row (4 cards)
        kpi_row = tk.Frame(right_col, bg=C_BG)
        kpi_row.pack(fill="x", pady=(0, 10))
        self.kpi_widgets = {}
        kpi_defs = (
            ("lowest_ram", "kpi_ram", C_ORANGE),
            ("fastest_cold", "kpi_cold", C_CYAN),
            ("fastest_warm", "kpi_warm", C_GREEN),
            ("lowest_cpu", "kpi_cpu", C_PURPLE),
        )
        for idx, (key, lkey, accent) in enumerate(kpi_defs):
            card = tk.Frame(kpi_row, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0 if idx == 0 else 6, 0))
            tk.Frame(card, bg=accent, height=3).pack(fill="x")
            lbl = tk.Label(card, text=self._t(lkey), bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 7, "bold"))
            lbl.pack(anchor="w", padx=10, pady=(6, 1))
            val = tk.Label(card, text="—", bg=C_PANEL, fg=accent, font=("Segoe UI", 10, "bold"))
            val.pack(anchor="w", padx=10)
            sub = tk.Label(card, text="Run benchmark to measure", bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 7))
            sub.pack(anchor="w", padx=10, pady=(1, 6))
            self.kpi_widgets[key] = (lbl, val, sub, lkey)

        # Results Card
        res_card = tk.Frame(right_col, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        res_card.pack(fill="both", expand=True, pady=(0, 8))

        res_hdr = tk.Frame(res_card, bg=C_PANEL)
        res_hdr.pack(fill="x", padx=12, pady=(8, 4))
        self.lbl_sec_results = tk.Label(res_hdr, text=self._t("sec_results"), bg=C_PANEL, fg=C_CYAN, font=("Segoe UI", 9, "bold"))
        self.lbl_sec_results.pack(side="left")
        self.lbl_progress = tk.Label(res_hdr, text="", bg=C_PANEL, fg=C_GREEN, font=("Segoe UI", 8, "bold"))
        self.lbl_progress.pack(side="right")

        self.progress = ttk.Progressbar(res_card, style="Lab.Horizontal.TProgressbar", mode="determinate")
        self.progress.pack(fill="x", padx=12, pady=(0, 6))

        cols = ("browser", "engine", "working", "private", "cpu", "cold", "warm", "fcp", "procs", "ok")
        self.tree = ttk.Treeview(res_card, columns=cols, show="headings", style="Lab.Treeview")
        col_widths = {"browser": 135, "engine": 92, "working": 84, "private": 84, "cpu": 56, "cold": 76, "warm": 76, "fcp": 72, "procs": 46, "ok": 44}
        for c in cols:
            self.tree.heading(c, text=self._t(f"col_{c}"))
            self.tree.column(c, width=col_widths[c], minwidth=40, stretch=True, anchor="w" if c in ("browser", "engine") else "e")
        self.tree.pack(fill="both", expand=True, padx=12, pady=(0, 6))

        # Publication Export Toolbar
        exp_bar = tk.Frame(res_card, bg=C_PANEL)
        exp_bar.pack(fill="x", padx=12, pady=(2, 10))
        self.btn_exp_png = self._make_btn(exp_bar, "📊 " + self._t("btn_export_png"), self._export_png, bg="#059669", fg="#FFFFFF", hover="#047857", pad=(7, 6))
        self.btn_exp_png.pack(side="left", padx=(0, 5))
        self.chart_theme_var = tk.StringVar(value="Light")
        ttk.Combobox(exp_bar, textvariable=self.chart_theme_var, values=["Light", "Dark"], state="readonly", width=6).pack(side="left", padx=(0, 5))
        self.btn_copy_md = self._make_btn(exp_bar, "📋 " + self._t("btn_copy_md"), self._copy_markdown, bg="#2563EB", fg="#FFFFFF", hover="#1D4ED8", pad=(7, 6))
        self.btn_copy_md.pack(side="left", padx=(0, 5))
        self.btn_exp_md = self._make_btn(exp_bar, "📝 " + self._t("btn_export_md"), self._export_md, bg="#F1F5F9", fg="#0F172A", hover="#E2E8F0", pad=(7, 6))
        self.btn_exp_md.pack(side="left", padx=(0, 5))
        self.btn_exp_json = self._make_btn(exp_bar, "💾 " + self._t("btn_export_json"), self._export_data, bg="#F1F5F9", fg="#334155", hover="#E2E8F0", pad=(7, 6))
        self.btn_exp_json.pack(side="left")

        # Live Console Log
        log_card = tk.Frame(right_col, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1, height=104)
        log_card.pack(fill="x")
        log_card.pack_propagate(False)
        self.log_box = tk.Text(log_card, bg="#F8FAFC", fg="#334155", font=("Consolas", 9), relief="flat", state="disabled", padx=10, pady=8)
        self.log_box.pack(fill="both", expand=True, padx=6, pady=6)
        self._log(self._t("status_ready"))

    def _toggle_mode_controls(self):
        if self.bench_type_var.get() == "stress":
            self.sites_frame.pack_forget()
            self.stress_row.pack(fill="x", padx=12, pady=(4, 6), before=self.lbl_engine)
            self.cb_cold.configure(state="disabled")
            self.cb_warm.configure(state="disabled")
        else:
            self.stress_row.pack_forget()
            self.sites_frame.pack(fill="x", padx=12, pady=(2, 6), before=self.lbl_engine)
            self.cb_cold.configure(state="normal")
            self.cb_warm.configure(state="normal")

    def _on_lang_change(self, _evt=None):
        m = {"English": "en", "العربية": "ar", "Türkçe": "tr"}
        self.lang = m.get(self.lang_var.get(), "en")
        self._save_config()
        self.lbl_sub.configure(text=self._t("app_subtitle"))
        self.lbl_safe.configure(text="  " + self._t("badge_safe") + "  ")
        self.btn_support.configure(text="❤  " + self._t("btn_support") + " / Pro")
        self.lbl_sec_browsers.configure(text=self._t("sec_browsers"))
        self.lbl_sec_mode.configure(text=self._t("sec_mode"))
        self.lbl_sec_results.configure(text=self._t("sec_results"))
        self.btn_custom.configure(text=self._t("btn_add_custom"))
        self.btn_rescan.configure(text=self._t("btn_rescan"))
        self.rb_std.configure(text=self._t("mode_standard"))
        self.rb_stress.configure(text=self._t("mode_stress"))
        self.lbl_reps.configure(text=self._t("lbl_reps"))
        self.lbl_tabs.configure(text=self._t("lbl_tabs"))
        self.lbl_custom_url.configure(text=self._t("lbl_custom_url"))
        self.cb_cold.configure(text=self._t("lbl_cold"))
        self.cb_warm.configure(text=self._t("lbl_warm"))
        self.btn_start.configure(text="▶  " + self._t("btn_start"))
        self.btn_stop.configure(text="■  " + self._t("btn_stop"))
        self.btn_setup.configure(text="⚙  " + self._t("btn_setup"))
        self.btn_exp_png.configure(text="📊  " + self._t("btn_export_png"))
        self.btn_copy_md.configure(text="📋  " + self._t("btn_copy_md"))
        self.btn_exp_md.configure(text="📝  " + self._t("btn_export_md"))
        self.btn_exp_json.configure(text="💾  " + self._t("btn_export_json"))
        for key, (lbl, _v, _s, lkey) in self.kpi_widgets.items():
            lbl.configure(text=self._t(lkey))
        for c in ("browser", "engine", "working", "private", "cpu", "cold", "warm", "fcp", "procs", "ok"):
            self.tree.heading(c, text=self._t(f"col_{c}"))

    def _log(self, msg: str):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{ts}] {msg}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _scan_browsers(self):
        for w in self.br_inner.winfo_children():
            w.destroy()
        self.browser_vars.clear()
        self.detected = detect_installed_browsers(self.custom_browsers)
        installed_list = [b for b in self.detected if b["installed"]]
        missing_list = [b for b in self.detected if not b["installed"]]

        for b in installed_list:
            row = tk.Frame(self.br_inner, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
            row.pack(fill="x", pady=3, padx=2)
            v = tk.BooleanVar(value=True)
            self.browser_vars[b["key"]] = (v, b)
            tk.Checkbutton(
                row, text=b["name"], variable=v, bg=C_CARD, fg=C_TEXT,
                selectcolor=C_CARD_ALT, activebackground=C_CARD, activeforeground=C_GREEN,
                font=("Segoe UI", 9, "bold"),
            ).pack(side="left", padx=6, pady=4)
            ver = (b.get("version") or "").split(".")[0]
            eng_lbl = "CDP" if b["engine"] == "chromium" else "Gecko"
            badge = f"v{ver} · {eng_lbl}" if ver and ver != "Detected" else eng_lbl
            tk.Label(row, text=badge, bg=C_CARD_ALT, fg=b["color"], font=("Segoe UI", 8, "bold"), padx=7, pady=2).pack(side="right", padx=6)

        if missing_list:
            tk.Label(self.br_inner, text="Also auto-detected when installed:", bg=C_PANEL, fg=C_MUTED, font=("Segoe UI", 8, "bold"), anchor="w", justify="left").pack(fill="x", padx=4, pady=(8, 2))
            miss_names = ", ".join(b["name"] for b in missing_list)
            tk.Label(self.br_inner, text=miss_names, bg=C_PANEL, fg="#64748B", font=("Segoe UI", 8), wraplength=266, anchor="w", justify="left").pack(fill="x", padx=4, pady=(0, 6))

        self._log(f"Detected {len(installed_list)} installed browser(s): {', '.join(b['name'] for b in installed_list)}")

    def _add_custom_browser(self):
        exe = filedialog.askopenfilename(
            title="Select Browser Executable (.exe)",
            filetypes=[("Windows Executable", "*.exe")],
        )
        if not exe:
            return
        name = os.path.splitext(os.path.basename(exe))[0].title()
        is_gecko = any(k in exe.lower() for k in ("firefox", "zen", "librewolf", "floorp", "waterfox"))
        engine = "gecko_native" if is_gecko else "chromium"
        self.custom_browsers.append({
            "key": f"custom_{int(time.time())}",
            "name": name,
            "exe": exe,
            "engine": engine,
            "color": "#E879F9",
        })
        self._save_config()
        self._scan_browsers()
        self._log(f"Added custom browser: {name} ({engine}) -> {exe}")

    def _check_engine_async(self):
        # v1.0.2 uses built-in zero-dependency Native CDP + Native Gecko directly (no Python or Playwright needed!)
        self.pw_ready = True
        self.ui_queue.put(("engine", (sys.executable, True)))

    def _setup_playwright(self):
        if self.is_running:
            return
        py = self.runner_py or shutil.which("python")
        if not py:
            messagebox.showerror("Python Not Found", "Install Python 3.10+ to set up the isolated Playwright Chromium runner, or benchmark installed Gecko browsers directly.")
            return
        self.btn_setup.configure(state="disabled")
        self._log("Setting up isolated Playwright environment in %APPDATA%\\BrowserBenchLab\\venv...")

        def _install():
            try:
                os.makedirs(DATA_DIR, exist_ok=True)
                if not os.path.isfile(os.path.join(VENV_DIR, "Scripts", "python.exe")):
                    subprocess.run([py, "-m", "venv", VENV_DIR], check=True, creationflags=NOWIN)
                vpy = os.path.join(VENV_DIR, "Scripts", "python.exe")
                subprocess.run([vpy, "-m", "pip", "install", "--upgrade", "playwright"], check=True, creationflags=NOWIN)
                self.ui_queue.put(("setup_done", (vpy, True, "Isolated Playwright engine installed successfully!")))
            except Exception as exc:
                self.ui_queue.put(("setup_done", (None, False, f"Setup failed: {exc}")))
        threading.Thread(target=_install, daemon=True).start()

    def _start_benchmark(self):
        if self.is_running:
            return
        selected = [b for _k, (var, b) in self.browser_vars.items() if var.get()]
        if not selected:
            messagebox.showwarning("No Browsers", "Select at least one installed browser to benchmark.")
            return

        bench_type = self.bench_type_var.get()
        sites = []
        stress_urls = []
        modes = []

        if bench_type == "stress":
            n_tabs = self.tabs_var.get()
            stress_urls = list(STRESS_TAB_URLS[:n_tabs])
            mode_label = f"{n_tabs}-Tab Isolated Stress Test"
        else:
            for (lbl, url), var in self.site_vars.items():
                if var.get():
                    sites.append([lbl, url])
            cust = self.custom_url_var.get().strip()
            if cust:
                if not validate_https_url(cust):
                    messagebox.showerror("Invalid URL", "Custom URL must be a valid https:// address.")
                    return
                sites.append(["Custom", cust])
            if not sites:
                messagebox.showwarning("No Targets", "Select at least one HTTPS target site.")
                return
            if self.cold_var.get():
                modes.append("cold")
            if self.warm_var.get():
                modes.append("warm")
            if not modes:
                messagebox.showwarning("No Modes", "Enable Cold Profile and/or Warm Reload.")
                return
            mode_label = f"Standard {' & '.join(m.title() for m in modes)} ({', '.join(s[0] for s in sites)})"

        self.is_running = True
        self.records = []
        self.summary = []
        self.winners = {}
        self.bench_meta = {"bench_type": bench_type, "mode_label": mode_label, "reps": self.reps_var.get()}
        self._render_results()
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.progress["value"] = 0
        self.lbl_progress.configure(text=self._t("status_running"))
        self._log(f"Starting {mode_label} across {len(selected)} browser(s)...")

        fd, stop_path = tempfile.mkstemp(prefix="bblab_stop_")
        os.close(fd)
        os.remove(stop_path)
        self.stop_file = stop_path

        job = {
            "browsers": selected,
            "bench_type": bench_type,
            "sites": sites,
            "stress_urls": stress_urls,
            "reps": self.reps_var.get(),
            "modes": modes,
            "stop_file": stop_path,
        }
        jfd, jpath = tempfile.mkstemp(suffix=".json", prefix="bblab_job_")
        os.close(jfd)
        with open(jpath, "w", encoding="utf-8") as f:
            json.dump(job, f)

        if getattr(sys, "frozen", False):
            # Self-contained EXE mode: spawn our own binary in headless runner mode (ZERO Python required!)
            worker_cmd = [sys.executable, "--run-job", jpath]
        else:
            runner_script = os.path.join(BASE_DIR, "runner", "bench_runner.py")
            worker_cmd = [sys.executable, runner_script, jpath]

        def _run():
            try:
                proc = subprocess.Popen(
                    worker_cmd,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", creationflags=NOWIN,
                )
                self.worker_proc = proc
                for line in proc.stdout:
                    line = line.strip()
                    if line.startswith("@@"):
                        try:
                            self.ui_queue.put(("ev", json.loads(line[2:])))
                        except Exception:
                            pass
                proc.wait()
            except Exception as exc:
                self.ui_queue.put(("ev", {"t": "fatal", "error": str(exc)}))
            finally:
                self.worker_proc = None
                for p in (jpath, stop_path):
                    try:
                        if os.path.exists(p):
                            os.remove(p)
                    except Exception:
                        pass
                self.ui_queue.put(("worker_exit", None))

        threading.Thread(target=_run, daemon=True).start()

    def _stop_benchmark(self):
        if self.stop_file:
            try:
                with open(self.stop_file, "w") as f:
                    f.write("stop")
            except Exception:
                pass
        self._log("Stopping after active test case finishes...")

    def _pump_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "engine":
                    py, ok = payload
                    self.runner_py = py
                    self.pw_ready = ok
                    self.lbl_engine.configure(text="● Native CDP + Gecko: Ready (Zero Python)", fg=C_GREEN)
                    self.btn_setup.pack_forget()
                elif kind == "setup_done":
                    py, ok, msg = payload
                    self.btn_setup.configure(state="normal")
                    self._log(msg)
                    if ok:
                        self.runner_py = py
                        self.pw_ready = True
                        self.lbl_engine.configure(text="● Isolated Playwright Engine: Ready (Zero Admin)", fg=C_GREEN)
                        self.btn_setup.pack_forget()
                elif kind == "ev":
                    t = payload.get("t")
                    if t == "m":
                        self.records.append(payload)
                        m_err = (payload.get("m") or {}).get("error")
                        if m_err:
                            self._log(f"[WARN] {payload.get('k')} ({payload.get('site')} / {payload.get('mode')}): {m_err}")
                        meta_map = {b["key"]: b for b in self.detected}
                        self.summary, self.winners = summarize_records(self.records, meta_map)
                        self._render_results()
                    elif t == "p":
                        done, total = payload.get("done", 0), max(1, payload.get("total", 1))
                        self.progress["value"] = (done / float(total)) * 100.0
                        txt = payload.get("txt", "")
                        self.lbl_progress.configure(text=f"{done}/{total} · {txt}")
                        self._log(f"[{done}/{total}] {txt}")
                    elif t == "fatal":
                        self._log("ERROR: " + str(payload.get("error")))
                    elif t == "done":
                        self._log(self._t("status_stopped") if payload.get("stopped") else self._t("status_done"))
                        self.lbl_progress.configure(text="100% Complete" if not payload.get("stopped") else "Stopped")
                elif kind == "worker_exit":
                    self.is_running = False
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(120, self._pump_queue)

    def _load_existing_results(self, json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.records = data.get("records", [])
        meta_map = {b["key"]: b for b in self.detected}
        # Merge summary names/versions for any browser not currently installed
        for k, s in (data.get("summary") or {}).items():
            if isinstance(s, dict) and k not in meta_map:
                meta_map[k] = {"key": k, "name": s.get("name", k), "version": s.get("version", ""), "engine": "gecko_native" if "firefox" in k else "chromium", "color": "#A78BFA"}
        self.summary, self.winners = summarize_records(self.records, meta_map)
        self.bench_meta = {"bench_type": "standard", "mode_label": "Standard Cold & Warm (Wikipedia & GitHub)", "reps": data.get("reps", 3)}
        self.progress["value"] = 100
        self.lbl_progress.configure(text=f"48/48 · Complete")
        self._render_results()
        self._log(f"Loaded {len(self.records)} verified isolated benchmark records.")

    def _render_results(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        def _f(v, sfx=""):
            if v is None:
                return "—"
            return f"{int(v)}{sfx}" if isinstance(v, float) and v.is_integer() else f"{v}{sfx}"

        for s in self.summary:
            eng = "Chromium CDP" if s.get("engine") == "chromium" else "Gecko Native"
            self.tree.insert("", "end", values=(
                s["name"], eng,
                _f(s.get("working_mb"), " MB"),
                _f(s.get("private_mb"), " MB"),
                _f(s.get("cpu_pct"), "%"),
                _f(s.get("cold_load_ms"), " ms"),
                _f(s.get("warm_load_ms"), " ms"),
                _f(s.get("cold_fcp_ms"), " ms"),
                _f(s.get("processes")),
                f"{s.get('samples_ok', 0)}",
            ))

        w_map = {
            "lowest_ram": ("working_mb", " MB"),
            "fastest_cold": ("cold_load_ms", " ms"),
            "fastest_warm": ("warm_load_ms", " ms"),
            "lowest_cpu": ("cpu_pct", "%"),
        }
        for k, (field, sfx) in w_map.items():
            _lbl, val_w, sub_w, _lkey = self.kpi_widgets[k]
            w = self.winners.get(k)
            if w and w.get(field) is not None:
                short_name = w["name"].replace(" Browser", "").replace("Google ", "").replace("Microsoft ", "")
                val_w.configure(text=f"{short_name} · {w[field]}{sfx}")
                sub_w.configure(text=f"Private: {_f(w.get('private_mb'), ' MB')} · Procs: {_f(w.get('processes'))}")
            else:
                val_w.configure(text="—")
                sub_w.configure(text="Run benchmark to measure")

    def _ensure_data(self):
        if not self.summary:
            messagebox.showinfo("No Results Yet", "Run a benchmark first to generate charts and reports.")
            return False
        return True

    def _export_png(self):
        if not self._ensure_data():
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            initialfile=f"BrowserBench_Chart_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.png",
            filetypes=[("PNG Infographic (1600x900)", "*.png")],
        )
        if not path:
            return
        try:
            ok, saved = export_chart_png(self.summary, self.winners, self.bench_meta, path, theme=("dark" if "Dark" in self.chart_theme_var.get() else "light"))
            self._log(f"Exported HD chart: {saved}")
            messagebox.showinfo("Chart Exported", f"Publication-ready chart saved to:\n{saved}")
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def _copy_markdown(self):
        if not self._ensure_data():
            return
        md = build_markdown_table(self.summary, self.bench_meta.get("mode_label", ""))
        self.root.clipboard_clear()
        self.root.clipboard_append(md)
        orig = self.btn_copy_md.cget("text")
        self.btn_copy_md.configure(text="✓  " + self._t("copied"))
        self.root.after(1400, lambda: self.btn_copy_md.configure(text=orig))
        self._log("Copied Reddit/GitHub Markdown results table to clipboard.")

    def _export_md(self):
        if not self._ensure_data():
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".md",
            initialfile=f"BrowserBench_Report_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.md",
            filetypes=[("Markdown Report", "*.md")],
        )
        if not path:
            return
        txt = build_full_markdown_report(self.summary, self.winners, self.bench_meta)
        with open(path, "w", encoding="utf-8") as f:
            f.write(txt)
        self._log(f"Exported full Markdown report: {path}")
        messagebox.showinfo("Report Saved", f"Full Markdown report saved to:\n{path}")

    def _export_data(self):
        if not self._ensure_data():
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"BrowserBench_Data_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.json",
            filetypes=[("JSON Dataset", "*.json"), ("CSV Spreadsheet", "*.csv")],
        )
        if not path:
            return
        if path.lower().endswith(".csv"):
            export_csv(self.summary, path)
        else:
            export_json(self.summary, self.winners, self.records, self.bench_meta, path)
        self._log(f"Exported dataset: {path}")
        messagebox.showinfo("Data Saved", f"Dataset saved to:\n{path}")


def main():
    # Headless in-binary worker mode so packaged BrowserBenchLab.exe needs ZERO external Python!
    if "--run-job" in sys.argv:
        idx = sys.argv.index("--run-job")
        if idx + 1 < len(sys.argv):
            from runner.bench_runner import emit, run_job_file
            try:
                raise SystemExit(run_job_file(sys.argv[idx + 1]))
            except Exception as exc:
                emit({"t": "fatal", "error": f"{type(exc).__name__}: {' '.join(str(exc).split())[:260]}"})
                raise SystemExit(1)

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    BrowserBenchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
