# -*- coding: utf-8 -*-
"""Детерминированная генерация демонстрационных данных (seed.sql)."""
from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "db" / "seed.sql"
STATS = ROOT / "db" / "seed_stats.json"

rng = random.Random(20261213)
TODAY = date(2026, 12, 13)


def d(text: str) -> date:
    return date.fromisoformat(text)


def add_days(value: date, days: int) -> date:
    return value + timedelta(days=days)


def dt(value: date, hour: int = 9, minute: int = 0) -> str:
    return f"{value.isoformat()} {hour:02d}:{minute:02d}:00"


def q(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def insert(table: str, columns: list[str], rows: list[list]) -> str:
    if not rows:
        return ""
    values = ",\n".join("    (" + ", ".join(q(v) for v in row) + ")" for row in rows)
    return f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n{values};\n"


# ---------------------------------------------------------------------
# Справочники
# ---------------------------------------------------------------------
categories = [
    (1, "К-01", "Классические", "Повседневные носки для делового стиля", 0),
    (2, "К-02", "Спортивные", "Носки для бега и активного отдыха", 0),
    (3, "К-03", "Домашние", "Мягкие носки для отдыха в номере", 0),
    (4, "К-04", "Детские", "Носки небольшого размера с ярким рисунком", 0),
    (5, "К-05", "Термоноски", "Утеплённые носки для холодной погоды", 1),
    (6, "К-06", "Для бассейна", "Носки, оставленные в раздевалке бассейна", 0),
    (7, "К-07", "Корпоративные", "Носки с логотипом компании или мероприятия", 0),
    (8, "К-08", "Праздничные", "Носки с новогодним и тематическим рисунком", 0),
    (9, "К-09", "Специализированные", "Компрессионные и медицинские носки", 0),
    (10, "К-10", "Премиальные", "Носки из тонкой шерсти и бамбука", 1),
]

room_categories = ("стандарт", "комфорт", "люкс", "семейный")
rooms = []
room_ids = []
for floor in range(1, 6):
    for idx in range(1, 7):
        number = f"{floor}{idx:02d}"
        cat = rng.choices(room_categories, weights=(50, 25, 15, 10))[0]
        status = "ремонт" if (floor == 2 and idx in (4, 5)) or (floor == 5 and idx == 6) else "активен"
        rooms.append((len(rooms) + 1, number, floor, cat, status, ""))
        room_ids.append(len(rooms))
active_rooms = [r[0] for r in rooms if r[4] == "активен"]

guests = []
first_names_m = ["Антон", "Дмитрий", "Сергей", "Алексей", "Иван", "Павел", "Максим", "Никита",
                 "Владислав", "Артём", "Егор", "Роман", "Глеб", "Матвей", "Илья"]
first_names_f = ["Анна", "Мария", "Екатерина", "Ольга", "Татьяна", "Наталья", "Ирина",
                 "Елена", "Светлана", "Юлия", "Дарья", "Полина", "Алина", "Ксения"]
last_names_m = ["Иванов", "Петров", "Сидоров", "Козлов", "Мельник", "Ковалёв", "Шевчук",
                "Борисевич", "Лукашук", "Грицук", "Мороз", "Павлюкевич", "Савчук",
                "Тарасевич", "Климович", "Жуковец", "Данилюк", "Кравченко", "Рыбак",
                "Ярошевич"]
last_names_f = ["Иванова", "Петрова", "Сидорова", "Козлова", "Мельник", "Ковалёва", "Шевчук",
                "Борисевич", "Лукашук", "Грицук", "Мороз", "Павлюкевич", "Савчук",
                "Тарасевич", "Климович", "Жуковец", "Данилюк", "Кравченко", "Рыбак",
                "Ярошевич"]
patronymics_m = ["Александрович", "Викторович", "Сергеевич", "Игоревич", "Петрович"]
patronymics_f = ["Александровна", "Викторовна", "Сергеевна", "Игоревна", "Петровна"]
for i in range(1, 41):
    if i % 2:
        surname = rng.choice(last_names_f)
        name = rng.choice(first_names_f)
        patronymic = rng.choice(patronymics_f)
    else:
        surname = rng.choice(last_names_m)
        name = rng.choice(first_names_m)
        patronymic = rng.choice(patronymics_m)
    full = f"{surname} {name} {patronymic}"
    phone = f"+375 ({rng.choice(['29', '33', '25', '44'])}) {rng.randint(100, 999):03d}-{rng.randint(10, 99):02d}-{rng.randint(10, 99):02d}"
    translit = f"guest{i:02d}@example.by"
    guests.append((i, full, phone, translit, "", dt(date(2025, 12, 1), 10, 0)))

staff = [
    (1, "С-001", "Малич Антон Васильевич", "диспетчер", "+375 (29) 111-22-33", 1),
    (2, "С-002", "Гурская Ольга Петровна", "горничная", "+375 (29) 222-33-44", 1),
    (3, "С-003", "Ковальчук Ирина Сергеевна", "горничная", "+375 (33) 333-44-55", 1),
    (4, "С-004", "Данилюк Марина Викторовна", "горничная", "+375 (25) 444-55-66", 1),
    (5, "С-005", "Шевчук Наталья Ивановна", "прачечная", "+375 (29) 555-66-77", 1),
    (6, "С-006", "Лукашук Сергей Николаевич", "прачечная", "+375 (33) 666-77-88", 1),
    (7, "С-007", "Мороз Дмитрий Александрович", "бассейн", "+375 (25) 777-88-99", 1),
    (8, "С-008", "Рыбак Павел Олегович", "спортзал", "+375 (29) 888-99-00", 1),
    (9, "С-009", "Кравченко Илья Викторович", "курьер", "+375 (33) 999-00-11", 1),
    (10, "С-010", "Ярошевич Елена Михайловна", "руководитель", "+375 (29) 101-20-30", 1),
]

# Проживания: 50 записей, по одному-двум на гостя
stays = []
stay_id = 1
for guest_id in range(1, 41):
    count = 1 if guest_id <= 30 else 2
    for _ in range(count):
        room = rng.choice(active_rooms)
        month = rng.randint(1, 11)
        day = rng.randint(1, 20)
        check_in = date(2026, month, day)
        check_out = add_days(check_in, rng.randint(2, 7))
        stays.append((stay_id, guest_id, room, check_in.isoformat(),
                      check_out.isoformat() if rng.random() < 0.95 else None))
        stay_id += 1
        if len(stays) >= 50:
            break
    if len(stays) >= 50:
        break

# Ячейки: 64, из них 5 ремонт и 3 архив
cells = []
cell_id = 1
zones = ("A", "B", "C")
zone_counter = {"A": 0, "B": 0, "C": 0}
repair = {7, 19, 33, 48, 61}
archive = {12, 29, 57}
for zone in zones:
    count = 22 if zone == "A" else 21
    for _ in range(count):
        zone_counter[zone] += 1
        status = "ремонт" if cell_id in repair else "архив" if cell_id in archive else "доступна"
        cells.append((cell_id, f"Я-{cell_id:02d}", zone, ((zone_counter[zone] - 1) % 4) + 1,
                      status, "Требуется замена крепления" if status == "ремонт" else ""))
        cell_id += 1
free_cells = [c[0] for c in cells if c[4] == "доступна"]

# ---------------------------------------------------------------------
# Находки
# ---------------------------------------------------------------------
categories_weights = (25, 20, 15, 12, 8, 6, 5, 4, 3, 2)
colors = ("чёрный", "белый", "серый", "синий", "красный", "зелёный", "бежевый", "пёстрый")
color_weights = (25, 15, 15, 12, 8, 6, 9, 10)
materials = ("хлопок", "шерсть", "синтетика", "смесовая", "бамбук")
material_weights = (50, 15, 15, 15, 5)
patterns = ("однотонный", "полосатый", "клетчатый", "рисунок", "надпись")
pattern_weights = (35, 25, 10, 22, 8)
conditions = ("новый", "хороший", "удовлетворительный", "повреждён")
condition_weights = (8, 47, 35, 10)
locations = ("номер", "прачечная", "бассейн", "спортзал", "ресепшен", "трансфер", "ресторан")
location_weights = (70, 8, 6, 5, 5, 3, 3)

findings = []
finding_meta = {}
finding_id = 1

# Распределение статусов на контрольную дату
buckets = (
    ("issued", 30, d("2026-01-05"), d("2026-10-20")),
    ("utilized", 12, d("2026-01-10"), d("2026-08-25")),
    ("stored", 45, d("2026-06-01"), d("2026-12-08")),
    ("reserved", 6, d("2026-09-01"), d("2026-12-05")),
    ("registered", 15, d("2026-12-08"), d("2026-12-12")),
    ("processing", 12, d("2026-12-05"), d("2026-12-12")),
)

plans = []
for bucket, count, start, end in buckets:
    span = (end - start).days
    for i in range(count):
        offset = round(span * (i + 0.5) / count) if count > 1 else 0
        plans.append((add_days(start, offset), bucket))
plans.sort(key=lambda x: (x[0], x[1]))

# Номера находок присваиваются в хронологическом порядке
for seq, (found_date, bucket) in enumerate(plans, start=1):
    location = rng.choices(locations, weights=location_weights)[0]
    room_id = rng.choice(active_rooms) if location == "номер" else None
    cat_idx = rng.choices(range(10), weights=categories_weights)[0]
    category_id = cat_idx + 1
    color = rng.choices(colors, weights=color_weights)[0]
    if category_id == 4:
        size = rng.randint(14, 21)
    elif category_id == 5:
        size = rng.randint(25, 33)
    else:
        size = rng.randint(22, 31)
    material = rng.choices(materials, weights=material_weights)[0]
    pattern = rng.choices(patterns, weights=pattern_weights)[0]
    condition = rng.choices(conditions, weights=condition_weights)[0]
    has_pair = 1 if rng.random() < 0.28 else 0
    if location == "номер":
        finder = rng.choice((2, 3, 4))
    elif location == "прачечная":
        finder = rng.choice((5, 6))
    elif location == "бассейн":
        finder = 7
    elif location == "спортзал":
        finder = 8
    else:
        finder = 1
    hour = rng.randint(8, 20)
    minute = rng.choice((0, 10, 15, 20, 25, 30, 35, 40, 45, 50))
    found_time = f"{hour:02d}:{minute:02d}"
    descriptions = [
        "Обнаружен под кроватью при уборке номера.",
        "Оставлен в ящике комода рядом с телевизором.",
        "Найден на полке в шкафу, аккуратно сложен.",
        "Обнаружен за батареей после выезда гостя.",
        "Найден в корзине для белья в ванной комнате.",
        "Оставлен на стуле у окна.",
        "Найден в шкафу для верхней одежды.",
        "Обнаружен в раздевалке после закрытия смены.",
        "Найден на скамейке у бассейна.",
        "Оставлен в шкафчике спортзала.",
    ]
    description = rng.choice(descriptions)
    reg_number = f"НС-2026-{seq:04d}"
    findings.append((finding_id, reg_number, found_date.isoformat(), found_time,
                     location, room_id, category_id, color, size, material, pattern,
                     condition, has_pair, description, finder,
                     dt(found_date, 8, 0), dt(found_date, 8, 0)))
    finding_meta[finding_id] = {
        "bucket": bucket,
        "found_date": found_date,
        "reg_number": reg_number,
        "category_id": category_id,
        "color": color,
        "size": size,
        "has_pair": has_pair,
        "description": description,
        "room_id": room_id,
        "location": location,
        "finder": finder,
    }
    finding_id += 1

# ---------------------------------------------------------------------
# Обработка и статусы
# ---------------------------------------------------------------------
processing_rows = []
processing_id = 1
history_updates = []
claims_source = []

cell_pool = free_cells[:]
cell_in_use = {}


def take_cell(fid: int) -> int:
    cell = cell_pool.pop(0)
    cell_in_use[fid] = cell
    return cell


def release_cell(fid: int) -> None:
    cell = cell_in_use.pop(fid, None)
    if cell is not None:
        cell_pool.append(cell)


for fid, meta in finding_meta.items():
    bucket = meta["bucket"]
    found = meta["found_date"]
    # Автоматический комплект операций
    for op, days in (("стирка", 1), ("дезинфекция", 1), ("сушка", 2), ("фотографирование", 2)):
        planned = add_days(found, days)
        if bucket == "registered":
            planned = add_days(TODAY, days)
        status = "запланирована"
        actual = None
        staff_id = None
        result = ""
        if bucket in ("на хранении", "stored", "reserved", "issued", "utilized"):
            status = "выполнена"
            actual = planned
            staff_id = rng.choice((5, 6, 2))
            result = "Выполнено по регламенту"
        elif bucket == "processing":
            if op in ("стирка", "дезинфекция"):
                status = "выполнена"
                actual = planned
                staff_id = rng.choice((5, 6, 2))
                result = "Выполнено"
        processing_rows.append((processing_id, fid, op, planned.isoformat(),
                                actual.isoformat() if actual else None, status,
                                staff_id, result))
        processing_id += 1

    if bucket == "registered":
        continue
    if bucket == "processing":
        start = add_days(found, 1)
        history_updates.append((fid, "на обработке", dt(start, 10, 0)))
        continue

    # Перевод в обработку
    start = add_days(found, 1)
    history_updates.append((fid, "на обработке", dt(start, 10, 0)))

    # Перевод на хранение
    stored = add_days(found, 2)
    cell = take_cell(fid)
    history_updates.append((fid, "на хранении", dt(stored, 12, 0), stored, cell))
    meta["stored_at"] = stored
    meta["cell_id"] = cell

    if bucket in ("stored",):
        continue

    if bucket in ("reserved", "issued"):
        reserve = add_days(stored, rng.randint(3, 30))
        if reserve > d("2026-12-10"):
            reserve = d("2026-12-10")
        history_updates.append((fid, "забронирована", dt(reserve, 15, 0)))
        meta["reserve_date"] = reserve
        if bucket == "issued":
            issue = add_days(reserve, rng.randint(1, 10))
            if issue > d("2026-12-11"):
                issue = d("2026-12-11")
            history_updates.append((fid, "выдана", dt(issue, 17, 0)))
            meta["issue_date"] = issue
            release_cell(fid)
        else:
            meta["reserve_date"] = reserve
        claims_source.append((fid, bucket, meta))

    if bucket == "utilized":
        disposal = add_days(stored, rng.randint(90, 140))
        if disposal > d("2026-12-12"):
            disposal = d("2026-12-12")
        processing_rows.append((processing_id, fid, "утилизация",
                                add_days(disposal, -1).isoformat(), disposal.isoformat(),
                                "выполнена", 1,
                                "Срок хранения истёк, вещь утилизирована"))
        processing_id += 1
        history_updates.append((fid, "утилизирована", dt(disposal, 16, 0)))
        meta["disposal_date"] = disposal
        release_cell(fid)

# ---------------------------------------------------------------------
# Заявки
# ---------------------------------------------------------------------
# Для выданных и забронированных находок создаём заявки с точными признаками
claims = []
for fid, bucket, meta in claims_source:
    if bucket == "issued":
        created = add_days(meta["reserve_date"], -rng.randint(1, 4))
        status = "выдана"
        resolved = meta["issue_date"]
    else:
        created = add_days(meta["reserve_date"], -rng.randint(1, 4))
        status = "подтверждена"
        resolved = meta["reserve_date"]
    claim_id = len(claims) + 1
    claims.append({
        "id": claim_id,
        "created": created,
        "guest_id": None,
        "room_id": meta["room_id"],
        "category_id": meta["category_id"],
        "color": meta["color"],
        "size": meta["size"],
        "wants_pair": meta["has_pair"],
        "status": status,
        "finding_id": fid,
        "resolved": resolved,
        "delivery": rng.choice(("на ресепшен", "курьер", "почта")),
        "description": meta["description"],
    })

# Остальные заявки: новые, в работе, отклонённые
extra_patterns = [
    ("на проверке", 8, d("2026-11-20"), d("2026-12-12")),
    ("новая", 5, d("2026-12-01"), d("2026-12-12")),
    ("отклонена", 11, d("2026-02-01"), d("2026-11-30")),
]
for status, count, start, end in extra_patterns:
    span = (end - start).days
    for i in range(count):
        created = add_days(start, round(span * (i + 0.5) / count))
        claim_id = len(claims) + 1
        claims.append({
            "id": claim_id,
            "created": created,
            "guest_id": None,
            "room_id": rng.choice(active_rooms),
            "category_id": rng.choice((None, 1, 2, 3, 4, 5, 8)),
            "color": rng.choice(colors),
            "size": rng.randint(15, 33),
            "wants_pair": rng.choice((None, 0, 1)),
            "status": status,
            "finding_id": None,
            "resolved": created if status == "отклонена" else None,
            "delivery": rng.choice(("на ресепшен", "курьер", "почта")),
            "description": "Гость сообщил о потере носков во время проживания.",
        })

# Привязываем заявки к проживаниям: гость и номер
stay_by_room = {}
for s in stays:
    stay_by_room.setdefault(s[2], []).append(s)
for claim in claims:
    options = [s for s in stay_by_room.get(claim["room_id"], [])
               if s[4] is not None and d(s[4]) <= claim["created"]]
    if not options:
        options = [s for s in stays if s[4] is not None and d(s[4]) <= claim["created"]]
    if options:
        stay = rng.choice(options)
        claim["guest_id"] = stay[1]
    else:
        claim["guest_id"] = rng.randint(1, 40)

# Для части активных заявок подготовим точные совпадения с находками,
# а для части — ситуации, когда подходящей находки нет.
stored_findings = [m for m in finding_meta.values() if m["bucket"] == "stored"]
active_claims = [c for c in claims if c["status"] in ("новая", "на проверке")]
rng.shuffle(active_claims)
for claim, meta in zip(active_claims[:3], rng.sample(stored_findings, 3)):
    claim["category_id"] = meta["category_id"]
    claim["color"] = meta["color"]
    claim["size"] = meta["size"]
    claim["wants_pair"] = meta["has_pair"]
    claim["description"] = "Описание совпадает с находкой " + meta["reg_number"]
for claim in active_claims[3:5]:
    for color in colors:
        for size in range(10, 41):
            if not any(m["color"] == color and m["size"] == size for m in stored_findings):
                claim["color"] = color
                claim["size"] = size
                claim["category_id"] = None
                claim["wants_pair"] = None
                break
        else:
            continue
        break

# Сортируем заявки по дате и присваиваем номера
claims.sort(key=lambda c: (c["created"], c["id"]))
for idx, claim in enumerate(claims, start=1):
    claim["number"] = f"ЗВ-2026-{idx:04d}"
    claim["id"] = idx

# ---------------------------------------------------------------------
# SQL
# ---------------------------------------------------------------------
out = []
out.append("-- Демонстрационные данные АРМ диспетчера забытых носков\n")
out.append("PRAGMA foreign_keys = ON;\nBEGIN TRANSACTION;\n")

out.append(insert("category", ["id", "code", "name", "description", "is_premium"],
                  [list(c) for c in categories]))
out.append(insert("room", ["id", "number", "floor", "category", "status", "notes"],
                  [list(r) for r in rooms]))
out.append(insert("guest", ["id", "full_name", "phone", "email", "notes", "created_at"],
                  [list(g) for g in guests]))
out.append(insert("staff", ["id", "personnel_no", "full_name", "role", "phone", "is_active"],
                  [list(s) for s in staff]))
out.append(insert("stay", ["id", "guest_id", "room_id", "check_in", "check_out"],
                  [list(s) for s in stays]))
out.append(insert("storage_cell", ["id", "code", "zone", "shelf", "status", "notes"],
                  [list(c) for c in cells]))
out.append(insert("finding",
                  ["id", "reg_number", "found_date", "found_time", "location_type", "room_id",
                   "category_id", "color", "size_cm", "material", "pattern",
                   "condition_state", "has_pair", "description", "found_by",
                   "created_at", "updated_at"],
                  [list(f) for f in findings]))

# Начальные статусы созданы. Обновления статусов и история.
for upd in history_updates:
    if len(upd) == 3:
        fid, status, moment = upd
        out.append(f"UPDATE finding SET status = {q(status)}, updated_at = {q(moment)} "
                   f"WHERE id = {fid};\n")
    else:
        fid, status, moment, stored_at, cell_id = upd
        out.append(f"UPDATE finding SET status = {q(status)}, stored_at = {q(stored_at.isoformat())}, "
                   f"storage_cell_id = {cell_id}, updated_at = {q(moment)} WHERE id = {fid};\n")

out.append(insert("processing",
                  ["id", "finding_id", "operation", "planned_date", "actual_date",
                   "status", "staff_id", "result"],
                  [list(p) for p in processing_rows]))

claim_rows = []
for c in claims:
    claim_rows.append([
        c["id"], c["number"], c["created"].isoformat(), c["guest_id"], c["room_id"],
        c["category_id"], c["color"], c["size"], c["wants_pair"], c["description"],
        c["delivery"], c["status"], c["finding_id"], 1,
        dt(c["created"], 10, 0), dt(c["resolved"] or c["created"], 12, 0),
        dt(c["resolved"], 18, 0) if c["resolved"] else None,
    ])
out.append(insert("claim",
                  ["id", "claim_number", "created_date", "guest_id", "room_id",
                   "desired_category_id", "color", "size_cm", "wants_pair", "description",
                   "delivery_method", "status", "finding_id", "processed_by",
                   "created_at", "updated_at", "resolved_at"],
                  claim_rows))
out.append("COMMIT;\n")

OUT.write_text("\n".join(out), encoding="utf-8")

stats = {
    "categories": len(categories),
    "rooms": len(rooms),
    "guests": len(guests),
    "staff": len(staff),
    "stays": len(stays),
    "cells": len(cells),
    "findings": len(findings),
    "processing": len(processing_rows),
    "claims": len(claims),
    "statuses": {s: sum(1 for m in finding_meta.values() if m["bucket"] == s)
                 for s in ("issued", "utilized", "stored", "reserved", "registered", "processing")},
}
STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
print(stats)
print(OUT)
