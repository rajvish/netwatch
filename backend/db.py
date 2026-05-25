import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

DB_PATH = "netwatch.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS latency_readings (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ts        TEXT NOT NULL,
                host      TEXT NOT NULL,
                latency_ms REAL
            );
            CREATE INDEX IF NOT EXISTS idx_latency_ts ON latency_readings(ts);

            CREATE TABLE IF NOT EXISTS bandwidth_readings (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                ts            TEXT NOT NULL,
                download_mbps REAL,
                upload_mbps   REAL
            );
            CREATE INDEX IF NOT EXISTS idx_bandwidth_ts ON bandwidth_readings(ts);

            CREATE TABLE IF NOT EXISTS camera_readings (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ts        TEXT NOT NULL,
                camera    TEXT NOT NULL,
                mp4_count INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_camera_ts ON camera_readings(ts);
        """)


def insert_latency(host: str, latency_ms: float | None):
    _purge("latency_readings", hours=24)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO latency_readings (ts, host, latency_ms) VALUES (?, ?, ?)",
            (datetime.utcnow().isoformat(), host, latency_ms),
        )


def insert_bandwidth(download_mbps: float, upload_mbps: float):
    _purge("bandwidth_readings", hours=24)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO bandwidth_readings (ts, download_mbps, upload_mbps) VALUES (?, ?, ?)",
            (datetime.utcnow().isoformat(), download_mbps, upload_mbps),
        )


def query_latency(hours: int = 1) -> list[dict]:
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ts, host, latency_ms FROM latency_readings WHERE ts >= ? ORDER BY ts",
            (cutoff,),
        ).fetchall()
    return [dict(r) for r in rows]


def query_bandwidth(hours: int = 24) -> list[dict]:
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ts, download_mbps, upload_mbps FROM bandwidth_readings WHERE ts >= ? ORDER BY ts",
            (cutoff,),
        ).fetchall()
    return [dict(r) for r in rows]


def insert_camera_reading(camera: str, mp4_count: int):
    _purge("camera_readings", hours=24)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO camera_readings (ts, camera, mp4_count) VALUES (?, ?, ?)",
            (datetime.utcnow().isoformat(), camera, mp4_count),
        )


def query_camera_readings(hours: int = 4) -> list[dict]:
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ts, camera, mp4_count FROM camera_readings WHERE ts >= ? ORDER BY ts",
            (cutoff,),
        ).fetchall()
    return [dict(r) for r in rows]


def _purge(table: str, hours: int):
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    with get_conn() as conn:
        conn.execute(f"DELETE FROM {table} WHERE ts < ?", (cutoff,))
