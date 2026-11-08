from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Значения берутся из переменных окружения, а при их отсутствии из файла .env
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # PostgreSQL: postgresql+asyncpg://user:password@host:port/db_name
    database_url: str
    test_database_url: str | None = None  # нужна только тестам
    db_pool_size: int = 5  # сколько соединений держит пул одного процесса
    db_echo: bool = False  # логировать SQL-запросы

    # HTTP-сервер
    host: str = "0.0.0.0"  # слушать все интерфейсы, иначе контейнер недоступен снаружи
    port: int = 8000
    metrics_port: int = 9000  # порт, на котором отдаются метрики
    fault_error_rate: float = 0.0  # доля запросов к API, которые искусственно отвечают 500
    fault_delay_ms: int = 0  # искусственная задержка каждого запроса к API
    graceful_shutdown_timeout: int = 5  # секунд на завершение текущих запросов после SIGTERM

    log_level: str = "INFO"
    app_version: str = "dev"  # идентификатор релиза
    deployment_environment: str = "local"  # окружение: local, minikube, prod


settings = Settings()
