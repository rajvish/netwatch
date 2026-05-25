import logging
import os

from flask import Flask, jsonify, send_from_directory

from camera import CAMERAS, count_mp4_files
from db import init_db, query_bandwidth, query_camera_readings, query_latency
from monitor import start_monitors

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/latency")
def latency():
    return no_cache(jsonify(query_latency(hours=1)))


@app.route("/api/bandwidth")
def bandwidth():
    return no_cache(jsonify(query_bandwidth(hours=24)))


@app.route("/api/camera/history")
def camera_history():
    return no_cache(jsonify(query_camera_readings(hours=4)))


@app.route("/api/status")
def status():
    return no_cache(jsonify({"status": "ok"}))


if __name__ == "__main__":
    init_db()
    start_monitors()
    app.run(host="0.0.0.0", port=5000, use_reloader=False)
