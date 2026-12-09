# Безопасность и приватность

См. подробную модель угроз в `THREAT_MODEL.md`. Ключевые гарантии:

- bind строго на IPv4 loopback; endpoint защищён ephemeral bearer token;
- endpoint принимает только GET `/metrics`, body ingestion через HTTP нет;
- вход проверяется по exact shape `telemetry-v1`, с enum и размерными лимитами;
- labels построены только из фиксированных категорий;
- сырые model IDs/error codes, prompts, filenames, paths и request/chat IDs
  не хранятся и не экспортируются;
- exporter failure изолируется от inference producer;
- никакой сети, Redis, scheduler, autostart, Plic license, user log или модели
  в пакете нет.

Синтетические fixtures не содержат пользовательских данных или секретов.

