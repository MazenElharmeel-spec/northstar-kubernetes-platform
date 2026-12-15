#!/usr/bin/env python3
"""Small, dependency-free HTTP workload used to demonstrate the platform."""

from __future__ import annotations

import json
import os
import re
import signal
import threading
import time
import uuid
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


VERSION = os.getenv("SERVICE_VERSION", "dev")
PORT = int(os.getenv("PORT", "8080"))
MAX_DELAY_MS = int(os.getenv("MAX_WORK_DELAY_MS", "250"))
HISTOGRAM_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.3, 0.5, 1.0)
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
draining = threading.Event()
metrics_lock = threading.Lock()
request_counts: defaultdict[tuple[str, str, int], int] = defaultdict(int)
duration_counts: defaultdict[tuple[str, str], int] = defaultdict(int)
duration_sums: defaultdict[tuple[str, str], float] = defaultdict(float)
duration_buckets: defaultdict[tuple[str, str, float | str], int] = defaultdict(int)
start_time = time.monotonic()


def encode_metrics() -> str:
    """Render Prometheus text with bounded, application-defined labels."""
    lines = [
        "# HELP northstar_http_requests_total Total HTTP requests by normalized route.",
        "# TYPE northstar_http_requests_total counter",
    ]
    with metrics_lock:
        counts = sorted(request_counts.items())
        histogram_keys = sorted(duration_counts)
        bucket_values = dict(duration_buckets)
        sums = dict(duration_sums)
        totals = dict(duration_counts)
    for (route, method, status), value in counts:
        lines.append(
            f'northstar_http_requests_total{{route="{route}",method="{method}",status="{status}"}} {value}'
        )
    lines.extend(
        [
            "# HELP northstar_http_request_duration_seconds Request duration in seconds.",
            "# TYPE northstar_http_request_duration_seconds histogram",
        ]
    )
    for route, method in histogram_keys:
        for boundary in HISTOGRAM_BUCKETS:
            cumulative = bucket_values.get((route, method, boundary), 0)
            lines.append(
                f'northstar_http_request_duration_seconds_bucket{{route="{route}",method="{method}",le="{boundary:g}"}} {cumulative}'
            )
        cumulative += bucket_values.get((route, method, "+Inf"), 0)
        lines.append(
            f'northstar_http_request_duration_seconds_bucket{{route="{route}",method="{method}",le="+Inf"}} {cumulative}'
        )
        key = (route, method)
        lines.append(
            f'northstar_http_request_duration_seconds_sum{{route="{route}",method="{method}"}} {sums[key]:.9f}'
        )
        lines.append(
            f'northstar_http_request_duration_seconds_count{{route="{route}",method="{method}"}} {totals[key]}'
        )
    lines.extend(
        [
            "# HELP northstar_build_info Build metadata.",
            "# TYPE northstar_build_info gauge",
            f'northstar_build_info{{version="{VERSION}"}} 1',
            "# HELP northstar_process_uptime_seconds Process uptime in seconds.",
            "# TYPE northstar_process_uptime_seconds gauge",
            f"northstar_process_uptime_seconds {time.monotonic() - start_time:.3f}",
            "",
        ]
    )
    return "\n".join(lines)


class Handler(BaseHTTPRequestHandler):
    server_version = "Northstar"
    sys_version = ""

    def do_GET(self) -> None:
        started = time.monotonic()
        parsed = urlsplit(self.path)
        route = self.normalized_route(parsed.path)
        request_id = self.request_id()
        status = 200

        if parsed.path == "/health/live":
            payload = {"status": "alive"}
        elif parsed.path == "/health/ready":
            if draining.is_set():
                status = 503
                payload = {"status": "draining"}
            else:
                payload = {"status": "ready"}
        elif parsed.path == "/metrics":
            body = encode_metrics().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Request-ID", request_id)
            self.end_headers()
            self.wfile.write(body)
            return
        elif draining.is_set():
            status = 503
            payload = {"error": "service is draining", "request_id": request_id}
        elif parsed.path == "/":
            payload = {"service": "northstar-api", "version": VERSION, "request_id": request_id}
        elif parsed.path == "/api/v1/work":
            query = parse_qs(parsed.query)
            requested = query.get("delay_ms", ["0"])[0]
            try:
                delay_ms = min(max(int(requested), 0), MAX_DELAY_MS)
            except ValueError:
                status = 400
                delay_ms = 0
                payload = {"error": "delay_ms must be an integer", "request_id": request_id}
            if status == 200:
                if delay_ms:
                    time.sleep(delay_ms / 1000)
                payload = {"result": "ok", "delay_ms": delay_ms, "version": VERSION, "request_id": request_id}
        else:
            status = 404
            payload = {"error": "not found", "request_id": request_id}

        body = json.dumps(payload, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Request-ID", request_id)
        self.end_headers()
        self.wfile.write(body)
        self.record(route, status, time.monotonic() - started, request_id)

    @staticmethod
    def normalized_route(path: str) -> str:
        if path in ("/", "/health/live", "/health/ready", "/metrics", "/api/v1/work"):
            return path
        return "/__other__"

    def request_id(self) -> str:
        candidate = self.headers.get("X-Request-ID", "")
        return candidate if REQUEST_ID_PATTERN.fullmatch(candidate) else str(uuid.uuid4())

    def record(self, route: str, status: int, elapsed: float, request_id: str) -> None:
        method = "GET"
        with metrics_lock:
            request_counts[(route, method, status)] += 1
            duration_counts[(route, method)] += 1
            duration_sums[(route, method)] += elapsed
            for boundary in HISTOGRAM_BUCKETS:
                if elapsed <= boundary:
                    duration_buckets[(route, method, boundary)] += 1
            duration_buckets[(route, method, "+Inf")] += 1
        log = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "level": "info" if status < 500 else "error",
            "message": "http_request",
            "request_id": request_id,
            "method": method,
            "route": route,
            "status": status,
            "duration_ms": round(elapsed * 1000, 3),
            "version": VERSION,
        }
        print(json.dumps(log, separators=(",", ":")), flush=True)

    def log_message(self, _format: str, *_args: object) -> None:
        # Access logs are emitted as structured JSON by record().
        return


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True

    def begin_shutdown(_signum: int, _frame: object) -> None:
        draining.set()
        threading.Thread(target=server.shutdown, name="http-shutdown", daemon=True).start()

    signal.signal(signal.SIGTERM, begin_shutdown)
    signal.signal(signal.SIGINT, begin_shutdown)
    print(json.dumps({"level": "info", "message": "server_started", "port": PORT, "version": VERSION}), flush=True)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        server.server_close()
        print(json.dumps({"level": "info", "message": "server_stopped"}), flush=True)


if __name__ == "__main__":
    main()
