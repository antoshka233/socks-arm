# -*- coding: utf-8 -*-
"""Сервисный слой АРМ диспетчера забытых носков."""
from __future__ import annotations

import csv
import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import config
from .db import AppError, Database

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Утилиты дат и форматирования
# ----------------------------------------------------------------------
def today() -> date:
    return date.today()


def parse_date(value: str | date | None, field_name: str = "дата") -> date:
    if isinstance(value, date):
        return value
    text = (value or "").strip()
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise AppError(f"Некорректная {field_name}: «{text}».",
                   "Введите дату в формате ДД.ММ.ГГГГ.")


def format_date(value: str | date | None) -> str:
    if not value:
        return ""
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    text = str(value)[:10]
    try:
        return datetime.strptime(text, "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return str(value)


def format_datetime(value: str | None) -> str:
    if not value:
        return ""
    text = str(value)
    try:
        moment = datetime.fromisoformat(text)
        return moment.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return format_date(text)


def format_int(value: Any) -> str:
    if value is None:
        return ""
    try:
        return f"{int(value):,}".replace(",", " ")
    except (TypeError, ValueError):
        return str(value)


def check_time(value: str, field_name: str = "время") -> str:
    text = (value or "").strip()
    if not re.fullmatch(r"[0-2][0-9]:[0-5][0-9]", text):
        raise AppError(f"Некорректное {field_name}: «{text}».",
                       "Введите время в формате ЧЧ:ММ.")
    return text


def check_date_range(date_from: str | None, date_to: str | None) -> tuple[str, str]:
    start = parse_date(date_from, "начальная дата").isoformat() if date_from else ""
    end = parse_date(date_to, "конечная дата").isoformat() if date_to else ""
    if start and end and start > end:
        raise AppError("Начальная дата больше конечной.",
                       "Измените период: начальная дата должна быть не позже конечной.")
    return start, end


# ----------------------------------------------------------------------
# Отчёты
# ----------------------------------------------------------------------
@dataclass
class ReportColumn:
    key: str
    label: str
    width: int = 110
    kind: str = "text"  # text | int | float | date | datetime | bool
    anchor: str = "w"


@dataclass
class ReportResult:
    title: str
    columns: list[ReportColumn]
    rows: list[dict]
    summary: list[tuple[str, str]] = field(default_factory=list)

    def display(self, row: dict, column: ReportColumn) -> str:
        value = row.get(column.key, "")
        if column.kind == "int":
            return format_int(value)
        if column.kind == "float":
            return "" if value is None else f"{float(value):.1f}".replace(".", ",")
        if column.kind == "date":
            return format_date(value)
        if column.kind == "datetime":
            return format_datetime(value)
        if column.kind == "bool":
            return "Да" if value else "Нет"
        return "" if value is None else str(value)

    def csv_value(self, row: dict, column: ReportColumn) -> str:
        if column.kind == "float":
            value = row.get(column.key, "")
            return "" if value is None else f"{float(value):.1f}".replace(".", ",")
        if column.kind == "date":
            return format_date(row.get(column.key))
        if column.kind == "datetime":
            return format_datetime(row.get(column.key))
        if column.kind == "bool":
            return "Да" if row.get(column.key) else "Нет"
        value = row.get(column.key, "")
        return "" if value is None else str(value)

    def export_csv(self, path: Path | str) -> None:
        path = Path(path)
        with path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh, delimiter=";", lineterminator="\r\n")
            writer.writerow([c.label for c in self.columns])
            for row in self.rows:
                writer.writerow([self.csv_value(row, c) for c in self.columns])
        log.info("Отчёт «%s» экспортирован в %s", self.title, path)


# ----------------------------------------------------------------------
# Валидация
# ----------------------------------------------------------------------
def validate_finding(data: dict) -> dict:
    cleaned = dict(data)
    found_date = parse_date(data.get("found_date"), "дата находки")
    if found_date > today():
        raise AppError("Дата находки не может быть в будущем.",
                       "Укажите фактическую дату обнаружения вещи.")
    cleaned["found_date"] = found_date.isoformat()
    cleaned["found_time"] = check_time(data.get("found_time", ""), "время находки")
    location = str(data.get("location_type", "")).strip()
    if location not in config.LOCATION_TYPES:
        raise AppError("Не выбран тип места находки.", "Выберите место из списка.")
    cleaned["location_type"] = location
    if location == "номер":
        if not data.get("room_id"):
            raise AppError("Для находки в номере укажите номер.",
                           "Выберите номер из справочника.")
        cleaned["room_id"] = int(data["room_id"])
    else:
        cleaned["room_id"] = None
    if not data.get("category_id"):
        raise AppError("Не выбрана категория носка.", "Выберите категорию из справочника.")
    cleaned["category_id"] = int(data["category_id"])
    color = str(data.get("color", "")).strip()
    if color not in config.COLORS:
        raise AppError("Некорректный цвет.", "Выберите цвет из списка.")
    cleaned["color"] = color
    try:
        size = int(data.get("size_cm", 0))
    except (TypeError, ValueError):
        size = 0
    if not 10 <= size <= 40:
        raise AppError("Размер должен быть от 10 до 40 см.",
                       "Укажите длину стопы в сантиметрах.")
    cleaned["size_cm"] = size
    for key, allowed, label in (
        ("material", config.MATERIALS, "материал"),
        ("pattern", config.PATTERNS, "рисунок"),
        ("condition_state", config.CONDITIONS, "состояние"),
    ):
        value = str(data.get(key, "")).strip()
        if value not in allowed:
            raise AppError(f"Некорректный {label}.", "Выберите значение из списка.")
        cleaned[key] = value
    cleaned["has_pair"] = 1 if str(data.get("has_pair")) in ("1", "True", "да") else 0
    cleaned["description"] = str(data.get("description", "")).strip()[:500]
    if not data.get("found_by"):
        raise AppError("Не указан сотрудник, обнаруживший вещь.",
                       "Выберите сотрудника из справочника.")
    cleaned["found_by"] = int(data["found_by"])
    return cleaned


def validate_claim(data: dict) -> dict:
    cleaned = dict(data)
    if not data.get("guest_id"):
        raise AppError("Не выбран гость.", "Выберите гостя из справочника.")
    cleaned["guest_id"] = int(data["guest_id"])
    cleaned["room_id"] = int(data["room_id"]) if data.get("room_id") else None
    cleaned["desired_category_id"] = (int(data["desired_category_id"])
                                      if data.get("desired_category_id") else None)
    color = str(data.get("color", "")).strip()
    if color not in config.COLORS:
        raise AppError("Некорректный цвет.", "Выберите цвет из списка.")
    cleaned["color"] = color
    try:
        size = int(data.get("size_cm", 0))
    except (TypeError, ValueError):
        size = 0
    if not 10 <= size <= 40:
        raise AppError("Размер должен быть от 10 до 40 см.",
                       "Укажите примерную длину стопы.")
    cleaned["size_cm"] = size
    wants = data.get("wants_pair")
    cleaned["wants_pair"] = None if wants in (None, "", "не важно") else int(bool(int(wants)))
    delivery = str(data.get("delivery_method", "")).strip()
    if delivery not in config.DELIVERY_METHODS:
        raise AppError("Не выбран способ возврата.", "Выберите способ из списка.")
    cleaned["delivery_method"] = delivery
    cleaned["description"] = str(data.get("description", "")).strip()[:500]
    return cleaned


# ----------------------------------------------------------------------
# Сервис
# ----------------------------------------------------------------------
class SocksService:
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------ Находки ------------------------------
    def list_findings(
        self,
        search: str = "",
        status: str = "",
        category_id: int | None = None,
        location_type: str = "",
        date_from: str = "",
        date_to: str = "",
        sort: str = "date_desc",
        only_overdue: bool = False,
    ) -> list[dict]:
        where = ["1 = 1"]
        params: list[Any] = []
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append(
                "(py_lower(reg_number) LIKE py_lower(?) OR py_lower(room_number) LIKE py_lower(?) "
                "OR py_lower(description) LIKE py_lower(?) OR py_lower(finder_name) LIKE py_lower(?) "
                "OR py_lower(category_name) LIKE py_lower(?))"
            )
            params += [pattern] * 5
        if status:
            where.append("status = ?")
            params.append(status)
        if category_id:
            where.append("category_id = ?")
            params.append(category_id)
        if location_type:
            where.append("location_type = ?")
            params.append(location_type)
        if date_from:
            where.append("found_date >= ?")
            params.append(parse_date(date_from, "начальная дата").isoformat())
        if date_to:
            where.append("found_date <= ?")
            params.append(parse_date(date_to, "конечная дата").isoformat())
        if only_overdue:
            where.append("operations_overdue > 0")
        order = {
            "date_desc": "found_date DESC, finding_id DESC",
            "date_asc": "found_date ASC, finding_id ASC",
            "days_desc": "storage_days DESC, found_date DESC",
            "size_asc": "size_cm ASC, found_date DESC",
            "status": "status, found_date DESC",
        }.get(sort, "found_date DESC, finding_id DESC")
        sql = f"SELECT * FROM v_finding_summary WHERE {' AND '.join(where)} ORDER BY {order}"
        return [dict(r) for r in self.db.query(sql, params)]

    def get_finding(self, finding_id: int) -> dict:
        row = self.db.query_one("SELECT * FROM v_finding_summary WHERE finding_id = ?",
                                (finding_id,))
        if not row:
            raise AppError("Находка не найдена.",
                           "Возможно, запись была удалена. Обновите список.")
        return dict(row)

    def get_processing(self, finding_id: int) -> list[dict]:
        rows = self.db.query(
            """
            SELECT p.*, s.full_name AS staff_name
              FROM processing p
              LEFT JOIN staff s ON s.id = p.staff_id
             WHERE p.finding_id = ?
             ORDER BY CASE p.status WHEN 'запланирована' THEN 0 ELSE 1 END,
                      p.planned_date, p.id
            """,
            (finding_id,),
        )
        return [dict(r) for r in rows]

    def get_history(self, finding_id: int) -> list[dict]:
        rows = self.db.query(
            "SELECT * FROM finding_history WHERE finding_id = ? ORDER BY changed_at, id",
            (finding_id,),
        )
        return [dict(r) for r in rows]

    def create_finding(self, data: dict) -> int:
        cleaned = validate_finding(data)
        with self.db.transaction() as conn:
            cur = conn.execute(
                """
                INSERT INTO finding (reg_number, found_date, found_time, location_type,
                                     room_id, category_id, color, size_cm, material,
                                     pattern, condition_state, has_pair, description,
                                     found_by, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'зарегистрирована')
                """,
                (
                    self._next_number("finding", "НС", "reg_number"),
                    cleaned["found_date"], cleaned["found_time"], cleaned["location_type"],
                    cleaned["room_id"], cleaned["category_id"], cleaned["color"],
                    cleaned["size_cm"], cleaned["material"], cleaned["pattern"],
                    cleaned["condition_state"], cleaned["has_pair"], cleaned["description"],
                    cleaned["found_by"],
                ),
            )
            finding_id = int(cur.lastrowid)
            found = parse_date(cleaned["found_date"])
            for operation, days in config.AUTO_OPERATIONS:
                conn.execute(
                    """
                    INSERT INTO processing (finding_id, operation, planned_date, status)
                    VALUES (?, ?, ?, 'запланирована')
                    """,
                    (finding_id, operation, (found + timedelta(days=days)).isoformat()),
                )
        log.info("Создана находка %s", finding_id)
        return finding_id

    def update_finding(self, finding_id: int, data: dict) -> None:
        current = self.get_finding(finding_id)
        if current["status"] not in ("зарегистрирована", "на обработке"):
            raise AppError("Редактировать можно только находку до передачи на хранение.",
                           "Находки на хранении, выданные и утилизированные не изменяются.")
        cleaned = validate_finding(data)
        with self.db.transaction() as conn:
            conn.execute(
                """
                UPDATE finding
                   SET found_date = ?, found_time = ?, location_type = ?, room_id = ?,
                       category_id = ?, color = ?, size_cm = ?, material = ?,
                       pattern = ?, condition_state = ?, has_pair = ?, description = ?,
                       found_by = ?, updated_at = datetime('now', 'localtime')
                 WHERE id = ?
                """,
                (
                    cleaned["found_date"], cleaned["found_time"], cleaned["location_type"],
                    cleaned["room_id"], cleaned["category_id"], cleaned["color"],
                    cleaned["size_cm"], cleaned["material"], cleaned["pattern"],
                    cleaned["condition_state"], cleaned["has_pair"], cleaned["description"],
                    cleaned["found_by"], finding_id,
                ),
            )

    def delete_finding(self, finding_id: int) -> None:
        current = self.get_finding(finding_id)
        if current["status"] != "зарегистрирована":
            raise AppError("Удалить можно только зарегистрированную находку.",
                           "После начала обработки запись сохраняется как история.")
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM finding WHERE id = ?", (finding_id,))

    def start_processing(self, finding_id: int) -> None:
        with self.db.transaction() as conn:
            cur = conn.execute(
                """UPDATE finding
                      SET status = 'на обработке',
                          updated_at = datetime('now', 'localtime')
                    WHERE id = ? AND status = 'зарегистрирована'""",
                (finding_id,),
            )
            if cur.rowcount == 0:
                raise AppError("Находка уже передана в обработку или её статус изменён.",
                               "Обновите карточку находки.")

    def complete_operation(self, processing_id: int, actual_date: str,
                           staff_id: int | None, result: str = "") -> None:
        item = self.db.query_one(
            """
            SELECT p.*, f.status AS finding_status
              FROM processing p JOIN finding f ON f.id = p.finding_id
             WHERE p.id = ?
            """,
            (processing_id,),
        )
        if not item:
            raise AppError("Операция не найдена.", "Обновите карточку находки.")
        if item["finding_status"] != "на обработке":
            raise AppError("Операцию можно выполнить только для находки в обработке.",
                           "Сначала переведите находку в статус «На обработке».")
        actual = parse_date(actual_date, "дата выполнения").isoformat()
        if actual < item["planned_date"]:
            raise AppError("Фактическая дата раньше плановой.",
                           "Укажите дату не ранее запланированной.")
        if actual > today().isoformat():
            raise AppError("Дата выполнения не может быть в будущем.",
                           "Укажите фактическую дату.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE processing
                      SET status = 'выполнена', actual_date = ?, staff_id = ?, result = ?
                    WHERE id = ? AND status = 'запланирована'""",
                (actual, staff_id, (result or "").strip()[:300], processing_id),
            )

    def available_cells(self) -> list[dict]:
        rows = self.db.query(
            """
            SELECT * FROM v_cell_occupancy
             WHERE cell_status = 'доступна' AND is_occupied = 0
             ORDER BY zone, shelf, code
            """
        )
        return [dict(r) for r in rows]

    def move_to_storage(self, finding_id: int, cell_id: int, stored_at: str) -> None:
        current = self.get_finding(finding_id)
        if current["status"] != "на обработке":
            raise AppError("На хранение можно передать только находку в обработке.",
                           "Проверьте текущий статус находки.")
        total = current["operations_total"] or 0
        done = current["operations_done"] or 0
        if total == 0 or done < total:
            raise AppError("Не завершены обязательные операции обработки.",
                           f"Выполнено {done} из {total}. Завершите стирку, дезинфекцию, "
                           "сушку и фотографирование.")
        cell = self.db.query_one(
            "SELECT * FROM v_cell_occupancy WHERE cell_id = ?", (cell_id,)
        )
        if not cell or cell["cell_status"] != "доступна" or cell["is_occupied"]:
            raise AppError("Выбранная ячейка недоступна.", "Выберите свободную ячейку.")
        stored = parse_date(stored_at, "дата размещения")
        if stored > today():
            raise AppError("Дата размещения не может быть в будущем.",
                           "Укажите фактическую дату.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE finding
                      SET status = 'на хранении', storage_cell_id = ?, stored_at = ?,
                          updated_at = datetime('now', 'localtime')
                    WHERE id = ?""",
                (cell_id, stored.isoformat(), finding_id),
            )

    def write_off(self, finding_id: int, reason: str = "") -> None:
        current = self.get_finding(finding_id)
        if current["status"] != "на хранении":
            raise AppError("Утилизировать можно только находку на хранении.",
                           "Проверьте статус записи.")
        if current["active_claim_id"]:
            raise AppError("По находке есть действующая заявка.",
                           "Сначала отклоните или завершите заявку.")
        with self.db.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM processing WHERE finding_id = ? AND operation = 'утилизация'",
                (finding_id,),
            ).fetchone()
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO processing (finding_id, operation, planned_date,
                                            actual_date, status, staff_id, result)
                    VALUES (?, 'утилизация', date('now', 'localtime'),
                            date('now', 'localtime'), 'выполнена', 1, ?)
                    """,
                    (finding_id, (reason or "Срок хранения истёк").strip()[:300]),
                )
            conn.execute(
                """UPDATE finding
                      SET status = 'утилизирована',
                          updated_at = datetime('now', 'localtime')
                    WHERE id = ?""",
                (finding_id,),
            )

    # ------------------------------ Заявки -------------------------------
    def list_claims(
        self,
        search: str = "",
        status: str = "",
        date_from: str = "",
        date_to: str = "",
        sort: str = "date_desc",
    ) -> list[dict]:
        where = ["1 = 1"]
        params: list[Any] = []
        if search.strip():
            pattern = f"%{search.strip()}%"
            where.append(
                "(py_lower(cl.claim_number) LIKE py_lower(?) OR py_lower(g.full_name) LIKE py_lower(?) "
                "OR py_lower(f.reg_number) LIKE py_lower(?) OR py_lower(cl.description) LIKE py_lower(?))"
            )
            params += [pattern] * 4
        if status:
            where.append("cl.status = ?")
            params.append(status)
        if date_from:
            where.append("cl.created_date >= ?")
            params.append(parse_date(date_from, "начальная дата").isoformat())
        if date_to:
            where.append("cl.created_date <= ?")
            params.append(parse_date(date_to, "конечная дата").isoformat())
        order = {
            "date_desc": "cl.created_date DESC, cl.id DESC",
            "date_asc": "cl.created_date ASC, cl.id ASC",
            "status": "cl.status, cl.created_date DESC",
            "guest": "g.full_name, cl.created_date DESC",
        }.get(sort, "cl.created_date DESC, cl.id DESC")
        sql = f"""
            SELECT cl.*, g.full_name AS guest_name, g.phone AS guest_phone,
                   r.number AS room_number, f.reg_number,
                   c.name AS category_name,
                   (SELECT MAX(v.match_percent) FROM v_claim_candidates v
                     WHERE v.claim_id = cl.id) AS best_match
              FROM claim cl
              JOIN guest g ON g.id = cl.guest_id
              LEFT JOIN room r ON r.id = cl.room_id
              LEFT JOIN finding f ON f.id = cl.finding_id
              LEFT JOIN category c ON c.id = f.category_id
             WHERE {' AND '.join(where)}
             ORDER BY {order}
        """
        return [dict(r) for r in self.db.query(sql, params)]

    def get_claim(self, claim_id: int) -> dict:
        row = self.db.query_one(
            """
            SELECT cl.*, g.full_name AS guest_name, g.phone AS guest_phone,
                   g.email AS guest_email, r.number AS room_number,
                   f.reg_number, f.status AS finding_status, f.storage_cell_id,
                   sc.code AS cell_code, c.name AS category_name,
                   (SELECT MAX(v.match_percent) FROM v_claim_candidates v
                     WHERE v.claim_id = cl.id) AS best_match
              FROM claim cl
              JOIN guest g ON g.id = cl.guest_id
              LEFT JOIN room r ON r.id = cl.room_id
              LEFT JOIN finding f ON f.id = cl.finding_id
              LEFT JOIN storage_cell sc ON sc.id = f.storage_cell_id
              LEFT JOIN category c ON c.id = f.category_id
             WHERE cl.id = ?
            """,
            (claim_id,),
        )
        if not row:
            raise AppError("Заявка не найдена.", "Возможно, запись была удалена.")
        return dict(row)

    def claim_candidates(self, claim_id: int, min_score: float = 0) -> list[dict]:
        rows = self.db.query(
            """
            SELECT * FROM v_claim_candidates
             WHERE claim_id = ? AND match_percent >= ?
             ORDER BY match_percent DESC, storage_days DESC, finding_id
             LIMIT 20
            """,
            (claim_id, min_score),
        )
        return [dict(r) for r in rows]

    def create_claim(self, data: dict) -> int:
        cleaned = validate_claim(data)
        with self.db.transaction() as conn:
            cur = conn.execute(
                """
                INSERT INTO claim (claim_number, created_date, guest_id, room_id,
                                   desired_category_id, color, size_cm, wants_pair,
                                   description, delivery_method, status, processed_by)
                VALUES (?, date('now', 'localtime'), ?, ?, ?, ?, ?, ?, ?, ?, 'новая', 1)
                """,
                (
                    self._next_number("claim", "ЗВ", "claim_number"),
                    cleaned["guest_id"], cleaned["room_id"], cleaned["desired_category_id"],
                    cleaned["color"], cleaned["size_cm"], cleaned["wants_pair"],
                    cleaned["description"], cleaned["delivery_method"],
                ),
            )
            claim_id = int(cur.lastrowid)
        log.info("Создана заявка %s", claim_id)
        return claim_id

    def update_claim(self, claim_id: int, data: dict) -> None:
        current = self.get_claim(claim_id)
        if current["status"] not in ("новая", "на проверке"):
            raise AppError("Редактировать можно только новую заявку или заявку на проверке.",
                           "Подтверждённые и закрытые заявки не изменяются.")
        cleaned = validate_claim(data)
        with self.db.transaction() as conn:
            conn.execute(
                """
                UPDATE claim
                   SET guest_id = ?, room_id = ?, desired_category_id = ?, color = ?,
                       size_cm = ?, wants_pair = ?, description = ?, delivery_method = ?,
                       processed_by = 1, updated_at = datetime('now', 'localtime')
                 WHERE id = ?
                """,
                (
                    cleaned["guest_id"], cleaned["room_id"], cleaned["desired_category_id"],
                    cleaned["color"], cleaned["size_cm"], cleaned["wants_pair"],
                    cleaned["description"], cleaned["delivery_method"], claim_id,
                ),
            )

    def delete_claim(self, claim_id: int) -> None:
        current = self.get_claim(claim_id)
        if current["status"] not in ("новая", "отклонена"):
            raise AppError("Удалить можно только новую или отклонённую заявку.",
                           "Заявки в работе и выданные сохраняются в истории.")
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM claim WHERE id = ?", (claim_id,))

    def take_claim(self, claim_id: int) -> None:
        with self.db.transaction() as conn:
            cur = conn.execute(
                """UPDATE claim
                      SET status = 'на проверке', processed_by = 1,
                          updated_at = datetime('now', 'localtime')
                    WHERE id = ? AND status = 'новая'""",
                (claim_id,),
            )
            if cur.rowcount == 0:
                raise AppError("Заявка уже взята в работу.", "Обновите список заявок.")

    def confirm_claim(self, claim_id: int, finding_id: int) -> None:
        current = self.get_claim(claim_id)
        if current["status"] not in ("новая", "на проверке"):
            raise AppError("Подтвердить можно только заявку в работе.",
                           "Проверьте статус заявки.")
        finding = self.get_finding(finding_id)
        if finding["status"] != "на хранении":
            raise AppError("Выбранная находка недоступна для подтверждения.",
                           "Подтвердить можно только находку на хранении.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE claim
                      SET status = 'подтверждена', finding_id = ?, processed_by = 1,
                          updated_at = datetime('now', 'localtime'),
                          resolved_at = datetime('now', 'localtime')
                    WHERE id = ?""",
                (finding_id, claim_id),
            )

    def reject_claim(self, claim_id: int, reason: str = "") -> None:
        current = self.get_claim(claim_id)
        if current["status"] not in ("новая", "на проверке", "подтверждена"):
            raise AppError("Эту заявку нельзя отклонить.",
                           "Проверьте статус заявки.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE claim
                      SET status = 'отклонена', processed_by = 1,
                          updated_at = datetime('now', 'localtime'),
                          resolved_at = datetime('now', 'localtime'),
                          description = CASE WHEN ? = '' THEN description
                                             ELSE description || ' | Отклонение: ' || ? END
                    WHERE id = ?""",
                ((reason or "").strip()[:200], (reason or "").strip()[:200], claim_id),
            )

    def issue_claim(self, claim_id: int) -> None:
        current = self.get_claim(claim_id)
        if current["status"] != "подтверждена":
            raise AppError("Выдать можно только подтверждённую заявку.",
                           "Сначала подтвердите совпадение с находкой.")
        with self.db.transaction() as conn:
            conn.execute(
                """UPDATE claim
                      SET status = 'выдана', processed_by = 1,
                          updated_at = datetime('now', 'localtime'),
                          resolved_at = datetime('now', 'localtime')
                    WHERE id = ?""",
                (claim_id,),
            )

    # ------------------------------ Ячейки -------------------------------
    def list_cells(self) -> list[dict]:
        rows = self.db.query("SELECT * FROM v_cell_occupancy ORDER BY code")
        return [dict(r) for r in rows]

    def zone_load(self) -> list[dict]:
        return [dict(r) for r in self.db.query("SELECT * FROM v_zone_load ORDER BY zone")]

    # --------------------------- Справочники -----------------------------
    def list_categories(self) -> list[dict]:
        rows = self.db.query(
            """SELECT c.*, (SELECT COUNT(*) FROM finding f WHERE f.category_id = c.id) AS usage_count
                 FROM category c ORDER BY c.code"""
        )
        return [dict(r) for r in rows]

    def list_rooms(self) -> list[dict]:
        rows = self.db.query(
            """SELECT r.*, (SELECT COUNT(*) FROM finding f WHERE f.room_id = r.id) AS finding_count
                 FROM room r ORDER BY r.number"""
        )
        return [dict(r) for r in rows]

    def list_staff(self, active_only: bool = False) -> list[dict]:
        sql = "SELECT * FROM staff"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY role, full_name"
        return [dict(r) for r in self.db.query(sql)]

    def list_guests(self) -> list[dict]:
        rows = self.db.query(
            """SELECT g.*, (SELECT COUNT(*) FROM claim c WHERE c.guest_id = g.id) AS claim_count
                 FROM guest g ORDER BY g.full_name"""
        )
        return [dict(r) for r in rows]

    def save_category(self, data: dict, category_id: int | None = None) -> int:
        code = str(data.get("code", "")).strip()
        name = str(data.get("name", "")).strip()
        if not re.fullmatch(r"К-\d{2}", code):
            raise AppError("Код категории должен иметь вид К-01.",
                           "Используйте две цифры после дефиса.")
        if len(name) < 3:
            raise AppError("Название категории слишком короткое.",
                           "Введите не менее трёх символов.")
        premium = 1 if data.get("is_premium") else 0
        with self.db.transaction() as conn:
            if category_id:
                conn.execute(
                    """UPDATE category SET code = ?, name = ?, description = ?, is_premium = ?
                        WHERE id = ?""",
                    (code, name, str(data.get("description", "")).strip(), premium, category_id),
                )
                return category_id
            cur = conn.execute(
                """INSERT INTO category (code, name, description, is_premium)
                   VALUES (?, ?, ?, ?)""",
                (code, name, str(data.get("description", "")).strip(), premium),
            )
            return int(cur.lastrowid)

    def delete_category(self, category_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM category WHERE id = ?", (category_id,))

    def save_room(self, data: dict, room_id: int | None = None) -> int:
        number = str(data.get("number", "")).strip()
        if not re.fullmatch(r"[1-5]\d{2}", number):
            raise AppError("Номер должен состоять из трёх цифр: 101…506.",
                           "Первая цифра — этаж.")
        floor = int(number[0])
        category = str(data.get("category", "стандарт"))
        if category not in ("стандарт", "комфорт", "люкс", "семейный"):
            raise AppError("Некорректная категория номера.", "Выберите категорию из списка.")
        status = str(data.get("status", "активен"))
        if status not in ("активен", "ремонт", "закрыт"):
            raise AppError("Некорректный статус номера.", "Выберите статус из списка.")
        with self.db.transaction() as conn:
            if room_id:
                conn.execute(
                    """UPDATE room SET number = ?, floor = ?, category = ?, status = ?, notes = ?
                        WHERE id = ?""",
                    (number, floor, category, status, str(data.get("notes", "")).strip(), room_id),
                )
                return room_id
            cur = conn.execute(
                """INSERT INTO room (number, floor, category, status, notes)
                   VALUES (?, ?, ?, ?, ?)""",
                (number, floor, category, status, str(data.get("notes", "")).strip()),
            )
            return int(cur.lastrowid)

    def delete_room(self, room_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM room WHERE id = ?", (room_id,))

    def save_staff(self, data: dict, staff_id: int | None = None) -> int:
        personnel_no = str(data.get("personnel_no", "")).strip()
        if not re.fullmatch(r"С-\d{3}", personnel_no):
            raise AppError("Табельный номер должен иметь вид С-001.",
                           "Используйте три цифры после дефиса.")
        full_name = str(data.get("full_name", "")).strip()
        if len(full_name) < 5:
            raise AppError("ФИО сотрудника слишком короткое.", "Введите полное имя.")
        role = str(data.get("role", ""))
        if role not in ("диспетчер", "горничная", "прачечная", "бассейн",
                        "спортзал", "курьер", "руководитель"):
            raise AppError("Некорректная должность.", "Выберите должность из списка.")
        active = 1 if data.get("is_active", True) else 0
        with self.db.transaction() as conn:
            if staff_id:
                conn.execute(
                    """UPDATE staff SET personnel_no = ?, full_name = ?, role = ?, phone = ?,
                                        is_active = ? WHERE id = ?""",
                    (personnel_no, full_name, role, str(data.get("phone", "")).strip(),
                     active, staff_id),
                )
                return staff_id
            cur = conn.execute(
                """INSERT INTO staff (personnel_no, full_name, role, phone, is_active)
                   VALUES (?, ?, ?, ?, ?)""",
                (personnel_no, full_name, role, str(data.get("phone", "")).strip(), active),
            )
            return int(cur.lastrowid)

    def delete_staff(self, staff_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM staff WHERE id = ?", (staff_id,))

    def save_guest(self, data: dict, guest_id: int | None = None) -> int:
        full_name = str(data.get("full_name", "")).strip()
        if len(full_name) < 5:
            raise AppError("ФИО гостя слишком короткое.", "Введите имя полностью.")
        phone = str(data.get("phone", "")).strip()
        if not re.fullmatch(r"\+375 \(\d{2}\) \d{3}-\d{2}-\d{2}", phone):
            raise AppError("Телефон должен иметь вид +375 (29) 123-45-67.",
                           "Проверьте формат номера.")
        email = str(data.get("email", "")).strip()
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise AppError("Некорректный адрес электронной почты.", "Проверьте адрес.")
        with self.db.transaction() as conn:
            if guest_id:
                conn.execute(
                    """UPDATE guest SET full_name = ?, phone = ?, email = ?, notes = ?
                        WHERE id = ?""",
                    (full_name, phone, email, str(data.get("notes", "")).strip(), guest_id),
                )
                return guest_id
            cur = conn.execute(
                """INSERT INTO guest (full_name, phone, email, notes)
                   VALUES (?, ?, ?, ?)""",
                (full_name, phone, email, str(data.get("notes", "")).strip()),
            )
            return int(cur.lastrowid)

    def delete_guest(self, guest_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM guest WHERE id = ?", (guest_id,))

    def save_cell(self, data: dict, cell_id: int | None = None) -> int:
        code = str(data.get("code", "")).strip()
        if not re.fullmatch(r"Я-\d{2}", code):
            raise AppError("Код ячейки должен иметь вид Я-01.", "Используйте две цифры.")
        zone = str(data.get("zone", "A"))
        if zone not in ("A", "B", "C"):
            raise AppError("Некорректная зона хранения.", "Выберите зону A, B или C.")
        try:
            shelf = int(data.get("shelf", 1))
        except (TypeError, ValueError):
            shelf = 0
        if not 1 <= shelf <= 4:
            raise AppError("Полка должна быть от 1 до 4.", "Выберите полку.")
        status = str(data.get("status", "доступна"))
        if status not in ("доступна", "ремонт", "архив"):
            raise AppError("Некорректный статус ячейки.", "Выберите статус из списка.")
        with self.db.transaction() as conn:
            if cell_id:
                conn.execute(
                    """UPDATE storage_cell SET code = ?, zone = ?, shelf = ?, status = ?, notes = ?
                        WHERE id = ?""",
                    (code, zone, shelf, status, str(data.get("notes", "")).strip(), cell_id),
                )
                return cell_id
            cur = conn.execute(
                """INSERT INTO storage_cell (code, zone, shelf, status, notes)
                   VALUES (?, ?, ?, ?, ?)""",
                (code, zone, shelf, status, str(data.get("notes", "")).strip()),
            )
            return int(cur.lastrowid)

    def delete_cell(self, cell_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM storage_cell WHERE id = ?", (cell_id,))

    # --------------------------- Вспомогательные --------------------------
    def _next_number(self, table: str, prefix: str, column: str) -> str:
        year = today().year
        row = self.db.query_one(
            f"SELECT MAX(CAST(substr({column}, 9, 4) AS INTEGER)) AS max_no "
            f"FROM {table} WHERE {column} LIKE ?",
            (f"{prefix}-{year}-%",),
        )
        number = int(row["max_no"] or 0) + 1 if row else 1
        return f"{prefix}-{year}-{number:04d}"

    def dashboard(self) -> dict:
        return {
            "findings": self.db.scalar("SELECT COUNT(*) FROM finding", default=0),
            "stored": self.db.scalar(
                "SELECT COUNT(*) FROM finding WHERE status IN ('на хранении','забронирована')",
                default=0),
            "claims": self.db.scalar(
                "SELECT COUNT(*) FROM claim WHERE status IN ('новая','на проверке')",
                default=0),
            "cells": self.db.scalar(
                "SELECT COUNT(*) FROM v_cell_occupancy WHERE cell_status='доступна' AND is_occupied=1",
                default=0),
            "free_cells": self.db.scalar(
                "SELECT COUNT(*) FROM v_cell_occupancy WHERE cell_status='доступна' AND is_occupied=0",
                default=0),
            "overdue": self.db.scalar(
                "SELECT COUNT(*) FROM processing WHERE status='запланирована' "
                "AND planned_date < date('now','localtime')", default=0),
            "issued": self.db.scalar(
                "SELECT COUNT(*) FROM finding WHERE status='выдана'", default=0),
        }

    # ------------------------------ Отчёты -------------------------------
    def operational_report(
        self,
        status: str = "",
        location_type: str = "",
        date_from: str = "",
        date_to: str = "",
    ) -> ReportResult:
        start, end = check_date_range(date_from, date_to)
        where = ["status IN ('зарегистрирована', 'на обработке', 'на хранении', 'забронирована')"]
        params: list[Any] = []
        if status:
            where = ["status = ?"]
            params.append(status)
        if location_type:
            where.append("location_type = ?")
            params.append(location_type)
        if start:
            where.append("found_date >= ?")
            params.append(start)
        if end:
            where.append("found_date <= ?")
            params.append(end)
        rows = [dict(r) for r in self.db.query(
            f"""SELECT * FROM v_finding_summary
                 WHERE {' AND '.join(where)}
                 ORDER BY CASE status
                            WHEN 'зарегистрирована' THEN 0
                            WHEN 'на обработке' THEN 1
                            WHEN 'забронирована' THEN 2
                            ELSE 3 END,
                          found_date, reg_number""",
            params,
        )]
        for row in rows:
            row["place"] = (f"номер {row['room_number']}" if row["location_type"] == "номер"
                            else row["location_type"])
            row["progress"] = f"{row['operations_done'] or 0}/{row['operations_total'] or 0}"
            row["item"] = f"{row['color']} / {row['size_cm']} см"
        columns = [
            ReportColumn("reg_number", "Номер", 90),
            ReportColumn("found_date", "Дата", 74, "date"),
            ReportColumn("place", "Место", 95),
            ReportColumn("category_name", "Категория", 115),
            ReportColumn("item", "Цвет / размер", 95),
            ReportColumn("status", "Статус", 105),
            ReportColumn("cell_code", "Ячейка", 55),
            ReportColumn("storage_days", "Дней", 48, "int"),
            ReportColumn("progress", "Обработка", 72),
            ReportColumn("operations_overdue", "Просроч.", 65, "int"),
        ]
        summary = [
            ("Находок", format_int(len(rows))),
            ("На хранении", format_int(sum(1 for r in rows if r["status"] == "на хранении"))),
            ("Просроченных операций", format_int(sum(int(r["operations_overdue"] or 0) for r in rows))),
            ("Действующих заявок", format_int(self.db.scalar(
                "SELECT COUNT(*) FROM claim WHERE status IN ('новая','на проверке')", default=0))),
        ]
        return ReportResult("Оперативный отчёт", columns, rows, summary)

    def summary_report(self, date_from: str, date_to: str,
                       group_by: str = "category") -> ReportResult:
        start, end = check_date_range(date_from, date_to)
        if not start:
            start = "2026-01-01"
        if not end:
            end = today().isoformat()
        if group_by == "location":
            group_expr = "f.location_type"
            group_label = "Место находки"
        else:
            group_expr = "c.name"
            group_label = "Категория"
        rows = [dict(r) for r in self.db.query(
            f"""
            SELECT {group_expr} AS grp,
                   COUNT(*) AS findings,
                   SUM(CASE WHEN f.status = 'выдана' THEN 1 ELSE 0 END) AS issued,
                   SUM(CASE WHEN f.status = 'утилизирована' THEN 1 ELSE 0 END) AS utilized,
                   SUM(CASE WHEN f.status IN ('на хранении','забронирована')
                            THEN 1 ELSE 0 END) AS in_storage,
                   ROUND(100.0 * SUM(CASE WHEN f.status = 'выдана' THEN 1 ELSE 0 END)
                         / COUNT(*), 1) AS return_rate,
                   ROUND(AVG(CASE WHEN f.status = 'выдана'
                                  THEN julianday(f.updated_at) - julianday(f.found_date) END), 1)
                         AS avg_days
              FROM finding f
              JOIN category c ON c.id = f.category_id
             WHERE f.found_date BETWEEN ? AND ?
             GROUP BY {group_expr}
             ORDER BY findings DESC, grp
            """,
            (start, end),
        )]
        columns = [
            ReportColumn("grp", group_label, 180),
            ReportColumn("findings", "Находок", 80, "int"),
            ReportColumn("issued", "Выдано", 76, "int"),
            ReportColumn("utilized", "Утилиз.", 76, "int"),
            ReportColumn("in_storage", "Хранится", 80, "int"),
            ReportColumn("return_rate", "Возврат, %", 90, "float"),
            ReportColumn("avg_days", "Срок, дней", 90, "float"),
        ]
        total = sum(r["findings"] for r in rows)
        issued = sum(r["issued"] for r in rows)
        summary = [
            ("Групп", format_int(len(rows))),
            ("Находок", format_int(total)),
            ("Выдано", format_int(issued)),
            ("Доля возврата", f"{issued * 100 / total:.1f} %".replace(".", ",") if total else "0 %"),
        ]
        return ReportResult("Сводный отчёт", columns, rows, summary)

    def problem_report(self, control_date: str, days_threshold: str = "60",
                       zone: str = "Все зоны", match_threshold: str = "70") -> ReportResult:
        control = parse_date(control_date, "контрольная дата")
        try:
            days_limit = int(days_threshold)
            min_match = float(match_threshold.replace(",", "."))
        except (TypeError, ValueError):
            raise AppError("Некорректный порог отчёта.", "Проверьте числовые параметры.")
        if days_limit < 1 or days_limit > 365:
            raise AppError("Порог хранения должен быть от 1 до 365 дней.",
                           "Измените значение порога.")
        zone_filter = "" if zone == "Все зоны" else " AND sc.zone = ?"
        params1: list[Any] = [control.isoformat(), control.isoformat(), days_limit,
                              control.isoformat(), days_limit]
        if zone_filter:
            params1.append(zone)
        findings = [dict(r) for r in self.db.query(
            f"""
            SELECT 'Находка' AS kind, f.reg_number AS object,
                   COALESCE('номер ' || r.number, f.location_type) || ' · ' ||
                   c.name || ' · ' || f.color || ' · ' || f.size_cm || ' см' AS description,
                   CAST(julianday(?) - julianday(f.stored_at) AS INTEGER) AS days,
                   CASE WHEN date(f.stored_at, '+90 day') < ?
                        THEN 'Истёк срок хранения'
                        ELSE 'Нет заявки более ' || ? || ' дней' END AS reason,
                   'Проверить и утилизировать' AS action
              FROM finding f
              JOIN category c ON c.id = f.category_id
              LEFT JOIN room r ON r.id = f.room_id
              LEFT JOIN storage_cell sc ON sc.id = f.storage_cell_id
             WHERE f.status = 'на хранении'
               AND f.stored_at IS NOT NULL
               AND CAST(julianday(?) - julianday(f.stored_at) AS INTEGER) >= ?
               AND NOT EXISTS (SELECT 1 FROM claim cl
                                WHERE cl.finding_id = f.id
                                  AND cl.status IN ('подтверждена','выдана'))
               {zone_filter}
            """,
            params1,
        )]
        claims = [dict(r) for r in self.db.query(
            """
            SELECT 'Заявка' AS kind, cl.claim_number AS object,
                   g.full_name || ' · ' || cl.color || ' · ' || cl.size_cm || ' см' AS description,
                   CAST(julianday(?) - julianday(cl.created_date) AS INTEGER) AS days,
                   'Нет подходящей находки' AS reason,
                   'Связаться с гостем' AS action
              FROM claim cl
              JOIN guest g ON g.id = cl.guest_id
             WHERE cl.status IN ('новая', 'на проверке')
               AND COALESCE((SELECT MAX(v.match_percent) FROM v_claim_candidates v
                              WHERE v.claim_id = cl.id), 0) < ?
            """,
            (control.isoformat(), min_match),
        )]
        zones = []
        if zone == "Все зоны":
            zones = [dict(r) for r in self.db.query(
                """SELECT 'Зона' AS kind, 'Зона ' || zone AS object,
                          cells_occupied || ' из ' || cells_available || ' ячеек занято' AS description,
                          NULL AS days,
                          'Высокая загрузка зоны' AS reason,
                          'Перераспределить хранение' AS action
                     FROM v_zone_load WHERE load_percent >= 90"""
            )]
        rows = findings + claims + zones
        rows.sort(key=lambda r: (-(r["days"] or 0), r["kind"], r["object"]))
        columns = [
            ReportColumn("kind", "Объект", 80),
            ReportColumn("object", "Идентификатор", 120),
            ReportColumn("description", "Описание", 380),
            ReportColumn("days", "Дней", 55, "int"),
            ReportColumn("reason", "Причина", 170),
            ReportColumn("action", "Действие", 170),
        ]
        summary = [
            ("Записей", format_int(len(rows))),
            ("Находки", format_int(len(findings))),
            ("Заявки", format_int(len(claims))),
            ("Зоны", format_int(len(zones))),
        ]
        return ReportResult("Проблемный отчёт", columns, rows, summary)
