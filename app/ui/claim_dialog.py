# -*- coding: utf-8 -*-
"""Форма заявки гостя."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..db import AppError
from ..services import SocksService
from . import theme, widgets
from .theme import COLORS


class ClaimDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService,
                 claim: dict | None = None):
        title = "Редактирование заявки" if claim else "Новая заявка"
        subtitle = ("Уточнение признаков забытой вещи" if claim
                    else "Регистрация обращения гостя о забытых носках")
        super().__init__(parent, title, subtitle, width=640, height=780)
        self.service = service
        self.claim = claim

        guests = service.list_guests()
        self.guest_map = {f"{g['full_name']} — {g['phone']}": g["id"] for g in guests}
        rooms = service.list_rooms()
        self.room_map = {"Без номера": None}
        self.room_map.update({f"{r['number']} ({r['category']})": r["id"] for r in rooms})
        categories = service.list_categories()
        self.category_map = {"Не указана": None}
        self.category_map.update({c["name"]: c["id"] for c in categories})

        current_guest = ""
        if claim:
            for label, gid in self.guest_map.items():
                if gid == claim["guest_id"]:
                    current_guest = label
                    break
        current_room = "Без номера"
        if claim and claim.get("room_id"):
            for label, rid in self.room_map.items():
                if rid == claim["room_id"]:
                    current_room = label
                    break
        current_category = "Не указана"
        if claim and claim.get("desired_category_id"):
            for label, cid in self.category_map.items():
                if cid == claim["desired_category_id"]:
                    current_category = label
                    break

        self.guest_var = tk.StringVar(value=current_guest or next(iter(self.guest_map), ""))
        self.room_var = tk.StringVar(value=current_room)
        self.category_var = tk.StringVar(value=current_category)
        self.color_var = tk.StringVar(value=claim["color"] if claim else "чёрный")
        self.size_var = tk.StringVar(value=str(claim["size_cm"]) if claim else "25")
        wants = claim.get("wants_pair") if claim else None
        self.pair_var = tk.StringVar(
            value="не важно" if wants is None else ("да" if wants else "нет"))
        self.delivery_var = tk.StringVar(
            value=claim["delivery_method"] if claim else "на ресепшен")

        self.add_field("Гость", ttk.Combobox(
            self.body, textvariable=self.guest_var, values=list(self.guest_map.keys()),
            state="readonly"), "Выберите гостя из справочника")
        self.add_field("Номер проживания", ttk.Combobox(
            self.body, textvariable=self.room_var, values=list(self.room_map.keys()),
            state="readonly"), "Помогает проверить, где могла быть оставлена вещь")

        row = tk.Frame(self.body, bg=COLORS["card"])
        row.grid_columnconfigure(0, weight=2)
        row.grid_columnconfigure(1, weight=1)
        cat_cell = tk.Frame(row, bg=COLORS["card"])
        cat_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(cat_cell, text="Предполагаемая категория", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 9, "bold"),
                 anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(cat_cell, textvariable=self.category_var,
                     values=list(self.category_map.keys()), state="readonly").pack(fill="x")
        size_cell = tk.Frame(row, bg=COLORS["card"])
        size_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(size_cell, text="Размер, см", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Spinbox(size_cell, from_=10, to=40, textvariable=self.size_var).pack(fill="x")
        self.add_label("Признаки потерянной вещи")
        self.add_widget(row)

        row2 = tk.Frame(self.body, bg=COLORS["card"])
        row2.grid_columnconfigure(0, weight=1)
        row2.grid_columnconfigure(1, weight=1)
        color_cell = tk.Frame(row2, bg=COLORS["card"])
        color_cell.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        tk.Label(color_cell, text="Цвет", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(color_cell, textvariable=self.color_var,
                     values=("чёрный", "белый", "серый", "синий", "красный",
                             "зелёный", "бежевый", "пёстрый"),
                     state="readonly").pack(fill="x")
        pair_cell = tk.Frame(row2, bg=COLORS["card"])
        pair_cell.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        tk.Label(pair_cell, text="Нужна пара", bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 3))
        ttk.Combobox(pair_cell, textvariable=self.pair_var,
                     values=("не важно", "да", "нет"), state="readonly").pack(fill="x")
        self.add_label("Цвет и парность")
        self.add_widget(row2)

        self.add_field("Способ возврата", ttk.Combobox(
            self.body, textvariable=self.delivery_var,
            values=("на ресепшен", "курьер", "почта"), state="readonly"))
        self.add_label("Комментарий", "Обстоятельства потери, особые приметы")
        self.description = widgets.make_text(self.body, height=5)
        self.add_widget(self.description)
        if claim:
            widgets.text_set(self.description, claim.get("description", ""))
        tk.Label(self.body, text="После сохранения заявка получает статус «Новая». "
                                 "Система подберёт находки по цвету, размеру, категории и парности.",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8), wraplength=560, justify="left",
                 anchor="w").grid(row=self._row, column=0, sticky="w", pady=(8, 0))

    def on_save(self) -> None:
        guest = self.guest_map.get(self.guest_var.get())
        if not guest:
            raise AppError("Не выбран гость.", "Выберите гостя из справочника.")
        pair = {"не важно": None, "да": 1, "нет": 0}[self.pair_var.get()]
        data = {
            "guest_id": guest,
            "room_id": self.room_map.get(self.room_var.get()),
            "desired_category_id": self.category_map.get(self.category_var.get()),
            "color": self.color_var.get(),
            "size_cm": self.size_var.get(),
            "wants_pair": pair,
            "delivery_method": self.delivery_var.get(),
            "description": widgets.text_get(self.description),
        }
        if self.claim:
            self.service.update_claim(self.claim["id"], data)
            self.result_id = self.claim["id"]
        else:
            self.result_id = self.service.create_claim(data)
