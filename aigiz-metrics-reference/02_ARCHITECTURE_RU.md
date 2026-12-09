# Архитектура

`TelemetryAggregator` строго валидирует `telemetry-v1`, преобразует модель,
backend, request state и ошибки в enums, затем хранит только фиксированные
gauge/counter/histogram агрегаты. `render_openmetrics` сериализует разрешённый
catalog. `LoopbackMetricsServer` обслуживает только authenticated `GET
/metrics` и bind-ится на `127.0.0.1`. `FailureIsolatedSink` изолирует
исключения optional telemetry sink от producer.

Обработка не хранит timestamps, raw model identifiers, error text, chat/request
IDs или события. `timestamp` проверяется, но не влияет на временное хранение:
это устраняет зависимость lifetime агрегатов от wall-clock jumps. Два
fixed-bucket histogram учитывают latency только у terminal request events.

Точные имена product модулей не выводились: полный исходник Плика не выдавался.
Все реальные runtime adapter paths требуют решения ведущей сессии.

## Таблица интеграции

| Символ/событие лаборатории | Предполагаемая capability Плика | Нужный адаптер | Риск | Проверка после переноса |
|---|---|---|---|---|
| `process.rssBytes`, `cpuPercent` | Snapshot состояния процесса inference | Локальный process sampler или event adapter | Неверная идентичность процесса/дерева | Сверить с ОС на synthetic нагрузки |
| `treeRssBytes`, `swapBytes`, `memoryPressure` | Optional platform telemetry | OS-specific sampler; может быть unavailable | Ноль вместо unknown | Отсутствующее поле даёт availability=0 и не выдаёт значение |
| `model.id`, `loaded`, `backend`, `contextTokens` | Событие выбранной/загруженной модели | Adapter, нормализующий model class и enum backend | Raw ID может включать путь/имя | Проверить 4B/9B/other/unknown; поиск исходного ID в exposition |
| `request.state`, `queueDepth` | Runtime request lifecycle / queue snapshot | Event adapter | Schema v1 не содержит request ID | Проверить повторные и out-of-order state snapshots |
| `ttftMs`, `totalMs`, `tokensPerSecond` | Terminal inference timing | Completion callback adapter | Повторный terminal event удваивает sample | Сверить с единичным mock request; до request ID дубли считаются явно |
| `toolSuccessCount`, `toolErrorCount`, `errorCode` | Tool outcome counters | Adapter с cumulative counts и enum error codes | Произвольный error text | Только exact bounded code mapping; сырой текст не экспортируется |
| `restartCount`, `hungCount` | Runtime health counters | Lifecycle adapter | Дубли/сброс источника counter | Проверить монотонный счётчик и reset после отдельного решения |
| `FailureIsolatedSink.submit` | Optional telemetry callback | Capability hook около producer | Exporter может повлиять на inference | Принудительно бросить исключение и подтвердить, что producer продолжает |

