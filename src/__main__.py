import uvicorn

from src.configurations.settings import settings

# Точка входа: python -m src
if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        log_config=None,  # uvicorn не настраивает логирование сам и пишет через наш root-логгер в stdout
        access_log=False,  # запросы логирует middleware в src/main.py, с временем ответа
        proxy_headers=True,  # брать IP клиента из X-Forwarded-For, который ставит nginx
        forwarded_allow_ips="*",  # бэкенд доступен только внутри сети контейнеров
        timeout_graceful_shutdown=settings.graceful_shutdown_timeout,
    )
