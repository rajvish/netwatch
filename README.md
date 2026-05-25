# NetWatch

Network and camera monitoring dashboard for Ubuntu 22.04.

## Requirements

### Backend
- Measure latency every 10 seconds by pinging `8.8.8.8` and the local ISP gateway (auto-detected via `ip route`)
- Measure download and upload bandwidth every 5 minutes using `speedtest-cli`
- Count mp4 files written in the last hour for FrontCamera, BackCamera, and SideCamera every 60 seconds
- Serve all results via a Flask HTTP API
- Store up to 24 hours of readings in a SQLite database (older records are purged automatically)
- Runs as a systemd service — survives terminal close and restarts on failure

### Frontend
- Live-updating dashboard in a browser, auto-refresh every 10 seconds
- Line chart: latency for the last hour (one series per host)
- Line chart: download and upload bandwidth over the last 24 hours
- Line chart: mp4 file count per camera over the last 4 hours (Front / Back / Side in distinct colors)

## Project Structure

```
netwatch/
├── backend/
│   ├── app.py           # Flask application and API routes
│   ├── camera.py        # mp4 file counting scoped to relevant date directories
│   ├── db.py            # SQLite schema, insert helpers, query helpers
│   ├── monitor.py       # Background threads: ping, speedtest, camera
│   └── requirements.txt
├── frontend/
│   └── index.html       # Self-contained dashboard (Chart.js via CDN)
└── netwatch.service     # systemd unit file
```

## Setup (Ubuntu 22.04)

```bash
# System dependencies
sudo apt update
sudo apt install -y python3-pip python3-venv iputils-ping

# Python environment
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running as a systemd service (recommended)

```bash
sudo cp netwatch.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable netwatch   # start on boot
sudo systemctl start netwatch
```

```bash
sudo systemctl status netwatch   # check status
journalctl -u netwatch -f        # stream logs
sudo systemctl restart netwatch  # restart after code changes
sudo systemctl stop netwatch     # stop
```

## Running manually

```bash
cd backend
source .venv/bin/activate
python app.py
```

Open **`http://localhost:5000`** in a browser. The Flask server also serves the frontend.

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/latency` | Latency readings for the last hour |
| `GET /api/bandwidth` | Bandwidth readings for the last 24 hours |
| `GET /api/camera/history` | mp4 file counts per camera for the last 4 hours |
| `GET /api/status` | Health check |

All responses are JSON arrays ordered by timestamp (UTC ISO 8601).

## Camera directories

| Camera | Path |
|---|---|
| FrontCamera | `/home/rajvish/cameras/FrontCamera` |
| BackCamera | `/home/rajvish/cameras/BackCamera` |
| SideCamera | `/home/rajvish/cameras/SideCamera` |

Directory structure: `<camera>/<YYYY-MM-DD>/001/<type>/<HH>/<filename>.mp4`
