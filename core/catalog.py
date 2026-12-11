# -*- coding: utf-8 -*-
"""Browser catalog, auto-detection, HTTPS validation, and statistical aggregation for BrowserBench Lab."""
from __future__ import annotations

import ctypes
import math
import os
import shutil
import statistics
import subprocess
from urllib.parse import urlsplit

NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

PF = os.environ.get("ProgramFiles", r"C:\Program Files")
PF86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
LOCAL = os.environ.get("LOCALAPPDATA", "")

KNOWN_BROWSERS = (
    {
        "key": "chrome",
        "name": "Google Chrome",
        "engine": "chromium",
        "color": "#10B981",
        "paths": (
            os.path.join(PF, r"Google\Chrome\Application\chrome.exe"),
            os.path.join(PF86, r"Google\Chrome\Application\chrome.exe"),
            os.path.join(LOCAL, r"Google\Chrome\Application\chrome.exe"),
        ),
    },
    {
        "key": "edge",
        "name": "Microsoft Edge",
        "engine": "chromium",
        "color": "#38BDF8",
        "paths": (
            os.path.join(PF86, r"Microsoft\Edge\Application\msedge.exe"),
            os.path.join(PF, r"Microsoft\Edge\Application\msedge.exe"),
        ),
    },
    {
        "key": "brave",
        "name": "Brave Browser",
        "engine": "chromium",
        "color": "#EA580C",
        "paths": (
            os.path.join(PF, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.join(PF86, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.join(LOCAL, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
        ),
    },
    {
        "key": "brave_origin",
        "name": "Brave Origin",
        "engine": "chromium",
        "color": "#D97706",
        "paths": (
            os.path.join(PF, r"BraveSoftware\Brave-Browser-Origin\Application\brave.exe"),
            os.path.join(LOCAL, r"BraveSoftware\Brave-Browser-Origin\Application\brave.exe"),
            os.path.join(PF, r"BraveSoftware\Brave-Origin\Application\brave.exe"),
            os.path.join(LOCAL, r"BraveSoftware\Brave-Origin\Application\brave.exe"),
        ),
    },
    {
        "key": "vivaldi",
        "name": "Vivaldi",
        "engine": "chromium",
        "color": "#EF4444",
        "paths": (
            os.path.join(LOCAL, r"Vivaldi\Application\vivaldi.exe"),
            os.path.join(PF, r"Vivaldi\Application\vivaldi.exe"),
            os.path.join(PF86, r"Vivaldi\Application\vivaldi.exe"),
        ),
    },
    {
        "key": "helium",
        "name": "Helium Browser",
        "engine": "chromium",
        "color": "#22D3EE",
        "paths": (
            os.path.join(LOCAL, r"imput\Helium\Application\chrome.exe"),
            os.path.join(LOCAL, r"imput\Helium\Application\helium.exe"),
            os.path.join(LOCAL, r"Helium\Application\chrome.exe"),
            os.path.join(LOCAL, r"Helium\Application\helium.exe"),
            os.path.join(PF, r"Helium\Application\chrome.exe"),
            os.path.join(PF, r"Helium\Application\helium.exe"),
        ),
    },
    {
        "key": "opera",
        "name": "Opera",
        "engine": "chromium",
        "color": "#FB7185",
        "paths": (
            os.path.join(LOCAL, r"Programs\Opera\opera.exe"),
            os.path.join(PF, r"Opera\opera.exe"),
            os.path.join(PF86, r"Opera\opera.exe"),
        ),
    },
    {
        "key": "opera_gx",
        "name": "Opera GX",
        "engine": "chromium",
        "color": "#F43F5E",
        "paths": (
            os.path.join(LOCAL, r"Programs\Opera GX\opera.exe"),
            os.path.join(PF, r"Opera GX\opera.exe"),
        ),
    },
    {
        "key": "thorium",
        "name": "Thorium",
        "engine": "chromium",
        "color": "#60A5FA",
        "paths": (
            os.path.join(LOCAL, r"Thorium\Application\thorium.exe"),
            os.path.join(PF, r"Thorium\Application\thorium.exe"),
        ),
    },
    {
        "key": "mise",
        "name": "Mise Browser",
        "engine": "chromium",
        "color": "#0EA5E9",
        "paths": (
            os.path.join(LOCAL, r"Programs\mise-browser\Mise Browser.exe"),
            os.path.join(LOCAL, r"Programs\Mise Browser\Mise Browser.exe"),
            os.path.join(PF, r"Mise Browser\Mise Browser.exe"),
        ),
    },
    {
        "key": "firefox_stable",
        "name": "Firefox (Installed)",
        "engine": "gecko_native",
        "color": "#F59E0B",
        "paths": (
            os.path.join(PF, r"Mozilla Firefox\firefox.exe"),
            os.path.join(PF86, r"Mozilla Firefox\firefox.exe"),
            os.path.join(LOCAL, r"Mozilla Firefox\firefox.exe"),
        ),
    },
    {
        "key": "zen",
        "name": "Zen Browser",
        "engine": "gecko_native",
        "color": "#C084FC",
        "paths": (
            os.path.join(PF, r"Zen Browser\zen.exe"),
            os.path.join(LOCAL, r"Zen Browser\zen.exe"),
            os.path.join(LOCAL, r"Programs\Zen Browser\zen.exe"),
        ),
    },
    {
        "key": "librewolf",
        "name": "LibreWolf",
        "engine": "gecko_native",
        "color": "#34D399",
        "paths": (
            os.path.join(PF, r"LibreWolf\librewolf.exe"),
            os.path.join(LOCAL, r"LibreWolf\librewolf.exe"),
        ),
    },
    {
        "key": "floorp",
        "name": "Floorp",
        "engine": "gecko_native",
        "color": "#818CF8",
        "paths": (
            os.path.join(PF, r"Ablaze Floorp\floorp.exe"),
            os.path.join(LOCAL, r"Ablaze Floorp\floorp.exe"),
        ),
    },
)

DEFAULT_STANDARD_SITES = (
    ("Wikipedia", "https://en.wikipedia.org/wiki/Windows_11"),
    ("GitHub", "https://github.com/ecfc2015/BrowserBench-Lab"),
)

STRESS_TAB_URLS = (
    "https://en.wikipedia.org/wiki/Windows_11",
    "https://en.wikipedia.org/wiki/Web_browser",
    "https://en.wikipedia.org/wiki/Python_(programming_language)",
    "https://github.com/explore",
    "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
    "https://developer.mozilla.org/en-US/docs/Web/CSS",
    "https://news.ycombinator.com/",
    "https://www.python.org/",
    "https://docs.python.org/3/",
    "https://archive.org/",
    "https://www.bbc.com/news",
    "https://stackoverflow.com/questions",
    "https://www.w3.org/",
    "https://en.wikipedia.org/wiki/Benchmark_(computing)",
    "https://en.wikipedia.org/wiki/Random-access_memory",
)


def validate_https_url(value: str) -> bool:
    if not isinstance(value, str):
        return False
    candidate = value.strip()
    if not candidate or len(candidate) > 2048 or any(ch.isspace() for ch in candidate):
        return False
    try:
        parts = urlsplit(candidate)
        _ = parts.port
        return bool(
            parts.scheme.lower() == "https"
            and parts.hostname
            and not parts.username
            and not parts.password
            and parts.hostname not in (".", "..")
        )
    except (TypeError, ValueError):
        return False


def get_powershell_exe() -> str:
    sys_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    for candidate in (
        os.path.join(sys_root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
        shutil.which("powershell"),
        shutil.which("pwsh"),
    ):
        if candidate and os.path.isfile(candidate):
            return candidate
    return "powershell.exe"


def _win32_file_version(exe_path: str) -> str:
    """Read FileVersion/ProductVersion directly via Win32 version.dll (zero subprocesses, PATH-independent)."""
    try:
        ver_dll = ctypes.windll.version
        size = ver_dll.GetFileVersionInfoSizeW(exe_path, None)
        if not size:
            return ""
        buf = ctypes.create_string_buffer(size)
        if not ver_dll.GetFileVersionInfoW(exe_path, 0, size, buf):
            return ""

        class VS_FIXEDFILEINFO(ctypes.Structure):
            _fields_ = [
                ("dwSignature", ctypes.c_uint32),
                ("dwStrucVersion", ctypes.c_uint32),
                ("dwFileVersionMS", ctypes.c_uint32),
                ("dwFileVersionLS", ctypes.c_uint32),
                ("dwProductVersionMS", ctypes.c_uint32),
                ("dwProductVersionLS", ctypes.c_uint32),
            ]

        ptr = ctypes.c_void_p()
        length = ctypes.c_uint(0)
        if not ver_dll.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length)) or not ptr.value:
            return ""
        info = ctypes.cast(ptr, ctypes.POINTER(VS_FIXEDFILEINFO)).contents
        ms = info.dwProductVersionMS or info.dwFileVersionMS
        ls = info.dwProductVersionLS or info.dwFileVersionLS
        parts = (ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF)
        if any(parts):
            return f"{parts[0]}.{parts[1]}.{parts[2]}.{parts[3]}" if parts[3] else f"{parts[0]}.{parts[1]}.{parts[2]}"
    except Exception:
        pass
    return ""


def get_exe_version(exe_path: str) -> str:
    if not exe_path or not os.path.isfile(exe_path):
        return ""
    ver = _win32_file_version(exe_path)
    if ver:
        return ver
    try:
        escaped = exe_path.replace("'", "''")
        out = subprocess.check_output(
            [
                get_powershell_exe(), "-NoProfile", "-NonInteractive", "-Command",
                f"(Get-Item '{escaped}').VersionInfo.ProductVersion",
            ],
            text=True, encoding="utf-8", errors="replace", timeout=6,
            creationflags=NOWIN,
        ).strip()
        return out or "Detected"
    except Exception:
        return "Detected"


def detect_installed_browsers(custom_browsers=None):
    found = []
    for item in KNOWN_BROWSERS:
        exe = next((p for p in item["paths"] if p and os.path.isfile(p)), None)
        found.append({
            "key": item["key"],
            "name": item["name"],
            "engine": item["engine"],
            "color": item["color"],
            "exe": exe,
            "installed": bool(exe),
            "version": get_exe_version(exe) if exe else "",
        })
    for idx, cb in enumerate(custom_browsers or []):
        exe = cb.get("exe", "")
        if exe and os.path.isfile(exe):
            found.append({
                "key": cb.get("key") or f"custom_{idx}",
                "name": cb.get("name") or os.path.splitext(os.path.basename(exe))[0],
                "engine": cb.get("engine") or "chromium",
                "color": cb.get("color") or "#E879F9",
                "exe": exe,
                "installed": True,
                "version": get_exe_version(exe),
                "custom": True,
            })
    return found


def median_value(values):
    cleaned = []
    for val in values:
        try:
            num = float(val)
            if math.isfinite(num) and num >= 0:
                cleaned.append(num)
        except (TypeError, ValueError, OverflowError):
            continue
    return round(statistics.median(cleaned), 1) if cleaned else None


def summarize_records(records, browser_meta_map):
    """Aggregate raw runner records into per-browser statistical medians & KPI winners."""
    by_browser = {}
    for rec in records:
        if rec.get("t") != "m":
            continue
        k = rec.get("k")
        m = rec.get("m") or {}
        bucket = by_browser.setdefault(k, {"all": [], "cold": [], "warm": [], "stress": [], "errors": 0})
        if m.get("error") or m.get("blocked"):
            bucket["errors"] += 1
            continue
        bucket["all"].append(m)
        mode = rec.get("mode", "cold")
        if mode in bucket:
            bucket[mode].append(m)

    summary = []
    for k, b in by_browser.items():
        meta = browser_meta_map.get(k, {})
        rows = b["all"]
        cold = b["cold"]
        warm = b["warm"]
        stress = b["stress"]
        entry = {
            "key": k,
            "name": meta.get("name", k),
            "version": meta.get("version", ""),
            "engine": meta.get("engine", "chromium"),
            "color": meta.get("color", "#10B981"),
            "samples_ok": len(rows),
            "samples_err": b["errors"],
            "cold_ttfb_ms": median_value([r.get("ttfb") for r in cold]),
            "cold_fcp_ms": median_value([r.get("fcp") for r in cold]),
            "cold_load_ms": median_value([r.get("load") for r in cold]),
            "warm_load_ms": median_value([r.get("load") for r in warm]),
            "stress_tabs": median_value([r.get("tab_count") for r in stress]),
            "stress_load_ms": median_value([r.get("load") for r in stress]),
            "working_mb": median_value([r.get("working_mb") for r in rows]),
            "private_mb": median_value([r.get("private_mb") for r in rows]),
            "cpu_pct": median_value([r.get("cpu_percent") for r in rows]),
            "processes": median_value([r.get("process_count") for r in rows]),
        }
        summary.append(entry)

    # Sort cleanly by lowest Working Set RAM (or cold load if RAM unavailable)
    summary.sort(key=lambda x: (
        x["working_mb"] if x["working_mb"] is not None else 10**9,
        x["cold_load_ms"] if x["cold_load_ms"] is not None else 10**9,
    ))

    def _winner(field):
        valid = [s for s in summary if s.get(field) is not None and s["samples_ok"] > 0]
        return min(valid, key=lambda s: s[field]) if valid else None

    winners = {
        "lowest_ram": _winner("working_mb"),
        "lowest_private": _winner("private_mb"),
        "fastest_cold": _winner("cold_load_ms"),
        "fastest_warm": _winner("warm_load_ms"),
        "lowest_cpu": _winner("cpu_pct"),
    }
    return summary, winners
