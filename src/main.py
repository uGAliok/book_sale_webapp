import asyncio
import logging
import random
import socket
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import ORJSONResponse
from prometheus_client import start_http_server
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.configurations.database import dispose_engine, get_async_session, global_init
from src.configurations.logging_config import setup_logging
from src.configurations.settings import settings
from src.routers import v1_router

setup_logging(settings.log_level, "bookstore-backend", settings.app_version, settings.deployment_environment, settings.db_echo)
logger = logging.getLogger(__name__)
access_logger = logging.getLogger("bookstore.access")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Код до yield выполняется при старте, после yield - при остановке (SIGTERM)
    global_init()
    metrics_server, _ = start_http_server(settings.metrics_port)  # /metrics на отдельном порту
    logger.info("Application started, version=%s", settings.app_version)
    yield
    metrics_server.shutdown()
    await dispose_engine()
    logger.info("Database connections closed, shutting down")


# Само приложение fastApi. именно оно запускается сервером и служит точкой входа
# в нем можно указать разные параметры для сваггера и для ручек (эндпоинтов).
app = FastAPI(
    title="Bookstore API",
    description="Учебное приложение: продавцы и их книги",
    version=settings.app_version,
    default_response_class=ORJSONResponse,  # Подключаем быстрый сериализатор
    responses={404: {"description": "Not found!"}},
    lifespan=lifespan,
)

app.include_router(v1_router)


# Искусственные сбои для демонстрации SLO, включаются переменными окружения
@app.middleware("http")
async def inject_faults(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        if settings.fault_delay_ms:
            await asyncio.sleep(settings.fault_delay_ms / 1000)
        if random.random() < settings.fault_error_rate:
            return ORJSONResponse(status_code=500, content={"detail": "Injected fault"})
    return await call_next(request)


# HTTP-метрики FastAPI: число запросов и время ответа по каждой ручке
Instrumentator(should_group_status_codes=True, should_ignore_untemplated=True).instrument(app, metric_namespace="bookstore", latency_lowr_buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))


# Одна запись на каждый HTTP-запрос: метод, путь, статус и время обработки
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    fields = {"http.method": request.method, "http.path": request.url.path, "client.address": request.client.host if request.client else None}
    try:
        response = await call_next(request)
        fields["http.status_code"] = response.status_code
        fields["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)
        level = logging.ERROR if response.status_code >= 500 else logging.WARNING if response.status_code >= 400 else logging.INFO
        access_logger.log(level, "%s %s %s", request.method, request.url.path, response.status_code, extra={"fields": fields})
        response.headers["X-App-Version"] = settings.app_version  # версия в каждом ответе
        return response
    except Exception:
        fields["http.status_code"] = 500
        fields["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)
        access_logger.exception("%s %s failed", request.method, request.url.path, extra={"fields": fields})
        return ORJSONResponse(status_code=500, content={"detail": "Internal Server Error"})


# Служебная ручка для проверки, что процесс жив, и какой экземпляр ответил
@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok", "version": settings.app_version, "instance": socket.gethostname()}


@app.get("/ready", tags=["service"])
async def ready(session: AsyncSession = Depends(get_async_session)):
    await session.execute(text("SELECT 1"))
    return {"status": "ready", "version": settings.app_version}
