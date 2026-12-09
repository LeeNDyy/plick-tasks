ALLOWED = {"cpu_percent", "rss_bytes", "tree_rss_bytes", "swap_bytes",
           "queue_depth", "ttft_ms", "total_ms", "tokens_per_second",
           "error_count", "restart_count", "hung_count"}


def bounded_summary(events):
    result = {name: [] for name in sorted(ALLOWED)}
    for event in events:
        for name, value in event.items():
            if name in ALLOWED and isinstance(value, (int, float)):
                result[name].append(value)
    return {name: {"count": len(values), "max": max(values) if values else None}
            for name, values in result.items()}

