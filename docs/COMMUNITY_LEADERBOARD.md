# 🏆 BrowserBench Lab — Community Multi-PC Browser Leaderboard

> Independent, community-contributed browser benchmarks across real-world hardware and operating systems.  
> **Want to add your PC's results?** Download [BrowserBench Lab v1.0.2](https://github.com/ecfc2015/BrowserBench-Lab/releases/latest) (Zero Admin · Zero Python · Zero Playwright), run a clean-profile test, and drop your exported PNG chart or Markdown table in [**Issue #1**](https://github.com/ecfc2015/BrowserBench-Lab/issues/1)!

---

## 🖥️ Entry #1 — Reference Baseline (`@ecfc2015`, Windows 11 `10.0.26300`)

**Methodology:** Fresh isolated temporary profiles per run, zero extensions, non-concurrent execution, installed stable Windows x64 binaries, exact 10-URL public HTTPS stress suite (`STRESS_TAB_URLS[:10]`).

### Workload A — 1 Single Tab Baseline (`Wikipedia` & `GitHub`, Medians)
| Browser | Version | Engine | Working RAM (MB) | Private RAM (MB) | Cold Load (ms) | Warm Load (ms) | CPU % | Procs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **Brave Browser** | `159.1.101.63` | Chromium CDP | **392.5 🏆** | **256.6 🏆** | 1223.5 | 756.7 | **6.2% 🏆** | 7 |
| **Google Chrome** | `158.0.8127.108` | Chromium CDP | 455.9 | 292.4 | 1143.4 | **703.0 🏆** | 6.8% | 8 |
| **Microsoft Edge** | `158.0.4370.61` | Chromium CDP | 472.1 | 298.3 | **1097.2 🏆** | 712.2 | 7.5% | 9 |
| **Firefox (Installed)** | `162.0` | Gecko Native | 636–800 | 555–588 | — | — | 4.5–8.6% | 6–11 |

### Workload B — 10 Simultaneous Live Tabs (`STRESS_TAB_URLS[:10]`, Medians)
| Browser | Version | Engine | Working RAM (MB) | Private RAM (MB) | Total Load | CPU % | Procs |
|---|---|---|---:|---:|---:|---:|---:|
| **Firefox (Installed)** | `153.0.3` / `162.0` | Gecko Native | **1469–1478 🏆** | **917–956 🏆** | Native Gecko | 6.8–9.1%* | 20–21 |
| **Microsoft Edge** | `158.0.4370.61` | Chromium CDP | 1747.7 | 1180.4 | **10.92s 🏆** | 12.6% | 18 |
| **Brave Browser** | `159.1.101.63` | Chromium CDP | 1793.3 | **1148.6** *(Chromium #1)* | 13.64s | 10.1% | 18 |
| **Google Chrome** | `159.0.8154.58` | Chromium CDP | 1812.2 | 1177.3 | 15.56s | **7.8%** *(Chromium #1)* | 19 |

*\*Updated in v1.0.1+ to measure full active Gecko process-tree CPU from launch (`t=0`) for honest parity with Chromium.*

---

## 🐧 Entry #2 — Linux Indie Browser Submission (`@Rakosn1cek`, [Mise Browser](https://github.com/Rakosn1cek/Mise-browser))

**Submitted via:** [Issue #1](https://github.com/ecfc2015/BrowserBench-Lab/issues/1) (built-in Mise Browser Task Manager screenshots on Linux, fresh isolated profile, matching our exact 1-Tab `Windows 11 - Wikipedia` and 10-Tab `STRESS_TAB_URLS[:10]` URLs).

| Browser | Engine | Workload | PSS (MB) | USS (MB)* | RSS (MB) | CPU % | Procs |
|---|---|---|---:|---:|---:|---:|---:|
| **Mise Browser** | Electron 45 / Chromium 156 | 1-Tab (`Wikipedia`) | 419.7 | **254.9** | 1046.9 | 1.4% | 5 |
| **Mise Browser** | Electron 45 / Chromium 156 | 10-Tab Stress | 907.9 | **694.9** | 3057.7 | 1.0% | 16 |

*\*Methodology note: Linux **USS (Unique Set Size)** is the closest conceptual counterpart to Windows **Private RAM**, while Linux **RSS** double-counts shared Electron/Chromium libraries across processes (unlike Windows Working Set / Linux PSS). Note also that Mise Browser is designed around true DOM tab hibernation on Linux/Windows/macOS.*

---

## ➕ Submit Your Own Results
Have **Vivaldi**, **Zen Browser**, **Brave Origin**, **Helium**, **LibreWolf**, **Floorp**, **Opera GX**, or **Firefox 162** on Windows 10/11?  
Run [BrowserBench Lab v1.0.2](https://github.com/ecfc2015/BrowserBench-Lab/releases/latest) (zero admin, zero Python) and drag-and-drop your exported chart into [**Issue #1**](https://github.com/ecfc2015/BrowserBench-Lab/issues/1)!
