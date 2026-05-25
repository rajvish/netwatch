import time
from datetime import datetime, timedelta
from pathlib import Path

CAMERAS = {
    "FrontCamera": "/home/rajvish/cameras/FrontCamera",
    "BackCamera":  "/home/rajvish/cameras/BackCamera",
    "SideCamera":  "/home/rajvish/cameras/SideCamera",
}


def count_mp4_files(camera: str, hours: int = 1) -> int:
    base = Path(CAMERAS[camera])
    cutoff = time.time() - hours * 3600

    # Only scan date directories that can contain files within the window.
    # The directory name format is YYYY-MM-DD so we check today + yesterday.
    now = datetime.now()
    candidate_dates = [
        (now - timedelta(days=d)).strftime("%Y-%m-%d")
        for d in range(hours // 24 + 2)
    ]

    count = 0
    for date_str in candidate_dates:
        date_dir = base / date_str
        if not date_dir.is_dir():
            continue
        for f in date_dir.rglob("*.mp4"):
            try:
                if f.stat().st_mtime >= cutoff:
                    count += 1
            except OSError:
                pass
    return count
