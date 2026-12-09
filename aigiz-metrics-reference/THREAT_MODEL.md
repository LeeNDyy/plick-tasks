# Threat model

## Scope and assets

This is a local, mock-only OpenMetrics exporter. It consumes already-structured
`telemetry-v1` objects in process and does not connect to live Plic chats. Assets
are local telemetry, availability of the inference producer, and the integrity
of the metrics endpoint.

## Threats and controls

| Threat | Control |
|---|---|
| Remote network client scrapes metrics | HTTP server binds a constant `127.0.0.1`; there is no configurable host or wildcard bind |
| Untrusted local process scrapes metrics | Per-run random bearer token, compared in constant time; no token in URL; server emits no request logs |
| Scraper tries to mutate exporter or submit events | Only `GET /metrics` is accepted; other paths are 404 and write methods are 405 |
| Malformed, unknown, or oversized telemetry | Strict v1 shape and enum validation; numeric and string bounds; rejected events increment a fixed-reason counter |
| Cardinality/memory exhaustion | Finite label enums, 80-series ceiling, fixed histogram arrays, saturating counters; no raw events or arbitrary strings retained |
| User text or identifiers leak through metrics/logs | Raw model ID and error code are only inspected transiently; labels are normalized enums; HTTP request logging is disabled; failure log contains only `internal_error` |
| Exporter fault stops local inference | `FailureIsolatedSink` contains exceptions at the optional telemetry boundary, logs a sanitized error code, and returns `False` |
| Missing host/platform capability is mistaken for zero | Optional values are omitted and a corresponding fixed `plic_platform_*_available` gauge indicates availability |
| Clock moves backwards or jumps | Timestamp syntax is validated, but event time is not used for retention or aggregation windows |
| Slow local connection occupies exporter | Per-connection socket timeout is two seconds; synchronous HTTP server limits thread creation |

## Residual limitations

Loopback is not an authentication boundary between mutually trusted processes
on the same machine. The token is process-local and protects accidental or
unauthorized scrapes, but a same-user process able to inspect the parent process
or its standard output may obtain it. The standalone mock CLI prints its
ephemeral address and token for local development; production integration must
deliver the token over the parent/child channel, not a persistent log.

The exporter does not discover operating-system process trees, swap, pressure,
or GPU backends. These are supplied only when the adapter has them. No network,
Redis, scheduler, remote service, persistence, autostart, or background
collection is implemented.

