# Локальная observability для Плика

Изолированная часть Айгиза: `metrics/`. Она реализует bounded aggregation и
loopback-only OpenMetrics exporter на стандартной библиотеке Python. Живые
чаты, документы и продуктивный runtime не подключаются.

## Требования и проверка

Поддерживаемый диапазон по заданию: Python 3.10–3.12. Зависимостей для
установки нет. Из корня code pack выполните:

```powershell
python -m unittest discover -v
```

Проверки включают исходные starter-тесты и 100 000 synthetic telemetry-v1
событий. Стресс-тест печатает измеренное увеличение текущей/пиковый памяти и
проверяет лимиты 64 KiB / 256 KiB и предел 80 series.

## Локальный mock exporter

Из корня code pack:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'metrics\source')
python -m plic_metrics
```

CLI печатает JSON с loopback URL и случайным токеном; запросите только
`GET /metrics` с заголовком `Authorization: Bearer <token>`. Остановите
`Ctrl+C`. Токен выводится для локальной ручной проверки, поэтому не сохраняйте
эту строку в общедоступном логе.

## Структура

- `source/plic_metrics/` — агрегатор, OpenMetrics renderer, сервер и adapter
  failure isolation;
- `tests/` — schema, privacy, server, isolation и cardinality/memory проверки;
- `fixtures/` — только synthetic valid/malformed events;
- `samples/` — OpenMetrics output;
- `METRIC_CATALOG.md`, `THREAT_MODEL.md`, `SUMMARY_API.md` — согласованный
  контракт и handoff.

Grafana dashboard приложен как stretch, но его импорт в Grafana не оценивался.
Отдельно проверен локальный 4B inference на поставленном Plic `0.99.0-rc1`
через loopback API встроенного engine. Это не Plic r8 и не проверка UI chat
path или автоматического telemetry hook; подробности и ограничения указаны в
`evidence/logs/native-runtime-check.txt` и `07_LIMITATIONS_RU.md`.

