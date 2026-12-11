# 🧪 BrowserBench Lab

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows)](https://github.com/ecfc2015/BrowserBench-Lab/releases)
[![Admin Rights](https://img.shields.io/badge/Admin%20Rights-Zero%20Required-10B981)](#security--privacy-first-by-design)
[![Browsers](https://img.shields.io/badge/Browsers-14%2B%20Auto--Detected%20%2B%20Custom%20.exe-38BDF8)](#supported-browsers)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20Python%20%7C%20Zero%20Playwright-059669)](#download--quick-start)
[![Support](https://img.shields.io/badge/Support%20Indie%20Dev-itch.io%20(PWYW)-EC4899?logo=itchdotio)](https://hamamstudios.itch.io/browserbench-lab)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B)](LICENSE)

**An independent, neutral, zero-admin, 100% open-source Windows browser benchmarking reference.**  
Built in direct response to community feedback from **`r/brave_browser`**, **`r/edge`**, **`r/software`**, and **`arewecleanyet.org`** — compare real-world **RAM, CPU, Cold/Warm Load Speed, and 10-Tab Stress** across **Chrome, Edge, Brave, Brave Origin, Vivaldi, Helium, Zen Browser, Installed Stable Firefox, Opera, Opera GX, LibreWolf, Floorp, Thorium — or any custom `.exe`** inside **fresh isolated temporary profiles**.

> **Zero Administrator Privileges · Zero Registry Touches · Zero Personal Profile Access · Zero Telemetry**  
> **Community-Driven Open-Core:** The complete core benchmark engine & desktop studio is 100% free and MIT-licensed so anyone can audit and reproduce every number. Optional supporter contributions & upcoming **Creator Pro Pack** (25/50-Tab Heavy Stress, Version-over-Version History Diff & Custom-Branded 4K Charts) fund ongoing neutral testing!
>
> ❤️ **Support independent neutral benchmarking (Pay What You Want — Free or Tip / Early Pro Supporter)** on [**itch.io →**](https://hamamstudios.itch.io/browserbench-lab)

---

## 🖼️ Live Interface Preview (Pure Light "Rexora" Studio UI)

![BrowserBench Lab Desktop Interface](docs/screenshots/01_browserbench_main.png)

---

## 📊 Sample 1-Click Exported Infographic (Real 10-Tab Windows 11 Stress Test)

Generated directly by **BrowserBench Lab's built-in 1-click HD PNG Chart Exporter** (`0` extensions, fresh isolated temp profiles, installed stable Windows 11 x64 binaries):

![10-Tab Simultaneous Stress Test Benchmark](docs/screenshots/02_multitab_10tab_stress_chart.png)

📄 **[10-Tab Stress Report](docs/MULTITAB_10TAB_BENCHMARK.md)** · 🏆 **[Community Multi-PC Leaderboard](docs/COMMUNITY_LEADERBOARD.md)** · ➕ **[Submit Your PC's Chart (Issue #1)](https://github.com/ecfc2015/BrowserBench-Lab/issues/1)**

### 🔍 Why Single-Tab vs 10-Tab Results Differ (Zero Contradiction — Real Architecture!)
- **1 Single Tab (Baseline Footprint):** Chromium browsers (**Brave `393 MB`**, **Chrome `456 MB`**, **Edge `472 MB`**) start significantly leaner than installed Firefox (`~636–890 MB` on a fresh profile).
- **10 Simultaneous Tabs (Scaling Under Load):** Chromium's per-site renderer isolation grows faster per added tab (`~142–155 MB/tab` → `1,748–1,812 MB` total), whereas modern installed Firefox (`153+`/`162`) scales more gently (`~75 MB/tab` → `1,469–1,603 MB`), overtaking Chromium on RAM at 10+ tabs while **Edge** still leads 10-tab load speed (`10.92s`), **Brave** leads Chromium Private RAM (`1,148.6 MB`), and **Chrome** leads Chromium CPU (`7.8%`).
- Every browser wins a different workload — run both modes on your own hardware to see which fits how *you* actually browse!

---

## ✨ Key Features

- **🛡️ Zero Admin Privileges · Zero Python Required (v1.0.2 Native CDP!):** Launches cleanly in standard user mode with a built-in, zero-dependency **Native Chrome DevTools Protocol (CDP)** + **Native Gecko** engine — never asks for UAC, never requires Python or Playwright setup, never modifies Windows Registry, and **never opens your personal browser profiles, logins, cookies, or extensions**.
- **🌐 14 Browsers Auto-Detected + Custom `.exe` Picker:**
  - **Built-In Native CDP Engine:** Google Chrome, Microsoft Edge, Brave Browser, **Brave Origin**, **Vivaldi**, **Helium Browser**, **Mise Browser**, Opera, Opera GX, Thorium.
  - **Native Gecko Engine:** **Installed Stable Firefox**, **Zen Browser**, **LibreWolf**, **Floorp** (runs isolated `--no-remote -profile <tmp>` sessions and measures full Win32 process-tree memory & CPU!).
  - **`+ Add Custom .exe`:** Benchmark Arc, Waterfox, Ungoogled Chromium, Nightly/Canary channels, or any local browser build in 1 click.
- **⚡ Two Scientific Benchmark Modes:**
  1. **Standard Cold & Warm Load:** Measures statistical medians across `1–5` repetitions for **TTFB, FCP, Full Load Time, Working Set RAM, Private Bytes RAM, CPU %, and Process Count** on Wikipedia, GitHub, or any custom `https://` URL.
  2. **Multi-Tab RAM Stress Test (`5 / 10 / 15` Simultaneous Tabs):** Opens real tabs simultaneously inside a clean temporary profile and measures settled multi-tab memory & CPU footprint.
- **📊 1-Click Publication Exports (Made for YouTubers, Bloggers, Reddit & QA Teams):**
  - **Export HD Chart (PNG):** Pixel-exact linear-scale `1600×900` publication infographic (**Pure Light** default + optional Dark theme) with explicit numeric axes.
  - **Copy Reddit/GitHub Markdown Table:** Ready to paste directly into Reddit posts or GitHub issues.
  - **Export Full Markdown Report (`.md`), CSV, and Raw JSON Dataset.**
- **🌍 Multilingual Interface:** Instant switching between **English** (default), **العربية (Arabic)**, and **Türkçe (Turkish)**.

---

## 📥 Download & Quick Start

### Option 1: Portable Windows x64 ZIP (Zero Admin · Zero Python · Works in 1 Click!)
- Download **`BrowserBenchLab_v1.0.2_Windows_x64.zip`** (+ `SHA256SUMS.txt`) from [**GitHub Releases**](https://github.com/ecfc2015/BrowserBench-Lab/releases/latest) or [**itch.io (Pay What You Want)**](https://hamamstudios.itch.io/browserbench-lab).
- Extract and double-click `BrowserBenchLab\BrowserBenchLab.exe` — click **Start Benchmark** immediately (no Python, no Playwright, no pip downloads!).

### Option 2: Run Directly from Python Source (Zero External Dependencies!)
```bash
git clone https://github.com/ecfc2015/BrowserBench-Lab.git
cd BrowserBench-Lab
python BrowserBenchLab.py
```
Requires **Windows 10/11** and **Python 3.10+ stdlib only** — zero `pip install` packages required!

---

## 🔒 Security & Privacy First by Design

- Every test case creates a fresh temporary directory via `tempfile.mkdtemp()` and deletes it immediately in `finally:`.
- Process memory (`WorkingSetSize`, `PrivatePageCount`) and CPU (`UserModeTime + KernelModeTime`) are scoped strictly to the isolated temporary profile's exact process tree.
- Zero background services, zero analytics, zero telemetry, zero ads.

---

## ❤️ Support Independent Development

If **BrowserBench Lab** saved you hours of manual browser testing or helped power your YouTube video, blog post, or QA workflow:
- ⭐ **Star this repository** on GitHub
- ❤️ **Support the developer (Pay What You Want)** on [**itch.io →**](https://hamamstudios.itch.io/browserbench-lab)

Created by **Mahmud Hamam ([Hamam Tech](https://github.com/ecfc2015))** · Released under the [MIT License](LICENSE).
