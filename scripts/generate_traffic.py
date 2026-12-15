#!/usr/bin/env python3
"""Generate low-rate, bounded traffic so local canary analysis has samples."""

import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--duration", type=int, default=180)
    parser.add_argument("--interval", type=float, default=0.5)
    args = parser.parse_args()
    deadline = time.monotonic() + max(1, min(args.duration, 900))
    sequence = 0
    while time.monotonic() < deadline:
        endpoint = "/api/v1/work?delay_ms=10" if sequence % 4 == 0 else "/"
        request = Request(f"{args.url.rstrip('/')}{endpoint}", headers={"X-Request-ID": f"demo-{sequence}"})
        try:
            with urlopen(request, timeout=3) as response:
                response.read()
        except (HTTPError, URLError, TimeoutError) as error:
            print(json.dumps({"event": "request_failed", "sequence": sequence, "error": str(error)}))
        sequence += 1
        time.sleep(max(0.05, min(args.interval, 5)))
    print(json.dumps({"event": "traffic_complete", "requests": sequence}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
