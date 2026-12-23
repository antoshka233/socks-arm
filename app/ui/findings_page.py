# -*- coding: utf-8 -*-
"""Страница журнала находок."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import SocksService, format_date, format_datetime, format_int
from . import finding_dialogs, theme, widgets
from .theme import COLORS


class FindingsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.rows: list[dict] = []
        self.selected_id: int | None = None
        self.sort_key = "date_desc"
        self.processing_rows: list[dict] = []
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        filter_card = theme.card(self)
        filter_card.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 10))
        filter_card.grid_columnconfigure(0, weight=1)

        def label(parent, text, col):
            tk.Label(parent, text=text, bg=COLORS["card"], fg=COLORS["muted"],
                     font=(theme.FONT_FAMILY, 8, "bold"), anchor="w").grid(
                row=0, column=col, sticky="w", padx=(0, 10), pady=(8, 3))

        for idx, text in enumerate(("ПОИСК", "СТАТУС", "КАТЕГОРИЯ", "МЕСТО", "ПЕРИОД С", "ПО")):
            label(filter_card, text, idx)

        self.search_var = tk.StringVar()
        self.search = widgets.SearchEntry(filter_card, self.search_var,
                                          "Номер, комната, описание", width=24)
        self.search.grid(row=1, column=0, sticky="ew", padx=(0, 12), pady=(0, 12))
        self.search.bind("<Return>", lambda _e: self.refresh())

        self.status_var = tk.StringVar(value="Все статусы")
        self.status_combo = ttk.Combobox(
            filter_card, textvariable=self.status_var, state="readonly", width=14,
            values=("Все статусы",) + config.FINDING_STATUSES)
        self.status_combo.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 12))
        self.status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        categories = self.service.list_categories()
        self.category_map = {"Все категории": None}
        self.category_map.update({c["name"]: c["id"] for c in categories})
        self.category_var = tk.StringVar(value="Все категории")
        category_combo = ttk.Combobox(filter_card, textvariable=self.category_var,
                                      state="readonly", width=18,
                                      values=list(self.category_map.keys()))
        category_combo.grid(row=1, column=2, sticky="w", padx=(0, 10), pady=(0, 12))
        category_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        self.location_var = tk.StringVar(value="Все места")
        location_combo = ttk.Combobox(
            filter_card, textvariable=self.location_var, state="readonly", width=13,
            values=("Все места",) + config.LOCATION_TYPES)
        location_combo.grid(row=1, column=3, sticky="w", padx=(0, 10), pady=(0, 12))
        location_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        self.date_from_var = tk.StringVar()
        self.date_to_var = tk.StringVar()
        date_from = ttk.Entry(filter_card, textvariable=self.date_from_var, width=10)
        date_from.grid(row=1, column=4, sticky="w", padx=(0, 8), pady=(0, 12))
        date_to = ttk.Entry(filter_card, textvariable=self.date_to_var, width=10)
        date_to.grid(row=1, column=5, sticky="w", padx=(0, 10), pady=(0, 12))
        for entry in (date_from, date_to):
            entry.bind("<Return>", lambda _e: self.refresh())

        buttons = tk.Frame(filter_card, bg=COLORS["card"])
        buttons.grid(row=1, column=6, sticky="e", pady=(0, 12))
        theme.make_button(buttons, "Найти", self.refresh, "primary").pack(
            side="left", padx=(0, 6))
        theme.make_button(buttons, "Сбросить", self.reset_filters, "ghost").pack(side="left")

        self.overdue_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(filter_card, text="Только с просроченными операциями",
                        variable=self.overdue_var,
                        command=self.refresh).grid(row=2, column=0, columnspan=3,
                                                   sticky="w", pady=(0, 10))

        paned = tk.PanedWindow(self, orient="horizontal", bg=COLORS["bg"],
                               sashwidth=8, sashrelief="flat", bd=0)
        paned.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        self.paned = paned
        self.after(120, lambda: paned.sash_place(0, 710, 0))

        left = tk.Frame(paned, bg=COLORS["bg"])
        paned.add(left, minsize=580, stretch="always")

        list_card = theme.card(left)
        list_card.pack(fill="both", expand=True)
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)

        list_header = tk.Frame(list_card, bg=COLORS["card"], padx=16, pady=12)
        list_header.grid(row=0, column=0, sticky="ew")
        tk.Label(list_header, text="Журнал находок", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 13, "bold")).pack(side="left")
        self.count_label = tk.Label(list_header, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"], font=(theme.FONT_FAMILY, 9))
        self.count_label.pack(side="left", padx=(10, 0))
        theme.make_button(list_header, "+ Новая находка", self.create_finding,
                          "primary").pack(side="right")

        tree_frame = tk.Frame(list_card, bg=COLORS["card"])
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        columns = [
            ("reg", "Номер", 84, "w"),
            ("date", "Дата", 72, "center"),
            ("place", "Место", 78, "w"),
            ("category", "Категория", 100, "w"),
            ("item", "Цвет / размер", 100, "w"),
            ("status", "Статус", 92, "w"),
            ("cell", "Ячейка", 56, "center"),
            ("days", "Дней", 50, "center"),
        ]
        self.tree = ttk.Treeview(tree_frame, columns=[c[0] for c in columns],
                                 show="headings", selectmode="browse")
        for key, text, width, anchor in columns:
            self.tree.heading(key, text=text, anchor=anchor,
                              command=lambda k=key: self._sort_by(k))
            self.tree.column(key, width=width, minwidth=40, anchor=anchor,
                             stretch=key in ("category", "place"))
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda _e: self.edit_finding())
        for status, bg in config.STATUS_BG.items():
            self.tree.tag_configure(f"st_{status}", background=bg,
                                    foreground=config.STATUS_COLORS[status])
        self.empty_list = widgets.EmptyState(
            tree_frame, "Находки не найдены",
            "Измените условия поиска или сбросьте фильтры.", "⌕")
        tk.Label(list_card, text="Двойной щелчок открывает карточку находки",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8), anchor="w").grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 10))

        self.detail_card = theme.card(paned)
        paned.add(self.detail_card, minsize=470, stretch="always")
        self.detail_card.grid_columnconfigure(0, weight=1)
        self.detail_card.grid_rowconfigure(3, weight=1)

        header = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18, pady=14)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        self.detail_title = tk.Label(header, text="Выберите находку", bg=COLORS["card"],
                                     fg=COLORS["text"], font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w", justify="left", wraplength=320)
        self.detail_title.grid(row=0, column=0, sticky="w")
        self.detail_sub = tk.Label(header, text="", bg=COLORS["card"], fg=COLORS["muted"],
                                   font=(theme.FONT_FAMILY, 9), anchor="w")
        self.detail_sub.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.status_pill = widgets.StatusPill(header, "")
        self.status_pill.grid(row=0, column=1, sticky="ne", padx=(8, 0))

        info = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18)
        info.grid(row=1, column=0, sticky="ew")
        self.info_labels: dict[str, tk.Label] = {}
        fields = [
            ("date", "Дата и время", 0, 0), ("place", "Место", 0, 1),
            ("category", "Категория", 1, 0), ("color", "Цвет / размер", 1, 1),
            ("material", "Материал", 2, 0), ("condition", "Состояние", 2, 1),
            ("finder", "Обнаружил", 3, 0), ("cell", "Ячейка / хранение до", 3, 1),
        ]
        for key, label, row, col in fields:
            info.grid_columnconfigure(col, weight=1)
            self.info_labels[key] = widgets.labeled_value(
                info, label, "—", row=row, column=col, wraplength=185)

        metrics = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18, pady=2)
        metrics.grid(row=2, column=0, sticky="ew")
        for i in range(4):
            metrics.grid_columnconfigure(i, weight=1)
        self.card_days = widgets.StatCard(metrics, "ДНЕЙ", "—", compact=True)
        self.card_ops = widgets.StatCard(metrics, "ОПЕРАЦИИ", "—", accent=COLORS["info"],
                                         compact=True)
        self.card_overdue = widgets.StatCard(metrics, "ПРОСРОЧ.", "—",
                                             accent=COLORS["warning"], compact=True)
        self.card_claim = widgets.StatCard(metrics, "ЗАЯВКА", "—", accent="#7A5AA6",
                                           compact=True)
        for i, card in enumerate((self.card_days, self.card_ops,
                                  self.card_overdue, self.card_claim)):
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 4, 0))

        notebook = ttk.Notebook(self.detail_card)
        notebook.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 8))

        ops_tab = tk.Frame(notebook, bg=COLORS["card"], padx=8, pady=8)
        ops_tab.grid_rowconfigure(1, weight=1)
        ops_tab.grid_columnconfigure(0, weight=1)
        notebook.add(ops_tab, text="  Обработка  ")
        ops_bar = tk.Frame(ops_tab, bg=COLORS["card"])
        ops_bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.btn_complete = theme.make_button(ops_bar, "Выполнить операцию",
                                              self.complete_operation, "secondary")
        self.btn_complete.pack(side="left")

        ops_frame = tk.Frame(ops_tab, bg=COLORS["card"])
        ops_frame.grid(row=1, column=0, sticky="nsew")
        ops_frame.grid_rowconfigure(0, weight=1)
        ops_frame.grid_columnconfigure(0, weight=1)
        ops_columns = [
            ("operation", "Операция", 90, "w"),
            ("planned", "План", 65, "center"),
            ("actual", "Факт", 65, "center"),
            ("status", "Статус", 80, "w"),
            ("staff", "Исполнитель", 130, "w"),
        ]
        self.ops_tree = ttk.Treeview(ops_frame, columns=[c[0] for c in ops_columns],
                                     show="headings", selectmode="browse", height=6)
        for key, text, width, anchor in ops_columns:
            self.ops_tree.heading(key, text=text, anchor=anchor)
            self.ops_tree.column(key, width=width, minwidth=45, anchor=anchor,
                                 stretch=key == "staff")
        ops_scroll = ttk.Scrollbar(ops_frame, orient="vertical",
                                   command=self.ops_tree.yview)
        ops_scroll.grid(row=0, column=1, sticky="ns")
        self.ops_tree.configure(yscrollcommand=ops_scroll.set)
        self.ops_tree.grid(row=0, column=0, sticky="nsew")
        self.ops_tree.bind("<Double-1>", lambda _e: self.complete_operation())
        self.ops_tree.bind("<<TreeviewSelect>>", lambda _e: self._update_complete_button())
        self.ops_tree.tag_configure("done", foreground=COLORS["success"])
        self.ops_tree.tag_configure("overdue", foreground=COLORS["danger"])

        hist_tab = tk.Frame(notebook, bg=COLORS["card"], padx=8, pady=8)
        hist_tab.grid_rowconfigure(0, weight=1)
        hist_tab.grid_columnconfigure(0, weight=1)
        notebook.add(hist_tab, text="  История  ")
        hist_frame = tk.Frame(hist_tab, bg=COLORS["card"])
        hist_frame.grid(row=0, column=0, sticky="nsew")
        hist_frame.grid_rowconfigure(0, weight=1)
        hist_frame.grid_columnconfigure(0, weight=1)
        hist_columns = [
            ("moment", "Когда", 115, "w"),
            ("old", "Было", 95, "w"),
            ("new", "Стало", 95, "w"),
            ("who", "Кто", 110, "w"),
            ("comment", "Комментарий", 150, "w"),
        ]
        self.hist_tree = ttk.Treeview(hist_frame, columns=[c[0] for c in hist_columns],
                                      show="headings", selectmode="none", height=6)
        for key, text, width, anchor in hist_columns:
            self.hist_tree.heading(key, text=text, anchor=anchor)
            self.hist_tree.column(key, width=width, minwidth=50, anchor=anchor,
                                  stretch=key == "comment")
        hist_scroll = ttk.Scrollbar(hist_frame, orient="vertical",
                                    command=self.hist_tree.yview)
        hist_scroll.grid(row=0, column=1, sticky="ns")
        self.hist_tree.configure(yscrollcommand=hist_scroll.set)
        self.hist_tree.grid(row=0, column=0, sticky="nsew")

        actions = tk.Frame(self.detail_card, bg=COLORS["card"], padx=16, pady=8)
        actions.grid(row=4, column=0, sticky="ew")
        self.action_bar = actions
        self.btn_edit = theme.make_button(actions, "Изменить", self.edit_finding, "secondary")
        self.btn_edit.pack(side="left", padx=(0, 5))
        self.btn_start = theme.make_button(actions, "В обработку", self.start_processing,
                                           "primary")
        self.btn_start.pack(side="left", padx=(0, 5))
        self.btn_storage = theme.make_button(actions, "Хранить", self.move_to_storage,
                                             "secondary")
        self.btn_storage.pack(side="left", padx=(0, 5))
        self.btn_writeoff = theme.make_button(actions, "Списать", self.write_off,
                                              "ghost")
        self.btn_writeoff.pack(side="left")
        self.btn_delete = theme.make_button(actions, "Удалить", self.delete_finding,
                                            "danger")
        self.btn_delete.pack(side="right")
        self.readonly_label = tk.Label(
            actions, text="Карточка доступна только для просмотра",
            bg=COLORS["card"], fg=COLORS["muted"], font=(theme.FONT_FAMILY, 9))
        for button in (self.btn_edit, self.btn_start, self.btn_storage,
                       self.btn_writeoff, self.btn_delete):
            button.configure(padding=(6, 4))

        self.detail_empty = widgets.EmptyState(
            self.detail_card, "Находка не выбрана",
            "Выберите запись в журнале слева, чтобы открыть карточку.", "◫")
        self.detail_empty.place(relx=0.5, rely=0.5, anchor="center")
        self._set_detail_enabled(False)

    # ------------------------------------------------------------------
    def _filters(self) -> dict:
        status = "" if self.status_var.get() == "Все статусы" else self.status_var.get()
        location = "" if self.location_var.get() == "Все места" else self.location_var.get()
        return {
            "search": self.search.value(),
            "status": status,
            "category_id": self.category_map.get(self.category_var.get()),
            "location_type": location,
            "date_from": self.date_from_var.get().strip(),
            "date_to": self.date_to_var.get().strip(),
            "sort": self.sort_key,
            "only_overdue": self.overdue_var.get(),
        }

    def refresh(self, select_id: int | None = None) -> None:
        try:
            self.rows = self.service.list_findings(**self._filters())
        except AppError as exc:
            widgets.show_error(self, "Не удалось загрузить находки", exc.message, exc.hint)
            return
        self.tree.delete(*self.tree.get_children())
        for row in self.rows:
            place = (f"№ {row['room_number']}" if row["location_type"] == "номер"
                     else row["location_type"])
            self.tree.insert(
                "", "end", iid=str(row["finding_id"]),
                values=(row["reg_number"], format_date(row["found_date"]), place,
                        row["category_name"], f"{row['color']} / {row['size_cm']}",
                        row["status"], row["cell_code"] or "—",
                        row["storage_days"] if row["storage_days"] is not None else "—"),
                tags=(f"st_{row['status']}",),
            )
        self.count_label.configure(text=f"{len(self.rows)} записей")
        if self.rows:
            self.empty_list.hide()
        else:
            self.empty_list.show()
        if select_id and self.tree.exists(str(select_id)):
            self.tree.selection_set(str(select_id))
            self.tree.focus(str(select_id))
            self._load_detail(select_id)
        elif self.rows:
            first = str(self.rows[0]["finding_id"])
            self.tree.selection_set(first)
            self.tree.focus(first)
            self._load_detail(int(first))
        else:
            self.selected_id = None
            self._show_empty_detail()

    def reset_filters(self) -> None:
        self.search_var.set("")
        self.search.clear()
        self.status_var.set("Все статусы")
        self.category_var.set("Все категории")
        self.location_var.set("Все места")
        self.date_from_var.set("")
        self.date_to_var.set("")
        self.overdue_var.set(False)
        self.refresh()

    def _sort_by(self, key: str) -> None:
        mapping = {
            "reg": "date_desc", "date": "date_asc" if self.sort_key == "date_asc" else "date_desc",
            "place": "date_desc", "category": "date_desc", "color": "date_desc",
            "size": "size_asc", "status": "status", "cell": "date_desc", "days": "days_desc",
        }
        self.sort_key = mapping.get(key, "date_desc")
        self.refresh(self.selected_id)

    # ------------------------------------------------------------------
    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if selection:
            self._load_detail(int(selection[0]))

    def _show_empty_detail(self) -> None:
        self.detail_empty.place(relx=0.5, rely=0.5, anchor="center")
        self.detail_title.configure(text="Выберите находку")
        self.detail_sub.configure(text="")
        self.status_pill.set("")
        self._set_detail_enabled(False)

    def _set_detail_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for button in (self.btn_edit, self.btn_start, self.btn_storage,
                       self.btn_writeoff, self.btn_delete, self.btn_complete):
            button.configure(state=state)

    def _load_detail(self, finding_id: int) -> None:
        try:
            finding = self.service.get_finding(finding_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось открыть находку", exc.message, exc.hint)
            self._show_empty_detail()
            return
        self.selected_id = finding_id
        self.detail_empty.place_forget()
        self.detail_title.configure(text=finding["reg_number"])
        place = (f"номер {finding['room_number']}" if finding["location_type"] == "номер"
                 else finding["location_type"])
        self.detail_sub.configure(
            text=f"{place} · {format_date(finding['found_date'])} "
                 f"{finding['found_time']} · {finding['finder_name']}")
        self.status_pill.set(finding["status"])
        self.info_labels["date"].configure(
            text=f"{format_date(finding['found_date'])} {finding['found_time']}")
        self.info_labels["place"].configure(text=place)
        self.info_labels["category"].configure(text=finding["category_name"])
        self.info_labels["color"].configure(
            text=f"{finding['color']} / {finding['size_cm']} см")
        self.info_labels["material"].configure(
            text=f"{finding['material']}, {finding['pattern']}")
        self.info_labels["condition"].configure(
            text=f"{finding['condition_state']}, "
                 f"{'пара' if finding['has_pair'] else 'без пары'}")
        self.info_labels["finder"].configure(text=finding["finder_name"])
        cell_text = finding["cell_code"] or "не назначена"
        if finding["storage_until"]:
            cell_text += f" · до {format_date(finding['storage_until'])}"
        self.info_labels["cell"].configure(text=cell_text)

        self.card_days.set(str(finding["storage_days"]) if finding["storage_days"] is not None else "—",
                           "на хранении" if finding["storage_days"] is not None else "не размещена")
        self.card_ops.set(f"{finding['operations_done'] or 0}/{finding['operations_total'] or 0}",
                          "выполнено")
        self.card_overdue.set(str(finding["operations_overdue"] or 0),
                              "операций",
                              accent=COLORS["danger"] if finding["operations_overdue"] else COLORS["muted"])
        self.card_claim.set(finding["active_claim_number"] or "нет",
                            finding["active_claim_status"] or "нет заявок",
                            accent="#7A5AA6" if finding["active_claim_number"] else COLORS["muted"])

        self._load_processing(finding_id)
        self._load_history(finding_id)
        self._update_buttons(finding)

    def _load_processing(self, finding_id: int) -> None:
        self.processing_rows = self.service.get_processing(finding_id)
        self.ops_tree.delete(*self.ops_tree.get_children())
        for idx, item in enumerate(self.processing_rows):
            tag = "done" if item["status"] == "выполнена" else (
                "overdue" if item["status"] == "запланирована"
                and item["planned_date"] < date.today().isoformat() else "")
            self.ops_tree.insert(
                "", "end", iid=str(item["id"]),
                values=(item["operation"], format_date(item["planned_date"]),
                        format_date(item["actual_date"]) if item["actual_date"] else "—",
                        item["status"], item["staff_name"] or "—"),
                tags=(tag,) if tag else ())

    def _load_history(self, finding_id: int) -> None:
        self.hist_tree.delete(*self.hist_tree.get_children())
        for item in self.service.get_history(finding_id):
            self.hist_tree.insert(
                "", "end",
                values=(format_datetime(item["changed_at"]), item["old_status"],
                        item["new_status"], item["changed_by"], item["comment"]))

    def _update_buttons(self, finding: dict) -> None:
        status = finding["status"]
        self._set_detail_enabled(True)
        all_done = (finding["operations_total"] or 0) > 0 and (
            finding["operations_done"] or 0) >= (finding["operations_total"] or 0)
        visible: list[tuple[tk.Widget, str]] = []
        if status in ("зарегистрирована", "на обработке"):
            visible.append((self.btn_edit, "normal"))
        if status == "зарегистрирована":
            visible.append((self.btn_start, "normal"))
        if status == "на обработке" and all_done:
            visible.append((self.btn_storage, "normal"))
        if status == "на хранении" and not finding["active_claim_id"]:
            visible.append((self.btn_writeoff, "normal"))
        if status == "зарегистрирована":
            visible.append((self.btn_delete, "normal"))
        for button in (self.btn_edit, self.btn_start, self.btn_storage,
                       self.btn_writeoff, self.btn_delete):
            button.pack_forget()
        self.readonly_label.pack_forget()
        for button, state in visible:
            button.configure(state=state)
            button.pack(side="left", padx=(0, 5))
        if not visible:
            self.readonly_label.pack(side="left")
        selected = self.ops_tree.selection()
        can_complete = False
        if selected and status == "на обработке":
            item_id = int(selected[0])
            item = next((p for p in self.processing_rows if p["id"] == item_id), None)
            can_complete = bool(item and item["status"] == "запланирована")
        self.btn_complete.configure(state="normal" if can_complete else "disabled")

    # ------------------------------------------------------------------
    def _update_complete_button(self) -> None:
        if not self.selected_id:
            return
        try:
            finding = self.service.get_finding(self.selected_id)
        except AppError:
            return
        self._update_buttons(finding)

    def create_finding(self) -> None:
        dialog = finding_dialogs.FindingDialog(self, self.service)
        result = dialog.show_modal()
        if result:
            self.refresh(result)
            self.app.set_status("Находка зарегистрирована")

    def edit_finding(self) -> None:
        if not self.selected_id:
            return
        finding = self.service.get_finding(self.selected_id)
        dialog = finding_dialogs.FindingDialog(self, self.service, finding)
        result = dialog.show_modal()
        if result:
            self.refresh(result)
            self.app.set_status("Данные находки обновлены")

    def start_processing(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(self, "Передать в обработку",
                                   "Находка перейдёт в статус «На обработке». "
                                   "После этого изменить её реквизиты нельзя.",
                                   "Передать"):
            return
        try:
            self.service.start_processing(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось изменить статус", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Находка передана в обработку")

    def complete_operation(self) -> None:
        selection = self.ops_tree.selection()
        if not selection or not self.selected_id:
            widgets.show_info(self, "Операция не выбрана",
                              "Выберите запланированную операцию во вкладке «Обработка».")
            return
        item_id = int(selection[0])
        item = next((p for p in self.processing_rows if p["id"] == item_id), None)
        if not item:
            return
        if item["status"] != "запланирована":
            widgets.show_info(self, "Операция уже завершена",
                              "Выберите запланированную операцию.")
            return
        finding = self.service.get_finding(self.selected_id)
        item = dict(item)
        item["reg_number"] = finding["reg_number"]
        dialog = finding_dialogs.ProcessingDialog(self, self.service, item)
        if dialog.show_modal():
            self.refresh(self.selected_id)
            self.app.set_status("Операция выполнена")

    def move_to_storage(self) -> None:
        if not self.selected_id:
            return
        finding = self.service.get_finding(self.selected_id)
        dialog = finding_dialogs.StorageDialog(self, self.service, finding)
        if dialog.show_modal():
            self.refresh(self.selected_id)
            self.app.set_status("Находка размещена на хранении")

    def write_off(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(
            self, "Утилизировать находку",
            "Находка будет переведена в статус «Утилизирована». "
            "Действие сохраняется в истории и не отменяется.",
            "Утилизировать", danger=True,
        ):
            return
        try:
            self.service.write_off(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось утилизировать находку", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Находка утилизирована")

    def delete_finding(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(
            self, "Удалить находку",
            "Удалить можно только зарегистрированную находку. "
            "Запись и назначенные операции будут удалены безвозвратно.",
            "Удалить", danger=True,
        ):
            return
        try:
            self.service.delete_finding(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось удалить находку", exc.message, exc.hint)
            return
        self.selected_id = None
        self.refresh()
        self.app.set_status("Находка удалена")
