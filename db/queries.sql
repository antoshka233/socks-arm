-- =====================================================================
-- АРМ диспетчера забытых носков
-- Содержательные SQL-запросы (SQLite 3)
-- =====================================================================

-- Q1. Выборка с условиями и сортировкой:
-- находки, находящиеся в работе в декабре 2026 года
SELECT reg_number, found_date, location_type, room_number,
       category_name, color, size_cm, status
  FROM v_finding_summary
 WHERE found_date BETWEEN '2026-12-01' AND '2026-12-31'
   AND status IN ('зарегистрирована', 'на обработке')
 ORDER BY found_date DESC, reg_number DESC;

-- Q2. Выборка с условиями и сортировкой:
-- находки зоны B, хранящиеся дольше 30 дней
SELECT reg_number, cell_code, zone, stored_at, storage_days,
       category_name, color, size_cm
  FROM v_finding_summary
 WHERE status = 'на хранении'
   AND zone = 'B'
   AND storage_days > 30
 ORDER BY storage_days DESC;

-- Q3. Соединение пяти таблиц:
-- выданные заявки с гостем, находкой, категорией и номером
SELECT cl.claim_number, cl.created_date, g.full_name AS guest,
       r.number AS room, f.reg_number, c.name AS category,
       f.color, f.size_cm, cl.delivery_method, cl.resolved_at
  FROM claim cl
  JOIN guest g      ON g.id = cl.guest_id
  JOIN finding f    ON f.id = cl.finding_id
  JOIN category c   ON c.id = f.category_id
  LEFT JOIN room r  ON r.id = cl.room_id
 WHERE cl.status = 'выдана'
 ORDER BY cl.resolved_at DESC
 LIMIT 10;

-- Q4. Соединение трёх таблиц:
-- просроченные операции обработки
SELECT p.operation, p.planned_date, f.reg_number,
       f.status AS finding_status, s.full_name AS responsible
  FROM processing p
  JOIN finding f ON f.id = p.finding_id
  LEFT JOIN staff s ON s.id = p.staff_id
 WHERE p.status = 'запланирована'
   AND p.planned_date < date('now', 'localtime')
 ORDER BY p.planned_date, f.reg_number;

-- Q5. Соединение трёх таблиц:
-- заявки в работе с гостем и номером проживания
SELECT cl.claim_number, cl.created_date, cl.status,
       g.full_name AS guest, g.phone, r.number AS room,
       cl.color, cl.size_cm, cl.delivery_method
  FROM claim cl
  JOIN guest g     ON g.id = cl.guest_id
  LEFT JOIN room r ON r.id = cl.room_id
 WHERE cl.status IN ('новая', 'на проверке')
 ORDER BY cl.created_date;

-- Q6. Агрегирование и группировка с HAVING:
-- категории с числом находок не менее 10
SELECT c.name AS category,
       COUNT(*) AS findings,
       SUM(CASE WHEN f.status = 'выдана' THEN 1 ELSE 0 END) AS issued,
       ROUND(100.0 * SUM(CASE WHEN f.status = 'выдана' THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS return_rate,
       ROUND(AVG(CASE WHEN f.status = 'выдана'
                      THEN julianday(f.updated_at) - julianday(f.found_date) END), 1)
             AS avg_days_to_return
  FROM finding f
  JOIN category c ON c.id = f.category_id
 GROUP BY c.id
HAVING COUNT(*) >= 10
 ORDER BY findings DESC;

-- Q7. Агрегирование и группировка:
-- месячная динамика находок, возвратов и утилизации
SELECT substr(found_date, 1, 7) AS month,
       COUNT(*) AS findings,
       SUM(CASE WHEN status = 'выдана' THEN 1 ELSE 0 END) AS issued,
       SUM(CASE WHEN status = 'утилизирована' THEN 1 ELSE 0 END) AS utilized
  FROM finding
 GROUP BY month
 ORDER BY month;

-- Q8. Обобщённое табличное выражение:
-- зоны хранения с загрузкой выше средней
WITH avg_load AS (
    SELECT AVG(load_percent) AS value FROM v_zone_load
)
SELECT z.zone, z.cells_total, z.cells_occupied, z.load_percent
  FROM v_zone_load z
 WHERE z.load_percent > (SELECT value FROM avg_load)
 ORDER BY z.load_percent DESC;

-- Q9. Поиск отсутствующих связей:
-- находки на хранении, по которым нет ни одной заявки
SELECT f.reg_number, f.found_date, f.stored_at,
       CAST(julianday(date('now', 'localtime')) - julianday(f.stored_at) AS INTEGER)
           AS storage_days,
       c.name AS category, f.color, f.size_cm
  FROM finding f
  JOIN category c ON c.id = f.category_id
 WHERE f.status = 'на хранении'
   AND NOT EXISTS (SELECT 1 FROM claim cl WHERE cl.finding_id = f.id)
 ORDER BY storage_days DESC;

-- Q10. Изменение данных (INSERT) с откатом:
BEGIN;
INSERT INTO finding (reg_number, found_date, found_time, location_type, room_id,
                     category_id, color, size_cm, material, pattern,
                     condition_state, has_pair, description, found_by)
VALUES ('НС-2026-9999', '2026-12-13', '09:20', 'номер', (SELECT id FROM room WHERE number = '301'),
        1, 'чёрный', 27, 'хлопок', 'однотонный', 'хороший', 0,
        'Демонстрационная вставка', 1);
SELECT last_insert_rowid() AS new_finding_id;
ROLLBACK;

-- Q11. Изменение данных (UPDATE) с откатом:
BEGIN;
UPDATE finding SET status = 'на обработке', updated_at = datetime('now', 'localtime')
 WHERE id = 119;
SELECT id, status FROM finding WHERE id = 119;
ROLLBACK;

-- Q12. Изменение данных (DELETE) с откатом:
BEGIN;
DELETE FROM finding WHERE id = 120;
SELECT changes() AS deleted_rows;
ROLLBACK;

-- Q13. Представление:
-- десять находок с наибольшим сроком хранения
SELECT reg_number, category_name, color, size_cm,
       cell_code, stored_at, storage_days, storage_until, is_expired
  FROM v_finding_summary
 WHERE status = 'на хранении'
 ORDER BY storage_days DESC
 LIMIT 10;

-- Q14. Оконная функция:
-- рейтинг категорий по числу находок и доле возврата
SELECT c.name AS category, COUNT(*) AS findings,
       ROUND(100.0 * SUM(CASE WHEN f.status = 'выдана' THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS return_rate,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS place
  FROM finding f
  JOIN category c ON c.id = f.category_id
 GROUP BY c.id
 ORDER BY place;

-- Q15. План выполнения запроса с составным индексом:
EXPLAIN QUERY PLAN
SELECT id FROM finding
 WHERE found_date BETWEEN '2026-11-01' AND '2026-12-31'
   AND status = 'на хранении'
 ORDER BY found_date;
