import sys
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "source"
sys.path.insert(0, str(SOURCE))


def valid_event(**overrides):
    event = {
        "timestamp": "2026-12-07T10:00:00Z",
        "process": {
            "rssBytes": 104857600,
            "cpuPercent": 12.5,
            "treeRssBytes": 125829120,
            "swapBytes": 0,
            "memoryPressure": "normal",
        },
        "model": {
            "id": "mock-model-4B",
            "loaded": True,
            "backend": "cpu",
            "contextTokens": 256,
        },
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
    for section, values in overrides.items():
        if section == "timestamp":
            event[section] = values["timestamp"]
        else:
            event[section].update(values)
    return event
