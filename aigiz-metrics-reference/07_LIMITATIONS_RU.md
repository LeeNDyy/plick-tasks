# Ограничения

- Plic r8 и его runtime event hook не были доступны. Отдельно проверен
  установленный Plic `0.99.0-rc1`: прямой локальный 4B inference через loopback
  API встроенного engine. Это не проверка adapter между UI и
  `TelemetryAggregator.ingest`.
- Защищённый UI chat path и автоматическая интеграция exporter с telemetry hook
  не проверены; native-runtime файл содержит сводку, не полный stdout/stderr.
  Скриншоты ключевых состояний не приложены.
- Python 3.14.7 выше согласованного для задачи диапазона 3.10–3.12; rerun на
  поддерживаемой версии нужен перед финальной приёмкой.
- OS swap/pressure/tree RSS и GPU backend adapters не включены, поскольку
  переносимое ядро должно работать без них.
- v1 не содержит request ID; повторяющиеся terminal snapshots нельзя безопасно
  дедуплицировать.
- Токен защищает scrape от случайного локального доступа, но не от процесса
  того же пользователя, способного прочитать parent/CLI memory или stdout.
- Dashboard JSON создан, но импорт в Grafana UI не проверен.

