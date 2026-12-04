# Bookstore: продавцы и книги

Учебное клиент-серверное приложение книжного магазина. Продавцы регистрируются и выставляют книги на продажу. Через веб-интерфейс и REST API можно создавать, просматривать, изменять и удалять продавцов и книги.

- **Бэкенд:** Python 3.12, FastAPI, SQLAlchemy 2 (async) + asyncpg, Alembic.
- **Фронтенд:** HTML, CSS, JavaScript без фреймворков, раздаётся через nginx.
- **База данных:** PostgreSQL 17.
- **Запуск:** Docker Compose или Kubernetes (minikube).

Как приложение соответствует методологии 12 факторов, описано в [Отчёт_1.md](Отчёты/Отчёт_1.md). Как оно развёрнуто в Kubernetes, описано в [Отчёт_2.md](Отчёты/Отчёт_2.md).

## Быстрый старт

Нужен установленный Docker (Docker Desktop или аналог с `docker compose`).

```bash
cp .env.example .env        # задать свои значения, как минимум POSTGRES_PASSWORD
docker compose up --build -d
```

Что поднимается при запуске:
1. `db`: PostgreSQL. Ждём, пока станет healthy.
2. `migrate`: применяет миграции и завершается.
3. `backend`: две реплики API.
4. `frontend`: nginx.

После запуска доступны:
- приложение: http://localhost:8080
- Swagger (документация API): http://localhost:8080/docs
- проверка бэкенда: http://localhost:8080/health

Остановить: `docker compose down`. Данные останутся в томе `pgdata`. Чтобы удалить и их, используйте `docker compose down -v`.

## Архитектура

```
браузер --> frontend (nginx :8080) --/api/--> backend x N (uvicorn :8000) --> db (PostgreSQL)
                                                     ^
                                    migrate (alembic upgrade head, разовый запуск)
```

Nginx отдаёт статику фронтенда, а запросы `/api/`, `/docs`, `/openapi.json` и `/health` распределяет по репликам бэкенда.

## Структура проекта

| Путь | Назначение |
|---|---|
| `src/main.py` | Приложение FastAPI, lifespan, `/health` |
| `src/__main__.py` | Точка входа `python -m src`: запуск uvicorn с портом из окружения |
| `src/configurations/` | Настройки из окружения, подключение к БД, логирование |
| `src/models/` | ORM-модели SQLAlchemy (таблицы) |
| `src/schemas/` | Pydantic-схемы: валидация входа и формат ответа |
| `src/routers/v1/` | Эндпоинты `/api/v1/books` и `/api/v1/sellers` |
| `migrations/` | Миграции Alembic |
| `tests/` | Тесты pytest (идут на отдельной тестовой базе PostgreSQL) |
| `frontend/` | Статика и конфигурация nginx |
| `docker/postgres/` | Скрипт создания тестовой базы |
| `k8s/` | Манифесты Kubernetes |
| `k8s/logging/` | Victoria Logs и сборщик логов Vector |
| `k8s/monitoring/` | Параметры helm-чарта Victoria Metrics |
| `k8s/grafana/` | Параметры helm-чарта Grafana и дашборд приложения |
| `k8s/strategies/` | Envoy Gateway и стратегии развёртывания |
| `src/metrics.py` | Метрики приложения |

## Переменные окружения

Все настройки задаются в `.env` (пример лежит в `.env.example`).

| Переменная | По умолчанию | Описание |
|---|---|---|
| `APP_VERSION` | `dev` | Версия релиза, тег Docker-образов |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | — | Учётные данные и имя основной базы |
| `POSTGRES_TEST_DB` | — | Имя тестовой базы |
| `POSTGRES_PORT` | `5445` | Порт PostgreSQL на хосте |
| `LOG_LEVEL` | `INFO` | Уровень логирования бэкенда |
| `DB_ECHO` | `false` | Логировать SQL-запросы |
| `BACKEND_REPLICAS` | `2` | Число реплик бэкенда |
| `FRONTEND_PORT` | `8080` | Порт приложения на хосте |

Сам бэкенд читает `DATABASE_URL`, `TEST_DATABASE_URL`, `PORT`, `LOG_LEVEL`, `DB_ECHO` и `APP_VERSION` (см. `src/configurations/settings.py`). В compose `DATABASE_URL` собирается из переменных `POSTGRES_*`.

## Частые команды

```bash
# Логи всех сервисов (приложение пишет логи в stdout)
docker compose logs -f backend

# Тесты (в контейнере, на тестовой базе)
docker compose run --rm tests

# Применить миграции вручную
docker compose run --rm migrate

# Создать новую миграцию после изменения моделей
docker compose run --rm migrate alembic revision --autogenerate -m "описание"

# Масштабирование: 3 реплики бэкенда
BACKEND_REPLICAS=3 docker compose up -d

# Выпуск новой версии и откат на предыдущую
APP_VERSION=1.0.1 docker compose up --build -d
APP_VERSION=1.0.0 docker compose up -d --no-build
```

Команда `alembic revision` создаёт файл внутри контейнера. Чтобы он появился в проекте, используйте `docker compose run --rm -v ./migrations:/app/migrations migrate alembic revision --autogenerate -m "описание"`.

Готовые запросы к API лежат в [api_tests.http](api_tests.http), их можно выполнить в VS Code через плагин REST Client.

## Запуск в Kubernetes (minikube)

Нужны Docker, minikube и kubectl. Все команды выполняются из корня проекта.

```bash
# Кластер с рантаймом docker (нужен для docker-env)
minikube start --driver=docker --container-runtime=docker

# Сборка образов сразу внутри minikube
eval $(minikube docker-env)
docker build -t bookstore-backend:1.0.0 .
docker build -t bookstore-frontend:1.0.0 ./frontend

# Развёртывание
kubectl apply -f k8s/
kubectl get pods -w          # ждать Completed у migrate и Running у остальных

# Открыть приложение в браузере (окно терминала не закрывать)
minikube service frontend
```

Что создаётся:

| Файл | Объекты |
|---|---|
| `k8s/01-configmap.yaml` | ConfigMap с настройками |
| `k8s/02-secret.yaml` | Secret с учётными данными базы |
| `k8s/03-postgres.yaml` | Service и StatefulSet PostgreSQL с томом |
| `k8s/04-migrate.yaml` | Job, который применяет миграции |
| `k8s/05-backend.yaml` | Deployment (2 пода) и Service бэкенда |
| `k8s/06-frontend.yaml` | Deployment (2 пода) и Service фронтенда типа NodePort |

Другие команды:

```bash
# Масштабирование
kubectl scale deployment backend --replicas=4

# Логи бэкенда и миграций
kubectl logs deployment/backend -f
kubectl logs job/migrate

# Запустить миграции заново
kubectl delete job migrate && kubectl apply -f k8s/04-migrate.yaml

# После пересборки образа перезапустить поды
kubectl rollout restart deployment/backend

# Удалить приложение и том с данными базы
kubectl delete -f k8s/
kubectl delete pvc data-postgres-0
```

## Логи (Victoria Logs)

Приложение пишет логи в stdout в формате JSON. В Kubernetes их собирает Vector (DaemonSet) и отправляет в Victoria Logs. Манифесты лежат в `k8s/logging/`, подробности в [Отчёт_3.md](Отчёты/Отчёт_3.md).

```bash
kubectl apply -f k8s/logging/
kubectl port-forward -n logging svc/victoria-logs 9428:9428
# vmui: http://localhost:9428/select/vmui/
```

## Метрики (Victoria Metrics)

Бэкенд отдаёт метрики на порту 9000, PostgreSQL через postgres-exporter на порту 9187. Victoria Metrics находит их по аннотациям `prometheus.io/*` на подах. Подробности в [Отчёт_4.md](Отчёты/Отчёт_4.md).

```bash
helm repo add vm https://victoriametrics.github.io/helm-charts/
helm install vm-single vm/victoria-metrics-single --version 0.49.0 -n monitoring --create-namespace -f k8s/monitoring/vm-single-values.yaml
kubectl port-forward svc/vm-single-victoria-metrics-single-server -n monitoring 8428:8428
# цели сбора: http://localhost:8428/targets, vmui: http://localhost:8428/vmui/
```

## SLI/SLO

Пробер (`src/prober.py`, `k8s/07-prober.yaml`) раз в 2 секунды проверяет приложение через nginx. Для демонстрации в бэкенде есть управляемые сбои:

```bash
kubectl set env deployment/backend FAULT_ERROR_RATE=0.2   # 20% ответов 500
kubectl set env deployment/backend FAULT_DELAY_MS=400     # задержка 400 мс
kubectl set env deployment/backend FAULT_ERROR_RATE- FAULT_DELAY_MS-   # выключить
```

Формулы SLI, SLO и SLA описаны в [Отчёт_5.md](Отчёты/Отчёт_5.md).

## Алерты

Правила vmalert и настройки Alertmanager лежат в `k8s/alerting/`, уведомления приходят в Telegram. Подробности в [Отчёт_6.md](Отчёты/Отчёт_6.md).

```bash
cp k8s/alerting/telegram.example.yaml k8s/alerting/telegram.local.yaml   # вписать токен бота и chat_id
helm install vm-alert vm/victoria-metrics-alert --version 0.52.1 -n monitoring -f k8s/alerting/alerts-values.yaml -f k8s/alerting/telegram.local.yaml
```

## Grafana

Grafana подключается к Victoria Metrics автоматически (provisioning), дашборд приложения лежит в `k8s/grafana/bookstore-dashboard.json`. Подробности в [Отчёт_7.md](Отчёты/Отчёт_7.md).

```bash
helm repo add grafana-community https://grafana-community.github.io/helm-charts
helm install grafana grafana-community/grafana --version 14.4.1 -n monitoring -f k8s/grafana/grafana-values.yaml
kubectl get secret grafana -n monitoring -o jsonpath="{.data.admin-password}" | base64 -d; echo   # пароль admin
kubectl port-forward svc/grafana 3000:80 -n monitoring   # http://localhost:3000
```

## Стратегии развёртывания

Envoy Gateway и манифесты стратегий (rolling, blue/green, canary, A/B, shadow) лежат в `k8s/strategies/`, namespace `deploy-demo`. Подробности в [Отчёт_8.md](Отчёты/Отчёт_8.md).

```bash
kubectl apply --server-side -f https://github.com/envoyproxy/gateway/releases/download/v1.10.0/install.yaml
kubectl apply -f k8s/strategies/00-namespace.yaml -f k8s/strategies/01-gateway.yaml
kubectl apply -f k8s/strategies/app/ -f k8s/strategies/canary/90-10.yaml
k8s/strategies/traffic.sh        # какая версия отвечает
k8s/strategies/reset.sh          # перед следующей стратегией
```

## API

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/v1/sellers/` | Создать продавца |
| GET | `/api/v1/sellers/` | Все продавцы с книгами |
| GET | `/api/v1/sellers/{id}` | Продавец с книгами |
| PUT | `/api/v1/sellers/{id}` | Обновить продавца (частично) |
| DELETE | `/api/v1/sellers/{id}` | Удалить продавца и его книги |
| POST | `/api/v1/books/` | Создать книгу |
| GET | `/api/v1/books/` | Все книги |
| GET | `/api/v1/books/{id}` | Книга |
| PUT | `/api/v1/books/{id}` | Обновить книгу |
| DELETE | `/api/v1/books/{id}` | Удалить книгу |
| GET | `/health` | Состояние, версия и имя экземпляра бэкенда |

## Полезные ссылки

#### По FastAPI

1. [Официальная документация](https://fastapi.tiangolo.com/)
2. [Лучшие практики](https://github.com/zhanymkanov/fastapi-best-practices)
3. [Собрание полезных библиотек и пакетов](https://github.com/mjhea0/awesome-fastapi)
4. [Полезная статья по структуре проекта](https://camillovisini.com/coding/abstracting-fastapi-services)

#### По принципам REST архитектуры

5. [Рекомендации по правильному написанию REST API](<https://github.com/stickfigure/blog/wiki/How-to-(and-how-not-to)-design-REST-APIs>)

#### По SQLAlchemy

6. [Видеокурс на YouTube на русском языке](https://youtube.com/playlist?list=PLeLN0qH0-mCXARD_K-USF2wHctxzEVp40&si=V7rZGqu1KVJvidLz)

#### По методологии

7. [The Twelve-Factor App](https://12factor.net/ru/)
