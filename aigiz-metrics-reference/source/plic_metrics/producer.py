"""Failure-isolated adapter for optional telemetry calls."""

import logging
from typing import Any, Protocol


class IngestSink(Protocol):
    def ingest(self, event: Any) -> bool:
        ...


class FailureIsolatedSink:
    """Keep telemetry failures from escaping into the inference producer."""

    def __init__(self, sink: IngestSink, logger: logging.Logger | None = None) -> None:
        self._sink = sink
        self._logger = logger or logging.getLogger(__name__)

    def submit(self, event: Any) -> bool:
        try:
            return self._sink.ingest(event)
        except Exception:
            self._logger.error("telemetry sink failed: internal_error")
            return False
