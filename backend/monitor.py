import re
import shutil
import subprocess
import threading
import time
import logging

import speedtest as speedtest_lib

from camera import CAMERAS, count_mp4_files
from db import insert_bandwidth, insert_camera_reading, insert_latency

log = logging.getLogger(__name__)

PING_INTERVAL = 10        # seconds
SPEEDTEST_INTERVAL = 300  # seconds (5 minutes)
CAMERA_INTERVAL = 60      # seconds (1 minute)
PING_BIN = shutil.which("ping") or "/usr/bin/ping"


def _get_default_gateway() -> str | None:
    try:
        out = subprocess.check_output(["/sbin/ip", "route"], text=True)
        m = re.search(r"default via (\S+)", out)
        return m.group(1) if m else None
    except Exception as e:
        log.warning("Could not detect gateway: %s", e)
        return None


def _ping(host: str) -> float | None:
    try:
        out = subprocess.check_output(
            [PING_BIN, "-c", "1", "-W", "2", host],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        m = re.search(r"time=(\d+\.?\d*)", out)
        return float(m.group(1)) if m else None
    except subprocess.CalledProcessError:
        return None
    except Exception as e:
        log.warning("Ping to %s failed: %s", host, e)
        return None


def _latency_loop():
    gateway = _get_default_gateway()
    if gateway:
        log.info("ISP gateway detected: %s", gateway)
    else:
        log.warning("No ISP gateway detected; will only ping 8.8.8.8")

    hosts = [h for h in ["8.8.8.8", gateway] if h]

    while True:
        try:
            for host in hosts:
                ms = _ping(host)
                insert_latency(host, ms)
                log.info("latency %s → %s ms", host, ms)
        except Exception as e:
            log.error("Latency loop error: %s", e)
        time.sleep(PING_INTERVAL)


def _speedtest_loop():
    while True:
        try:
            st = speedtest_lib.Speedtest(secure=True)
            st.get_best_server()
            dl = st.download() / 1e6
            ul = st.upload() / 1e6
            insert_bandwidth(dl, ul)
            log.info("speedtest: ↓%.1f Mbps ↑%.1f Mbps", dl, ul)
        except Exception as e:
            log.error("Speedtest failed: %s", e)
        time.sleep(SPEEDTEST_INTERVAL)


def _camera_loop():
    while True:
        try:
            for camera in CAMERAS:
                count = count_mp4_files(camera)
                insert_camera_reading(camera, count)
                log.info("camera %s → %d mp4 files (last 1h)", camera, count)
        except Exception as e:
            log.error("Camera loop error: %s", e)
        time.sleep(CAMERA_INTERVAL)


def start_monitors():
    for target, name in [
        (_latency_loop,  "latency"),
        (_speedtest_loop, "speedtest"),
        (_camera_loop,   "camera"),
    ]:
        t = threading.Thread(target=target, name=name, daemon=True)
        t.start()
        log.info("Started %s monitor thread", name)
