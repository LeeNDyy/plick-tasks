"""Render a fixed OpenMetrics catalog from a bounded aggregate snapshot."""

from .aggregator import (
    BACKENDS,
    ERROR_CLASSES,
    INVALID_REASONS,
    LATENCY_BUCKETS_MS,
    MODEL_CLASSES,
    PLATFORM_METRICS,
    PRESSURES,
    REQUEST_STATES,
    TOOL_RESULTS,
)


def _number(value: float | int) -> str:
    if isinstance(value, int):
        return str(value)
    return format(value, ".15g")


def _labels(**labels: str) -> str:
    if not labels:
        return ""
    return "{" + ",".join(f'{name}="{value}"' for name, value in labels.items()) + "}"


def _scalar(
    output: list[str],
    name: str,
    help_text: str,
    metric_type: str,
    rows: list[tuple[dict[str, str], float | int]],
) -> None:
    output.extend((f"# HELP {name} {help_text}", f"# TYPE {name} {metric_type}"))
    output.extend(f"{name}{_labels(**labels)} {_number(value)}" for labels, value in rows)


def _histogram(
    output: list[str],
    name: str,
    help_text: str,
    histogram: dict[str, int | tuple[int, ...]],
) -> None:
    output.extend((f"# HELP {name} {help_text}", f"# TYPE {name} histogram"))
    counts = histogram["counts"]
    for index, upper_bound in enumerate(LATENCY_BUCKETS_MS):
        output.append(f'{name}_bucket{{le="{upper_bound}"}} {counts[index]}')
    output.append(f'{name}_bucket{{le="+Inf"}} {histogram["count"]}')
    output.append(f'{name}_count {histogram["count"]}')
    output.append(f'{name}_sum {histogram["sum"]}')


def render_openmetrics(snapshot: dict) -> str:
    """Return OpenMetrics 1.0 text; every emitted label value is a fixed enum."""
    output: list[str] = []
    gauges = snapshot["gauges"]

    scalar_metrics = (
        ("plic_process_rss_bytes", "Resident memory of the Plic process in bytes.", "process_rss_bytes"),
        ("plic_process_cpu_percent", "CPU utilization of the Plic process in percent.", "process_cpu_percent"),
        ("plic_process_tree_rss_bytes", "Resident memory of the Plic process tree in bytes.", "process_tree_rss_bytes"),
        ("plic_process_swap_bytes", "Swap memory used by the Plic process in bytes.", "process_swap_bytes"),
        ("plic_model_context_tokens", "Current model context size in tokens.", "model_context_tokens"),
        ("plic_request_queue_depth", "Current queued request count.", "request_queue_depth"),
        ("plic_generation_tokens_per_second", "Current generation throughput in tokens per second.", "tokens_per_second"),
    )
    for name, help_text, key in scalar_metrics:
        value = gauges[key]
        if value is not None:
            _scalar(output, name, help_text, "gauge", [({}, value)])

    _scalar(
        output,
        "plic_memory_pressure",
        "Current memory pressure state, one-hot by fixed state.",
        "gauge",
        [({"pressure": value}, int(snapshot["pressure"] == value)) for value in PRESSURES],
    )
    _scalar(
        output,
        "plic_model_selected",
        "Selected model class, one-hot; raw model identifiers are never exported.",
        "gauge",
        [({"model_class": value}, int(snapshot["selected_model"] == value)) for value in MODEL_CLASSES],
    )
    _scalar(
        output,
        "plic_model_loaded",
        "Loaded model class, one-hot; raw model identifiers are never exported.",
        "gauge",
        [({"model_class": value}, int(snapshot["loaded_model"] == value)) for value in MODEL_CLASSES],
    )
    _scalar(
        output,
        "plic_inference_backend_info",
        "Current inference backend, one-hot by fixed backend.",
        "gauge",
        [({"backend": value}, int(snapshot["backend"] == value)) for value in BACKENDS],
    )
    _scalar(
        output,
        "plic_request_state",
        "Current request state, one-hot by fixed state.",
        "gauge",
        [
            ({"request_state": value}, int(snapshot["request_state"] == value))
            for value in REQUEST_STATES
        ],
    )
    availability_names = {
        "backend": "plic_platform_backend_available",
        "memory_pressure": "plic_platform_pressure_available",
        "swap_bytes": "plic_platform_swap_available",
        "tree_rss_bytes": "plic_platform_tree_rss_available",
    }
    for metric in PLATFORM_METRICS:
        _scalar(
            output,
            availability_names[metric],
            f"Whether optional {metric} telemetry is available in the latest event.",
            "gauge",
            [({}, int(snapshot["platform_available"][metric]))],
        )

    _histogram(
        output,
        "plic_request_ttft_milliseconds",
        "First-token latency in milliseconds for terminal request events.",
        snapshot["histograms"]["ttft"],
    )
    _histogram(
        output,
        "plic_request_total_milliseconds",
        "Total request latency in milliseconds for terminal request events.",
        snapshot["histograms"]["total"],
    )

    _scalar(
        output,
        "plic_tool_events_total",
        "Observed tool outcomes derived from cumulative telemetry counters.",
        "counter",
        [
            ({"tool_result": value}, snapshot["tool_results"][value])
            for value in TOOL_RESULTS
        ],
    )
    _scalar(
        output,
        "plic_tool_errors_total",
        "Tool errors by bounded error class; raw error text is never exported.",
        "counter",
        [({"error_class": value}, snapshot["tool_errors"][value]) for value in ERROR_CLASSES],
    )
    for name, help_text, key in (
        ("plic_request_stop_total", "Requests entering a stop or cancel state.", "stop_total"),
        ("plic_runtime_restarts_total", "Runtime restarts reported by telemetry.", "restart_total"),
        ("plic_runtime_hung_total", "Runtime hangs reported by telemetry.", "hung_total"),
    ):
        _scalar(output, name, help_text, "counter", [({}, snapshot[key])])

    _scalar(
        output,
        "plic_invalid_events_total",
        "Rejected telemetry events by bounded validation reason.",
        "counter",
        [
            ({"validation_reason": value}, snapshot["invalid_events"][value])
            for value in INVALID_REASONS
        ],
    )
    return "\n".join(output) + "\n# EOF\n"
