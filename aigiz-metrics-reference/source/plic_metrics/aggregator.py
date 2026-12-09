"""Validate telemetry-v1 events and retain only bounded aggregates."""

from collections.abc import Mapping
from datetime import datetime
import math
import re
from typing import Any


MODEL_CLASSES = ("4B", "9B", "other", "unknown")
BACKENDS = ("unknown", "cpu", "metal", "cuda", "vulkan", "directml", "rocm", "mixed")
PRESSURES = ("unknown", "normal", "warning", "critical")
REQUEST_STATES = ("idle", "queued", "running", "stopping", "completed", "failed", "cancelled")
TOOL_RESULTS = ("success", "error")
ERROR_CLASSES = ("timeout", "backend_unavailable", "tool_failed", "cancelled", "malformed", "other")
INVALID_REASONS = ("malformed", "unknown", "missing_field", "invalid_type", "out_of_range")
PLATFORM_METRICS = ("backend", "memory_pressure", "swap_bytes", "tree_rss_bytes")
LATENCY_BUCKETS_MS = (50, 100, 250, 500, 1000, 2500, 5000, 10000, 30000, 60000)
SERIES_BUDGET = 80
MAX_INTEGER = 9_223_372_036_854_775_807
MAX_NUMBER = 1_000_000_000_000.0

_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
_MODEL_4B_RE = re.compile(r"(?<![A-Za-z0-9])4b(?![A-Za-z0-9])", re.IGNORECASE)
_MODEL_9B_RE = re.compile(r"(?<![A-Za-z0-9])9b(?![A-Za-z0-9])", re.IGNORECASE)


def _saturating_add(left: int, right: int) -> int:
    return min(left + right, MAX_INTEGER)


class TelemetryValidationError(ValueError):
    """A rejected event with a bounded, non-sensitive reason code."""

    def __init__(self, reason: str) -> None:
        if reason not in INVALID_REASONS:
            raise ValueError("invalid validation reason")
        self.reason = reason
        super().__init__(reason)


def _check_keys(value: Mapping[str, Any], required: set[str], allowed: set[str]) -> None:
    if not required.issubset(value):
        raise TelemetryValidationError("missing_field")
    if len(value) > len(allowed) or any(key not in allowed for key in value):
        raise TelemetryValidationError("unknown")


def _integer(value: Any, *, required: bool = False) -> int | None:
    if value is None and not required:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise TelemetryValidationError("invalid_type")
    if value < 0 or value > MAX_INTEGER:
        raise TelemetryValidationError("out_of_range")
    return value


def _number(value: Any, *, required: bool = False) -> float | None:
    if value is None and not required:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TelemetryValidationError("invalid_type")
    if isinstance(value, int) and (value > MAX_NUMBER or value < -MAX_NUMBER):
        raise TelemetryValidationError("out_of_range")
    number = float(value)
    if not math.isfinite(number):
        raise TelemetryValidationError("invalid_type")
    if number < 0 or number > MAX_NUMBER:
        raise TelemetryValidationError("out_of_range")
    return number


def _enum(value: Any, choices: tuple[str, ...]) -> str:
    if not isinstance(value, str):
        raise TelemetryValidationError("invalid_type")
    if value not in choices:
        raise TelemetryValidationError("unknown")
    return value


def _timestamp(value: Any) -> None:
    if not isinstance(value, str):
        raise TelemetryValidationError("invalid_type")
    if len(value) > 64 or not _TIMESTAMP_RE.fullmatch(value):
        raise TelemetryValidationError("malformed")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TelemetryValidationError("malformed") from exc
    if parsed.utcoffset() is None:
        raise TelemetryValidationError("malformed")


def _model_class(model_id: str) -> str:
    if not model_id.strip():
        return "unknown"
    has_4b = _MODEL_4B_RE.search(model_id) is not None
    has_9b = _MODEL_9B_RE.search(model_id) is not None
    if has_4b and not has_9b:
        return "4B"
    if has_9b and not has_4b:
        return "9B"
    return "other"


def _error_class(error_code: str | None) -> str:
    if error_code is None:
        return "other"
    normalized = error_code.strip().lower()
    if normalized in ("timeout", "request_timeout", "tool_timeout"):
        return "timeout"
    if normalized in ("backend_unavailable", "backend_missing"):
        return "backend_unavailable"
    if normalized in ("cancelled", "canceled", "stopped"):
        return "cancelled"
    if normalized in ("malformed", "invalid_input"):
        return "malformed"
    if normalized in ("tool_failed", "execution_failed"):
        return "tool_failed"
    return "other"


def _validated_event(event: Any) -> dict[str, Any]:
    if not isinstance(event, Mapping):
        raise TelemetryValidationError("malformed")
    _check_keys(
        event,
        {"timestamp", "process", "model", "request"},
        {"timestamp", "process", "model", "request"},
    )
    _timestamp(event["timestamp"])

    process = event["process"]
    if not isinstance(process, Mapping):
        raise TelemetryValidationError("invalid_type")
    _check_keys(
        process,
        {"rssBytes", "cpuPercent"},
        {"rssBytes", "cpuPercent", "treeRssBytes", "swapBytes", "memoryPressure"},
    )
    rss_bytes = _integer(process["rssBytes"], required=True)
    cpu_percent = _number(process["cpuPercent"], required=True)
    tree_rss_bytes = _integer(process.get("treeRssBytes"))
    swap_bytes = _integer(process.get("swapBytes"))
    pressure = process.get("memoryPressure")
    if pressure is not None:
        pressure = _enum(pressure, PRESSURES)

    model = event["model"]
    if not isinstance(model, Mapping):
        raise TelemetryValidationError("invalid_type")
    _check_keys(
        model,
        {"id", "loaded"},
        {"id", "loaded", "backend", "contextTokens"},
    )
    model_id = model["id"]
    if not isinstance(model_id, str):
        raise TelemetryValidationError("invalid_type")
    if len(model_id) > 256:
        raise TelemetryValidationError("out_of_range")
    if not isinstance(model["loaded"], bool):
        raise TelemetryValidationError("invalid_type")
    backend = model.get("backend")
    if backend is not None:
        backend = _enum(backend, BACKENDS)
    context_tokens = _integer(model.get("contextTokens"))

    request = event["request"]
    if not isinstance(request, Mapping):
        raise TelemetryValidationError("invalid_type")
    _check_keys(
        request,
        {"state"},
        {
            "state",
            "queueDepth",
            "ttftMs",
            "totalMs",
            "tokensGenerated",
            "tokensPerSecond",
            "toolSuccessCount",
            "toolErrorCount",
            "restartCount",
            "hungCount",
            "errorCode",
        },
    )
    state = _enum(request["state"], REQUEST_STATES)
    queue_depth = _integer(request.get("queueDepth"))
    ttft_ms = _integer(request.get("ttftMs"))
    total_ms = _integer(request.get("totalMs"))
    tokens_generated = _integer(request.get("tokensGenerated"))
    tokens_per_second = _number(request.get("tokensPerSecond"))
    tool_success_count = _integer(request.get("toolSuccessCount"))
    tool_error_count = _integer(request.get("toolErrorCount"))
    restart_count = _integer(request.get("restartCount"))
    hung_count = _integer(request.get("hungCount"))
    error_code = request.get("errorCode")
    if error_code is not None:
        if not isinstance(error_code, str):
            raise TelemetryValidationError("invalid_type")
        if len(error_code) > 128:
            raise TelemetryValidationError("out_of_range")
    if (
        tokens_per_second is None
        and tokens_generated is not None
        and total_ms
        and tokens_generated * 1000.0 / total_ms > MAX_NUMBER
    ):
        raise TelemetryValidationError("out_of_range")

    return {
        "rss_bytes": rss_bytes,
        "cpu_percent": cpu_percent,
        "tree_rss_bytes": tree_rss_bytes,
        "swap_bytes": swap_bytes,
        "pressure": pressure,
        "model_class": _model_class(model_id),
        "model_loaded": model["loaded"],
        "backend": backend,
        "context_tokens": context_tokens,
        "state": state,
        "queue_depth": queue_depth,
        "ttft_ms": ttft_ms,
        "total_ms": total_ms,
        "tokens_generated": tokens_generated,
        "tokens_per_second": tokens_per_second,
        "tool_success_count": tool_success_count,
        "tool_error_count": tool_error_count,
        "restart_count": restart_count,
        "hung_count": hung_count,
        "error_class": _error_class(error_code),
    }


class TelemetryAggregator:
    """Constant-space accumulator; raw events and unbounded labels are never kept."""

    def __init__(self) -> None:
        self._gauges: dict[str, float | int | None] = {
            "process_rss_bytes": None,
            "process_cpu_percent": None,
            "process_tree_rss_bytes": None,
            "process_swap_bytes": None,
            "model_context_tokens": None,
            "request_queue_depth": None,
            "tokens_per_second": None,
        }
        self._selected_model: str | None = None
        self._loaded_model: str | None = None
        self._backend = "unknown"
        self._pressure = "unknown"
        self._request_state: str | None = None
        self._platform_available = {name: False for name in PLATFORM_METRICS}
        self._histograms = {
            "ttft": {"counts": [0] * len(LATENCY_BUCKETS_MS), "count": 0, "sum": 0},
            "total": {"counts": [0] * len(LATENCY_BUCKETS_MS), "count": 0, "sum": 0},
        }
        self._tool_results = {name: 0 for name in TOOL_RESULTS}
        self._tool_errors = {name: 0 for name in ERROR_CLASSES}
        self._invalid_events = {name: 0 for name in INVALID_REASONS}
        self._stop_total = 0
        self._restart_total = 0
        self._hung_total = 0
        self._last_request_state: str | None = None
        self._source_counts: dict[str, int] = {}

    def ingest(self, event: Any) -> bool:
        """Aggregate one schema-v1 event; rejected inputs increment bounded counters."""
        try:
            row = _validated_event(event)
        except TelemetryValidationError as exc:
            self._invalid_events[exc.reason] = min(
                self._invalid_events[exc.reason] + 1, MAX_INTEGER
            )
            return False

        self._gauges["process_rss_bytes"] = row["rss_bytes"]
        self._gauges["process_cpu_percent"] = row["cpu_percent"]
        self._gauges["process_tree_rss_bytes"] = row["tree_rss_bytes"]
        self._gauges["process_swap_bytes"] = row["swap_bytes"]
        self._gauges["model_context_tokens"] = row["context_tokens"]
        self._gauges["request_queue_depth"] = row["queue_depth"]
        throughput = row["tokens_per_second"]
        if throughput is None and row["tokens_generated"] is not None and row["total_ms"]:
            throughput = row["tokens_generated"] * 1000.0 / row["total_ms"]
        self._gauges["tokens_per_second"] = throughput

        self._selected_model = row["model_class"]
        self._loaded_model = row["model_class"] if row["model_loaded"] else None
        self._backend = row["backend"] or "unknown"
        self._pressure = row["pressure"] or "unknown"
        self._request_state = row["state"]
        self._platform_available["tree_rss_bytes"] = row["tree_rss_bytes"] is not None
        self._platform_available["swap_bytes"] = row["swap_bytes"] is not None
        self._platform_available["memory_pressure"] = row["pressure"] not in (None, "unknown")
        self._platform_available["backend"] = row["backend"] not in (None, "unknown")

        if row["state"] in ("completed", "failed", "cancelled"):
            if row["ttft_ms"] is not None:
                self._observe("ttft", row["ttft_ms"])
            if row["total_ms"] is not None:
                self._observe("total", row["total_ms"])

        stop_states = ("stopping", "cancelled")
        if row["state"] in stop_states and self._last_request_state not in stop_states:
            self._stop_total = _saturating_add(self._stop_total, 1)
        self._last_request_state = row["state"]

        self._add_source_counter("tool_success_count", row["tool_success_count"])
        error_delta = self._add_source_counter("tool_error_count", row["tool_error_count"])
        if error_delta:
            self._tool_errors[row["error_class"]] = _saturating_add(
                self._tool_errors[row["error_class"]], error_delta
            )
        self._add_source_counter("restart_count", row["restart_count"])
        self._add_source_counter("hung_count", row["hung_count"])
        return True

    def _add_source_counter(self, name: str, current: int | None) -> int:
        if current is None:
            return 0
        previous = self._source_counts.get(name, 0)
        delta = current - previous if current >= previous else current
        self._source_counts[name] = current
        if name == "tool_success_count":
            self._tool_results["success"] = _saturating_add(self._tool_results["success"], delta)
        elif name == "tool_error_count":
            self._tool_results["error"] = _saturating_add(self._tool_results["error"], delta)
        elif name == "restart_count":
            self._restart_total = _saturating_add(self._restart_total, delta)
        elif name == "hung_count":
            self._hung_total = _saturating_add(self._hung_total, delta)
        return delta

    def _observe(self, name: str, value: int) -> None:
        histogram = self._histograms[name]
        histogram["count"] = _saturating_add(histogram["count"], 1)
        histogram["sum"] = _saturating_add(histogram["sum"], value)
        for index, upper_bound in enumerate(LATENCY_BUCKETS_MS):
            if value <= upper_bound:
                histogram["counts"][index] = _saturating_add(
                    histogram["counts"][index], 1
                )

    def snapshot(self) -> dict[str, Any]:
        """Return a bounded copy suitable for rendering or tests."""
        return {
            "gauges": dict(self._gauges),
            "selected_model": self._selected_model,
            "loaded_model": self._loaded_model,
            "backend": self._backend,
            "pressure": self._pressure,
            "request_state": self._request_state,
            "platform_available": dict(self._platform_available),
            "histograms": {
                name: {
                    "counts": tuple(values["counts"]),
                    "count": values["count"],
                    "sum": values["sum"],
                }
                for name, values in self._histograms.items()
            },
            "tool_results": dict(self._tool_results),
            "tool_errors": dict(self._tool_errors),
            "invalid_events": dict(self._invalid_events),
            "stop_total": self._stop_total,
            "restart_total": self._restart_total,
            "hung_total": self._hung_total,
        }

