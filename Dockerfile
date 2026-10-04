# base: общие зависимости для тестов и приложения
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt


# test: base + dev-зависимости и тесты
FROM base AS test

COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt

COPY pytest.ini .
COPY src ./src
COPY tests ./tests

CMD ["pytest"]


# runtime: финальный образ приложения (собирается по умолчанию, т.к. последний)
FROM base AS runtime

COPY alembic.ini .
COPY migrations ./migrations
COPY src ./src

RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

# exec-форма: python становится PID 1 и сам получает SIGTERM
CMD ["python", "-m", "src"]
