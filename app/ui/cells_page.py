# -*- coding: utf-8 -*-
"""Страница хранилища: ячейки и загрузка зон."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import SocksService, format_date
from . import theme, widgets
from .theme import COLORS

CELL_BG = {
    "free": "#EAF3EC",
    "occupied": "#FBF1DC",
    "reserved": "#EFE8F7",
    "repair": "#F3E8E2",
    "archive": "#EEF0F2",
}
CELL_FG = {
    "free": "#2E7D5B",
    "occupied": "#9A6A14",
    "reserved": "#6B4E93",
    "repair": "#8A5A44",
    "archive": "#6B7280",
}


class CellsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.cells: list[dict] = []
        self.selected_cell: dict | None = None
        self.zone_var = tk.StringVar(value="Все зоны")
        self.status_var = tk.StringVar(value="Все ячейки")
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        cards = tk.Frame(self, bg=COLORS["bg"])
        cards.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 8))
        for i in range(4):
            cards.grid_columnconfigure(i, weight=1)
        self.zone_cards = {}
        for i, zone in enumerate(("A", "B", "C")):
            card = widgets.StatCard(cards, f"ЗОНА {zone}", "—")
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            self.zone_cards[zone] = card
        self.card_free = widgets.StatCard(cards, "СВОБОДНО", "—", accent=COLORS["info"])
        self.card_free.grid(row=0, column=3, sticky="ew", padx=(6, 0))

        filter_card = theme.card(self)
        filter_card.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
        left = tk.Frame(filter_card, bg=COLORS["card"], padx=14, pady=10)
        left.pack(fill="x")
        tk.Label(left, text="ЗОНА", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(side="left", padx=(0, 6))
        zone_combo = ttk.Combobox(left, textvariable=self.zone_var, state="readonly",
                                  width=12, values=("Все зоны", "A", "B", "C"))
        zone_combo.pack(side="left", padx=(0, 18))
        zone_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        tk.Label(left, text="СОСТОЯНИЕ", bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold")).pack(side="left", padx=(0, 6))
        status_combo = ttk.Combobox(
            left, textvariable=self.status_var, state="readonly", width=18,
            values=("Все ячейки", "Свободные", "Занятые", "Ремонт", "Архив"))
        status_combo.pack(side="left")
        status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        tk.Label(left, text="Нажмите на ячейку, чтобы увидеть находку",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8)).pack(side="right")

        body = tk.Frame(self, bg=COLORS["bg"])
        body.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 14))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)

        grid_card = theme.card(body)
        grid_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        grid_card.grid_rowconfigure(1, weight=1)
        grid_card.grid_columnconfigure(0, weight=1)
        grid_header = tk.Frame(grid_card, bg=COLORS["card"], padx=16, pady=12)
        grid_header.grid(row=0, column=0, sticky="ew")
        tk.Label(grid_header, text="Схема хранения", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 13, "bold")).pack(side="left")
        self.grid_hint = tk.Label(grid_header, text="", bg=COLORS["card"],
                                  fg=COLORS["muted"], font=(theme.FONT_FAMILY, 9))
        self.grid_hint.pack(side="left", padx=(10, 0))

        self.canvas = tk.Canvas(grid_card, bg=COLORS["card"], highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.cells_frame = tk.Frame(self.canvas, bg=COLORS["card"])
        self.canvas.create_window((0, 0), window=self.cells_frame, anchor="nw")
        self.cells_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.canvas.find_all()[0], width=e.width))

        side = theme.card(body)
        side.grid(row=0, column=1, sticky="nsew")
        side.configure(width=300)
        side.grid_propagate(False)
        self.side_title = tk.Label(side, text="Ячейка не выбрана", bg=COLORS["card"],
                                   fg=COLORS["text"], font=(theme.FONT_FAMILY, 14, "bold"),
                                   anchor="w", justify="left", wraplength=250)
        self.side_title.pack(fill="x", padx=18, pady=(16, 2))
        self.side_sub = tk.Label(side, text="Выберите ячейку на схеме", bg=COLORS["card"],
                                 fg=COLORS["muted"], font=(theme.FONT_FAMILY, 9),
                                 anchor="w", justify="left", wraplength=250)
        self.side_sub.pack(fill="x", padx=18, pady=(0, 10))
        self.side_info = tk.Frame(side, bg=COLORS["card"], padx=18)
        self.side_info.pack(fill="both", expand=True)
        self.side_labels: dict[str, tk.Label] = {}
        for idx, (key, label) in enumerate((("status", "Состояние"), ("finding", "Находка"),
                                            ("category", "Категория"), ("stored", "Размещена"),
                                            ("days", "Дней на хранении"))):
            self.side_labels[key] = widgets.labeled_value(
                self.side_info, label, "—", row=idx, column=0, wraplength=250)
        self.btn_open = theme.make_button(side, "Открыть находку", self.open_finding,
                                          "secondary")
        self.btn_open.pack(fill="x", padx=18, pady=(0, 8))
        self.btn_open.configure(state="disabled")
        theme.make_button(side, "Обновить схему", self.refresh, "ghost").pack(
            fill="x", padx=18, pady=(0, 16))

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        try:
            self.cells = self.service.list_cells()
            zones = self.service.zone_load()
        except AppError as exc:
            widgets.show_error(self, "Не удалось загрузить хранилище", exc.message, exc.hint)
            return
        for z in zones:
            self.zone_cards[z["zone"]].set(
                f"{z['load_percent']:.0f} %",
                f"{z['cells_occupied']} из {z['cells_available']} занято",
                accent=COLORS["danger"] if (z["load_percent"] or 0) >= 90 else COLORS["accent"])
        free = sum(1 for c in self.cells if c["cell_status"] == "доступна"
                   and not c["is_occupied"])
        self.card_free.set(str(free), "ячеек готовы к размещению")
        self._build_grid()

    def _build_grid(self) -> None:
        for child in self.cells_frame.winfo_children():
            child.destroy()
        zone = self.zone_var.get()
        status_filter = self.status_var.get()
        rows = [c for c in self.cells if zone == "Все зоны" or c["zone"] == zone]
        if status_filter == "Свободные":
            rows = [c for c in rows if c["cell_status"] == "доступна" and not c["is_occupied"]]
        elif status_filter == "Занятые":
            rows = [c for c in rows if c["is_occupied"]]
        elif status_filter == "Ремонт":
            rows = [c for c in rows if c["cell_status"] == "ремонт"]
        elif status_filter == "Архив":
            rows = [c for c in rows if c["cell_status"] == "архив"]
        columns = 8
        for idx, cell in enumerate(rows):
            frame = tk.Frame(self.cells_frame, bg=CELL_BG.get("free"),
                             highlightbackground=COLORS["border"], highlightthickness=1,
                             cursor="hand2")
            frame.grid(row=idx // columns, column=idx % columns, padx=3, pady=2,
                       sticky="nsew")
            key = self._cell_kind(cell)
            frame.configure(bg=CELL_BG[key])
            code = tk.Label(frame, text=cell["code"], bg=CELL_BG[key], fg=CELL_FG[key],
                            font=(theme.FONT_FAMILY, 11, "bold"), anchor="w")
            code.pack(fill="x", padx=8, pady=(4, 0))
            if cell["is_occupied"]:
                text = f"{cell['reg_number']}\n{cell['finding_status']}"
            elif cell["cell_status"] == "ремонт":
                text = "ремонт"
            elif cell["cell_status"] == "архив":
                text = "архив"
            else:
                text = "свободна"
            detail = tk.Label(frame, text=text, bg=CELL_BG[key], fg=COLORS["text"],
                              font=(theme.FONT_FAMILY, 7), anchor="w", justify="left")
            detail.pack(fill="x", padx=8, pady=(0, 4))
            for widget in (frame, code, detail):
                widget.bind("<Button-1>", lambda _e, c=cell: self._select_cell(c))
        for i in range(columns):
            self.cells_frame.grid_columnconfigure(i, weight=1)
        self.grid_hint.configure(text=f"{len(rows)} ячеек")

    @staticmethod
    def _cell_kind(cell: dict) -> str:
        if cell["cell_status"] == "ремонт":
            return "repair"
        if cell["cell_status"] == "архив":
            return "archive"
        if cell["is_occupied"]:
            return "reserved" if cell["finding_status"] == "забронирована" else "occupied"
        return "free"

    def _select_cell(self, cell: dict) -> None:
        self.selected_cell = cell
        self.side_title.configure(text=f"Ячейка {cell['code']}")
        self.side_sub.configure(text=f"Зона {cell['zone']} · полка {cell['shelf']}")
        self.side_labels["status"].configure(
            text=(f"занята ({cell['finding_status']})" if cell["is_occupied"]
                  else cell["cell_status"]))
        self.side_labels["finding"].configure(text=cell["reg_number"] or "—")
        self.side_labels["category"].configure(text=cell["category_name"] or "—")
        self.side_labels["stored"].configure(
            text=format_date(cell["stored_at"]) if cell["stored_at"] else "—")
        days = None
        if cell["stored_at"]:
            from datetime import date
            days = (date.today() - date.fromisoformat(cell["stored_at"])).days
        self.side_labels["days"].configure(
            text=f"{days} дней" if days is not None else "—")
        self.btn_open.configure(state="normal" if cell["finding_id"] else "disabled")

    def open_finding(self) -> None:
        if not self.selected_cell or not self.selected_cell["finding_id"]:
            return
        finding_id = self.selected_cell["finding_id"]
        self.app.show_page("findings")
        page = self.app.pages.get("findings")
        if page is not None and hasattr(page, "refresh"):
            page.refresh(finding_id)
