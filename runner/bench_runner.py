# -*- coding: utf-8 -*-
"""Isolated multi-browser benchmark runner for BrowserBench Lab.

Supports:
1) Chromium browsers (Chrome, Edge, Brave, Vivaldi, Helium, Opera, Opera GX, Thorium, custom)
   via Playwright persistent temporary profiles (--disable-extensions, zero personal profile access).
2) Native Gecko browsers (Installed Firefox, Zen Browser, LibreWolf, Floorp) via isolated
   `--no-remote -profile <tmp>` process-tree measurement (zero personal profile access).
3) Both Standard (Cold / Warm) AND Multi-Tab Stress Test (5 / 10 / 15 simultaneous tabs)!
Emits one JSON line prefixed with @@ per event.
"""
from __future__ import print_function

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def get_powershell_exe():
    sys_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    for candidate in (
        os.path.join(sys_root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
        shutil.which("powershell"),
        shutil.which("pwsh"),
    ):
        if candidate and os.path.isfile(candidate):
            return candidate
    return "powershell.exe"
BLOCK_MARKERS = (
    "captcha", "unusual traffic", "access denied", "are you human",
    "verify you are", "security check", "slide to verify", "robot or human",
)
JS_METRICS = r"""() => {
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const paint = performance.getEntriesByType('paint').find(x => x.name === 'first-contentful-paint');
  return {
    ttfb: nav.responseStart || null,
    load: nav.loadEventEnd || null,
    fcp: paint ? paint.startTime : null,
    title: document.title,
    text: document.body ? document.body.innerText.slice(0, 1200) : ''
  };
}"""


def emit(payload):
    sys.stdout.write("@@" + json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def validate_https_url(value):
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or len(value) > 2048 or any(ch.isspace() for ch in value):
        return False
    try:
        parts = urlsplit(value)
        _ = parts.port
        return bool(
            parts.scheme.lower() == "https"
            and parts.hostname
            and not parts.username
            and not parts.password
            and parts.hostname not in (".", "..")
        )
    except Exception:
        return False


def _safe_metric(value):
    try:
        number = float(value)
        if number < 0 or number != number or number == float("inf"):
            return None
        return round(number, 2)
    except (TypeError, ValueError, OverflowError):
        return None


def _process_tree_stats(profile_dir, exe_name):
    """Collect total Working Set, Private Bytes, CPU time, and process count for the isolated profile."""
    needle = ps_quote(os.path.normpath(profile_dir))
    name = ps_quote(exe_name.lower())
    script = (
        "$needle=" + needle + "; $name=" + name + "; "
        "$all=@(Get-CimInstance Win32_Process -ErrorAction Stop); "
        "$roots=@($all | Where-Object { $_.Name -ieq $name -and $_.CommandLine -and "
        "$_.CommandLine.IndexOf($needle,[System.StringComparison]::OrdinalIgnoreCase) -ge 0 }); "
        "$ids=New-Object 'System.Collections.Generic.HashSet[int]'; "
        "$sessions=New-Object 'System.Collections.Generic.HashSet[int]'; $byPid=@{}; "
        "foreach($p in $all){ $byPid[[int]$p.ProcessId]=$p }; "
        "foreach($r in $roots){ [void]$ids.Add([int]$r.ProcessId); [void]$sessions.Add([int]$r.SessionId) }; "
        "$changed=$true; while($changed){ $changed=$false; foreach($p in $all){ "
        "if($sessions.Contains([int]$p.SessionId) -and $ids.Contains([int]$p.ParentProcessId) "
        "-and -not $ids.Contains([int]$p.ProcessId)){ $parent=$byPid[[int]$p.ParentProcessId]; "
        "if($parent -and $parent.CreationDate -and $p.CreationDate -and $p.CreationDate -ge $parent.CreationDate){ "
        "[void]$ids.Add([int]$p.ProcessId); $changed=$true } } } }; "
        "$items=@($all | Where-Object { $ids.Contains([int]$_.ProcessId) }); "
        "$ws=0L; $priv=0L; $cpu=0L; foreach($p in $items){ "
        "$ws += [long]($p.WorkingSetSize -as [long]); "
        "$priv += [long]($p.PrivatePageCount -as [long]); "
        "$cpu += [long]($p.UserModeTime -as [long]) + [long]($p.KernelModeTime -as [long]) }; "
        "[pscustomobject]@{count=@($items).Count;working=$ws;private=$priv;cpu=$cpu} | ConvertTo-Json -Compress"
    )
    try:
        result = subprocess.run(
            [get_powershell_exe(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            creationflags=NOWIN,
        )
    except Exception:
        return None
    if result.returncode != 0:
        return None
    try:
        data = json.loads((result.stdout or "").strip())
        if isinstance(data, list):
            data = data[0] if data else {}
        if not isinstance(data, dict) or int(data.get("count") or 0) < 1:
            return None
        return {
            "working_bytes": max(0, int(data.get("working") or 0)),
            "private_bytes": max(0, int(data.get("private") or 0)),
            "cpu_100ns": max(0, int(data.get("cpu") or 0)),
            "process_count": int(data.get("count") or 0),
        }
    except Exception:
        return None


def _kill_profile_tree(profile_dir):
    needle = ps_quote(os.path.normpath(profile_dir))
    script = (
        "$needle=" + needle + "; "
        "$all=@(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue); "
        "$roots=@($all | Where-Object { $_.CommandLine -and "
        "$_.CommandLine.IndexOf($needle,[System.StringComparison]::OrdinalIgnoreCase) -ge 0 }); "
        "foreach($r in $roots){ Stop-Process -Id $r.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    try:
        subprocess.run(
            [get_powershell_exe(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, creationflags=NOWIN,
        )
    except Exception:
        pass


def calc_cpu_pct(before, after, elapsed_s):
    if not before or not after:
        return None
    try:
        elapsed = max(0.001, float(elapsed_s))
        cpu_delta = max(0, int(after.get("cpu_100ns", 0)) - int(before.get("cpu_100ns", 0)))
        cores = max(1, int(os.cpu_count() or 1))
        return round(min(100.0, 100.0 * cpu_delta / (10000000.0 * elapsed * cores)), 1)
    except Exception:
        return None


def measure_playwright_page(context, url):
    if not validate_https_url(url):
        return {"error": "Invalid HTTPS URL"}
    page = context.new_page()
    stats = {"requests": 0, "bytes": 0, "failed_requests": 0}
    page.on("request", lambda _r: stats.__setitem__("requests", stats["requests"] + 1))
    page.on("requestfailed", lambda _r: stats.__setitem__("failed_requests", stats["failed_requests"] + 1))

    def on_finished(req):
        try:
            sz = req.sizes()
            stats["bytes"] += int(sz.get("responseBodySize") or 0) + int(sz.get("responseHeadersSize") or 0)
        except Exception:
            pass

    page.on("requestfinished", on_finished)
    try:
        resp = page.goto(url, wait_until="load", timeout=45000)
        page.wait_for_timeout(900)
        metrics = page.evaluate(JS_METRICS)
        status = int(resp.status) if resp else 0
        body_txt = ((metrics.get("title") or "") + " " + (metrics.get("text") or "")).lower()
        blocked = status >= 400 or any(mk in body_txt for mk in BLOCK_MARKERS)
        metrics.pop("title", None)
        metrics.pop("text", None)
        metrics.update(stats)
        metrics["status"] = status
        metrics["blocked"] = blocked
        for k in ("ttfb", "fcp", "load"):
            metrics[k] = _safe_metric(metrics.get(k))
        return metrics
    except Exception as exc:
        return {"error": " ".join(str(exc).split())[:180]}
    finally:
        try:
            page.close()
        except Exception:
            pass


def measure_chromium_standard(playwright, browser_info, url, mode):
    profile_dir = tempfile.mkdtemp(prefix="bblab_case_")
    context = None
    try:
        context = playwright.chromium.launch_persistent_context(
            profile_dir,
            executable_path=browser_info["exe"],
            headless=True,
            args=["--disable-extensions", "--no-first-run", "--no-default-browser-check"],
        )
        if mode == "warm":
            measure_playwright_page(context, url)
            time.sleep(0.25)
        exe_name = os.path.basename(browser_info["exe"])
        before = _process_tree_stats(profile_dir, exe_name)
        t0 = time.perf_counter()
        metrics = measure_playwright_page(context, url)
        elapsed = max(0.001, time.perf_counter() - t0)
        after = _process_tree_stats(profile_dir, exe_name)
        if before and after:
            metrics["cpu_percent"] = calc_cpu_pct(before, after, elapsed)
            metrics["working_mb"] = round(after["working_bytes"] / 1048576.0, 1)
            metrics["private_mb"] = round(after["private_bytes"] / 1048576.0, 1)
            metrics["process_count"] = after["process_count"]
        return metrics
    except Exception as exc:
        return {"error": " ".join(str(exc).split())[:180]}
    finally:
        if context is not None:
            try:
                context.close()
            except Exception:
                pass
        time.sleep(0.25)
        shutil.rmtree(profile_dir, ignore_errors=True)


def measure_chromium_stress(playwright, browser_info, urls):
    """Open N tabs simultaneously in one fresh isolated profile and measure settled RAM/CPU."""
    profile_dir = tempfile.mkdtemp(prefix="bblab_stress_")
    context = None
    try:
        context = playwright.chromium.launch_persistent_context(
            profile_dir,
            executable_path=browser_info["exe"],
            headless=True,
            args=["--disable-extensions", "--no-first-run", "--no-default-browser-check"],
        )
        exe_name = os.path.basename(browser_info["exe"])
        before = _process_tree_stats(profile_dir, exe_name)
        t0 = time.perf_counter()
        opened = 0
        pages = []
        for u in urls:
            if not validate_https_url(u):
                continue
            pg = context.new_page()
            pages.append(pg)
            try:
                pg.goto(u, wait_until="domcontentloaded", timeout=25000)
                opened += 1
            except Exception:
                pass
        time.sleep(2.5)  # Allow renderer memory to settle across all simultaneous tabs
        elapsed = max(0.001, time.perf_counter() - t0)
        after = _process_tree_stats(profile_dir, exe_name)
        metrics = {
            "tab_count": opened,
            "load": round(elapsed * 1000.0, 1),
            "blocked": opened == 0,
        }
        if before and after:
            metrics["cpu_percent"] = calc_cpu_pct(before, after, elapsed)
            metrics["working_mb"] = round(after["working_bytes"] / 1048576.0, 1)
            metrics["private_mb"] = round(after["private_bytes"] / 1048576.0, 1)
            metrics["process_count"] = after["process_count"]
        return metrics
    except Exception as exc:
        return {"error": " ".join(str(exc).split())[:180]}
    finally:
        if context is not None:
            try:
                context.close()
            except Exception:
                pass
        time.sleep(0.3)
        shutil.rmtree(profile_dir, ignore_errors=True)


def measure_gecko_native(browser_info, urls, mode="cold"):
    """Measure native installed Gecko browser (Firefox Stable, Zen, LibreWolf, Floorp) in isolated profile."""
    profile_dir = tempfile.mkdtemp(prefix="bblab_gecko_")
    proc = None
    try:
        exe = browser_info["exe"]
        exe_name = os.path.basename(exe)
        # Write clean user.js to skip welcome tours & telemetry in this temp profile only
        with open(os.path.join(profile_dir, "user.js"), "w", encoding="utf-8") as f:
            f.write('user_pref("browser.shell.checkDefaultBrowser", false);\n')
            f.write('user_pref("browser.aboutwelcome.enabled", false);\n')
            f.write('user_pref("datareporting.policy.firstRunURL", "");\n')
            f.write('user_pref("toolkit.telemetry.enabled", false);\n')

        valid_urls = [u for u in urls if validate_https_url(u)]
        if not valid_urls:
            return {"error": "No valid HTTPS URLs"}

        def _launch_and_measure(settle_s):
            cmd = [exe, "--headless", "--no-remote", "-profile", profile_dir] + valid_urls
            t_start = time.perf_counter()
            p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
            time.sleep(settle_s)
            elapsed = max(0.001, time.perf_counter() - t_start)
            a_stats = _process_tree_stats(profile_dir, exe_name)
            try:
                p.terminate()
                p.wait(timeout=4)
            except Exception:
                pass
            _kill_profile_tree(profile_dir)
            return a_stats, elapsed

        if mode == "warm":
            _launch_and_measure(3.5)
            time.sleep(0.6)

        # Wait long enough for isolated Gecko profile + tabs to finish loading and settle
        settle = 11.0 if len(valid_urls) > 1 else 6.0
        after, elapsed = _launch_and_measure(settle)
        if not after:
            return {"error": "Gecko process exited before measurement"}

        # Compute full active process-tree CPU share from launch (t=0 -> elapsed) for honest parity
        cores = max(1, int(os.cpu_count() or 1))
        total_cpu_pct = round(min(100.0, 100.0 * int(after.get("cpu_100ns", 0)) / (10000000.0 * elapsed * cores)), 1)

        return {
            "tab_count": len(valid_urls),
            "load": None,
            "ttfb": None,
            "fcp": None,
            "cpu_percent": total_cpu_pct,
            "working_mb": round(after["working_bytes"] / 1048576.0, 1),
            "private_mb": round(after["private_bytes"] / 1048576.0, 1),
            "process_count": after["process_count"],
            "blocked": False,
        }
    except Exception as exc:
        return {"error": " ".join(str(exc).split())[:180]}
    finally:
        _kill_profile_tree(profile_dir)
        time.sleep(0.35)
        shutil.rmtree(profile_dir, ignore_errors=True)


def run_job(job):
    selected = job.get("browsers") or []
    bench_type = job.get("bench_type") or "standard"  # "standard" or "stress"
    sites = job.get("sites") or []
    stress_urls = job.get("stress_urls") or []
    reps = max(1, min(5, int(job.get("reps") or 2)))
    modes = [m for m in (job.get("modes") or ["cold", "warm"]) if m in ("cold", "warm")]
    stop_file = job.get("stop_file") or ""

    need_pw = any(b.get("engine") == "chromium" for b in selected)
    pw_ctx = None
    playwright = None
    if need_pw:
        from playwright.sync_api import sync_playwright
        pw_ctx = sync_playwright()
        playwright = pw_ctx.__enter__()

    try:
        if bench_type == "stress":
            total = len(selected) * reps
        else:
            total = len(selected) * len(sites) * reps * len(modes)

        done = 0
        stopped = False

        for b in selected:
            for rep in range(reps):
                if stop_file and os.path.exists(stop_file):
                    stopped = True
                    break

                if bench_type == "stress":
                    if b.get("engine") == "gecko_native":
                        m = measure_gecko_native(b, stress_urls, mode="cold")
                    else:
                        m = measure_chromium_stress(playwright, b, stress_urls)
                    emit({"t": "m", "k": b["key"], "site": f"{len(stress_urls)}-Tab Stress", "mode": "stress", "m": m})
                    done += 1
                    emit({"t": "p", "done": done, "total": total, "txt": f"{b['name']} | {len(stress_urls)} Tabs | {rep+1}/{reps}"})
                    time.sleep(0.5)
                else:
                    for site_name, url in sites:
                        for mode in modes:
                            if stop_file and os.path.exists(stop_file):
                                stopped = True
                                break
                            if b.get("engine") == "gecko_native":
                                m = measure_gecko_native(b, [url], mode=mode)
                            else:
                                m = measure_chromium_standard(playwright, b, url, mode)
                            emit({"t": "m", "k": b["key"], "site": site_name, "mode": mode, "m": m})
                            done += 1
                            emit({"t": "p", "done": done, "total": total, "txt": f"{b['name']} | {site_name} | {mode.title()} | {rep+1}/{reps}"})
                            time.sleep(0.45)
                        if stopped:
                            break
                if stopped:
                    break
            if stopped:
                break
        emit({"t": "done", "stopped": stopped})
    finally:
        if pw_ctx is not None:
            try:
                pw_ctx.__exit__(None, None, None)
            except Exception:
                pass


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: bench_runner.py JOB.json")
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        job = json.load(f)
    if job.get("mode") == "detect":
        have_pw = False
        try:
            import playwright  # noqa: F401
            have_pw = True
        except Exception:
            have_pw = False
        emit({"t": "detect", "have_pw": have_pw})
        return 0
    run_job(job)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        emit({"t": "fatal", "error": f"{type(exc).__name__}: {' '.join(str(exc).split())[:260]}"})
        raise SystemExit(1)
