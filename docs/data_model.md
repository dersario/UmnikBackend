# Модель данных СППР ВП (PostgreSQL 16 + PostGIS + Pydantic)

Документ описывает концептуальную и логическую модель данных СППР ВП по разделу 1.3 ТЗ v1.3 (работа КП Э1-2, задачи 1.2.2 и 1.2.3), включая ER-диаграмму, структуру всех 18 таблиц, секционирование на 40 млн записей, индексы, механизм версионирования/отката и маппинг на Pydantic-схемы.

---

## 1. Обзор пяти групп сущностей

Вся модель делится на 5 логических групп строго по разделу 1.3 ТЗ (итого **18 таблиц**):

1. **Сеть (3 таблицы):** `stations`, `segments`, `crossing_objects`
2. **Ограничения и график (2 секционированные таблицы):** `restrictions` (5 видов ограничений), `train_schedules` (6-й вид — нитки графика)
3. **Ресурсы и нормативы (2 таблицы):** `recovery_trains`, `work_norms`
4. **Инциденты и решения (4 таблицы):** `incidents`, `calculations`, `scenarios`, `decisions`
5. **Служебные (7 таблиц):** `roles`, `users`, `refresh_tokens`, `dataset_versions`, `import_jobs`, `weight_profiles`, `audit_logs`

---

## 2. ER-диаграмма

```mermaid
erDiagram
    roles ||--o{ users : "has"
    users ||--o{ refresh_tokens : "owns"
    users ||--o{ audit_logs : "performs"
    users ||--o{ dataset_versions : "creates"
    users ||--o{ import_jobs : "starts"
    users ||--o{ weight_profiles : "creates"
    users ||--o{ work_norms : "creates"
    users ||--o{ incidents : "creates"
    users ||--o{ calculations : "starts"
    users ||--o{ decisions : "approves"

    dataset_versions ||--o{ import_jobs : "tracked_by"
    dataset_versions ||--o{ stations : "versions"
    dataset_versions ||--o{ segments : "versions"
    dataset_versions ||--o{ crossing_objects : "versions"
    dataset_versions ||--o{ recovery_trains : "versions"
    dataset_versions ||--o{ restrictions : "versions"
    dataset_versions ||--o{ train_schedules : "versions"
    dataset_versions ||--o{ calculations : "snapshot_of"

    stations ||--o{ segments : "from_station"
    stations ||--o{ segments : "to_station"
    stations ||--o{ recovery_trains : "base_station"
    stations ||--o{ restrictions : "at_station"
    stations ||--o{ incidents : "at_station"

    segments ||--o{ crossing_objects : "located_on"
    segments ||--o{ restrictions : "affects"
    segments ||--o{ train_schedules : "occupies"
    segments ||--o{ incidents : "located_on"

    recovery_trains ||--o{ restrictions : "blocked_by_emergency"

    incidents ||--o{ calculations : "analyzed_by"
    weight_profiles ||--o{ calculations : "weighted_by"
    calculations ||--o{ scenarios : "produces"
    incidents ||--o| decisions : "resolved_by"
    calculations ||--o{ decisions : "used_in"
    scenarios ||--o| decisions : "selected_in"
```

---

## 3. Механизм версионирования данных и отката (ЗД-6, АН-10)

Чтобы поддержать режимы загрузки (`append`, `replace_period`, `upsert`, `dry_run`), откат версии с точным совпадением контрольных сумм (ЗД-6) и воспроизводимость старых расчётов (АН-10) **без копирования 40 млн строк**, все 6 версионируемых таблиц (`stations`, `segments`, `crossing_objects`, `recovery_trains`, `restrictions`, `train_schedules`) имеют два служебных поля:

- `dataset_version_id BIGINT NOT NULL REFERENCES dataset_versions(id)` — версия, создавшая запись;
- `superseded_by_version_id BIGINT NULL REFERENCES dataset_versions(id)` — версия, которая заменила/удалила запись (по умолчанию `NULL` — запись актуальна).

**Как это работает:**
1. **Выборка состояния на версию `V`** (для текущей карты `V = latest_active`, для воспроизводимого расчёта `V = calculation.dataset_version_id`):
   ```sql
   WHERE dataset_version_id <= :V
     AND (superseded_by_version_id IS NULL OR superseded_by_version_id > :V)
   ```
2. **Режим `append`:** массовая вставка через `COPY` с `dataset_version_id = V_new`, `superseded_by_version_id = NULL`.
3. **Режим `replace_period`:** в одной транзакции сначала `UPDATE ... SET superseded_by_version_id = V_new WHERE <период> AND superseded_by_version_id IS NULL`, затем `COPY` новых строк с `dataset_version_id = V_new`.
4. **Режим `upsert` (по бизнес-ключу):** `UPDATE` заменяемых строк (`superseded_by_version_id = V_new`) + `COPY` обновлённых/новых версий строк.
5. **Откат версии `V`:** в транзакции:
   - `DELETE FROM <table> WHERE dataset_version_id = :V;`
   - `UPDATE <table> SET superseded_by_version_id = NULL WHERE superseded_by_version_id = :V;`
   - `UPDATE dataset_versions SET status = 'rolled_back', rolled_back_at = NOW() WHERE id = :V;`
   Контрольная сумма активных строк полностью возвращается к исходной.

---

## 4. Детальное описание таблиц

### Группа 1: Сеть

#### `stations` — Станции (200–300 записей)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `code` | `VARCHAR(32)` | `NOT NULL` (код ЕСР / внешний код станции) |
| `name` | `VARCHAR(255)` | `NOT NULL` |
| `station_type` | `VARCHAR(50)` | `NOT NULL` (`junction`, `intermediate`, `freight`, `passenger`, `depot`) |
| `km` | `NUMERIC(8,3)` | Координата по оси пути (опционально) |
| `geom` | `GEOMETRY(Point, 4326)` | `NOT NULL` (координаты WGS-84) |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |

#### `segments` — Перегоны (300–400 записей)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `from_station_id` | `BIGINT` | `NOT NULL REFERENCES stations(id)` |
| `to_station_id` | `BIGINT` | `NOT NULL REFERENCES stations(id)` |
| `length_km` | `NUMERIC(8,3)` | `NOT NULL CHECK (length_km > 0)` |
| `tracks_count` | `SMALLINT` | `NOT NULL CHECK (tracks_count >= 1)` (путность: 1, 2, ...) |
| `is_electrified` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |
| `max_speed_kmh` | `SMALLINT` | `NOT NULL CHECK (max_speed_kmh > 0)` (установленная скорость) |
| `start_km` | `NUMERIC(8,3)` | `NOT NULL` |
| `end_km` | `NUMERIC(8,3)` | `NOT NULL CHECK (end_km >= start_km)` |
| `geom` | `GEOMETRY(LineString, 4326)` | `NOT NULL` |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |

#### `crossing_objects` — Искусственные сооружения и зоны опасности (1 000–2 000 записей)
Покрывает статические ограничения проходимости из раздела 1.3 (мосты/тоннели с габаритом и грузоподъёмностью, зоны ЛЭП и трубопроводов).

| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `code` | `VARCHAR(64)` | `NOT NULL` |
| `segment_id` | `BIGINT` | `NOT NULL REFERENCES segments(id)` |
| `object_type` | `VARCHAR(32)` | `NOT NULL` (`bridge`, `tunnel`, `overpass`, `power_line`, `pipeline`) |
| `name` | `VARCHAR(255)` | `NULL` |
| `km` | `NUMERIC(8,3)` | `NOT NULL` |
| `max_weight_t` | `NUMERIC(8,2)` | `NULL` (допустимая масса/нагрузка для мостов) |
| `clearance_class` | `VARCHAR(32)` | `NULL` (габарит приближения строений) |
| `hazard_radius_m` | `INTEGER` | `NULL` (радиус зоны опасности для ЛЭП/трубопроводов) |
| `risk_weight` | `NUMERIC(5,2)` | `NOT NULL DEFAULT 0` (вклад в критерий К4) |
| `geom` | `GEOMETRY(Geometry, 4326)` | `NOT NULL` (`Point` или `Polygon`) |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |

---

### Группа 2: Ограничения и график движения (секционированные)

> **Важно про PostgreSQL 16:** в секционированных таблицах `PRIMARY KEY` обязан включать ключ партиционирования (`valid_from` / `enter_at`). Ссылаться внешними ключами *из* партиционированной таблицы на обычные (`segments`, `stations`, `dataset_versions`) можно; ссылаться *на* партиционированную таблицу внешними ключами не нужно (в обосновании сценария хранится снимок `applied_restrictions` в JSONB).

#### `restrictions` — 5 видов инфраструктурных ограничений (~130 тыс. / до ~4 млн записей в год)
Партиционирование: **`PARTITION BY RANGE (valid_from)`** (помесячно: `restrictions_2026_01`, `restrictions_2026_02`, …).

| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGINT` | `GENERATED ALWAYS AS IDENTITY` |
| `external_id` | `VARCHAR(64)` | `NULL` (ключ для `upsert` и отображения в обосновании АН-6) |
| `restriction_type` | `VARCHAR(32)` | `NOT NULL CHECK (restriction_type IN ('speed_limit','window','planned_repair','unplanned_closure','emergency_event'))` |
| `segment_id` | `BIGINT` | `NULL REFERENCES segments(id)` (должен быть задан `segment_id` или `station_id`) |
| `station_id` | `BIGINT` | `NULL REFERENCES stations(id)` |
| `start_km` | `NUMERIC(8,3)` | `NULL` |
| `end_km` | `NUMERIC(8,3)` | `NULL CHECK (end_km IS NULL OR start_km IS NULL OR end_km >= start_km)` |
| `valid_from` | `TIMESTAMPTZ` | `NOT NULL` (**ключ партиционирования**) |
| `valid_to` | `TIMESTAMPTZ` | `NULL CHECK (valid_to IS NULL OR valid_to > valid_from)` (`NULL` = неизвестное окончание для внеплановых закрытий!) |
| `speed_limit_kmh` | `SMALLINT` | `NULL CHECK (speed_limit_kmh > 0)` (для `speed_limit`, `planned_repair`) |
| `available_tracks` | `SMALLINT` | `NULL CHECK (available_tracks >= 0)` (`0` = полное закрытие, `1` = движение по одному пути) |
| `is_full_block` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `blocked_train_id` | `BIGINT` | `NULL REFERENCES recovery_trains(id)` (для `emergency_event`, занимающего ВП) |
| `risk_weight` | `NUMERIC(5,2)` | `NOT NULL DEFAULT 0` (вклад в критерий К4) |
| `source` | `VARCHAR(100)` | `NOT NULL DEFAULT 'import'` |
| `params` | `JSONB` | `NOT NULL DEFAULT '{}'` (доп. атрибуты, комментарий, номер приказа) |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |
| **PK** | `PRIMARY KEY (id, valid_from)` | Обязательно с ключом партиционирования |

#### `train_schedules` — 6-й вид ограничения: нитки графика (~1,15 млн / до ~35 млн записей в год)
Партиционирование: **`PARTITION BY RANGE (enter_at)`** (помесячно: `train_schedules_2026_01`, …). Максимально узкая таблица под высокую скорость `COPY` и быструю выборку 48-часового окна.

| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGINT` | `GENERATED ALWAYS AS IDENTITY` |
| `segment_id` | `BIGINT` | `NOT NULL REFERENCES segments(id)` |
| `train_number` | `VARCHAR(24)` | `NOT NULL` |
| `train_category` | `VARCHAR(24)` | `NOT NULL` (`passenger`, `freight`, `suburban`, `special`) |
| `direction` | `SMALLINT` | `NOT NULL CHECK (direction IN (1, -1))` (чётное/нечётное) |
| `track_number` | `SMALLINT` | `NOT NULL DEFAULT 1` |
| `enter_at` | `TIMESTAMPTZ` | `NOT NULL` (**ключ партиционирования**) |
| `exit_at` | `TIMESTAMPTZ` | `NOT NULL CHECK (exit_at > enter_at)` |
| `priority_weight` | `NUMERIC(4,2)` | `NOT NULL DEFAULT 1.0` (вес задержки поезда для критерия К3) |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |
| **PK** | `PRIMARY KEY (id, enter_at)` | Обязательно с ключом партиционирования |

---

### Группа 3: Ресурсы и нормативы

#### `recovery_trains` — Восстановительные поезда (8–12 записей)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `code` | `VARCHAR(32)` | `NOT NULL` (например, `ВП-3012`) |
| `name` | `VARCHAR(255)` | `NOT NULL` |
| `base_station_id` | `BIGINT` | `NOT NULL REFERENCES stations(id)` |
| `train_class` | `VARCHAR(32)` | `NOT NULL` (класс ВП: `I`, `II`, `III`) |
| `crane_capacity_t` | `NUMERIC(8,2)` | `NOT NULL CHECK (crane_capacity_t > 0)` (грузоподъёмность крана, т) |
| `train_weight_t` | `NUMERIC(8,2)` | `NOT NULL DEFAULT 400` (для проверки грузоподъёмности мостов) |
| `clearance_class` | `VARCHAR(32)` | `NOT NULL DEFAULT '1-Т'` (для проверки габаритов) |
| `equipment` | `JSONB` | `NOT NULL DEFAULT '[]'` (состав техники: краны, бульдозеры, тягачи) |
| `design_speed_kmh` | `SMALLINT` | `NOT NULL CHECK (design_speed_kmh > 0)` (конструкционная скорость) |
| `ready_time_min` | `SMALLINT` | `NOT NULL DEFAULT 40 CHECK (ready_time_min >= 0)` (время готовности к отправлению) |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'ready' CHECK (status IN ('ready','busy','maintenance'))` |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` |
| `superseded_by_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |

#### `work_norms` — Нормативы времени работ (АН-5)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `version` | `INTEGER` | `NOT NULL` (версия таблицы нормативов) |
| `incident_type` | `VARCHAR(64)` | `NOT NULL` (сход грузового, сход локомотива, обрыв контактной сети и т.д.) |
| `severity` | `VARCHAR(32)` | `NOT NULL DEFAULT 'medium'` (`low`, `medium`, `high`) |
| `required_crane_capacity_t` | `NUMERIC(8,2)` | `NOT NULL DEFAULT 0` |
| `required_equipment` | `JSONB` | `NOT NULL DEFAULT '[]'` |
| `base_duration_min` | `INTEGER` | `NOT NULL CHECK (base_duration_min > 0)` |
| `two_trains_factor` | `NUMERIC(4,2)` | `NOT NULL DEFAULT 0.65 CHECK (two_trains_factor > 0 AND two_trains_factor <= 1)` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |
| `created_by` | `BIGINT` | `NULL REFERENCES users(id)` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

---

### Группа 4: Инциденты, расчёты, сценарии и решения

#### `incidents` — Инциденты
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `title` | `VARCHAR(255)` | `NOT NULL` |
| `incident_type` | `VARCHAR(64)` | `NOT NULL` |
| `severity` | `VARCHAR(32)` | `NOT NULL DEFAULT 'medium'` |
| `segment_id` | `BIGINT` | `NULL REFERENCES segments(id)` |
| `station_id` | `BIGINT` | `NULL REFERENCES stations(id)` |
| `km` | `NUMERIC(8,3)` | `NULL` |
| `geom` | `GEOMETRY(Point, 4326)` | `NOT NULL` |
| `occurred_at` | `TIMESTAMPTZ` | `NOT NULL` (время `t0`) |
| `params` | `JSONB` | `NOT NULL DEFAULT '{}'` (число сошедших вагонов, нужная грузоподъёмность, описание) |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'new' CHECK (status IN ('new','calculating','calculated','approved','closed'))` |
| `created_by` | `BIGINT` | `NOT NULL REFERENCES users(id)` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

#### `calculations` — Запуски расчётов (АН-8, АН-10)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `incident_id` | `BIGINT` | `NOT NULL REFERENCES incidents(id) ON DELETE CASCADE` |
| `dataset_version_id` | `BIGINT` | `NOT NULL REFERENCES dataset_versions(id)` (фиксация среза данных для воспроизводимости) |
| `weight_profile_id` | `BIGINT` | `NOT NULL REFERENCES weight_profiles(id)` |
| `norm_version` | `INTEGER` | `NOT NULL` (версия нормативов работ на момент расчёта) |
| `algorithm_version` | `VARCHAR(32)` | `NOT NULL` (например, `1.0.0`) |
| `params` | `JSONB` | `NOT NULL DEFAULT '{}'` (горизонт анализа `48h`, `k_paths`, `max_scenarios=15`, `random_seed`) |
| `celery_task_id` | `VARCHAR(64)` | `NULL` |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','running','completed','failed','cancelled','timeout'))` |
| `error_message` | `TEXT` | `NULL` |
| `execution_time_ms` | `INTEGER` | `NULL` |
| `rejected_summary` | `JSONB` | `NOT NULL DEFAULT '[]'` (причины отсева недопустимых и доминируемых вариантов — АН-6) |
| `created_by` | `BIGINT` | `NOT NULL REFERENCES users(id)` |
| `started_at` | `TIMESTAMPTZ` | `NULL` |
| `finished_at` | `TIMESTAMPTZ` | `NULL` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

#### `scenarios` — Сформированные сценарии (10–15 на расчёт)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `calculation_id` | `BIGINT` | `NOT NULL REFERENCES calculations(id) ON DELETE CASCADE` |
| `rank` | `SMALLINT` | `NOT NULL` (1..15) |
| `total_score` | `NUMERIC(8,6)` | `NOT NULL` (рейтинг `R(s)` в диапазоне `[0, 1]`) |
| `scheme` | `VARCHAR(16)` | `NOT NULL CHECK (scheme IN ('single','double'))` (1 или 2 ВП) |
| `train_ids` | `BIGINT[]` | `NOT NULL` (массив 1 или 2 `recovery_trains.id`) |
| `departure_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `arrival_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `recovery_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `k1_arrival_min` | `NUMERIC(10,2)` | `NOT NULL` (К1: время прибытия первого ВП, мин) |
| `k2_recovery_min` | `NUMERIC(10,2)` | `NOT NULL` (К2: расчётное время восстановления движения, мин) |
| `k3_delay_train_hours` | `NUMERIC(10,2)` | `NOT NULL` (К3: влияние на график, поездо-часы) |
| `k4_risk_score` | `NUMERIC(10,4)` | `NOT NULL` (К4: балл риска) |
| `k5_reserve_weakening` | `NUMERIC(6,4)` | `NOT NULL` (К5: доля полигона с ослабленным резервом `0..1`) |
| `criteria_contributions` | `JSONB` | `NOT NULL` (нормированные `x̃ᵢ` и вклад `wᵢ*(1-x̃ᵢ)` каждого критерия) |
| `route_data` | `JSONB` | `NOT NULL` (последовательность станций/перегонов, точки ожидания, GeoJSON маршрута для ИН-6) |
| `applied_restrictions` | `JSONB` | `NOT NULL` (перечень учтённых ограничений: `id`, `external_id`, `type`, `wait_min`, `period` — АН-6) |
| `justification_text` | `TEXT` | `NOT NULL` (сформированный по шаблону текст обоснования — АН-6) |

#### `decisions` — Утверждённые решения (АН-9)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `incident_id` | `BIGINT` | `NOT NULL REFERENCES incidents(id)` |
| `calculation_id` | `BIGINT` | `NOT NULL REFERENCES calculations(id)` |
| `scenario_id` | `BIGINT` | `NOT NULL REFERENCES scenarios(id)` |
| `approved_by` | `BIGINT` | `NOT NULL REFERENCES users(id)` |
| `approved_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `comment` | `TEXT` | `NULL` |

---

### Группа 5: Служебные сущности

#### `roles` — Роли (4 фиксированные записи)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `code` | `VARCHAR(32)` | `PRIMARY KEY` (`dispatcher`, `analyst`, `manager`, `admin`) |
| `name` | `VARCHAR(100)` | `NOT NULL` (Диспетчер, Аналитик, Руководитель, Администратор) |
| `description` | `TEXT` | `NULL` |

#### `users` — Пользователи (ДС-1…ДС-6)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `username` | `VARCHAR(64)` | `NOT NULL UNIQUE` |
| `full_name` | `VARCHAR(255)` | `NOT NULL` |
| `email` | `VARCHAR(255)` | `NULL UNIQUE` |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` (Argon2id) |
| `role_code` | `VARCHAR(32)` | `NOT NULL REFERENCES roles(code)` |
| `auth_provider` | `VARCHAR(32)` | `NOT NULL DEFAULT 'local'` (`local`, перспектива `ldap`) |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` (ручная блокировка админом — ДС-4) |
| `failed_login_attempts` | `SMALLINT` | `NOT NULL DEFAULT 0` |
| `locked_until` | `TIMESTAMPTZ` | `NULL` (блокировка на 15 мин после 5 неудач — ДС-4) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

#### `refresh_tokens` — Токены обновления сессий (ДС-6)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `user_id` | `BIGINT` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` |
| `token_hash` | `VARCHAR(64)` | `NOT NULL UNIQUE` (SHA-256) |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

#### `dataset_versions` — Версии наборов данных (ЗД-6)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `entity_scope` | `VARCHAR(64)` | `NOT NULL` (`stations`, `segments`, `restrictions`, `train_schedules`, `full`, …) |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','active','rolled_back','failed'))` |
| `parent_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` |
| `description` | `TEXT` | `NULL` |
| `row_counts` | `JSONB` | `NOT NULL DEFAULT '{}'` (число загруженных строк по сущностям) |
| `checksums` | `JSONB` | `NOT NULL DEFAULT '{}'` (контрольные суммы таблиц для проверки отката ЗД-6) |
| `created_by` | `BIGINT` | `NULL REFERENCES users(id)` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `rolled_back_at` | `TIMESTAMPTZ` | `NULL` |

#### `import_jobs` — Задания импорта (ЗД-1…ЗД-5)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `dataset_version_id` | `BIGINT` | `NULL REFERENCES dataset_versions(id)` (`NULL` при `dry_run`) |
| `entity_type` | `VARCHAR(64)` | `NOT NULL` |
| `file_name` | `VARCHAR(255)` | `NOT NULL` |
| `file_format` | `VARCHAR(16)` | `NOT NULL CHECK (file_format IN ('csv','xlsx','geojson'))` |
| `import_mode` | `VARCHAR(24)` | `NOT NULL CHECK (import_mode IN ('append','replace_period','upsert','dry_run'))` |
| `error_threshold` | `INTEGER` | `NOT NULL DEFAULT 100` (допустимый порог ошибок — ЗД-4) |
| `period_from` | `TIMESTAMPTZ` | `NULL` (для `replace_period`) |
| `period_to` | `TIMESTAMPTZ` | `NULL` |
| `status` | `VARCHAR(24)` | `NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','running','completed','failed'))` |
| `total_rows` | `INTEGER` | `NOT NULL DEFAULT 0` |
| `loaded_rows` | `INTEGER` | `NOT NULL DEFAULT 0` |
| `error_rows` | `INTEGER` | `NOT NULL DEFAULT 0` |
| `error_report_path` | `VARCHAR(512)` | `NULL` (путь к CSV-отчёту ошибок ЗД-4) |
| `celery_task_id` | `VARCHAR(64)` | `NULL` |
| `created_by` | `BIGINT` | `NOT NULL REFERENCES users(id)` |
| `started_at` | `TIMESTAMPTZ` | `NULL` |
| `finished_at` | `TIMESTAMPTZ` | `NULL` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

#### `weight_profiles` — Профили весов критериев К1–К5 (АН-5)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `name` | `VARCHAR(128)` | `NOT NULL` |
| `version` | `INTEGER` | `NOT NULL` |
| `w1_arrival` | `NUMERIC(5,4)` | `NOT NULL CHECK (w1_arrival >= 0)` |
| `w2_recovery` | `NUMERIC(5,4)` | `NOT NULL CHECK (w2_recovery >= 0)` |
| `w3_delay` | `NUMERIC(5,4)` | `NOT NULL CHECK (w3_delay >= 0)` |
| `w4_risk` | `NUMERIC(5,4)` | `NOT NULL CHECK (w4_risk >= 0)` |
| `w5_reserve` | `NUMERIC(5,4)` | `NOT NULL CHECK (w5_reserve >= 0)` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `created_by` | `BIGINT` | `NULL REFERENCES users(id)` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| **CHECK** | `ABS((w1_arrival + w2_recovery + w3_delay + w4_risk + w5_reserve) - 1.0) < 0.0001` | Сумма весов = 1 |

#### `audit_logs` — Журнал аудита (ЖР-3, ИН-11)
| Поле | Тип PostgreSQL | Ограничения / Описание |
|---|---|---|
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `user_id` | `BIGINT` | `NULL REFERENCES users(id)` |
| `username` | `VARCHAR(64)` | `NOT NULL` (снимок логина на случай удаления/переименования) |
| `action` | `VARCHAR(64)` | `NOT NULL` (`login`, `login_failed`, `import_start`, `version_rollback`, `calc_start`, `scenario_approve`, `weights_update`, `user_block`, …) |
| `resource_type` | `VARCHAR(64)` | `NULL` |
| `resource_id` | `VARCHAR(64)` | `NULL` |
| `details` | `JSONB` | `NOT NULL DEFAULT '{}'` |
| `ip_address` | `INET` | `NULL` |
| `request_id` | `VARCHAR(64)` | `NULL` |

> **Защита от изменения (ЖР-3):** на уровне API отсутствуют `PUT`/`PATCH`/`DELETE` для `audit_logs`, а в PostgreSQL при необходимости добавляется простая роль/триггер `BEFORE UPDATE OR DELETE ON audit_logs` с `RAISE EXCEPTION`.

---

## 5. Индексы и стратегия производительности (40 млн строк, выборка ≤ 1 с)

Ключевой запрос расчёта — выборка всех активных ограничений и ниток графика за 48-часовое окно `[t0, t0 + 48h]` по перегонам зоны анализа.

### Партиционирование
- `restrictions` и `train_schedules` разбиваются по месяцам: 12 партиций в год (при 40 млн строк это ~3,3 млн строк на партицию `train_schedules`).
- Запрос с условием `enter_at >= :t0 - INTERVAL '6 hours' AND enter_at <= :t0 + INTERVAL '48 hours'` задействует **Partition Pruning** в PostgreSQL и сканирует максимум 1–2 месячные партиции (если окно попадает на границу месяца).
- Автосоздание партиций: простая SQL-функция/утилита в миграции Alembic (создаёт партиции на год вперёд + по требованию в модуле импорта перед `COPY`).

### Ключевые индексы
```sql
-- 1. Пространственные индексы (PostGIS) для карты и поиска по полигону
CREATE INDEX ix_stations_geom ON stations USING GIST (geom);
CREATE INDEX ix_segments_geom ON segments USING GIST (geom);
CREATE INDEX ix_crossings_geom ON crossing_objects USING GIST (geom);
CREATE INDEX ix_incidents_geom ON incidents USING GIST (geom);

-- 2. Главные индексы для 48-часового окна расчёта (на партиционированных таблицах)
CREATE INDEX ix_train_schedules_seg_time
    ON train_schedules (segment_id, enter_at, exit_at)
    WHERE superseded_by_version_id IS NULL;

CREATE INDEX ix_restrictions_seg_time
    ON restrictions (segment_id, valid_from, valid_to)
    WHERE superseded_by_version_id IS NULL;

-- Для внеплановых закрытий с неизвестным окончанием (valid_to IS NULL)
CREATE INDEX ix_restrictions_open_ended
    ON restrictions (segment_id, valid_from)
    WHERE valid_to IS NULL AND superseded_by_version_id IS NULL;

-- По километражу (требование раздела 1.3 и задачи 1.5.2)
CREATE INDEX ix_restrictions_km
    ON restrictions (segment_id, start_km, end_km);

-- 3. Быстрый откат версий данных (ЗД-6)
CREATE INDEX ix_train_schedules_ver ON train_schedules (dataset_version_id);
CREATE INDEX ix_restrictions_ver ON restrictions (dataset_version_id);

-- 4. Аудит и списки в UI
CREATE INDEX ix_audit_logs_time_user ON audit_logs (created_at DESC, user_id, action);
CREATE INDEX ix_calculations_incident ON calculations (incident_id, created_at DESC);
CREATE INDEX ix_scenarios_calc_rank ON scenarios (calculation_id, rank);
```

---

## 6. Маппинг на Pydantic v2 (пример структуры схем)

Чтобы не дублировать код и держать контракты API в порядке, в `app/schemas/` применяется единый шаблон `Base` → `Create` / `Update` → `Read` с `ConfigDict(from_attributes=True)`:

- `IncidentCreate`: `title`, `incident_type`, `severity`, `segment_id`/`station_id`, `km`, `lat`, `lon`, `occurred_at`, `params` (с `@model_validator`: задан либо `segment_id`, либо `station_id`).
- `ScenarioRead`: `id`, `rank`, `total_score`, `scheme`, `train_ids`, `departure_at`, `arrival_at`, `recovery_at`, `criteria: CriteriaScores` (`k1`..`k5`), `criteria_contributions`, `route_data`, `applied_restrictions`, `justification_text`.
- `ScenarioCompareResponse`: список 2–3 `ScenarioRead` + `deltas` (разница по К1–К5 относительно базового/первого сценария, требование АН-7).
- `WeightProfileCreate`: `name`, `w1_arrival`..`w5_reserve` (с валидатором суммы `== 1.0`).
- `ImportJobRead`: `id`, `status`, `entity_type`, `import_mode`, `total_rows`, `loaded_rows`, `error_rows`, `dataset_version_id`, `error_report_url`.

---

## 7. Сводка шаблонов CSV для импорта (основа задачи 1.2.3 и ЗД-7)

Для каждой загружаемой сущности формируется отдельный CSV-шаблон (UTF-8, разделитель `,`, даты в ISO-8601 UTC):

| Сущность (`entity_type`) | Обязательные колонки CSV | Бизнес-ключ для `upsert` |
|---|---|---|
| `stations` | `code, name, station_type, lat, lon, km` | `code` |
| `segments` | `code, name, from_station_code, to_station_code, length_km, tracks_count, is_electrified, max_speed_kmh, start_km, end_km, wkt_geom` | `code` |
| `crossing_objects` | `code, segment_code, object_type, name, km, max_weight_t, clearance_class, hazard_radius_m, risk_weight, lat, lon` | `code` |
| `recovery_trains` | `code, name, base_station_code, train_class, crane_capacity_t, train_weight_t, clearance_class, design_speed_kmh, ready_time_min, status, equipment_json` | `code` |
| `restrictions` | `external_id, restriction_type, segment_code, station_code, start_km, end_km, valid_from, valid_to, speed_limit_kmh, available_tracks, is_full_block, blocked_train_code, risk_weight, source` | `external_id` |
| `train_schedules` | `segment_code, train_number, train_category, direction, track_number, enter_at, exit_at, priority_weight` | `(segment_code, train_number, enter_at)` |
