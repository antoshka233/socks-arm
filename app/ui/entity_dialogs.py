# -*- coding: utf-8 -*-
"""Формы справочников."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..services import SocksService
from . import theme, widgets
from .theme import COLORS


class CategoryDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict | None = None):
        super().__init__(parent, "Категория носков" if not item else "Редактирование категории",
                         "Классификатор забытых вещей", width=540, height=470)
        self.service = service
        self.item = item
        self.code_var = tk.StringVar(value=item["code"] if item else "К-11")
        self.name_var = tk.StringVar(value=item["name"] if item else "")
        self.premium_var = tk.BooleanVar(value=bool(item["is_premium"]) if item else False)
        self.add_field("Код", ttk.Entry(self.body, textvariable=self.code_var),
                       "Формат: К-01")
        self.add_field("Название", ttk.Entry(self.body, textvariable=self.name_var))
        self.add_label("Описание")
        self.description = widgets.make_text(self.body, height=4)
        self.add_widget(self.description)
        if item:
            widgets.text_set(self.description, item.get("description", ""))
        ttk.Checkbutton(self.body, text="Премиальная категория",
                        variable=self.premium_var).grid(
            row=self._row, column=0, sticky="w", pady=(6, 0))

    def on_save(self) -> None:
        data = {"code": self.code_var.get(), "name": self.name_var.get(),
                "description": widgets.text_get(self.description),
                "is_premium": self.premium_var.get()}
        self.result_id = self.service.save_category(
            data, self.item["id"] if self.item else None)


class RoomDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict | None = None):
        super().__init__(parent, "Номер гостиницы" if not item else "Редактирование номера",
                         "Номерной фонд", width=540, height=520)
        self.service = service
        self.item = item
        self.number_var = tk.StringVar(value=item["number"] if item else "101")
        self.category_var = tk.StringVar(value=item["category"] if item else "стандарт")
        self.status_var = tk.StringVar(value=item["status"] if item else "активен")
        self.add_field("Номер", ttk.Entry(self.body, textvariable=self.number_var),
                       "Три цифры, первая — этаж")
        self.add_field("Категория", ttk.Combobox(
            self.body, textvariable=self.category_var, state="readonly",
            values=("стандарт", "комфорт", "люкс", "семейный")))
        self.add_field("Статус", ttk.Combobox(
            self.body, textvariable=self.status_var, state="readonly",
            values=("активен", "ремонт", "закрыт")))
        self.add_label("Примечание")
        self.notes = widgets.make_text(self.body, height=3)
        self.add_widget(self.notes)
        if item:
            widgets.text_set(self.notes, item.get("notes", ""))

    def on_save(self) -> None:
        data = {"number": self.number_var.get(), "category": self.category_var.get(),
                "status": self.status_var.get(), "notes": widgets.text_get(self.notes)}
        self.result_id = self.service.save_room(
            data, self.item["id"] if self.item else None)


class StaffDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict | None = None):
        super().__init__(parent, "Сотрудник" if not item else "Редактирование сотрудника",
                         "Служба забытых вещей", width=560, height=600)
        self.service = service
        self.item = item
        self.no_var = tk.StringVar(value=item["personnel_no"] if item else "С-011")
        self.name_var = tk.StringVar(value=item["full_name"] if item else "")
        self.role_var = tk.StringVar(value=item["role"] if item else "горничная")
        self.phone_var = tk.StringVar(value=item["phone"] if item else "")
        self.active_var = tk.BooleanVar(value=bool(item["is_active"]) if item else True)
        self.add_field("Табельный номер", ttk.Entry(self.body, textvariable=self.no_var),
                       "Формат: С-001")
        self.add_field("ФИО", ttk.Entry(self.body, textvariable=self.name_var))
        self.add_field("Должность", ttk.Combobox(
            self.body, textvariable=self.role_var, state="readonly",
            values=("диспетчер", "горничная", "прачечная", "бассейн",
                    "спортзал", "курьер", "руководитель")))
        self.add_field("Телефон", ttk.Entry(self.body, textvariable=self.phone_var))
        ttk.Checkbutton(self.body, text="Сотрудник активен",
                        variable=self.active_var).grid(
            row=self._row, column=0, sticky="w", pady=(8, 0))

    def on_save(self) -> None:
        data = {"personnel_no": self.no_var.get(), "full_name": self.name_var.get(),
                "role": self.role_var.get(), "phone": self.phone_var.get(),
                "is_active": self.active_var.get()}
        self.result_id = self.service.save_staff(
            data, self.item["id"] if self.item else None)


class CellDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict | None = None):
        super().__init__(parent, "Ячейка хранения" if not item else "Редактирование ячейки",
                         "Склад забытых вещей", width=540, height=520)
        self.service = service
        self.item = item
        self.code_var = tk.StringVar(value=item["code"] if item else "Я-65")
        self.zone_var = tk.StringVar(value=item["zone"] if item else "A")
        self.shelf_var = tk.StringVar(value=str(item["shelf"]) if item else "1")
        self.status_var = tk.StringVar(value=item["cell_status"] if item else "доступна")
        self.add_field("Код", ttk.Entry(self.body, textvariable=self.code_var),
                       "Формат: Я-01")
        self.add_field("Зона", ttk.Combobox(
            self.body, textvariable=self.zone_var, state="readonly",
            values=("A", "B", "C")))
        self.add_field("Полка", ttk.Spinbox(
            self.body, from_=1, to=4, textvariable=self.shelf_var))
        self.add_field("Статус", ttk.Combobox(
            self.body, textvariable=self.status_var, state="readonly",
            values=("доступна", "ремонт", "архив")))
        self.add_label("Примечание")
        self.notes = widgets.make_text(self.body, height=3)
        self.add_widget(self.notes)
        if item:
            widgets.text_set(self.notes, item.get("notes", ""))

    def on_save(self) -> None:
        data = {"code": self.code_var.get(), "zone": self.zone_var.get(),
                "shelf": self.shelf_var.get(), "status": self.status_var.get(),
                "notes": widgets.text_get(self.notes)}
        self.result_id = self.service.save_cell(
            data, self.item["id"] if self.item else None)


class GuestDialog(widgets.FormDialog):
    def __init__(self, parent: tk.Misc, service: SocksService, item: dict | None = None):
        super().__init__(parent, "Гость" if not item else "Редактирование гостя",
                         "Контактные данные для возврата вещи", width=560, height=520)
        self.service = service
        self.item = item
        self.name_var = tk.StringVar(value=item["full_name"] if item else "")
        self.phone_var = tk.StringVar(value=item["phone"] if item else "+375 (29) ")
        self.email_var = tk.StringVar(value=item["email"] if item else "")
        self.add_field("ФИО", ttk.Entry(self.body, textvariable=self.name_var))
        self.add_field("Телефон", ttk.Entry(self.body, textvariable=self.phone_var),
                       "Формат: +375 (29) 123-45-67")
        self.add_field("Электронная почта", ttk.Entry(self.body, textvariable=self.email_var))
        self.add_label("Примечание")
        self.notes = widgets.make_text(self.body, height=3)
        self.add_widget(self.notes)
        if item:
            widgets.text_set(self.notes, item.get("notes", ""))

    def on_save(self) -> None:
        data = {"full_name": self.name_var.get(), "phone": self.phone_var.get(),
                "email": self.email_var.get(), "notes": widgets.text_get(self.notes)}
        self.result_id = self.service.save_guest(
            data, self.item["id"] if self.item else None)
