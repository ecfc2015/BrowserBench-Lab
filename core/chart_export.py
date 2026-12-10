# -*- coding: utf-8 -*-
"""1-Click Publication Chart (HD PNG / HTML), Markdown Report, CSV & JSON Exporter for BrowserBench Lab."""
from __future__ import annotations

import csv
import datetime
import json
import math
import os
import platform
import shutil
import subprocess
import tempfile

NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

HEADLESS_BROWSERS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
)


def _fmt(val, suffix=""):
    if val is None:
        return "—"
    if isinstance(val, float) and val.is_integer():
        return f"{int(val)}{suffix}"
    return f"{val}{suffix}"


def _nice_ceil(val, step):
    if not val or val <= 0:
        return step * 4
    return int(math.ceil(val / float(step)) * step)


def build_markdown_table(summary, meta_note=""):
    lines = []
    lines.append("| Browser | Version | Engine | Working RAM (MB) | Private RAM (MB) | CPU % | Cold Load (ms) | Warm Load (ms) | Cold FCP (ms) | Procs |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for s in summary:
        ver = (s.get("version") or "—").split()[0]
        eng = "Chromium CDP" if s.get("engine") == "chromium" else "Gecko Native"
        lines.append(
            f"| **{s['name']}** | `{ver}` | {eng} | "
            f"{_fmt(s.get('working_mb'))} | {_fmt(s.get('private_mb'))} | "
            f"{_fmt(s.get('cpu_pct'), '%')} | {_fmt(s.get('cold_load_ms'))} | "
            f"{_fmt(s.get('warm_load_ms'))} | {_fmt(s.get('cold_fcp_ms'))} | {_fmt(s.get('processes'))} |"
        )
    if meta_note:
        lines.append("")
        lines.append(f"*{meta_note}*")
    lines.append("")
    lines.append("*Generated with [BrowserBench Lab](https://github.com/ecfc2015/BrowserBench-Lab) (Zero-Admin, Isolated Clean Profiles, MIT Open Source).*")
    return "\n".join(lines)


def build_full_markdown_report(summary, winners, bench_meta):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    mode_lbl = bench_meta.get("mode_label", "Standard Cold & Warm")
    total_ok = sum(s.get("samples_ok", 0) for s in summary)
    total_err = sum(s.get("samples_err", 0) for s in summary)

    lines = [
        f"# BrowserBench Lab — Isolated Windows Browser Benchmark Report",
        "",
        f"> **Date:** `{ts}` · **OS:** `{platform.platform()}` · **Mode:** `{mode_lbl}` · **Runs:** `{total_ok}` succeeded (`{total_err}` errors)  ",
        f"> **Methodology:** Fresh isolated temporary profile per run, zero extensions, zero personal profile access, non-concurrent execution, statistical medians.",
        "",
        "## Executive Summary",
        "",
        build_markdown_table(summary),
        "",
        "## Key Winners",
        "",
    ]
    if winners.get("lowest_ram"):
        w = winners["lowest_ram"]
        lines.append(f"- **Lowest Working RAM:** **{w['name']}** (`{w['working_mb']} MB` Working / `{_fmt(w.get('private_mb'))} MB` Private)")
    if winners.get("lowest_cpu"):
        w = winners["lowest_cpu"]
        lines.append(f"- **Lowest CPU Share:** **{w['name']}** (`{w['cpu_pct']}%`)")
    if winners.get("fastest_cold"):
        w = winners["fastest_cold"]
        lines.append(f"- **Fastest Cold Load:** **{w['name']}** (`{w['cold_load_ms']} ms`)")
    if winners.get("fastest_warm"):
        w = winners["fastest_warm"]
        lines.append(f"- **Fastest Warm Reload:** **{w['name']}** (`{w['warm_load_ms']} ms`)")
    lines.append("")
    lines.append("---")
    lines.append("Reproduce this benchmark yourself for free (zero admin rights required): https://github.com/ecfc2015/BrowserBench-Lab")
    return "\n".join(lines)


def export_csv(summary, out_path):
    fields = [
        "name", "version", "engine", "samples_ok", "samples_err",
        "working_mb", "private_mb", "cpu_pct", "processes",
        "cold_ttfb_ms", "cold_fcp_ms", "cold_load_ms", "warm_load_ms", "stress_tabs",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in summary:
            w.writerow(row)


def export_json(summary, winners, records, bench_meta, out_path):
    payload = {
        "tool": "BrowserBench Lab v1.0.1",
        "timestamp": datetime.datetime.now().isoformat(),
        "os": platform.platform(),
        "meta": bench_meta,
        "winners": {k: (v["name"] if v else None) for k, v in winners.items()},
        "summary": summary,
        "records": records,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def build_chart_html(summary, winners, bench_meta, theme="light"):
    """Build pixel-exact linear-scale 1600x900 publication chart HTML (Pure Light default or Dark)."""
    mode_lbl = bench_meta.get("mode_label", "Isolated Clean-Profile Benchmark")
    total_ok = sum(s.get("samples_ok", 0) for s in summary)
    is_stress = bench_meta.get("bench_type") == "stress"
    is_light = theme != "dark"

    ram_vals = [x for s in summary for x in (s.get("working_mb"), s.get("private_mb")) if isinstance(x, (int, float))]
    max_ram = _nice_ceil(max(ram_vals) if ram_vals else 500, 100)
    if max_ram < 400:
        max_ram = 400

    if is_stress:
        right_vals = [s.get("cpu_pct") for s in summary if isinstance(s.get("cpu_pct"), (int, float))]
        max_right = _nice_ceil(max(right_vals) if right_vals else 16, 4)
        if max_right < 12:
            max_right = 12
    else:
        lat_vals = [x for s in summary for x in (s.get("cold_load_ms"), s.get("warm_load_ms")) if isinstance(x, (int, float))]
        max_right = _nice_ceil(max(lat_vals) if lat_vals else 2000, 400)
        if max_right < 1200:
            max_right = 1200

    ram_ticks = [int(max_ram * i / 4) for i in range(5)]
    right_ticks = [int(max_right * i / 4) for i in range(5)]

    # Fit cleanly for up to 7 browsers
    shown = summary[:7]
    compact = len(shown) >= 5

    ram_rows = ""
    right_rows = ""
    for s in shown:
        color = s.get("color") or "#10B981"
        ver = (s.get("version") or "").split(".")[0]
        ver_tag = f"v{ver}" if ver and ver != "Detected" else ""
        w_mb = s.get("working_mb") or 0.0
        p_mb = s.get("private_mb") or 0.0
        w_pct = min(100.0, (w_mb / max_ram) * 100.0)
        p_pct = min(100.0, (p_mb / max_ram) * 100.0)
        procs = f"{int(s['processes'])} procs" if s.get("processes") is not None else ""
        cpu = f"CPU {s['cpu_pct']}%" if s.get("cpu_pct") is not None else ""
        pill = " · ".join(x for x in (cpu, procs) if x)

        ram_rows += f"""
        <div class="group">
          <div class="g-title"><span>{s['name']} <small>{ver_tag}</small></span><span class="pill">{pill}</span></div>
          <div class="bar-line">
            <span class="blbl">Working</span>
            <div class="track"><div class="fill" style="width:{w_pct:.2f}%; background:{color};"></div></div>
            <span class="bnum" style="color:{color}">{_fmt(s.get('working_mb'), ' MB')}</span>
          </div>
          <div class="bar-line">
            <span class="blbl">Private</span>
            <div class="track"><div class="fill fill-dim" style="width:{p_pct:.2f}%; background:{color};"></div></div>
            <span class="bnum">{_fmt(s.get('private_mb'), ' MB')}</span>
          </div>
        </div>"""

        if is_stress:
            c_pct_val = s.get("cpu_pct") or 0.0
            c_bar = min(100.0, (c_pct_val / max_right) * 100.0)
            load_pill = (
                f"Total load {round(s['stress_load_ms'] / 1000.0, 2)}s"
                if s.get("stress_load_ms") is not None
                else "Native Gecko (settled)"
            )
            tabs_lbl = f"{int(s['stress_tabs'])} tabs · {int(s.get('processes') or 0)} procs"
            right_rows += f"""
            <div class="group">
              <div class="g-title"><span>{s['name']} <small>{tabs_lbl}</small></span><span class="pill">{load_pill}</span></div>
              <div class="bar-line">
                <span class="blbl">CPU %</span>
                <div class="track"><div class="fill" style="width:{c_bar:.2f}%; background:{color};"></div></div>
                <span class="bnum" style="color:{color}">{_fmt(s.get('cpu_pct'), '%')}</span>
              </div>
            </div>"""
        else:
            c_ms = s.get("cold_load_ms") or 0.0
            wm_ms = s.get("warm_load_ms") or 0.0
            c_bar = min(100.0, (c_ms / max_right) * 100.0)
            wm_bar = min(100.0, (wm_ms / max_right) * 100.0)
            fcp_txt = f"FCP {s['cold_fcp_ms']:.0f} ms" if s.get("cold_fcp_ms") is not None else "Native Gecko"
            ttfb_txt = f"TTFB {s['cold_ttfb_ms']:.0f} ms" if s.get("cold_ttfb_ms") is not None else "Process Tree"
            right_rows += f"""
            <div class="group">
              <div class="g-title"><span>{s['name']} <small>{fcp_txt}</small></span><span class="pill">{ttfb_txt}</span></div>
              <div class="bar-line">
                <span class="blbl">Cold</span>
                <div class="track"><div class="fill" style="width:{c_bar:.2f}%; background:{color};"></div></div>
                <span class="bnum" style="color:{color}">{_fmt(s.get('cold_load_ms'), ' ms')}</span>
              </div>
              <div class="bar-line">
                <span class="blbl">Warm</span>
                <div class="track"><div class="fill fill-dim" style="width:{wm_bar:.2f}%; background:{color};"></div></div>
                <span class="bnum">{_fmt(s.get('warm_load_ms'), ' ms')}</span>
              </div>
            </div>"""

    w_ram = winners.get("lowest_ram")
    w_cold = winners.get("fastest_cold")
    w_warm = winners.get("fastest_warm")
    w_cpu = winners.get("lowest_cpu")

    k1_title = f"{w_ram['name']} — {w_ram['working_mb']} MB" if w_ram else "—"
    k1_sub = f"{_fmt(w_ram.get('private_mb'), ' MB')} Private · {_fmt(w_ram.get('cpu_pct'), '%')} CPU" if w_ram else ""
    k2_lbl = "LOWEST CPU SHARE" if is_stress else "FASTEST COLD LOAD"
    k2_w = w_cpu if is_stress else w_cold
    k2_title = (f"{k2_w['name']} — {k2_w['cpu_pct']}%" if is_stress else f"{k2_w['name']} — {k2_w['cold_load_ms']} ms") if k2_w else "—"
    k2_sub = f"{_fmt(k2_w.get('working_mb'), ' MB')} Working · {_fmt(k2_w.get('processes'))} processes" if k2_w else ""
    k3_lbl = "LOWEST PRIVATE RAM" if is_stress else "FASTEST WARM RELOAD"
    k3_w = winners.get("lowest_private") if is_stress else w_warm
    k3_title = (f"{k3_w['name']} — {k3_w['private_mb']} MB" if is_stress else f"{k3_w['name']} — {k3_w['warm_load_ms']} ms") if k3_w else "—"
    k3_sub = f"{_fmt(k3_w.get('working_mb'), ' MB')} Working · {_fmt(k3_w.get('cpu_pct'), '%')} CPU" if k3_w else ""

    right_title = f"Median CPU Share — Exact Linear Scale (0–{max_right}%)" if is_stress else f"Page Load Latency — Exact Linear Scale (0–{max_right:,} ms)"
    right_sub = "10 simultaneous live tabs · Process count & total load time shown per browser · Lower is better" if is_stress else "Separate bars: Cold Profile Load (top) vs Warm Reload (bottom) · Lower is better"
    right_unit = "%" if is_stress else " ms"

    if is_light:
        bg_css = "radial-gradient(circle at 12% 14%, rgba(16,185,129,0.10), transparent 44%), radial-gradient(circle at 88% 84%, rgba(37,99,235,0.09), transparent 48%), linear-gradient(145deg, #F8FAFC 0%, #F1F5F9 55%, #EEF2F7 100%)"
        fg_main, fg_sub, fg_lbl = "#0F172A", "#475569", "#334155"
        card_bg, card_bdr = "#FFFFFF", "#CBD5E1"
        track_bg, grid_line = "#E2E8F0", "rgba(15,23,42,0.10)"
        pill_bg, pill_fg = "#F1F5F9", "#334155"
        meta_bg, meta_fg, meta_bdr = "#ECFDF5", "#047857", "#10B981"
        shadow_css = "0 8px 24px rgba(15,23,42,0.06)"
        accent_h1 = "#059669"
    else:
        bg_css = "radial-gradient(circle at 18% 18%, rgba(16,185,129,0.20), transparent 45%), radial-gradient(circle at 82% 80%, rgba(56,189,248,0.18), transparent 48%), linear-gradient(145deg, #060B14 0%, #0B1324 55%, #07101E 100%)"
        fg_main, fg_sub, fg_lbl = "#F8FAFC", "#94A3B8", "#CBD5E1"
        card_bg, card_bdr = "rgba(15,23,42,0.88)", "rgba(148,163,184,0.22)"
        track_bg, grid_line = "rgba(30,41,59,0.95)", "rgba(148,163,184,0.16)"
        pill_bg, pill_fg = "rgba(30,41,59,0.95)", "#CBD5E1"
        meta_bg, meta_fg, meta_bdr = "rgba(16,185,129,0.14)", "#34D399", "rgba(16,185,129,0.55)"
        shadow_css = "none"
        accent_h1 = "#10B981"

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      width: 1600px; height: 900px; overflow: hidden;
      font-family: 'Segoe UI', system-ui, sans-serif; color: {fg_main};
      background: {bg_css};
      padding: 36px 52px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .top {{ display: flex; justify-content: space-between; align-items: center; }}
    h1 {{ font-size: 36px; font-weight: 900; letter-spacing: -0.5px; color: {fg_main}; }}
    h1 span {{ color: {accent_h1}; }}
    .sub {{ font-size: 16px; color: {fg_sub}; margin-top: 3px; }}
    .meta-pill {{
      background: {meta_bg}; border: 1.5px solid {meta_bdr};
      border-radius: 999px; padding: 9px 20px; font-size: 15px; font-weight: 700; color: {meta_fg};
    }}
    .kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-top: 16px; }}
    .kpi {{ background: {card_bg}; border: 1.5px solid {card_bdr}; border-radius: 15px; padding: 14px 20px; box-shadow: {shadow_css}; }}
    .kpi-lbl {{ font-size: 12px; font-weight: 800; letter-spacing: 0.9px; color: {fg_sub}; text-transform: uppercase; }}
    .kpi-val {{ font-size: 24px; font-weight: 900; margin-top: 4px; }}
    .kpi-note {{ font-size: 13px; color: {fg_lbl}; margin-top: 3px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-top: 16px; flex: 1; }}
    .card {{
      background: {card_bg}; border: 1.5px solid {card_bdr}; box-shadow: {shadow_css};
      border-radius: 18px; padding: 20px 24px 16px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .card h2 {{ font-size: 20px; font-weight: 800; margin-bottom: 2px; color: {fg_main}; }}
    .card-sub {{ font-size: 13px; color: {fg_sub}; margin-bottom: 10px; }}
    .group {{ margin-bottom: {'8px' if compact else '13px'}; }}
    .g-title {{ display: flex; justify-content: space-between; align-items: center; font-size: {'14px' if compact else '16px'}; font-weight: 700; color: {fg_main}; margin-bottom: 4px; }}
    .g-title small {{ font-size: 12px; color: {fg_sub}; font-weight: 600; margin-left: 4px; }}
    .pill {{ font-size: 11px; color: {pill_fg}; background: {pill_bg}; padding: 2px 9px; border-radius: 999px; border: 1px solid {card_bdr}; font-weight: 600; }}
    .bar-line {{ display: grid; grid-template-columns: 60px 1fr 88px; align-items: center; gap: 10px; margin-bottom: {'3px' if compact else '5px'}; }}
    .blbl {{ font-size: 11px; font-weight: 700; color: {fg_sub}; text-align: right; }}
    .track {{
      height: {'11px' if compact else '14px'}; background: {track_bg}; border-radius: 7px; overflow: hidden;
      background-image: repeating-linear-gradient(90deg, transparent, transparent calc(25% - 1px), {grid_line} calc(25% - 1px), {grid_line} 25%);
    }}
    .fill {{ height: 100%; border-radius: 7px; }}
    .fill-dim {{ opacity: 0.62; }}
    .bnum {{ font-size: {'12px' if compact else '13px'}; font-weight: 800; color: {fg_main}; text-align: right; font-variant-numeric: tabular-nums; }}
    .axis {{ display: grid; grid-template-columns: 60px 1fr 88px; gap: 10px; padding-top: 6px; border-top: 1px solid {card_bdr}; font-size: 12px; color: {fg_sub}; font-weight: 600; }}
    .ticks {{ display: flex; justify-content: space-between; }}
    .foot {{ display: flex; justify-content: space-between; align-items: center; margin-top: 12px; padding-top: 10px; border-top: 1px solid {card_bdr}; font-size: 13px; color: {fg_sub}; }}
    .foot b {{ color: {fg_main}; }}
    </style></head><body>
      <div class="top">
        <div>
          <h1>BrowserBench Lab — <span>Neutral Windows Benchmark</span></h1>
          <div class="sub">{mode_lbl} · {total_ok} clean-profile runs · Zero admin rights · Zero extensions · Statistical Medians</div>
        </div>
        <div class="meta-pill">github.com/ecfc2015/BrowserBench-Lab</div>
      </div>

      <div class="kpis">
        <div class="kpi" style="border-top: 4px solid #D97706;">
          <div class="kpi-lbl">Lowest Working RAM</div>
          <div class="kpi-val" style="color:#D97706;">{k1_title}</div>
          <div class="kpi-note">{k1_sub}</div>
        </div>
        <div class="kpi" style="border-top: 4px solid #0284C7;">
          <div class="kpi-lbl">{k2_lbl}</div>
          <div class="kpi-val" style="color:#0284C7;">{k2_title}</div>
          <div class="kpi-note">{k2_sub}</div>
        </div>
        <div class="kpi" style="border-top: 4px solid #059669;">
          <div class="kpi-lbl">{k3_lbl}</div>
          <div class="kpi-val" style="color:#059669;">{k3_title}</div>
          <div class="kpi-note">{k3_sub}</div>
        </div>
      </div>

      <div class="grid">
        <div class="card">
          <div>
            <h2>Memory Footprint — Exact Linear Scale (0–{max_ram} MB)</h2>
            <div class="card-sub">Separate bars: Working Set (top) vs Private Bytes (bottom) · Lower is better</div>
          </div>
          <div>{ram_rows}</div>
          <div class="axis"><span></span><div class="ticks">{"".join(f"<span>{t} MB</span>" for t in ram_ticks)}</div><span></span></div>
        </div>
        <div class="card">
          <div>
            <h2>{right_title}</h2>
            <div class="card-sub">{right_sub}</div>
          </div>
          <div>{right_rows}</div>
          <div class="axis"><span></span><div class="ticks">{"".join(f"<span>{t:,}{right_unit}</span>" for t in right_ticks)}</div><span></span></div>
        </div>
      </div>

      <div class="foot">
        <div><b>OS:</b> {platform.platform()} · <b>Date:</b> {datetime.datetime.now().strftime("%Y-%m-%d")} · Fresh temporary profiles per run</div>
        <div><b>Free &amp; Open Source (MIT):</b> github.com/ecfc2015/BrowserBench-Lab</div>
      </div>
    </body></html>"""


def export_chart_png(summary, winners, bench_meta, out_png_path, theme="light"):
    """Render the exact linear-scale 1600x900 PNG chart using installed Edge/Chrome headless."""
    html = build_chart_html(summary, winners, bench_meta, theme=theme)
    browser_exe = next((p for p in HEADLESS_BROWSERS if os.path.isfile(p)), None)
    if not browser_exe:
        html_fallback = os.path.splitext(out_png_path)[0] + ".html"
        with open(html_fallback, "w", encoding="utf-8") as f:
            f.write(html)
        return False, html_fallback

    tmp_dir = tempfile.mkdtemp(prefix="bblab_chart_")
    try:
        html_file = os.path.join(tmp_dir, "chart.html")
        prof_dir = os.path.join(tmp_dir, "prof")
        with open(html_file, "w", encoding="utf-8") as f:
            f.write(html)
        cmd = [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--hide-scrollbars",
            f"--user-data-dir={prof_dir}",
            "--window-size=1600,900",
            "--force-device-scale-factor=1",
            f"--screenshot={out_png_path}",
            "file:///" + html_file.replace("\\", "/"),
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, creationflags=NOWIN)
        if res.returncode == 0 and os.path.isfile(out_png_path) and os.path.getsize(out_png_path) > 5000:
            return True, out_png_path
        raise RuntimeError("Headless screenshot returned empty output")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
