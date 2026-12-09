"""Run a local mock-only exporter with an ephemeral scrape token."""

import json
import secrets
import sys
import time

from .aggregator import TelemetryAggregator
from .server import LoopbackMetricsServer


def main() -> int:
    aggregator = TelemetryAggregator()
    aggregator.ingest(
        {
            "timestamp": "2026-12-07T12:00:00Z",
            "process": {
                "rssBytes": 104857600,
                "cpuPercent": 12.5,
                "treeRssBytes": 125829120,
                "swapBytes": 0,
                "memoryPressure": "normal",
            },
            "model": {"id": "mock-4B", "loaded": True, "backend": "cpu", "contextTokens": 256},
            "request": {
                "state": "completed",
                "queueDepth": 0,
                "ttftMs": 180,
                "totalMs": 1200,
                "tokensGenerated": 24,
                "toolSuccessCount": 1,
                "toolErrorCount": 0,
                "restartCount": 0,
                "hungCount": 0,
            },
        }
    )
    token = secrets.token_urlsafe(32)
    server = LoopbackMetricsServer(aggregator, token)
    server.start()
    host, port = server.address
    print(json.dumps({"address": f"http://{host}:{port}/metrics", "token": server.token}))
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        return 0
    finally:
        server.close()


if __name__ == "__main__":
    sys.exit(main())
