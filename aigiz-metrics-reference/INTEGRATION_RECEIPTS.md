# Integration receipts

| Consumer or boundary | Contract checked | Receipt/status |
|---|---|---|
| Arseniy (`@LeeNDyy8`) | Agreed bounded schema and labels before implementation | User confirmed agreement on 2026-12-08; no consumer runtime or code was available to run |
| Bogdan (`@Zoshibka12`) | Bounded `model_class` plus backend/context/latency/throughput fields | User confirmed agreement on 2026-12-08; no consumer runtime or code was available to run |
| Supplied Plic `0.99.0-rc1` | Local 4B model inference through bundled engine loopback API | `pass` as a native smoke test; TTFT 1,169.98 ms, total 2,333.61 ms, 18.16 tokens/s; summary in `evidence/logs/native-runtime-check.txt` |
| Plic r8 black-box runtime | Native process/model/request event adapter and protected UI chat path | `not_evaluated`: tested binary was `0.99.0-rc1`; exporter hook/UI path, 9B inference, raw native stdout/stderr, and screenshots were not tested/captured |
| Loopback exporter | Loopback bind, token guard, OpenMetrics output, invalid routes/methods | `pass`: covered by local unit/integration tests |
| Standalone mock CLI | Startup, authenticated scrape, OpenMetrics EOF, shutdown | `pass`: manual local smoke test; token redacted from `evidence/logs/cli-smoke.txt` |
| Grafana dashboard | Import and render against Grafana | `not_evaluated`: dashboard JSON syntax checked; no Grafana instance was available |

No live chats, documents, user telemetry, license material, or Plic internals
were accessed.
