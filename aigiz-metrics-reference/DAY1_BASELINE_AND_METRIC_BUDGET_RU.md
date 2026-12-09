# День 1 — baseline и metric budget

Дата фиксации: 2026-12-08.

## Baseline до изменений

- Code pack SHA-256:
  `7717dcdde52178cfd3cbd874dedd22f36e1ff911729e982327d5a83f5f3cbbb0`
- Команда из корня распакованного pack: `python3 -m unittest discover -v`
- Результат до изменений: **2 теста, OK**. Полный вывод:
  `evidence/logs/baseline.txt`.
- Baseline commit: `d6b79cf` (`baseline from VDRO code pack`).
- Среда: Windows 11 Pro x64; Intel Core i5-11400H, 6 cores / 12 threads;
  15.7 GiB RAM; Intel UHD Graphics + NVIDIA GeForce GTX 1650.
- Использован CPython 3.14.7; целевой диапазон задания — 3.10–3.12, поэтому
  проверка поддерживаемых версий остаётся `not_evaluated`.
- Git: `2.56.0.windows.1`; Windows PowerShell:
  `5.1.26100.9818`; Node.js не использовался. Полный preflight:
  `evidence/logs/preflight.txt`.

## Решение и границы данных

Входная схема — неизменённая `telemetry-v1`. Неизвестные поля/enum и
malformed events отвергаются и увеличивают только один из фиксированных
счётчиков `validation_reason`. Сырые события, timestamps, IDs, произвольные
model IDs и error text не хранятся. Gauge/state хранится только для последнего
валидного события; histograms и counters — bounded cumulative in-memory до
перезапуска exporter.

Полный список `metric -> type -> labels -> retention -> source` находится в
`METRIC_CATALOG.md`. Threat model — в `THREAT_MODEL.md`.

Разрешённые enum labels: `model_class={4B,9B,other,unknown}`;
`backend={unknown,cpu,metal,cuda,vulkan,directml,rocm,mixed}`;
`request_state={idle,queued,running,stopping,completed,failed,cancelled}`;
`pressure={unknown,normal,warning,critical}`;
`tool_result={success,error}`;
`error_class={timeout,backend_unavailable,tool_failed,cancelled,malformed,other}`;
`validation_reason={malformed,unknown,missing_field,invalid_type,out_of_range}`.
Histogram label `le` допускается только с перечисленными в budget границами.

## Metric budget

| Группа | Максимум рядов |
|---|---:|
| Scalar gauges: process/context/queue/throughput | 7 |
| Memory-pressure enum | 4 |
| Selected + loaded model class | 8 |
| Backend enum | 8 |
| Request-state enum | 7 |
| Platform-availability gauges | 4 |
| Две latency histograms: по 10 границ + `+Inf` + `_count` + `_sum` | 26 |
| Tool outcomes | 2 |
| Tool error classes | 6 |
| Stop/restart/hung counters | 3 |
| Validation-reason counters | 5 |
| **Жёсткий максимум** | **80** |

Границы latency в миллисекундах фиксированы: `50, 100, 250, 500, 1000, 2500,
5000, 10000, 30000, 60000, +Inf`. Динамические labels разрешены только из
фиксированных enum в каталоге; histogram `le` ограничен этими границами.

## Проверки и результат

- Baseline до реализации: 2 теста прошли.
- После реализации: 21 тест прошёл.
- 100 000 synthetic events: **80 series**; измеренный рост памяти агрегатора
  **7 220 bytes current / 11 493 bytes peak**, ограничения — **65 536 / 262 144
  bytes**. Raw result: `evidence/measurements/cardinality-memory.txt`.
- Negative case: unknown/malformed event отвергается, учитывается bounded
  reason; произвольное значение не становится label.
- Первый отрицательный сценарий: неизвестное поле/enum отвергается,
  увеличивается только фиксированный `validation_reason`, новая series не
  появляется.
- Endpoint bind — `127.0.0.1`; scrape требует bearer token; failure isolation
  и replay проверены тестами.

## Threat model — кратко

Exporter доступен только на loopback и только для `GET /metrics` с одноразовым
bearer token. Не принимает произвольные paths или payload labels. Не хранит
сырые события, prompts, filenames, пути, request/chat IDs, model IDs или тексты
ошибок. Неизвестные/malformed inputs отвергаются; optional telemetry failure
изолирован от producer. Отсутствующие platform measurements не превращаются
в ноль: значение опускается, доступность обозначается отдельно.

Отдельный smoke test локальной 4B-модели на Plic 0.99.0-rc1 приложен в
`evidence/logs/native-runtime-check.txt`; он не подключал живые чаты к exporter
и не подтверждает r8 или автоматический telemetry hook. Это файл-сводка, не
полный stdout/stderr. Native screenshots отсутствуют; соответствующие
требования для r8 остаются `not_evaluated`.
