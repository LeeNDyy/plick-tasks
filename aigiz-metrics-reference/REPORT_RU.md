# Итоговый отчёт: локальная observability Плика

## Baseline и среда

- Code pack: `release-observability-lab.zip`; SHA-256:
  `7717dcdde52178cfdc3bd874dedd22f36e1ff911729e982327d5a83f5f3cbbb0`.
- Baseline до изменений: `python3 -m unittest discover -v` — **2 теста, OK**.
  Полный вывод: `evidence/logs/baseline.txt`.
- Baseline commit: `d6b79cf` (`baseline from VDRO code pack`).
- ОС: Windows 11 Pro, build `10.0.26300`, x64; CPU: Intel Core i5-11400H,
  6 cores / 12 threads; RAM: 15.7 GiB; GPU: Intel UHD Graphics и NVIDIA GTX
  1650. Подробный preflight: `evidence/logs/preflight.txt`.
- Использованы Python 3.14.7, Git 2.56.0.windows.1 и Windows PowerShell
  5.1.26100.9818. Python 3.14.7 вне заданного диапазона 3.10–3.12; проверки
  на поддерживаемых версиях — `not_evaluated`. Node.js не использовался.

## Схема, метрики и budget

Exporter принимает неизменённый `telemetry-v1`. Он строго проверяет поля и
enum; malformed/unknown события отвергаются и увеличивают только bounded
`plic_invalid_events_total` с фиксированным `validation_reason`.

Полный каталог `metric -> type -> labels -> retention -> source` находится в
`METRIC_CATALOG.md`. Он задаёт следующий набор: process RSS/CPU/tree RSS/swap
и pressure; selected/loaded model, context и backend; request state/queue,
TTFT/total latency и tokens/s; tool outcomes/errors; Stop/restart/hung;
invalid events и platform-availability gauges.

Разрешены только фиксированные enum labels:

- `model_class={4B,9B,other,unknown}`
- `backend={unknown,cpu,metal,cuda,vulkan,directml,rocm,mixed}`
- `request_state={idle,queued,running,stopping,completed,failed,cancelled}`
- `pressure={unknown,normal,warning,critical}`
- `tool_result={success,error}`
- `error_class={timeout,backend_unavailable,tool_failed,cancelled,malformed,other}`
- `validation_reason={malformed,unknown,missing_field,invalid_type,out_of_range}`

Для latency histogram допускается только фиксированный `le`:
`50,100,250,500,1000,2500,5000,10000,30000,60000,+Inf`.

Жёсткий budget — **80 time series**: scalar gauges 7, pressure 4, model 8,
backend 8, request state 7, platform availability 4, две histograms 26,
tool outcomes 2, tool error classes 6, Stop/restart/hung 3 и validation
reasons 5.

Gauges/state хранят только последнее валидное событие. Histograms и counters
накапливаются в bounded in-memory структуре с момента запуска exporter и
сбрасываются при его перезапуске. Сырые события, timestamps, prompts,
request/chat IDs, paths, filenames, model IDs и тексты ошибок не хранятся и
не становятся labels.

## Threat model и первый отрицательный сценарий

Exporter слушает только `127.0.0.1` на случайном порту. Случайный bearer-token
выдаётся для конкретного запуска и защищает `GET /metrics`; это не токен,
одноразовый на один HTTP-запрос. Неизвестные маршруты и методы отвергаются.
Optional telemetry failure изолирован от producer. Отсутствующие platform
measurements опускаются, а availability gauge показывает их отсутствие;
отсутствие не подменяется нулевым измерением.

Первый отрицательный сценарий: событие с неизвестным полем или enum должно быть
отвергнуто, увеличить только фиксированную validation reason и не создать
новую series. Это покрыто тестами. Полное описание границ — в
`THREAT_MODEL.md`.

## Baseline и результаты проверок

- До изменений: **2 теста, OK**; после реализации: **21 тест, OK**.
- На 100 000 synthetic events: максимум **80 series**; рост памяти агрегатора
  **7 220 bytes current / 11 493 bytes peak**, лимиты — **65 536 / 262 144
  bytes**. Это synthetic baseline exporter, не измерение RAM Плика.
- Полные логи: `evidence/logs/baseline.txt`,
  `evidence/logs/final-tests.txt`; измерение: `evidence/measurements/cardinality-memory.txt`.
- Проверены malformed/unknown inputs, недоступные optional поля, clock jump,
  accelerated 24-hour replay, loopback/token guard, неизвестные маршруты и
  методы, а также failure isolation.

## Отдельная проверка локальной модели

На доступном Plic `0.99.0-rc1` выполнен локальный inference модели 4B через
loopback API встроенного engine. Warm streaming: TTFT **1,169.98 ms**, total
**2,333.61 ms**, throughput **18.16 tokens/s**; process-tree RSS после запроса
**3,456,040,960 bytes** (около 3.46 GB), VRAM **1,838,929,672 bytes** (около
1.84 GB). Cold-запрос занял **10,899 ms**, включая загрузку модели около
**10,129 ms**. Сводка замера: `evidence/logs/native-runtime-check.txt`.

Это был запрос напрямую к локальному engine, не через Plic UI chat path.
Автоматическая интеграция exporter с telemetry hook не проверялась. Это не
Plic r8; 9B inference не запускался. Приложенный native-runtime файл —
сводка измерений, а не полный машинный stdout/stderr. Нативные screenshots
не приложены; эти пункты нельзя считать приёмкой r8.

## Статусы

| Проверка | Статус |
|---|---|
| Baseline code pack | pass: 2 теста |
| Exporter и итоговые тесты | pass: 21 тест |
| 100 000 synthetic events, предел 80 series и memory budget | pass |
| Loopback-only endpoint, token guard, invalid input и failure isolation | pass |
| Прямой локальный inference 4B на Plic 0.99.0-rc1 | pass как отдельный smoke test |
| Plic r8, защищённый UI chat path и автоматический telemetry hook | not_evaluated |
| Inference на 9B | not_evaluated |
| Python 3.10–3.12 | not_evaluated |
| Grafana import/render и platform-specific adapters | not_evaluated |
| Полный native stdout/stderr и screenshots ключевых состояний | not_evaluated |

## Git trace

Ветка: `aygiz/observability`. Baseline: `d6b79cf`. Основной implementation
commit до этой отчётной корректировки:
`a0668882a461a9d7b528da5d1421376fe9b78e25`; итоговый документационный commit
указан в корневом `COMMITS.txt` handoff ZIP.

`git log --oneline`:

```text
a066888 Document day-one baseline and metric budget
b8794f0 Align labels and handoff package tests
ab88d71 Add bounded local Plic metrics exporter
57d4e76 remove generated bytecode from baseline
d6b79cf baseline from VDRO code pack
```

`git diff --stat d6b79cf..a066888`: **45 files changed, 2,556 insertions**.
Полный change set реализации включён в `patches/metrics.patch`.

## Передача и ограничения

Согласованная schema summary предназначена Арсению (`@LeeNDyy8`); для Богдана
(`@Zoshibka12`) существенны bounded `model_class`, backend, context, latency и
throughput. Их подтверждение схемы отражено в `INTEGRATION_RECEIPTS.md`;
consumer runtime/code не предоставлялись для интеграционного прогона.

Сдан mock-first exporter и synthetic validation. Нативный smoke test 4B не
доказывает подключение telemetry к живому UI. Plic r8, UI hook, 9B, поддерживаемые
версии Python, Grafana import и raw native screenshots/logs остаются явно
непроверенными. Redis, scheduler и отдельный сервер Плика не добавлялись.
