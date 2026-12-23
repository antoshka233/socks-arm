# -*- coding: utf-8 -*-
"""Страница справочников."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..db import AppError
from ..services import SocksService
from . import entity_dialogs, theme, widgets
from .theme import COLORS


class ReferenceTab(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService, title: str,
                 columns: list[tuple[str, str, int, str]], loader,
                 dialog_class, deleter, row_values, add_label: str):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.title = title
        self.columns = columns
        self.loader = loader
        self.dialog_class = dialog_class
        self.deleter = deleter
        self.row_values = row_values
        self.add_label = add_label
        self.rows: list[dict] = []
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        header = theme.card(self)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 10))
        inner = tk.Frame(header, bg=COLORS["card"], padx=16, pady=12)
        inner.pack(fill="x")
        tk.Label(inner, text=self.title, bg=COLORS["card"], fg=COLORS["text"],
                 font=(theme.FONT_FAMILY, 13, "bold")).pack(side="left")
        self.count = tk.Label(inner, text="", bg=COLORS["card"], fg=COLORS["muted"],
                              font=(theme.FONT_FAMILY, 9))
        self.count.pack(side="left", padx=(10, 0))
        theme.make_button(inner, self.add_label, self.add, "primary").pack(side="right")

        card = theme.card(self)
        card.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)
        frame = tk.Frame(card, bg=COLORS["card"])
        frame.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in self.columns],
                                 show="headings", selectmode="browse")
        for key, label, width, anchor in self.columns:
            self.tree.heading(key, text=label, anchor=anchor)
            self.tree.column(key, width=width, minwidth=50, anchor=anchor,
                             stretch=key in ("name", "full_name", "number", "code"))
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<Double-1>", lambda _e: self.edit())
        self.empty = widgets.EmptyState(frame, "Записей нет",
                                        "Добавьте первую запись справочника.", "○")
        actions = tk.Frame(card, bg=COLORS["card"], padx=12, pady=8)
        actions.grid(row=1, column=0, sticky="ew")
        theme.make_button(actions, "Изменить", self.edit, "secondary").pack(
            side="left", padx=(0, 5))
        theme.make_button(actions, "Удалить", self.delete, "danger").pack(side="left")

    def refresh(self) -> None:
        try:
            self.rows = self.loader()
        except AppError as exc:
            widgets.show_error(self, "Не удалось загрузить справочник", exc.message, exc.hint)
            return
        self.tree.delete(*self.tree.get_children())
        for idx, item in enumerate(self.rows):
            self.tree.insert("", "end", iid=str(idx), values=self.row_values(item),
                             tags=("odd" if idx % 2 else "even",))
        self.tree.tag_configure("odd", background=COLORS["row_alt"])
        self.tree.tag_configure("even", background=COLORS["card"])
        self.count.configure(text=f"{len(self.rows)} записей")
        if self.rows:
            self.empty.hide()
        else:
            self.empty.show()

    def _selected(self) -> dict | None:
        selection = self.tree.selection()
        if not selection:
            return None
        return self.rows[int(selection[0])]

    def add(self) -> None:
        dialog = self.dialog_class(self, self.service)
        if dialog.show_modal():
            self.refresh()
            self.app.set_status("Запись добавлена")

    def edit(self) -> None:
        item = self._selected()
        if not item:
            return
        dialog = self.dialog_class(self, self.service, item)
        if dialog.show_modal():
            self.refresh()
            self.app.set_status("Запись обновлена")

    def delete(self) -> None:
        item = self._selected()
        if not item:
            return
        if not widgets.ask_confirm(
            self, "Удалить запись",
            "Удалить можно только запись, которая не используется в журнале. "
            "Проверка связей выполняется базой данных.",
            "Удалить", danger=True,
        ):
            return
        try:
            self.deleter(item)
        except AppError as exc:
            widgets.show_error(self, "Не удалось удалить запись", exc.message, exc.hint)
            return
        self.refresh()
        self.app.set_status("Запись удалена")


class ReferencesPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky="nsew", padx=12, pady=(8, 12))
        self.tabs: list[ReferenceTab] = []

        categories = ReferenceTab(
            notebook, app, service, "Категории носков",
            [("code", "Код", 80, "center"), ("name", "Название", 230, "w"),
             ("premium", "Премиум", 80, "center"), ("usage", "Находок", 80, "center"),
             ("description", "Описание", 330, "w")],
            service.list_categories, entity_dialogs.CategoryDialog,
            lambda item: service.delete_category(item["id"]),
            lambda item: (item["code"], item["name"],
                          "Да" if item["is_premium"] else "Нет",
                          item["usage_count"], item["description"]),
            "+ Категория",
        )
        notebook.add(categories, text="  Категории  ")
        self.tabs.append(categories)

        rooms = ReferenceTab(
            notebook, app, service, "Номерной фонд",
            [("number", "Номер", 90, "center"), ("floor", "Этаж", 70, "center"),
             ("category", "Категория", 120, "w"), ("status", "Статус", 100, "w"),
             ("findings", "Находок", 80, "center"), ("notes", "Примечание", 280, "w")],
            service.list_rooms, entity_dialogs.RoomDialog,
            lambda item: service.delete_room(item["id"]),
            lambda item: (item["number"], item["floor"], item["category"],
                          item["status"], item["finding_count"], item["notes"]),
            "+ Номер",
        )
        notebook.add(rooms, text="  Номера  ")
        self.tabs.append(rooms)

        staff = ReferenceTab(
            notebook, app, service, "Сотрудники",
            [("no", "Табельный", 90, "center"), ("full_name", "ФИО", 240, "w"),
             ("role", "Должность", 120, "w"), ("phone", "Телефон", 140, "w"),
             ("active", "Активен", 80, "center")],
            service.list_staff, entity_dialogs.StaffDialog,
            lambda item: service.delete_staff(item["id"]),
            lambda item: (item["personnel_no"], item["full_name"], item["role"],
                          item["phone"], "Да" if item["is_active"] else "Нет"),
            "+ Сотрудник",
        )
        notebook.add(staff, text="  Сотрудники  ")
        self.tabs.append(staff)

        def cell_rows():
            return [dict(item, id=item["cell_id"]) for item in service.list_cells()]

        cells = ReferenceTab(
            notebook, app, service, "Ячейки хранения",
            [("code", "Код", 80, "center"), ("zone", "Зона", 60, "center"),
             ("shelf", "Полка", 60, "center"), ("status", "Состояние", 110, "w"),
             ("occupied", "Находка", 110, "w"), ("notes", "Примечание", 260, "w")],
            cell_rows, entity_dialogs.CellDialog,
            lambda item: service.delete_cell(item["id"]),
            lambda item: (item["code"], item["zone"], item["shelf"],
                          item["cell_status"], item["reg_number"] or "—", item["notes"]),
            "+ Ячейка",
        )
        notebook.add(cells, text="  Ячейки  ")
        self.tabs.append(cells)

        guests = ReferenceTab(
            notebook, app, service, "Гости",
            [("full_name", "ФИО", 240, "w"), ("phone", "Телефон", 150, "w"),
             ("email", "Почта", 180, "w"), ("claims", "Заявок", 70, "center"),
             ("notes", "Примечание", 250, "w")],
            service.list_guests, entity_dialogs.GuestDialog,
            lambda item: service.delete_guest(item["id"]),
            lambda item: (item["full_name"], item["phone"], item["email"],
                          item["claim_count"], item["notes"]),
            "+ Гость",
        )
        notebook.add(guests, text="  Гости  ")
        self.tabs.append(guests)

    def refresh(self) -> None:
        for tab in self.tabs:
            tab.refresh()
