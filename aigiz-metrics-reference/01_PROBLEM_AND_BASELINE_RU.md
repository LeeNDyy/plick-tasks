# Проблема и baseline

Полный forensic report Плика содержит полезный контекст после проблемы, но не
даёт ограниченного временного ряда RAM/CPU, модели, очереди, latency и ошибок.
Системный exporter без фильтрации собрал бы лишние данные и не имел бы
ограничения cardinality.

Code pack SHA-256:
`7717dcdde52178cfd3cbd874dedd22f36e1ff911729e982327d5a83f5f3cbbb0`

Starter baseline выполнен до изменений:

```text
python3 -m unittest discover -v
Ran 2 tests
OK
```

Полный первоначальный вывод находится в `evidence/logs/baseline.txt`. Baseline
и исходный pack зафиксированы commit `d6b79cf`; cleanup сгенерированного
Python bytecode — `57d4e76`.

Окружение: Windows 11 Pro x64, Intel Core i5-11400H (6 cores/12 threads),
15.7 GiB RAM, Intel UHD Graphics + NVIDIA GeForce GTX 1650. Использован
CPython 3.14.7, Git 2.56.0.windows.1 и Windows PowerShell 5.1.26100.9818.
Текущий Python за границей поддерживаемого диапазона 3.10–3.12.

