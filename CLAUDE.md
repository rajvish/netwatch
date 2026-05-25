# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies (Ubuntu 22.04)
cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

# Run manually
cd backend && source .venv/bin/activate && python app.py

# systemd service (production)
sudo systemctl start|stop|restart|status netwatch
journalctl -u netwatch -f
```

## Architecture

The backend is a single Flask process (`app.py`) started at `http://0.0.0.0:5000`. It serves the frontend (`../frontend/index.html`) as a static file at `/` and exposes four API routes. Three daemon threads are started at launch via `monitor.start_monitors()`:

| Thread | File | Interval | What it does |
|---|---|---|---|
| latency | `monitor.py` | 10 s | Pings `8.8.8.8` and ISP gateway (auto-detected via `ip route`), stores ms to `latency_readings` |
| speedtest | `monitor.py` | 5 min | Runs `speedtest-cli`, stores Mbps to `bandwidth_readings` |
| camera | `monitor.py` | 60 s | Counts mp4 files written in the last hour for each camera, stores to `camera_readings` |

**`camera.py`** contains `count_mp4_files(camera, hours)`. It scopes the scan to only the relevant `YYYY-MM-DD` date directories — **never** use `rglob` from the camera root; the trees contain 75k+ files and will hang.

**`db.py`** uses a fresh SQLite connection per call (open → commit/rollback → close). Do not cache connections across threads — the Flask request thread will see stale data from the monitor thread's writes if connections are shared.

**`frontend/index.html`** is self-contained. It fetches all three API endpoints every 10 seconds and updates three Chart.js line charts. Always use `structuredClone(chartDefaults)` when creating each chart — shallow spread (`{ ...chartDefaults }`) causes Chart.js to share the `scales` object between charts and corrupts one of them.

## Key Constraints

- `use_reloader=False` is required in `app.run()` — Flask's reloader forks the process and double-starts the monitor threads.
- The ISP gateway is detected once at thread start. Restart the service to pick up network changes.
- `speedtest-cli` blocks for 15–30 s per run — expected.
- Camera directories: `FrontCamera`, `BackCamera`, `SideCamera` under `/home/rajvish/cameras/`. Structure: `<camera>/<YYYY-MM-DD>/001/<type>/<HH>/<filename>.mp4`.
- The systemd unit file is at `netwatch.service` in the project root. After any code change, run `sudo systemctl restart netwatch`.
