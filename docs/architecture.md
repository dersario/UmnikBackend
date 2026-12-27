# Архитектура бэкенда СППР ВП

Документ описывает трёхслойную архитектуру бэкенда, взаимодействие контейнеров, структуру репозитория, контракты API и ключевые архитектурные решения (ADR) для **Системы поддержки принятия решений по планированию и координации работы восстановительных поездов (СППР ВП)** по ТЗ v1.3 (работа КП Э1-2, задача 1.2.1).

> **Принцип проектирования:** учебно-конкурсная, прагматичная архитектура. Выполнены все количественные и функциональные требования ТЗ v1.3 (1–40 млн записей, расчёт ≤ 60 с / цель 10 с, 50 пользователей, 4 роли, 6 видов ограничений, 5 контейнеров), но без избыточных паттернов вроде микросервисов, CQRS, Event Sourcing или абстрактных фабрик ради фабрик.

---

## 1. Технологический стек

| Слой / компонент | Технология | Назначение |
|---|---|---|
| Веб-фреймворк / API | **FastAPI** (Python 3.12) | REST API, OpenAPI / Swagger UI, DI |
| Валидация и DTO | **Pydantic v2** (`pydantic-settings`) | Схемы запросов/ответов, валидация импорта, настройки |
| ORM и доступ к БД | **SQLAlchemy 2.0 (async)** + **asyncpg** + **GeoAlchemy2** | Асинхронные запросы, PostGIS, массовый `COPY` |
| Миграции | **Alembic** | Версионирование схемы БД с откатом (ЖР-5) |
| СУБД | **PostgreSQL 16 + PostGIS** | Хранилище данных, пространственные запросы, секционирование |
| Брокер и кэш | **Redis 7** | Очередь Celery, кэш снимков для расчёта, счётчик попыток входа |
| Фоновые задачи | **Celery** (prefork pool) | Тяжёлые расчёты сценариев (тайм-аут 120 с) и массовый импорт |
| Веб-сервер / прокси | **Nginx** | HTTPS, раздача фронтенда, проксирование `/api` |
| Безопасность | **Argon2** (`argon2-cffi` / `pwdlib`), **PyJWT** | Хэши паролей, Access + Refresh JWT, RBAC |
| Логирование | **structlog** (JSON) | Структурированные логи с `request_id` и `user_id` (ЖР-2) |

---

## 2. Контейнерная архитектура (5 контейнеров)

Система разворачивается одной командой `docker compose up` (раздел 1.2 ТЗ):

```mermaid
flowchart LR
    Client["Браузер оператора"] -->|HTTPS :443| Nginx["nginx (Reverse Proxy + Static SPA)"]
    Nginx -->|/api/v1, /docs, /health| API["api (FastAPI + Uvicorn)"]
    API -->|Async SQL / COPY| DB[("db (PostgreSQL 16 + PostGIS)")]
    API -->|Enqueue tasks / Cache / Rate-limit| Redis[("redis 7")]
    Redis -->|Queues: calculations, imports| Worker["worker (Celery prefork)"]
    Worker -->|Read snapshot / Write results / COPY| DB
    Worker -->|Cache snapshots / Task state| Redis
```

### Роли контейнеров
1. **`nginx`** — терминирует TLS/HTTPS, отдаёт статику фронтенда, проксирует `/api/`, `/health`, `/ready` в `api`, задаёт лимит размера тела запроса для загрузки больших файлов импорта (например, до 200 МБ).
2. **`api`** — FastAPI-приложение. Отвечает за быстрые синхронные операции (≤ 3 с): аутентификация, проверка прав, CRUD инцидентов/справочников, просмотр карты и слоёв ограничений, приём файлов импорта, постановка задач в Celery, выдача результатов и отчётов.
3. **`worker`** — Celery-воркер, использующий **тот же Python-пакет `backend/app`**, что и `api` (единая кодовая база без дублирования моделей и репозиториев). Обслуживает две очереди:
   - `calculations` — расчёт сценариев ВП (жёсткий тайм-аут 120 с, отмена по `task_id`, требование АН-8);
   - `imports` — валидация и загрузка больших файлов CSV/XLSX/GeoJSON (требование 2.1.2).
4. **`db`** — PostgreSQL 16 с расширением `postgis`. Хранит сеть, ресурсы, инциденты, сценарии, аудит и месячные партиции таблиц `restrictions` и `train_schedules` (до 40 млн записей/год).
5. **`redis`** — выполняет три задачи (в разных логических БД `db0`/`db1`/`db2`):
   - `db0`: брокер и бэкенд результатов Celery;
   - `db1`: кэш снимков данных (`NetworkSnapshot`) для расчётов по району (TTL 15–30 мин, инвалидируется при смене активной версии данных);
   - `db2`: счётчик неудачных попыток входа (блокировка на 15 мин после 5 ошибок — ДС-4) и быстрая проверка отозванных сессий.

---

## 3. Трёхслойная архитектура бэкенда

Внутри `backend/app` применяется классическая **трёхслойная архитектура** с чётким однонаправленным потоком зависимостей сверху вниз + два выделенных чистых доменных модуля (`analytics/` и `importers/`), не привязанных к HTTP.

```mermaid
flowchart TD
    subgraph L1["Слой 1: Presentation / API (FastAPI + Pydantic)"]
        Routers["Routers (/api/v1/*)"]
        Schemas["Pydantic v2 DTO (Request / Response)"]
        Deps["Dependencies (JWT Auth, RBAC Guard, DB Session)"]
        MW["Middleware (JSON Logging, Request ID, CORS, Error Handler)"]
    end

    subgraph L2["Слой 2: Business Logic / Services"]
        Services["Domain Services (Incident, Calculation, Scenario, Import, Auth, Settings, Audit)"]
        Analytics["analytics/ — Чистое ядро расчёта (Граф, Дейкстра, Йен, К1–К5, Парето, Обоснование)"]
        Importers["importers/ — Конвейер импорта (CSV/XLSX/GeoJSON -> Валидатор -> Отчёт)"]
    end

    subgraph L3["Слой 3: Data Access / Repositories (SQLAlchemy 2.0 + asyncpg)"]
        Repos["Repositories (Network, Restriction, Resource, Incident, Calculation, User, Audit)"]
        Models["SQLAlchemy ORM Models + PostGIS"]
        RedisClient["Redis Cache & Lock Client"]
    end

    Celery["worker/ (Celery Tasks)"]

    Routers --> Deps
    Routers --> Schemas
    Routers --> Services
    Celery --> Services
    Services --> Analytics
    Services --> Importers
    Services --> Repos
    Services --> RedisClient
    Repos --> Models
```

### Правила разделения слоёв

1. **Слой 1 — Presentation (`app/api/`, `app/schemas/`)**
   - Принимает HTTP-запрос, валидирует входные данные через Pydantic v2, проверяет аутентификацию и роль через `Depends(require_roles(...))`, вызывает один метод сервиса, возвращает Pydantic-схему ответа.
   - **Запрещено:** писать SQL/ORM-запросы, бизнес-правила расчёта, прямые обращения к Redis или Celery внутри роутера.
   - Все ошибки сервисного слоя (например, `NotFoundError`, `ConflictError`, `ForbiddenError`, `ValidationDomainError`) централизованно маппятся в HTTP-коды (`404`, `409`, `403`, `422`) единым обработчиком исключений.

2. **Слой 2 — Service / Business Logic (`app/services/`, `app/analytics/`, `app/importers/`)**
   - Управляет бизнес-сценариями (use cases), границами транзакций (`async with session.begin()`), проверками предметных правил, записью в журнал аудита (`AuditService`) и постановкой задач в Celery.
   - **`app/analytics/`** — полностью автономный расчётный пакет на чистом Python (dataclass/Pydantic + `heapq`/`bisect`). Не импортирует ни FastAPI, ни SQLAlchemy. Принимает на вход `NetworkSnapshot` и параметры инцидента, возвращает список сценариев с критериями К1–К5, рейтингом и обоснованием. Это позволяет:
     - тестировать алгоритмы на 10–15 контрольных инцидентах за миллисекунды без поднятия БД;
     - обновлять расчётное ядро независимо от API (требование раздела 1.2 ТЗ).
   - **`app/importers/`** — конвейер загрузки: парсер формата (`CSV` / `XLSX` / `GeoJSON`) → единый поток словарей → валидатор (ЗД-3, собирает все ошибки до порога и формирует CSV-отчёт ЗД-4) → передача валидных батчей в `ImportRepository` для записи через `COPY`.

3. **Слой 3 — Data Access (`app/repositories/`, `app/db/`)**
   - Инкапсулирует все запросы к PostgreSQL/PostGIS через `AsyncSession` (SQLAlchemy 2.0) и массовую вставку через `asyncpg.Connection.copy_records_to_table`.
   - Реализует единый фильтр версионирования данных (`dataset_version_id <= V AND (superseded_by_version_id IS NULL OR superseded_by_version_id > V)`), чтобы выборки карты, расчёта и воспроизводимости (АН-10) всегда читали консистентный срез.
   - Не содержит бизнес-логики (например, не считает рейтинг и не проверяет роли).

---

## 4. Структура репозитория

Структура соответствует разделу 1.2 ТЗ и остаётся плоской и понятной:

```text
UmnikG/
├── backend/
│   ├── alembic/                    # Миграции схемы и партиций PostgreSQL
│   ├── alembic.ini
│   ├── pyproject.toml              # Зависимости (uv / poetry / pip)
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py                 # Точка входа FastAPI, middleware, exception handlers
│   │   ├── core/
│   │   │   ├── config.py           # Settings (pydantic-settings, .env)
│   │   │   ├── security.py         # Argon2, JWT access/refresh, AuthProvider Protocol
│   │   │   ├── permissions.py      # Матрица прав (4 роли -> набор permissions)
│   │   │   ├── logging.py          # Настройка JSON-логирования (ЖР-2)
│   │   │   └── exceptions.py       # Доменные исключения
│   │   ├── api/
│   │   │   ├── deps.py             # get_db, get_current_user, require_permission
│   │   │   ├── health.py           # GET /health, GET /ready (ЖР-1)
│   │   │   └── v1/
│   │   │       ├── router.py       # Сборка всех роутеров /api/v1
│   │   │       ├── auth.py         # login, refresh, logout, me
│   │   │       ├── network.py      # stations, segments, crossings, search
│   │   │       ├── restrictions.py # ограничения и нитки с фильтром по времени
│   │   │       ├── resources.py    # ВП, статусы готовности
│   │   │       ├── incidents.py    # CRUD инцидентов, история расчётов и решений
│   │   │       ├── calculations.py # запуск расчёта, статус, отмена, повтор (АН-10)
│   │   │       ├── scenarios.py    # список сценариев, сравнение (АН-7), утверждение (АН-9)
│   │   │       ├── imports.py      # загрузка, прогресс, отчёт ошибок, версии, откат, шаблоны
│   │   │       ├── settings.py     # профили весов и нормативы работ (АН-5)
│   │   │       ├── dashboard.py    # панель показателей (ИН-7)
│   │   │       ├── admin.py        # управление пользователями и ролями (ИН-10)
│   │   │       └── audit.py        # просмотр журнала аудита с фильтрами (ИН-11)
│   │   ├── schemas/                # Pydantic v2 модели (по файлу на домен)
│   │   ├── services/               # Слой бизнес-логики (по сервису на домен)
│   │   ├── repositories/           # Слой доступа к БД (SQLAlchemy 2.0 + asyncpg COPY)
│   │   ├── db/
│   │   │   ├── base.py             # DeclarativeBase
│   │   │   ├── session.py          # async_engine, async_sessionmaker
│   │   │   ├── redis.py            # Клиент Redis (кэш, rate-limit)
│   │   │   └── models/             # ORM-модели по 5 группам сущностей
│   │   ├── analytics/              # Независимое расчётное ядро (Э1-3)
│   │   │   ├── models.py           # Внутренние структуры снимка и графа
│   │   │   ├── graph.py            # Граф с time-dependent весами + двоичный поиск окон
│   │   │   ├── routing.py          # Зависящий от времени Дейкстра + алгоритм Йена (k путей)
│   │   │   ├── generator.py        # Перебор ВП/пар ВП, маршрутов и времени отправления
│   │   │   ├── scoring.py          # Критерии К1–К5, Парето-отсев, рейтинг R(s)
│   │   │   └── explainer.py        # Генерация текстового и структурного обоснования (АН-6)
│   │   └── importers/              # Модуль загрузки данных (Э1-5, Э2-1)
│   │       ├── parsers.py          # CSV, XLSX, GeoJSON -> поток строк
│   │       ├── validators.py       # Правила ЗД-3 + сбор отчёта ошибок CSV (ЗД-4)
│   │       └── templates.py        # Генерация/выдача шаблонов импорта (ЗД-7)
│   └── tests/
│       ├── unit/                   # Юнит-тесты analytics/, validators, permissions
│       ├── integration/            # Тесты API + PostgreSQL/PostGIS + COPY
│       └── benchmarks/             # Замеры 30 инцидентов (≤ 60 с) и импорта 1 млн строк
├── worker/
│   ├── Dockerfile
│   ├── celery_app.py               # Конфигурация Celery, очереди, тайм-ауты
│   ├── async_runner.py             # Хелпер запуска async-репозиториев в Celery (NullPool)
│   └── tasks/
│       ├── calculation_tasks.py    # Асинхронный расчёт сценариев (АН-8)
│       └── import_tasks.py         # Фоновый импорт больших файлов (2.1.2)
├── deploy/
│   ├── docker-compose.yml
│   ├── .env.example
│   ├── nginx/nginx.conf
│   └── scripts/                    # backup.sh, restore.sh (ЖР-4), rollback.sh (ЖР-5)
├── data/
│   ├── templates/                  # Эталонные CSV-шаблоны (1.2.3)
│   ├── generator/                  # Python-генератор модельного набора (1.4.3)
│   └── control_incidents/          # 10–15 эталонных + 30 нагрузочных инцидентов (1.4.4)
├── frontend/                       # Веб-интерфейс (отдельная часть проекта)
└── docs/
    ├── architecture.md             # Этот документ
    ├── data_model.md               # Модель данных, ER-диаграмма, индексы, Pydantic
    └── backend_plan.md             # Поэтапный план реализации бэкенда
```

---

## 5. Ключевые потоки выполнения

### 5.1 Асинхронный расчёт сценариев (АН-1…АН-10)

```mermaid
sequenceDiagram
    actor User as Диспетчер / Аналитик
    participant API as FastAPI (api)
    participant DB as PostgreSQL
    participant Redis as Redis (Broker + Cache)
    participant Worker as Celery Worker

    User->>API: POST /api/v1/incidents/{id}/calculations
    API->>DB: Создать запись calculations (status=pending, version, weights)
    API->>DB: Записать событие в audit_logs
    API->>Redis: Отправить задачу run_calculation(calc_id) в очередь calculations
    API-->>User: 202 Accepted {calculation_id, status: "pending"}

    Worker->>Redis: Забрать задачу run_calculation(calc_id)
    Worker->>DB: Обновить status=running
    Worker->>Redis: Проверить кэш снимка snapshot:{version}:{zone}:{time_bucket}
    alt Кэш пуст (cache miss)
        Worker->>DB: Выборка сети, ВП, ограничений и ниток за [t0, t0+48ч] (≤ 1 с)
        Worker->>Worker: Построить отсортированные свободные интервалы по перегонам
        Worker->>Redis: Сохранить снимок (TTL 20 мин)
    end
    Worker->>Worker: analytics: Дейкстра -> Йен -> варианты -> К1..К5 -> Парето -> топ 10–15 + обоснование
    Worker->>DB: Сохранить scenarios + обновить calculations (status=completed, execution_time_ms)

    User->>API: GET /api/v1/calculations/{id} (polling)
    API->>DB: Прочитать статус и список сценариев
    API-->>User: 200 OK {status: "completed", scenarios: [...]}
```

**Обработка тайм-аута и отмены (АН-8):**
- На задаче Celery выставлены `soft_time_limit=115`, `time_limit=120`. При `SoftTimeLimitExceeded` воркер перехватывает исключение и записывает в БД `status = 'timeout'` с понятным сообщением.
- `POST /api/v1/calculations/{id}/cancel` вызывает `celery_app.control.revoke(task_id, terminate=True)` и переводит статус в `cancelled`.

### 5.2 Аутентификация, сессии и матрица прав (ДС-1…ДС-6)

- **Подключаемый провайдер (ДС-5):** в `app/core/security.py` объявляется минимальный интерфейс:
  ```python
  class AuthProvider(Protocol):
      async def authenticate(self, username: str, password: str) -> User | None: ...
  ```
  Сейчас подключён `LocalAuthProvider` (проверка хэша Argon2 по таблице `users`), в будущем без изменения роутеров и сервисов можно подставить `LdapAuthProvider`.
- **Защита от перебора (ДС-4):** при ошибке входа инкрементируется счётчик в Redis (`auth:fail:{username}` с TTL 15 мин) и обновляется `users.failed_login_attempts`/`locked_until`. На 5-й неудачной попытке вход блокируется на 15 минут. Единый ответ `401 Unauthorized` при неверном логине или пароле (ДС-1).
- **Токены (ДС-6):**
  - Access JWT (TTL 15–30 мин, подпись HS256, в payload: `sub`, `role`, `jti`, `exp`);
  - Refresh Token (TTL 7 дней, хранится в таблице `refresh_tokens` в виде SHA-256 хэша);
  - При блокировке пользователя администратором все его `refresh_tokens` отзываются (`revoked_at = NOW()`), а `user_id` помещается в короткий блок-лист Redis на время жизни Access Token (30 мин), чтобы доступ прекратился мгновенно.
- **Проверка прав на сервере (ДС-2, ДС-3):**
  Матрица прав из раздела 1.6 ТЗ задаётся декларативно в `app/core/permissions.py` (константный словарь `ROLE_PERMISSIONS`), а на каждом эндпоинте используется зависимость `Depends(require_permission(Permission.APPROVE_SCENARIO))`. При отсутствии права возвращается строго `403 Forbidden`.

---

## 6. Сводка REST API (`/api/v1`)

| Группа | Основные эндпоинты | Роли |
|---|---|---|
| **Health (ЖР-1)** | `GET /health`, `GET /ready` | Открыто (внутр. сеть) |
| **Auth (ДС-1, ДС-6)** | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | Авторизованные |
| **Сеть (ИН-2)** | `GET /network/stations`, `GET /network/segments` (GeoJSON), `GET /network/crossings`, `GET /network/search?q=&km=` | Все 4 роли |
| **Ограничения (ИН-3)** | `GET /restrictions?at=&types=&bbox=`, `GET /restrictions/{id}` | Все 4 роли |
| **Ресурсы** | `GET /resources/trains`, `PATCH /resources/trains/{id}/status` | Чтение: все; статус: Диспетчер, Аналитик |
| **Инциденты (ИН-4, ИН-5)** | `GET /incidents`, `POST /incidents`, `GET /incidents/{id}`, `PATCH /incidents/{id}` | Чтение: все; запись: Диспетчер, Аналитик |
| **Расчёты (АН-8, АН-10)** | `POST /incidents/{id}/calculations`, `GET /calculations/{id}`, `POST /calculations/{id}/cancel`, `POST /calculations/{id}/replay` | Диспетчер, Аналитик, Руководитель |
| **Сценарии (АН-6, АН-7, АН-9)** | `GET /calculations/{id}/scenarios`, `GET /scenarios/compare?ids=1,2,3`, `POST /scenarios/{id}/approve` | Сравнение: Дисп/Анал/Рук; утверждение: только Руководитель |
| **Импорт (ЗД-1…ЗД-7)** | `POST /imports/upload`, `GET /imports/jobs/{id}`, `GET /imports/jobs/{id}/errors.csv`, `GET /imports/versions`, `POST /imports/versions/{id}/rollback`, `GET /imports/templates/{entity}` | Аналитик, Администратор |
| **Настройки (АН-5, ИН-9)** | `GET/POST /settings/weight-profiles`, `GET/POST /settings/work-norms` | Чтение: все; изменение: только Аналитик |
| **Дашборд (ИН-7)** | `GET /dashboard/summary` | Диспетчер, Аналитик, Руководитель |
| **Админ (ИН-10)** | `GET/POST /admin/users`, `PATCH /admin/users/{id}`, `POST /admin/users/{id}/block`, `POST /admin/users/{id}/reset-password` | Только Администратор |
| **Аудит (ЖР-3, ИН-11)** | `GET /audit/logs?user_id=&action=&from=&to=` | Руководитель, Администратор |

---

## 7. Записи архитектурных решений (ADR, задача 1.2.1)

### ADR-01: Использование Celery вместо arq для очереди задач
- **Контекст:** в ТЗ 1.2.1 требуется зафиксировать выбор между Celery и arq; расчёт графа с алгоритмом Дейкстры/Йена является CPU-bound задачей, а в системе 5 контейнеров.
- **Решение:** использовать **Celery** с `prefork` пулом и двумя очередями (`calculations`, `imports`).
- **Обоснование:** CPU-нагруженные вычисления в `prefork`-процессах не блокируют цикл событий, поддерживаются нативные `soft_time_limit`/`time_limit` (120 с) и отмена `revoke(terminate=True)` (АН-8), масштабирование под 50 пользователей сводится к флагу `--concurrency`.
- **Интеграция с async-репозиториями:** чтобы не дублировать слой доступа к данным (sync + async), задачи Celery запускают корутины через тонкий хелпер `run_async()` с `NullPool` у `AsyncEngine` (каждая задача открывает и корректно закрывает соединение `asyncpg` в своём event loop).

### ADR-02: PostgreSQL 16 + PostGIS как единая БД
- **Контекст:** необходимо хранить геометрии станций (`POINT`), перегонов (`LINESTRING`), объектов пересечения и делать пространственный поиск по полигону, а также обеспечить совместимость с Postgres Pro (задача 2.4.3).
- **Решение:** **PostgreSQL 16 + PostGIS** в системе координат `SRID 4326` (WGS-84) с GIST-индексами.
- **Обоснование:** зрелое СПО, прямая поддержка GeoJSON (`ST_AsGeoJSON` / `ST_GeomFromGeoJSON`), проверка попадания координат в полигон (`ST_Contains`, ЗД-3), бесшовный переход на Postgres Pro.

### ADR-03: Разделение `restrictions` и `train_schedules` с месячным секционированием
- **Контекст:** при масштабировании ×30 объём данных достигает 40 млн строк/год, из которых ~88% (~35 млн) — нитки графика движения (`train_schedules`), а ~12% (~5 млн) — остальные 5 видов ограничений.
- **Решение:** хранить нитки графика в отдельной узкой таблице `train_schedules`, остальные 5 видов ограничений — в таблице `restrictions`. Обе таблицы декларативно секционируются по месяцам (`PARTITION BY RANGE`).
- **Обоснование:** таблица ниток остаётся компактной (нет десятка `NULL`-колонок от других видов ограничений), индекс `(segment_id, enter_at, exit_at)` внутри одной месячной партиции легко помещается в память, обеспечивая выборку 48-часового окна анализа значительно быстрее 1 с (критерий задачи 1.5.2).

### ADR-04: Отказ от лишних слоёв абстракции (KISS для конкурсного проекта)
- **Решение:** не внедрять микросервисы, шину событий (Kafka/RabbitMQ), CQRS, динамический конструктор ролей в БД и сложный Unit-of-Work поверх SQLAlchemy.
- **Обоснование:** модульный монолит (единый пакет `backend/app` + тонкий `worker/`) с трёхслойным разделением полностью покрывает требование независимого обновления подсистем, ускоряет разработку в 2–3 раза и легко защищается на конкурсе.
