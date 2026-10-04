import logging
import socket
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import ORJSONResponse

from src.configurations.database import dispose_engine, global_init
from src.configurations.logging_config import setup_logging
from src.configurations.settings import settings
from src.routers import v1_router

setup_logging(settings.log_level, settings.db_echo)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Код до yield выполняется при старте, после yield - при остановке (SIGTERM)
    global_init()
    logger.info("Application started, version=%s", settings.app_version)
    yield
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


# Служебная ручка для проверки, что процесс жив, и какой экземпляр ответил
@app.get("/health", tags=["service"])
async def health():
    return {"status": "ok", "version": settings.app_version, "instance": socket.gethostname()}
