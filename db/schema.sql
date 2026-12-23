-- =====================================================================
-- АРМ диспетчера забытых носков
-- Скрипт создания схемы базы данных (SQLite 3)
-- =====================================================================
PRAGMA foreign_keys = ON;
PRAGMA encoding = 'UTF-8';

-- ---------------------------------------------------------------------
-- Справочник категорий носков
-- ---------------------------------------------------------------------
CREATE TABLE category (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT    NOT NULL UNIQUE CHECK (code GLOB 'К-[0-9][0-9]'),
    name         TEXT    NOT NULL UNIQUE
                         CHECK (length(trim(name)) BETWEEN 3 AND 60),
    description  TEXT    NOT NULL DEFAULT '',
    is_premium   INTEGER NOT NULL DEFAULT 0 CHECK (is_premium IN (0, 1))
);

-- ---------------------------------------------------------------------
-- Номерной фонд гостиницы
-- ---------------------------------------------------------------------
CREATE TABLE room (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    number    TEXT    NOT NULL UNIQUE CHECK (number GLOB '[1-5][0-9][0-9]'),
    floor     INTEGER NOT NULL CHECK (floor BETWEEN 1 AND 5),
    category  TEXT    NOT NULL
                      CHECK (category IN ('стандарт', 'комфорт', 'люкс', 'семейный')),
    status    TEXT    NOT NULL DEFAULT 'активен'
                      CHECK (status IN ('активен', 'ремонт', 'закрыт')),
    notes     TEXT    NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------
-- Гости, обращающиеся за забытыми вещами
-- ---------------------------------------------------------------------
CREATE TABLE guest (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name   TEXT    NOT NULL CHECK (length(trim(full_name)) BETWEEN 5 AND 120),
    phone       TEXT    NOT NULL
                        CHECK (phone GLOB '+375 ([0-9][0-9]) [0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    email       TEXT    NOT NULL DEFAULT ''
                        CHECK (email = '' OR email LIKE '%_@_%._%'),
    notes       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ---------------------------------------------------------------------
-- Сотрудники службы: горничные, прачечная, бассейн, курьер, диспетчер
-- ---------------------------------------------------------------------
CREATE TABLE staff (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    personnel_no  TEXT    NOT NULL UNIQUE CHECK (personnel_no GLOB 'С-[0-9][0-9][0-9]'),
    full_name     TEXT    NOT NULL CHECK (length(trim(full_name)) BETWEEN 5 AND 120),
    role          TEXT    NOT NULL
                          CHECK (role IN ('диспетчер', 'горничная', 'прачечная',
                                          'бассейн', 'спортзал', 'курьер', 'руководитель')),
    phone         TEXT    NOT NULL DEFAULT '',
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- ---------------------------------------------------------------------
-- Проживание гостя в номере: связывает гостя и номер на период
-- ---------------------------------------------------------------------
CREATE TABLE stay (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id   INTEGER NOT NULL REFERENCES guest(id)
                       ON UPDATE CASCADE ON DELETE RESTRICT,
    room_id    INTEGER NOT NULL REFERENCES room(id)
                       ON UPDATE CASCADE ON DELETE RESTRICT,
    check_in   TEXT    NOT NULL
                       CHECK (check_in GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                              AND check_in = date(check_in)),
    check_out  TEXT    CHECK (check_out IS NULL
                              OR (check_out GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                  AND check_out = date(check_out)
                                  AND check_out > check_in)),
    UNIQUE (guest_id, room_id, check_in)
);

-- ---------------------------------------------------------------------
-- Ячейки хранения находок
-- ---------------------------------------------------------------------
CREATE TABLE storage_cell (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    code    TEXT    NOT NULL UNIQUE CHECK (code GLOB 'Я-[0-9][0-9]'),
    zone    TEXT    NOT NULL CHECK (zone IN ('A', 'B', 'C')),
    shelf   INTEGER NOT NULL CHECK (shelf BETWEEN 1 AND 4),
    status  TEXT    NOT NULL DEFAULT 'доступна'
                    CHECK (status IN ('доступна', 'ремонт', 'архив')),
    notes   TEXT    NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------
-- Находки — основная операция учёта
-- ---------------------------------------------------------------------
CREATE TABLE finding (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    reg_number       TEXT    NOT NULL UNIQUE
                             CHECK (reg_number GLOB 'НС-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]'),
    found_date       TEXT    NOT NULL
                             CHECK (found_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                    AND found_date = date(found_date)),
    found_time       TEXT    NOT NULL
                             CHECK (found_time GLOB '[0-2][0-9]:[0-5][0-9]'
                                    AND time(found_time) IS NOT NULL),
    location_type    TEXT    NOT NULL
                             CHECK (location_type IN ('номер', 'прачечная', 'бассейн',
                                                      'спортзал', 'ресепшен', 'трансфер',
                                                      'ресторан')),
    room_id          INTEGER REFERENCES room(id)
                             ON UPDATE CASCADE ON DELETE RESTRICT,
    category_id      INTEGER NOT NULL REFERENCES category(id)
                             ON UPDATE CASCADE ON DELETE RESTRICT,
    color            TEXT    NOT NULL
                             CHECK (color IN ('чёрный', 'белый', 'серый', 'синий',
                                              'красный', 'зелёный', 'бежевый', 'пёстрый')),
    size_cm          INTEGER NOT NULL CHECK (size_cm BETWEEN 10 AND 40),
    material         TEXT    NOT NULL
                             CHECK (material IN ('хлопок', 'шерсть', 'синтетика',
                                                 'смесовая', 'бамбук')),
    pattern          TEXT    NOT NULL
                             CHECK (pattern IN ('однотонный', 'полосатый', 'клетчатый',
                                                'рисунок', 'надпись')),
    condition_state  TEXT    NOT NULL
                             CHECK (condition_state IN ('новый', 'хороший',
                                                        'удовлетворительный', 'повреждён')),
    has_pair         INTEGER NOT NULL DEFAULT 0 CHECK (has_pair IN (0, 1)),
    description      TEXT    NOT NULL DEFAULT '',
    found_by         INTEGER NOT NULL REFERENCES staff(id)
                             ON UPDATE CASCADE ON DELETE RESTRICT,
    storage_cell_id  INTEGER REFERENCES storage_cell(id)
                             ON UPDATE CASCADE ON DELETE RESTRICT,
    stored_at        TEXT    CHECK (stored_at IS NULL
                                    OR (stored_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                        AND stored_at = date(stored_at))),
    status           TEXT    NOT NULL DEFAULT 'зарегистрирована'
                             CHECK (status IN ('зарегистрирована', 'на обработке',
                                               'на хранении', 'забронирована',
                                               'выдана', 'утилизирована')),
    created_at       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    -- Номер указывается только для находок в номере, и наоборот
    CHECK ((location_type = 'номер') = (room_id IS NOT NULL)),
    -- Ячейка и дата хранения обязательны начиная со статуса «на хранении»
    CHECK (status IN ('зарегистрирована', 'на обработке')
           OR (storage_cell_id IS NOT NULL AND stored_at IS NOT NULL)),
    -- До перевода на хранение ячейка не назначается
    CHECK (status NOT IN ('зарегистрирована', 'на обработке')
           OR (storage_cell_id IS NULL AND stored_at IS NULL))
);

-- ---------------------------------------------------------------------
-- Заявки гостей на возврат носков
-- ---------------------------------------------------------------------
CREATE TABLE claim (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_number         TEXT    NOT NULL UNIQUE
                                 CHECK (claim_number GLOB 'ЗВ-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]'),
    created_date         TEXT    NOT NULL
                                 CHECK (created_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                        AND created_date = date(created_date)),
    guest_id             INTEGER NOT NULL REFERENCES guest(id)
                                 ON UPDATE CASCADE ON DELETE RESTRICT,
    room_id              INTEGER REFERENCES room(id)
                                 ON UPDATE CASCADE ON DELETE RESTRICT,
    desired_category_id  INTEGER REFERENCES category(id)
                                 ON UPDATE CASCADE ON DELETE RESTRICT,
    color                TEXT    NOT NULL
                                 CHECK (color IN ('чёрный', 'белый', 'серый', 'синий',
                                                  'красный', 'зелёный', 'бежевый', 'пёстрый')),
    size_cm              INTEGER NOT NULL CHECK (size_cm BETWEEN 10 AND 40),
    wants_pair           INTEGER CHECK (wants_pair IS NULL OR wants_pair IN (0, 1)),
    description          TEXT    NOT NULL DEFAULT '',
    delivery_method      TEXT    NOT NULL
                                 CHECK (delivery_method IN ('на ресепшен', 'курьер', 'почта')),
    status               TEXT    NOT NULL DEFAULT 'новая'
                                 CHECK (status IN ('новая', 'на проверке', 'подтверждена',
                                                   'отклонена', 'выдана')),
    finding_id           INTEGER REFERENCES finding(id)
                                 ON UPDATE CASCADE ON DELETE RESTRICT,
    processed_by         INTEGER REFERENCES staff(id)
                                 ON UPDATE CASCADE ON DELETE RESTRICT,
    created_at           TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at           TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    resolved_at          TEXT,
    CHECK (status NOT IN ('подтверждена', 'выдана') OR finding_id IS NOT NULL)
);

-- ---------------------------------------------------------------------
-- Операции обработки находки: стирка, дезинфекция, сушка, фото, ремонт
-- ---------------------------------------------------------------------
CREATE TABLE processing (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    finding_id    INTEGER NOT NULL REFERENCES finding(id)
                          ON UPDATE CASCADE ON DELETE CASCADE,
    operation     TEXT    NOT NULL
                          CHECK (operation IN ('стирка', 'дезинфекция', 'сушка',
                                               'фотографирование', 'ремонт', 'утилизация')),
    planned_date  TEXT    NOT NULL
                          CHECK (planned_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                 AND planned_date = date(planned_date)),
    actual_date   TEXT    CHECK (actual_date IS NULL
                                 OR (actual_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                                     AND actual_date = date(actual_date))),
    status        TEXT    NOT NULL DEFAULT 'запланирована'
                          CHECK (status IN ('запланирована', 'выполнена', 'отменена')),
    staff_id      INTEGER REFERENCES staff(id)
                          ON UPDATE CASCADE ON DELETE RESTRICT,
    result        TEXT    NOT NULL DEFAULT '',
    CHECK (status <> 'выполнена' OR actual_date IS NOT NULL),
    CHECK (actual_date IS NULL OR actual_date >= planned_date),
    UNIQUE (finding_id, operation)
);

-- ---------------------------------------------------------------------
-- История изменения статусов находки
-- ---------------------------------------------------------------------
CREATE TABLE finding_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    finding_id  INTEGER NOT NULL REFERENCES finding(id)
                        ON UPDATE CASCADE ON DELETE CASCADE,
    old_status  TEXT    NOT NULL,
    new_status  TEXT    NOT NULL,
    changed_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    changed_by  TEXT    NOT NULL DEFAULT 'система',
    comment     TEXT    NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------
-- Индексы
-- ---------------------------------------------------------------------
CREATE INDEX idx_finding_status_date   ON finding (status, found_date);
CREATE INDEX idx_finding_room_date     ON finding (room_id, found_date);
CREATE INDEX idx_finding_category      ON finding (category_id);
CREATE INDEX idx_claim_status_date     ON claim (status, created_date);
CREATE INDEX idx_processing_status_plan ON processing (status, planned_date);
CREATE INDEX idx_history_finding       ON finding_history (finding_id, changed_at);
CREATE INDEX idx_stay_guest            ON stay (guest_id);
CREATE INDEX idx_stay_room             ON stay (room_id);

-- В одной ячейке хранится не более одной активной находки
CREATE UNIQUE INDEX ux_finding_active_cell
    ON finding (storage_cell_id)
    WHERE storage_cell_id IS NOT NULL
      AND status IN ('на хранении', 'забронирована');

-- По одной находке — не более одной действующей заявки
CREATE UNIQUE INDEX ux_claim_active_finding
    ON claim (finding_id)
    WHERE finding_id IS NOT NULL
      AND status IN ('подтверждена', 'выдана');

-- ---------------------------------------------------------------------
-- Триггеры: допустимые переходы статусов находки
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_finding_status_transition
BEFORE UPDATE OF status ON finding
WHEN OLD.status <> NEW.status
     AND NOT (
         (OLD.status = 'зарегистрирована' AND NEW.status = 'на обработке')
         OR (OLD.status = 'на обработке'   AND NEW.status = 'на хранении')
         OR (OLD.status = 'на хранении'    AND NEW.status IN ('забронирована', 'утилизирована'))
         OR (OLD.status = 'забронирована'  AND NEW.status IN ('выдана', 'на хранении'))
     )
BEGIN
    SELECT RAISE(ABORT, 'Недопустимый переход статуса находки');
END;

-- На хранение можно перевести только с заполненной ячейкой
CREATE TRIGGER trg_finding_storage_guard
BEFORE UPDATE OF status ON finding
WHEN NEW.status IN ('на хранении', 'забронирована', 'выдана')
     AND (NEW.storage_cell_id IS NULL OR NEW.stored_at IS NULL)
BEGIN
    SELECT RAISE(ABORT, 'Для хранения необходимо выбрать ячейку и дату размещения');
END;

-- Запрет удаления находки, вышедшей из статуса регистрации
CREATE TRIGGER trg_finding_delete_guard
BEFORE DELETE ON finding
WHEN OLD.status <> 'зарегистрирована'
BEGIN
    SELECT RAISE(ABORT, 'Нельзя удалить находку после начала обработки');
END;

-- История: создание находки
CREATE TRIGGER trg_finding_history_insert
AFTER INSERT ON finding
BEGIN
    INSERT INTO finding_history (finding_id, old_status, new_status,
                                 changed_at, changed_by, comment)
    VALUES (NEW.id, '—', NEW.status, NEW.created_at,
            COALESCE((SELECT full_name FROM staff WHERE id = NEW.found_by), 'система'),
            'Регистрация находки');
END;

-- История: изменение статуса
CREATE TRIGGER trg_finding_history_update
AFTER UPDATE OF status ON finding
WHEN OLD.status <> NEW.status
BEGIN
    INSERT INTO finding_history (finding_id, old_status, new_status,
                                 changed_at, changed_by, comment)
    VALUES (NEW.id, OLD.status, NEW.status, NEW.updated_at,
            COALESCE((SELECT full_name FROM staff
                       WHERE role = 'диспетчер' AND is_active = 1
                       ORDER BY id LIMIT 1), 'система'),
            'Изменение статуса');
END;

-- ---------------------------------------------------------------------
-- Триггеры: заявки и синхронизация статуса находки
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_claim_status_transition
BEFORE UPDATE OF status ON claim
WHEN OLD.status <> NEW.status
     AND NOT (
         (OLD.status = 'новая'       AND NEW.status IN ('на проверке', 'отклонена'))
         OR (OLD.status = 'на проверке' AND NEW.status IN ('подтверждена', 'отклонена'))
         OR (OLD.status = 'подтверждена' AND NEW.status IN ('выдана', 'отклонена'))
     )
BEGIN
    SELECT RAISE(ABORT, 'Недопустимый переход статуса заявки');
END;

-- Подтвердить заявку можно только по свободной находке на хранении
CREATE TRIGGER trg_claim_confirm_guard
BEFORE UPDATE OF status ON claim
WHEN NEW.status = 'подтверждена' AND OLD.status <> 'подтверждена'
BEGIN
    SELECT CASE
        WHEN NEW.finding_id IS NULL
            THEN RAISE(ABORT, 'Для подтверждения заявки выберите находку')
        WHEN (SELECT status FROM finding WHERE id = NEW.finding_id) <> 'на хранении'
            THEN RAISE(ABORT, 'Подтвердить можно только находку на хранении')
        WHEN (SELECT storage_cell_id FROM finding WHERE id = NEW.finding_id) IS NULL
            THEN RAISE(ABORT, 'У находки не указана ячейка хранения')
    END;
END;

-- Изменение заявки автоматически меняет статус связанной находки
CREATE TRIGGER trg_claim_status_sync
AFTER UPDATE OF status ON claim
WHEN OLD.status <> NEW.status AND NEW.finding_id IS NOT NULL
BEGIN
    UPDATE finding
       SET status = CASE NEW.status
                        WHEN 'подтверждена' THEN 'забронирована'
                        WHEN 'выдана'       THEN 'выдана'
                        WHEN 'отклонена'    THEN 'на хранении'
                        ELSE status
                    END,
           updated_at = datetime('now', 'localtime')
     WHERE id = NEW.finding_id
       AND NEW.status IN ('подтверждена', 'выдана', 'отклонена')
       AND status IN ('на хранении', 'забронирована');
END;

-- ---------------------------------------------------------------------
-- Представления
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_finding_summary;
CREATE VIEW v_finding_summary AS
SELECT
    f.id                                             AS finding_id,
    f.reg_number,
    f.found_date,
    f.found_time,
    f.status,
    f.location_type,
    f.room_id,
    r.number                                         AS room_number,
    f.category_id,
    c.code                                           AS category_code,
    c.name                                           AS category_name,
    c.is_premium,
    f.color,
    f.size_cm,
    f.material,
    f.pattern,
    f.condition_state,
    f.has_pair,
    f.description,
    f.found_by,
    st.full_name                                     AS finder_name,
    f.storage_cell_id,
    sc.code                                          AS cell_code,
    sc.zone,
    f.stored_at,
    f.created_at,
    f.updated_at,
    (SELECT COUNT(*) FROM processing p
      WHERE p.finding_id = f.id)                     AS operations_total,
    (SELECT COUNT(*) FROM processing p
      WHERE p.finding_id = f.id AND p.status = 'выполнена') AS operations_done,
    (SELECT COUNT(*) FROM processing p
      WHERE p.finding_id = f.id
        AND p.status = 'запланирована'
        AND p.planned_date < date('now', 'localtime')) AS operations_overdue,
    CASE WHEN f.stored_at IS NOT NULL
         THEN CAST(julianday(date('now', 'localtime')) - julianday(f.stored_at) AS INTEGER)
         ELSE NULL END                               AS storage_days,
    CASE WHEN f.stored_at IS NOT NULL
         THEN date(f.stored_at, '+90 day') ELSE NULL END AS storage_until,
    CASE WHEN f.stored_at IS NOT NULL
              AND date(f.stored_at, '+90 day') < date('now', 'localtime')
              AND f.status = 'на хранении'
         THEN 1 ELSE 0 END                           AS is_expired,
    (SELECT cl.id FROM claim cl
      WHERE cl.finding_id = f.id
        AND cl.status IN ('подтверждена', 'выдана')
      ORDER BY cl.id DESC LIMIT 1)                   AS active_claim_id,
    (SELECT cl.claim_number FROM claim cl
      WHERE cl.finding_id = f.id
        AND cl.status IN ('подтверждена', 'выдана')
      ORDER BY cl.id DESC LIMIT 1)                   AS active_claim_number,
    (SELECT cl.status FROM claim cl
      WHERE cl.finding_id = f.id
        AND cl.status IN ('подтверждена', 'выдана')
      ORDER BY cl.id DESC LIMIT 1)                   AS active_claim_status
FROM finding f
JOIN category c      ON c.id = f.category_id
JOIN staff st        ON st.id = f.found_by
LEFT JOIN room r     ON r.id = f.room_id
LEFT JOIN storage_cell sc ON sc.id = f.storage_cell_id;

DROP VIEW IF EXISTS v_cell_occupancy;
CREATE VIEW v_cell_occupancy AS
SELECT
    sc.id          AS cell_id,
    sc.code,
    sc.zone,
    sc.shelf,
    sc.status      AS cell_status,
    sc.notes,
    f.id           AS finding_id,
    f.reg_number,
    f.status       AS finding_status,
    c.name         AS category_name,
    f.stored_at,
    CASE WHEN f.id IS NULL THEN 0 ELSE 1 END AS is_occupied
FROM storage_cell sc
LEFT JOIN finding f
       ON f.storage_cell_id = sc.id
      AND f.status IN ('на хранении', 'забронирована')
LEFT JOIN category c ON c.id = f.category_id;

DROP VIEW IF EXISTS v_zone_load;
CREATE VIEW v_zone_load AS
SELECT
    zone,
    COUNT(*)                                             AS cells_total,
    SUM(CASE WHEN cell_status = 'доступна' THEN 1 ELSE 0 END) AS cells_available,
    SUM(is_occupied)                                     AS cells_occupied,
    ROUND(100.0 * SUM(is_occupied)
          / NULLIF(SUM(CASE WHEN cell_status = 'доступна' THEN 1 ELSE 0 END), 0), 1)
                                                         AS load_percent
FROM v_cell_occupancy
GROUP BY zone;

DROP VIEW IF EXISTS v_claim_candidates;
CREATE VIEW v_claim_candidates AS
SELECT
    claim_id,
    claim_number,
    finding_id,
    reg_number,
    category_name,
    color,
    size_cm,
    has_pair,
    room_number,
    cell_code,
    stored_at,
    storage_days,
    raw_score,
    denominator,
    ROUND(raw_score * 100.0 / denominator, 1) AS match_percent
FROM (
    SELECT
        cl.id                                AS claim_id,
        cl.claim_number,
        f.id                                 AS finding_id,
        f.reg_number,
        c.name                               AS category_name,
        f.color,
        f.size_cm,
        f.has_pair,
        r.number                             AS room_number,
        sc.code                              AS cell_code,
        f.stored_at,
        CAST(julianday(date('now', 'localtime')) - julianday(f.stored_at) AS INTEGER)
                                             AS storage_days,
        40 * (cl.color = f.color)
        + 30 * (cl.size_cm = f.size_cm)
        + CASE WHEN cl.desired_category_id IS NOT NULL
               THEN 20 * (cl.desired_category_id = f.category_id) ELSE 0 END
        + CASE WHEN cl.wants_pair IS NOT NULL
               THEN 10 * (cl.wants_pair = f.has_pair) ELSE 0 END
                                             AS raw_score,
        70
        + CASE WHEN cl.desired_category_id IS NOT NULL THEN 20 ELSE 0 END
        + CASE WHEN cl.wants_pair IS NOT NULL THEN 10 ELSE 0 END
                                             AS denominator
    FROM claim cl
    CROSS JOIN finding f
    JOIN category c ON c.id = f.category_id
    LEFT JOIN room r ON r.id = f.room_id
    LEFT JOIN storage_cell sc ON sc.id = f.storage_cell_id
    WHERE cl.status IN ('новая', 'на проверке')
      AND f.status = 'на хранении'
);
