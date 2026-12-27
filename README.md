# СППР ВП — Backend

Бэкенд **Системы поддержки принятия решений по планированию и координации работы восстановительных поездов (СППР ВП)**.

## Стек технологий

- **API:** Python 3.12+, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`)
- **БД и геоданные:** PostgreSQL 16 + PostGIS 3.4, SQLAlchemy 2.0 (async), `asyncpg`, GeoAlchemy2, Alembic
- **Кэш и брокер:** Redis 7 (задел под Celery worker в Этапе 2)
- **Безопасность:** Argon2id (`argon2-cffi`), JWT (`PyJWT`), RBAC (4 роли)
- **Инструменты:** Poetry, pytest (`pytest-asyncio`, `httpx`), Ruff, Docker Compose

## Структура репозитория

```text
UmnikBackend/
├── backend/
│   ├── alembic/                    # Миграции PostgreSQL + PostGIS и помесячные партиции
│   ├── app/
│   │   ├── api/                    # Health-пробы и REST-роутеры /api/v1/*
│   │   ├── core/                   # Конфигурация, безопасность (Argon2/JWT), исключения
│   │   ├── db/                     # DeclarativeBase, async-сессии, 18 ORM-моделей, партиции
│   │   ├── repositories/           # Репозитории с единым фильтром версионирования данных
│   │   ├── schemas/                # Pydantic v2 DTO для всех эндпоинтов
│   │   ├── scripts/                # Сид-скрипт (seed.py) и экспорт JSON-схем для фронтенда
│   │   ├── services/               # Слой бизнес-логики
│   │   └── main.py                 # Точка входа FastAPI
│   ├── tests/                      # Юнит-тесты
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── poetry.toml
│   └── poetry.lock
├── deploy/
│   ├── docker-compose.yml          # PostGIS 16 + Redis 7 + FastAPI API
│   └── .env.example                # Шаблон переменных окружения
└── docs/
    ├── architecture.md             # Архитектура бэкенда и сводка API
    ├── data_model.md               # Модель данных (18 таблиц, индексы, партиции)
    ├── backend_plan.md             # Поэтапный план реализации (Этапы 1–2)
    └── api_schemas.json            # JSON Schema всех DTO для фронтенда
```

## Быстрый старт (Docker Compose)

1. При необходимости скопируйте файл переменных окружения и скорректируйте значения:
   ```bash
   cp deploy/.env.example deploy/.env
   ```
2. Поднимите стенд (`db`, `redis`, `api`):
   ```bash
   docker compose -f deploy/docker-compose.yml up -d --build
   ```
   При старте контейнер `api` автоматически выполняет `alembic upgrade head`, запускает сид-скрипт (создаёт 4 роли и стартового администратора) и поднимает Uvicorn.

3. Откройте документацию API:
   - **Swagger UI:** http://localhost:8000/docs
   - **ReDoc:** http://localhost:8000/redoc
   - **OpenAPI JSON:** http://localhost:8000/openapi.json
   - **Health / Ready:** http://localhost:8000/health, http://localhost:8000/ready

4. Стартовая учётная запись администратора (по умолчанию, настраивается в `.env`):
   - `username`: `admin`
   - `password`: `admin123`

## Локальная разработка (Poetry)

Виртуальное окружение создаётся внутри `backend/.venv` (настроено в `backend/poetry.toml`):

```bash
cd backend
poetry install
```

Полезные команды:

```bash
# Прогон тестов
poetry run pytest -v

# Проверка линтером
poetry run ruff check app tests

# Миграции БД (при поднятой PostgreSQL)
poetry run alembic upgrade head
poetry run alembic downgrade -1

# Повторный запуск сида (идемпотентный)
poetry run python -m app.scripts.seed

# Перегенерация JSON Schema для фронтенда (docs/api_schemas.json)
poetry run python -m app.scripts.export_frontend_schemas
```

## Текущий статус реализации

- [x] **Шаг 1.1:** Каркас `backend/`, Docker-стенд (`db`, `redis`, `api`), базовая аутентификация (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`, Argon2 + JWT, единый `401`), сид 4 ролей и администратора.
- [x] **Шаг 1.2:** Все 18 ORM-моделей SQLAlchemy 2.0, асинхронный Alembic, стартовая миграция с PostGIS, помесячным секционированием `restrictions` и `train_schedules`, GIST/BTREE-индексами и базовыми репозиториями.
- [x] **Контракты для фронтенда:** Pydantic v2 схемы и все 38 путей API в Swagger UI (`/docs`) + экспорт [docs/api_schemas.json](docs/api_schemas.json).
- [ ] **Шаг 1.3:** Базовый CSV-импорт через `COPY` и версионирование данных.
- [ ] **Шаг 1.4:** Реализация сервисов и обработчиков карты, ограничений и инцидентов.
- [ ] **Шаг 1.5:** Расчётное ядро (`app/analytics/`).
