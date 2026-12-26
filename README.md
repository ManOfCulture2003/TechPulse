# TechPulse — PC Health & Security Monitor
 
**A private, local-first Windows-friendly system health dashboard.** A practical Python portfolio application for software development, IT support, analytics and junior security roles.

> **MVP status (October 2026):** Core metrics and dashboard were exercised in a Linux test environment; automated tests passed there. The Windows Event Log integration and Windows batch launcher have **not yet been end-to-end tested on a Windows PC**. It is an educational diagnostic tool, not an antivirus or a production SIEM.

**Dashboard preview (Linux development environment, not a Windows verification):**

Preview screenshot is included in the downloadable ZIP; source files live in this GitHub repository.

## What it does

- Monitors live **CPU, RAM, system disk, and network rates** every 15 seconds while running.
- Saves samples in a local SQLite database; displays trends over 30 minutes, 2 hours, 24 hours or 7 days.
- Flags explainable resource thresholds (CPU >= 90%, RAM >= 85%, disk >= 90%) **only when the local collector is running and readings are fresh**. Old samples, collection failures, and disconnected dashboards cannot be reported as healthy.
- Lists the top seven running processes by resident memory, without any ability to kill them.
- Optionally shows the **25 most recent Windows Security event 4625 failed-sign-in records from the previous 24 hours**, where permitted. Only event IDs and timestamps are returned.
- The Export button follows the chart range, initially two hours. Select a shorter range if the download exceeds the row limit. The API streams up to 10,000 collected history rows as CSV (10-minute to 7-day UTC window; HTTP 413 for larger exports), plus a **privacy-minimized JSON diagnostic report** with 60-minute CPU/RAM/disk summaries, sample gaps and collector status. No process names, usernames, IPs or device identifiers are included in the report.
- Provides a small documented REST API at `/api/docs`.
- Uses no cloud services, analytics SDKs or paid APIs. All assets and data processing run locally.

## Start on Windows (beginner-friendly)

1. Install **Python 3.11 or newer** from [python.org](https://www.python.org/downloads/) if you do not already have it. On the installer, enable **Add python.exe to PATH**.
2. Unzip this repository to a regular folder, such as `Documents/TechPulse`.
3. Double-click **`run_windows.bat`**. The launcher checks Python 3.11+, creates an isolated `.venv`, and installs dependencies from `requirements.txt` on the first run (internet needed for installation). It also repairs missing packages or changed requirements on later runs.
4. Wait for **`[TechPulse] Dashboard ready`**. Your browser opens only after the local API responds. If it does not open automatically, visit **http://127.0.0.1:8765**.
5. Keep the command window open while monitoring. **Press Ctrl+C** or close the command window to stop.

**Nothing is installed as a background service.** The app does not launch automatically when you turn on your PC.

> **Startup troubleshooting:** If Python is missing or older than 3.11, install/update it and restart the terminal. If port 8765 is busy, close the other app or use the manual command with a different port. If package installation fails, check your internet connection and the error shown in the command window. The launcher never opens the dashboard before the server reports ready, and exits with a nonzero status when startup fails.

## Run manually (Windows / macOS / Linux)

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Windows Command Prompt: .venv\Scripts\activate.bat
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765. The web interface is served from the local app; do not use `--host 0.0.0.0` on a machine you want to keep private.

## Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests cover API responses, host-header restrictions, alert thresholds, history storage and export, data pruning and downsampling, system sampling, event-log access failures, and launcher startup/recovery behavior using isolated mocks (no browser or package installs during tests). GitHub Actions is configured to run on Ubuntu and Windows when pushed to GitHub.

## Project architecture

```text
Browser (HTML + CSS + JavaScript)
         │ HTTP on 127.0.0.1:8765 only
         ▼
FastAPI REST endpoints
         ├── Monitor (psutil): CPU, memory, disk, network, processes
         ├── HistoryStore: SQLite, seven-day retention, CSV export
         └── Optional Windows Security log reader: event 4625
```

### Important source files

| File | Purpose |
| --- | --- |
| `app/main.py` | Routes and background collector; the application's entry point. |
| `launch.py` | Readiness-aware startup, local Python environment repair and helpful errors. |
| `app/monitor.py` | Reads machine data and translates metric thresholds into useful alerts. |
| `app/storage.py` | Persists metrics and queries trends safely using SQLite. |
| `app/windows_events.py` | Optional read-only Windows event query; returns minimal data. |
| `app/static/` | Dark responsive dashboard, custom chart renderer and live refresh. |
| `tests/` | Automated API, database, monitoring and Windows-event behavior tests. |
| `.github/workflows/tests.yml` | Continuous integration (CI) test workflow. |

## REST endpoints

| Endpoint | Output |
| --- | --- |
| `GET /api/health` | API liveness and separate collector status (starting, running, error, stopped, disabled). |
| `GET /api/overview` | Latest metrics, timestamp freshness (`fresh`, `waiting`, `stale`, `invalid`), collector state, and live alerts only when both checks pass. |
| `GET /api/history?minutes=120` | Downsampled metric history (10–10,080 minutes). |
| `GET /api/processes` | Top seven processes by RAM. |
| `GET /api/security` | Optional Windows 4625 events or an access explanation. |
| `GET /api/export.csv` | Numeric system metrics as a CSV download. |
| `GET /api/diagnostics.json?minutes=60` | Download privacy-minimized JSON diagnostics for 10–1,440 minutes, including summary metrics, sampling gaps, and collector state. |
| `GET /api/docs` | Generated interactive API docs. |

## Privacy and security model

- Start commands bind to **localhost** (`127.0.0.1`), not a public network interface. Requests with unexpected Host headers are rejected.
- No authentication is supplied because the intended deployment is **one user on their own computer**. Do not expose this prototype to your LAN or the internet.
- No raw usernames, Windows event messages, visited websites, browser histories, passwords, personal files, or IP addresses are collected.
- Process list is only viewed on demand; it is **not written** to SQLite.
- The downloadable JSON diagnostic report contains aggregated system percentages, timestamp-based sampling gaps, and collector status. It omits usernames, IP addresses, process names, file paths, device identifiers and Windows event details. Inspect the report before sharing because timestamps and performance patterns may still reveal usage habits.
- Metrics stay in `data/techpulse.sqlite3`, which is excluded from Git. The default retention is seven days; old records are pruned periodically while the monitor runs.
- The Windows security feature may require additional Windows permissions; failure is shown as unavailable instead of pretending the system is safe.
- A failed Windows sign-in (4625) may have innocent explanations. TechPulse does **not** claim to detect attacks or malware.

## Limits

- Sampling only occurs while the app is open. Monitoring is not continuous after the terminal closes. Previously stored samples are marked outdated after three missed collection intervals (minimum 45 seconds); even a recent stored row cannot be labeled healthy unless the current collector has succeeded. Collector failures are reported separately from HTTP-server liveness.
- The first CPU reading is intentionally primed before sampling; network readings are rates between two counter samples.
- Diagnostic gap counts indicate intervals between saved samples of at least twice the expected interval (minimum 30 seconds). They do **not** establish whether monitoring was continuously running, and summaries are historical, not live health assessments.
- The Security panel is Windows-specific and may lack permission even on Windows. The MVP does not monitor firewall rules or antivirus status.
- This is not an agent deployed across enterprise machines, not a threat-detection model, and not a production hardening tool.
- Tests passed locally on Linux; validate Windows compatibility with the real PC before claiming that the Windows feature works.

## Next engineering milestones

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for planned features and engineering milestones.

## Credits

Designed and built as a learning portfolio project with AI-assisted implementation. The owner should be able to explain, modify, test and demonstrate its architecture before describing it as their independent software engineering experience.

HistoryStore.prune requires a positive whole number of days. Zero, negative values, booleans, fractions, and nonnumeric values are rejected before opening a deletion transaction. The normal seven-day retention is unchanged.

Battery readings are optional. Unsupported sensors and invalid percentages are reported as unavailable instead of interrupting core sampling or putting non-finite values into JSON. Valid percentages from 0 to 100 still appear normally. Tests use controlled sensor readings rather than relying on the host battery.

Seven-day history retention runs before the app starts serving requests, even when collection is disabled. Existing periodic pruning and bounded streaming CSV exports remain in place. The integration test checks the actual SQLite row count as well as the HTTP export, then restarts the app to confirm that retained data remains available.

Capacity validation is checked together with startup retention and HTTP exports. The integration tests reject impossible memory/disk replacements, verify that overview/history/CSV keep the earlier valid reading, and inspect SQLite to confirm old rows were pruned. The supplied readings are consistency-checked; this is not a hardware diagnostic guarantee.

Creating the private Python environment has a 120-second timeout. A timeout produces a clear startup error and does not save a successful-install stamp or proceed to dependency installation. Existing folders are not automatically deleted. The separate dependency-install timeout remains 300 seconds.

If the dependency stamp contains invalid UTF-8, the launcher treats it as an invalid cache and runs dependency repair. A new stamp is saved only after installation and import checks succeed. File permission errors still stop startup with an error.

Summary argument validation from main is integrated with the pending capacity and retention checks. Integration tests reject malformed summary arguments after startup pruning, then verify that a valid summary and HTTP history/export still contain the valid reading.

Direct CSV export calls reject invalid clock types before accessing SQLite. Equivalent time-zone-aware clocks select the same rows. When a caller supplies a custom row limit, the rejection message reports that limit instead of always saying 10000.
