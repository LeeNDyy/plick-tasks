# Результаты

Полный лог: `evidence/logs/final-tests.txt`.

- `python -m unittest discover -v`: **21 passed**.
- 100,000 synthetic events: **80 series**.
- Current memory growth: **7,220 bytes** (limit 65,536 bytes).
- Peak memory growth: **11,493 bytes** (limit 262,144 bytes).
- Malformed/unknown, missing optional data, clock jump, loopback/auth and
  failure isolation and accelerated 24-hour replay covered by tests.
- Local 4B inference smoke test on supplied Plic `0.99.0-rc1`: pass through
  the bundled engine's loopback API; TTFT 1,169.98 ms, total 2,333.61 ms,
  throughput 18.16 tokens/s. This did not exercise the UI chat path or exporter
  hook. Summary: `evidence/logs/native-runtime-check.txt`.
- Native Plic r8 adapter/UI integration: `not_evaluated`; the tested binary
  was `0.99.0-rc1`, 9B inference was not run, and raw native stdout/stderr and
  screenshots were not captured.
- Python 3.10–3.12 validation: `not_evaluated` (only Python 3.14.7 available).
- Grafana import/render: `not_evaluated`.

