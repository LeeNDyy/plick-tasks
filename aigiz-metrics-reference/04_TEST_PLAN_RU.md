# План тестирования

| Проверка | Ожидание |
|---|---|
| Valid v1 event | Обновлены gauges/counters/histograms |
| Missing fields, wrong types, negative/oversized numbers | Событие отвергнуто, ограниченная причина учтена |
| Unknown property/enum | Событие отвергнуто, arbitrary value не попадает в output |
| Optional platform fields отсутствуют | Метрика пропущена; availability=0, не подставляется ноль |
| 4B/9B and loaded=false | Labels остаются enum, selected не выдаётся за loaded |
| Clock moves backwards | Lifetime aggregation продолжает работать без timestamps retention |
| 401/404/405 paths | Без token нет scrape, только фиксированный path и GET |
| Bind and token | Address равен `127.0.0.1`; слабый token отвергается |
| Throwing telemetry sink | Ошибка не уходит producer; в логе только internal error code |
| 100,000 synthetic events | Не больше 80 series; current growth <=64 KiB, peak <=256 KiB |

Запустить все проверки:

```powershell
python -m unittest discover -v
```

Реальный Plic r8, Grafana UI и Python 3.10–3.12 в текущем окружении
недоступны; эти проверки не маркируются как PASS.

