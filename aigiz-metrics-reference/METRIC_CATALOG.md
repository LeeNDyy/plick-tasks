# Metric catalog and budget

This catalog is the bounded output contract for the accepted `telemetry-v1`
input. The input schema is unchanged. The exporter never exports raw model
identifiers, request/chat identifiers, tool names, error messages, prompts,
paths, or filenames.

| Metric | OpenMetrics type | Labels | Retention | Source and behavior |
|---|---|---|---|---|
| `plic_process_rss_bytes` | gauge | none | Latest accepted event only | `process.rssBytes` |
| `plic_process_cpu_percent` | gauge | none | Latest accepted event only | `process.cpuPercent` |
| `plic_process_tree_rss_bytes` | gauge | none | Latest accepted event only; omitted when missing | `process.treeRssBytes` |
| `plic_process_swap_bytes` | gauge | none | Latest accepted event only; omitted when missing | `process.swapBytes` |
| `plic_memory_pressure` | gauge | `pressure` | Latest accepted event only | One-hot: `unknown`, `normal`, `warning`, `critical` |
| `plic_model_selected` | gauge | `model_class` | Latest accepted event only | One-hot: `4B`, `9B`, `other`, `unknown` |
| `plic_model_loaded` | gauge | `model_class` | Latest accepted event only | One-hot; all zero when the model is selected but not loaded |
| `plic_model_context_tokens` | gauge | none | Latest accepted event only; omitted when missing | `model.contextTokens` |
| `plic_inference_backend_info` | gauge | `backend` | Latest accepted event only | One-hot: `unknown`, `cpu`, `metal`, `cuda`, `vulkan`, `directml`, `rocm`, `mixed` |
| `plic_request_state` | gauge | `request_state` | Latest accepted event only | One-hot: `idle`, `queued`, `running`, `stopping`, `completed`, `failed`, `cancelled` |
| `plic_request_queue_depth` | gauge | none | Latest accepted event only; omitted when missing | `request.queueDepth` |
| `plic_request_ttft_milliseconds` | histogram | fixed `le` bucket | Cumulative since exporter start; fixed bucket array | `request.ttftMs`; terminal request events only |
| `plic_request_total_milliseconds` | histogram | fixed `le` bucket | Cumulative since exporter start; fixed bucket array | `request.totalMs`; terminal request events only |
| `plic_generation_tokens_per_second` | gauge | none | Latest accepted event only; omitted when unavailable | `tokensPerSecond`; otherwise derived from `tokensGenerated / totalMs` when possible |
| `plic_tool_events_total` | counter | `tool_result` | Cumulative since exporter start; saturating | `success` or `error`, from cumulative source-counter deltas |
| `plic_tool_errors_total` | counter | `error_class` | Cumulative since exporter start; saturating | `timeout`, `backend_unavailable`, `tool_failed`, `cancelled`, `malformed`, `other` |
| `plic_request_stop_total` | counter | none | Cumulative since exporter start; saturating | Transitions into `stopping`/`cancelled`, not repeated snapshots |
| `plic_runtime_restarts_total` | counter | none | Cumulative since exporter start; saturating | Delta of `request.restartCount` |
| `plic_runtime_hung_total` | counter | none | Cumulative since exporter start; saturating | Delta of `request.hungCount` |
| `plic_invalid_events_total` | counter | `validation_reason` | Cumulative since exporter start; saturating | `malformed`, `unknown`, `missing_field`, `invalid_type`, `out_of_range` |
| `plic_platform_backend_available` | gauge | none | Latest accepted event only | 0 means backend unavailable/unknown |
| `plic_platform_pressure_available` | gauge | none | Latest accepted event only | 0 means pressure unavailable/unknown |
| `plic_platform_swap_available` | gauge | none | Latest accepted event only | 0 means swap unavailable, not a zero-valued measurement |
| `plic_platform_tree_rss_available` | gauge | none | Latest accepted event only | 0 means tree RSS unavailable, not a zero-valued measurement |

Latency bucket upper bounds in milliseconds are fixed at `50, 100, 250, 500,
1000, 2500, 5000, 10000, 30000, 60000`, plus `+Inf`, `_count`, and `_sum`.
No event-controlled value becomes a label.
Dynamic enum labels are limited to `model_class`, `backend`, `request_state`,
`pressure`, `tool_result`, `error_class`, and `validation_reason`. Histograms use
the fixed OpenMetrics `le` bucket label with only the numeric bounds above.

## Exact series budget

The maximum is **80 series**, not a target that grows with traffic:

| Group | Maximum series |
|---|---:|
| Process, context, queue, throughput scalar gauges | 7 |
| Memory-pressure one-hot | 4 |
| Selected and loaded model classes | 8 |
| Backend one-hot | 8 |
| Request-state one-hot | 7 |
| Platform availability gauges (no labels) | 4 |
| Two ten-boundary histograms (`10` buckets + `+Inf` + count + sum each) | 26 |
| Tool outcomes | 2 |
| Tool error classes | 6 |
| Stop, restart, hung counters | 3 |
| Invalid-event reasons | 5 |
| **Maximum** | **80** |

Optional scalar platform measurements are omitted when absent. In particular,
unavailable swap, pressure, tree RSS, or backend data is not exported as a
zero measurement; availability is explicit.

## Retention and aggregation

The aggregator retains only the latest accepted gauge/state values, fixed-size
cumulative histogram arrays, saturating counters, and the previous cumulative
source-counter values needed to calculate deltas. All state is in-memory and is
reset when the exporter process restarts. It stores no event list, timestamp
history, or arbitrary label values. Counters and sums saturate at signed 64-bit
max to keep their representation bounded.

Input validation requires the exact v1 object shape and rejects unknown fields
and enum values. Resource guards cap model IDs at 256 characters, error codes
at 128 characters, numeric gauge values at `1e12`, and integer fields at signed
64-bit max. These source values are used transiently only; model IDs and error
text are reduced to bounded categories and never stored.

The timestamp is validated but deliberately not used to age or evict data.
Therefore wall-clock jumps cannot expand retention or change lifetime
aggregates. Repeated terminal snapshots are each treated as measurements:
v1 has no request identifier with which to safely deduplicate them.

