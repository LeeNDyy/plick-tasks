# Стартовая инструкция

Из корня архива распакуйте ZIP, убедитесь, что установлен Python 3.10–3.12,
затем выполните:

```powershell
python --version
python -m unittest discover -v
$env:PYTHONPATH = (Join-Path (Get-Location) 'source')
python -m plic_metrics
```

Последняя команда изолированного архива запускается из его корня, где папка
`source/` является корневой. При запуске из code pack используйте
`metrics\source` вместо `source`. Mock exporter напечатает loopback URL и
случайный токен; для scrape используйте только `GET /metrics` с
`Authorization: Bearer <token>`. Остановка — `Ctrl+C`.

Для нативного прогона Plic r8 требуется отдельно установленный developer build
и доступ оператора к локальному запуску. Не подключайте live chats или данные
пользователя.

