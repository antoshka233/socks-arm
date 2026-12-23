# -*- coding: utf-8 -*-
"""Формы находки, размещения на хранение и выполнения операции."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import ttk

from ..db import AppError
from ..services import SocksService, format_date
from . import theme, widgets
from .theme import COLORS


def _combo_map(items: list[dict], label_key: str, id_key: str = "id") -> dict[str, int]:
    return {str(item[label_key]): int(item[id_key]) for item in items}


class FindingDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService,
                 finding: dict | None = None):
        title = "Редактирование находки" if finding else "Новая находка"
        subtitle = ("Исправление данных до передачи в обработку" if finding
                    else "Регистрация забытого носка в журнале")
        super().__init__(parent, title, subtitle, width=680, height=900)
        self.service = service
        self.finding = finding

        categories = service.list_categories()
        self.category_map = _combo_map(categories, "name")
        staff = service.list_staff(active_only=True)
        self.staff_map = {f"{s['full_name']} — {s['role']}": s["id"] for s in staff}
        rooms = service.list_rooms()
        self.room_map = {f"{r['number']} ({r['category']})": r["id"] for r in rooms}

        current_category = ""
        if finding:
            for label, cid in self.category_map.items():
                if cid == finding["category_id"]:
                    current_category = label
                    break
        current_staff = ""
        for label, sid in self.staff_map.items():
            if finding and sid == finding["found_by"]:
                current_staff = label
                break
        if not current_staff and self.staff_map:
            current_staff = next(iter(self.staff_map))
        current_room = ""
        for label, rid in self.room_map.items():
            if finding and finding["room_id"] and rid == finding["room_id"]:
                current_room = label
                break
        if not current_room and not finding and self.room_map:
            current_room = next(iter(self.room_map))

        self.date_var = tk.StringVar(
            value=format_date(finding["found_date"]) if finding else format_date(date.today()))
        self.time_var = tk.StringVar(value=finding["found_time"] if finding else "10:00")
        self.location_var = tk.StringVar(
            value=finding["location_type"] if finding else "номер")
        self.room_var = tk.StringVar(value=current_room)
        self.category_var = tk.StringVar(
            value=current_category or (next(iter(self.category_map), "")))
        self.color_var = tk.StringVar(value=finding["color"] if finding else "чёрный")
        self.size_var = tk.StringVar(value=str(finding["size_cm"]) if finding else "25")
        self.material_var = tk.StringVar(value=finding["material"] if finding else "хлопок")
        self.pattern_var = tk.StringVar(value=finding["pattern"] if finding else "однотонный")
        self.condition_var = tk.StringVar(
            value=finding["condition_state"] if finding else "хороший")
        self.pair_var = tk.BooleanVar(value=bool(finding["has_pair"]) if finding else False)
        self.staff_var = tk.StringVar(value=current_staff)

        row = tk.Frame(self.body, bg=COLORS["card"])
        row.grid_columnconfigure(0, weight=1)
        row.grid_columnconfigure(1, weight=1)
        for col, (label, var) in enumerate((("Дата находки", self.date_var),
                                            ("Время находки", self.time_var))):
            cell = tk.Frame(row, bg=COLORS["card"])
            cell.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0))
            tk.Label(cell, text=label, bg=COLORS["card"], fg=COLORS["text"],
                     font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
            ttk.Entry(cell, textvariable=var).pack(fill="x")
        self.add_label("Когда и во сколько обнаружена вещь",
                       "Дата в формате ДД.ММ.ГГГГ, время — ЧЧ:ММ")
        self.add_widget(row)

        location_row = tk.Frame(self.body, bg=COLORS["card"])
        location_row.grid_columnconfigure(0, weight=1)
        location_row.grid_columnconfigure(1, weight=1)
        loc_cell = tk.Frame(location_row, bg=COLORS["card"])
        loc_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(loc_cell, text="Место находки", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        self.location_combo = ttk.Combobox(loc_cell, textvariable=self.location_var,
                                           values=("номер", "прачечная", "бассейн", "спортзал",
                                                   "ресепшен", "трансфер", "ресторан"),
                                           state="readonly")
        self.location_combo.pack(fill="x")
        self.location_combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_room())
        room_cell = tk.Frame(location_row, bg=COLORS["card"])
        room_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(room_cell, text="Номер", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        self.room_combo = ttk.Combobox(room_cell, textvariable=self.room_var,
                                       values=list(self.room_map.keys()), state="readonly")
        self.room_combo.pack(fill="x")
        self.add_label("Где забыта вещь", "Для номера выберите номер из справочника")
        self.add_widget(location_row)

        cat_row = tk.Frame(self.body, bg=COLORS["card"])
        cat_row.grid_columnconfigure(0, weight=2)
        cat_row.grid_columnconfigure(1, weight=1)
        cat_cell = tk.Frame(cat_row, bg=COLORS["card"])
        cat_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(cat_cell, text="Категория", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(cat_cell, textvariable=self.category_var,
                     values=list(self.category_map.keys()), state="readonly").pack(fill="x")
        color_cell = tk.Frame(cat_row, bg=COLORS["card"])
        color_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(color_cell, text="Цвет", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(color_cell, textvariable=self.color_var,
                     values=("чёрный", "белый", "серый", "синий", "красный",
                             "зелёный", "бежевый", "пёстрый"),
                     state="readonly").pack(fill="x")
        self.add_label("Опознавательные признаки")
        self.add_widget(cat_row)

        size_row = tk.Frame(self.body, bg=COLORS["card"])
        size_row.grid_columnconfigure(0, weight=1)
        size_row.grid_columnconfigure(1, weight=2)
        size_cell = tk.Frame(size_row, bg=COLORS["card"])
        size_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(size_cell, text="Размер, см", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Spinbox(size_cell, from_=10, to=40, textvariable=self.size_var).pack(fill="x")
        mat_cell = tk.Frame(size_row, bg=COLORS["card"])
        mat_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(mat_cell, text="Материал", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(mat_cell, textvariable=self.material_var,
                     values=("хлопок", "шерсть", "синтетика", "смесовая", "бамбук"),
                     state="readonly").pack(fill="x")
        self.add_label("Размер и материал")
        self.add_widget(size_row)

        pattern_row = tk.Frame(self.body, bg=COLORS["card"])
        pattern_row.grid_columnconfigure(0, weight=1)
        pattern_row.grid_columnconfigure(1, weight=1)
        pat_cell = tk.Frame(pattern_row, bg=COLORS["card"])
        pat_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(pat_cell, text="Рисунок", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(pat_cell, textvariable=self.pattern_var,
                     values=("однотонный", "полосатый", "клетчатый", "рисунок", "надпись"),
                     state="readonly").pack(fill="x")
        cond_cell = tk.Frame(pattern_row, bg=COLORS["card"])
        cond_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(cond_cell, text="Состояние", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(cond_cell, textvariable=self.condition_var,
                     values=("новый", "хороший", "удовлетворительный", "повреждён"),
                     state="readonly").pack(fill="x")
        self.add_label("Рисунок и состояние")
        self.add_widget(pattern_row)

        pair = ttk.Checkbutton(self.body, text="У носка сохранилась пара (найдены оба)",
                               variable=self.pair_var, style="TCheckbutton")
        self.add_widget(pair, (2, 6))

        self.add_field("Кто обнаружил", ttk.Combobox(
            self.body, textvariable=self.staff_var, values=list(self.staff_map.keys()),
            state="readonly"))
        self.add_label("Описание", "Приметы, место обнаружения, особенности")
        self.description = widgets.make_text(self.body, height=4)
        self.add_widget(self.description, (0, 4))
        if finding:
            widgets.text_set(self.description, finding.get("description", ""))

        self._sync_room()
        self.after(50, lambda: self.save_button.focus_set())

    def _sync_room(self) -> None:
        if self.location_var.get() == "номер":
            self.room_combo.configure(state="readonly")
        else:
            self.room_combo.configure(state="disabled")
            self.room_var.set("")

    def on_save(self) -> None:
        category = self.category_map.get(self.category_var.get())
        staff = self.staff_map.get(self.staff_var.get())
        if not category:
            raise AppError("Не выбрана категория носка.", "Выберите категорию из списка.")
        if not staff:
            raise AppError("Не выбран сотрудник.", "Выберите сотрудника из списка.")
        room_id = None
        if self.location_var.get() == "номер":
            room_id = self.room_map.get(self.room_var.get())
            if not room_id:
                raise AppError("Не выбран номер.", "Выберите номер, где обнаружена вещь.")
        data = {
            "found_date": self.date_var.get(),
            "found_time": self.time_var.get(),
            "location_type": self.location_var.get(),
            "room_id": room_id,
            "category_id": category,
            "color": self.color_var.get(),
            "size_cm": self.size_var.get(),
            "material": self.material_var.get(),
            "pattern": self.pattern_var.get(),
            "condition_state": self.condition_var.get(),
            "has_pair": 1 if self.pair_var.get() else 0,
            "description": widgets.text_get(self.description),
            "found_by": staff,
        }
        if self.finding:
            self.service.update_finding(self.finding["finding_id"], data)
            self.result_id = self.finding["finding_id"]
        else:
            self.result_id = self.service.create_finding(data)


class StorageDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, finding: dict):
        super().__init__(parent, "Размещение на хранение",
                         f"Находка {finding['reg_number']} · {finding['category_name']} · "
                         f"{finding['color']} · {finding['size_cm']} см",
                         width=540, height=360)
        self.service = service
        self.finding = finding
        cells = service.available_cells()
        self.cell_map = {f"{c['code']} · зона {c['zone']} · полка {c['shelf']}": c["cell_id"]
                         for c in cells}
        self.cell_var = tk.StringVar(value=next(iter(self.cell_map), ""))
        self.date_var = tk.StringVar(value=format_date(date.today()))
        self.add_field("Свободная ячейка", ttk.Combobox(
            self.body, textvariable=self.cell_var, values=list(self.cell_map.keys()),
            state="readonly"), "Ячейка закрепляется за находкой до выдачи или утилизации")
        self.add_field("Дата размещения", ttk.Entry(self.body, textvariable=self.date_var),
                       "Формат: ДД.ММ.ГГГГ")
        tk.Label(self.body, text="После размещения находка получает статус «На хранении», "
                                 "а срок хранения рассчитывается как 90 дней.",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8), wraplength=460, justify="left",
                 anchor="w").grid(row=self._row, column=0, sticky="w", pady=(8, 0))

    def on_save(self) -> None:
        cell = self.cell_map.get(self.cell_var.get())
        if not cell:
            raise AppError("Свободная ячейка не выбрана.",
                           "Освободите ячейку или создайте новую в справочнике.")
        self.service.move_to_storage(self.finding["finding_id"], cell, self.date_var.get())
        self.result_id = self.finding["finding_id"]


class ProcessingDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict):
        super().__init__(parent, "Выполнение операции",
                         f"{item['operation'].capitalize()} · {item['reg_number']}",
                         width=560, height=520)
        self.service = service
        self.item = item
        staff = service.list_staff(active_only=True)
        self.staff_map = {f"{s['full_name']} — {s['role']}": s["id"] for s in staff}
        current = next(iter(self.staff_map), "")
        self.date_var = tk.StringVar(
            value=format_date(max(date.today(), date.fromisoformat(item["planned_date"]))))
        self.staff_var = tk.StringVar(value=current)
        self.add_field("Дата выполнения", ttk.Entry(self.body, textvariable=self.date_var),
                       f"Не ранее плановой даты {format_date(item['planned_date'])}")
        self.add_field("Исполнитель", ttk.Combobox(
            self.body, textvariable=self.staff_var, values=list(self.staff_map.keys()),
            state="readonly"))
        self.add_label("Результат")
        self.result = widgets.make_text(self.body, height=3)
        self.add_widget(self.result)
        if item.get("result"):
            widgets.text_set(self.result, item["result"])

    def on_save(self) -> None:
        staff = self.staff_map.get(self.staff_var.get())
        self.service.complete_operation(self.item["id"], self.date_var.get(), staff,
                                        widgets.text_get(self.result))
        self.result_id = self.item["finding_id"]
