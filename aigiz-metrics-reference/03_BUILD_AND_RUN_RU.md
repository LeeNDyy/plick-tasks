# Сборка и запуск

Зависимостей сверх стандартной библиотеки Python нет. Поддерживаемая среда по
ТЗ — CPython 3.10–3.12.

Из корня code pack:

```powershell
python -m unittest discover -v
$env:PYTHONPATH = (Join-Path (Get-Location) 'metrics\source')
python -m plic_metrics
```

Exporter слушает случайный свободный порт на `127.0.0.1`. CLI печатает
JSON-строку с адресом и ephemeral token. Scrape:

```powershell
$headers = @{ Authorization = 'Bearer <token>' }
Invoke-WebRequest -Uri 'http://127.0.0.1:<port>/metrics' -Headers $headers
```

Только standalone mock CLI печатает token для ручного использования. При
интеграции parent должен передать token по приватному локальному IPC.
Остановка mock-сервера — `Ctrl+C`.

