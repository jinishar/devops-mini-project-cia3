"""DevOps mini project - a small Task API instrumented for Prometheus."""
import os
import time
import socket

from flask import Flask, jsonify, request, Response, g
from prometheus_client import (
    Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST,
)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

REQUEST_COUNT = Counter(
    "app_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds", "Request latency in seconds", ["endpoint"]
)
TASKS_GAUGE = Gauge("app_tasks_total", "Number of tasks currently stored")
APP_INFO = Gauge("app_info", "Application info", ["version"])


def create_app():
    app = Flask(__name__)
    tasks = {}
    counter = {"next_id": 1}
    APP_INFO.labels(version=APP_VERSION).set(1)

    @app.before_request
    def _start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def _record_metrics(response):
        endpoint = request.url_rule.rule if request.url_rule else "unknown"
        if endpoint != "/metrics":
            REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
            REQUEST_LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
        return response

    @app.get("/")
    def index():
        return jsonify(
            message="DevOps Mini Project - Task API",
            version=APP_VERSION,
            hostname=socket.gethostname(),
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/ready")
    def ready():
        return jsonify(status="ready")

    @app.get("/api/tasks")
    def list_tasks():
        return jsonify(list(tasks.values()))

    @app.post("/api/tasks")
    def create_task():
        data = request.get_json(silent=True) or {}
        title = str(data.get("title", "")).strip()
        if not title:
            return jsonify(error="title is required"), 400
        task = {"id": counter["next_id"], "title": title, "done": False}
        tasks[task["id"]] = task
        counter["next_id"] += 1
        TASKS_GAUGE.set(len(tasks))
        return jsonify(task), 201

    @app.put("/api/tasks/<int:task_id>")
    def update_task(task_id):
        task = tasks.get(task_id)
        if task is None:
            return jsonify(error="not found"), 404
        data = request.get_json(silent=True) or {}
        if "title" in data:
            task["title"] = str(data["title"]).strip() or task["title"]
        if "done" in data:
            task["done"] = bool(data["done"])
        return jsonify(task)

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id):
        if tasks.pop(task_id, None) is None:
            return jsonify(error="not found"), 404
        TASKS_GAUGE.set(len(tasks))
        return "", 204

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
