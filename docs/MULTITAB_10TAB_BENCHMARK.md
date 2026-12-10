# BrowserBench Lab — Isolated Windows Browser Benchmark Report

> **Date:** `2026-12-10 22:27` · **OS:** `Windows-11-10.0.26300-SP0` · **Mode:** `10-Tab Simultaneous Stress Test (Installed Stable Windows 11 Browsers)` · **Runs:** `8` succeeded (`0` errors)  
> **Methodology:** Fresh isolated temporary profile per run, zero extensions, zero personal profile access, non-concurrent execution, statistical medians.

## Executive Summary

| Browser | Version | Engine | Working RAM (MB) | Private RAM (MB) | CPU % | Cold Load (ms) | Warm Load (ms) | Cold FCP (ms) | Procs |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Firefox (Installed)** | `153.0.3` | Gecko Native | 1469.3 | 955.8 | 3.3% | — | — | — | 21 |
| **Microsoft Edge** | `158.0.4370.61` | Chromium CDP | 1747.7 | 1180.4 | 12.6% | — | — | — | 18 |
| **Brave Browser** | `159.1.101.63` | Chromium CDP | 1793.3 | 1148.6 | 10.1% | — | — | — | 18 |
| **Google Chrome** | `159.0.8154.58` | Chromium CDP | 1812.2 | 1177.3 | 7.8% | — | — | — | 19 |

*Generated with [BrowserBench Lab](https://github.com/ecfc2015/BrowserBench-Lab) (Zero-Admin, Isolated Clean Profiles, MIT Open Source).*

## Key Winners

- **Lowest Working RAM:** **Firefox (Installed)** (`1469.3 MB` Working / `955.8 MB` Private)
- **Lowest CPU Share:** **Firefox (Installed)** (`3.3%`)

---
Reproduce this benchmark yourself for free (zero admin rights required): https://github.com/ecfc2015/BrowserBench-Lab