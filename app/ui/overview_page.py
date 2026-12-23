# -*- coding: utf-8 -*-
"""Стартовая страница «Обзор»."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import SocksService, format_date
from . import theme, widgets
from .theme import COLORS


class KpiCard(tk.Frame):
    def __init__(self, parent: tk.Misc, icon: str, label: str, color: str,
                 bg: str):
        super().__init__(parent, bg=COLORS["card"], highlightbackground=COLORS["border"],
                         highlightthickness=1)
        tk.Frame(self, bg=color, width=5).pack(side="left", fill="y")
        inner = tk.Frame(self, bg=COLORS["card"], padx=14, pady=11)
        inner.pack(side="left", fill="both", expand=True)
        top = tk.Frame(inner, bg=COLORS["card"])
        top.pack(fill="x")
        tk.Label(top, text=icon, bg=bg, fg=color, font=(theme.FONT_FAMILY, 13, "bold"),
                 width=2, height=1).pack(side="left")
        tk.Label(top, text=label, bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8, "bold"), anchor="w").pack(
            side="left", padx=(7, 0))
        self.value = tk.Label(inner, text="—", bg=COLORS["card"], fg=COLORS["text"],
                              font=(theme.FONT_FAMILY, 23, "bold"), anchor="w")
        self.value.pack(fill="x", pady=(3, 0))
        self.hint = tk.Label(inner, text="", bg=COLORS["card"], fg=COLORS["muted"],
                             font=(theme.FONT_FAMILY, 8), anchor="w")
        self.hint.pack(fill="x")

    def set(self, value: str, hint: str = "") -> None:
        self.value.configure(text=value)
        self.hint.configure(text=hint)


class OverviewPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.recent_rows: list[dict] = []
        self.claim_rows: list[dict] = []
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        kpi = tk.Frame(self, bg=COLORS["bg"])
        kpi.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 10))
        for i in range(4):
            kpi.grid_columnconfigure(i, weight=1)
        self.card_findings = KpiCard(kpi, "◉", "ВСЕГО НАХОДОК", COLORS["accent"],
                                     COLORS["accent_light"])
        self.card_stored = KpiCard(kpi, "▦", "НА ХРАНЕНИИ", COLORS["info"],
                                   COLORS["info_light"])
        self.card_claims = KpiCard(kpi, "✉", "ЗАЯВОК В РАБОТЕ", COLORS["gold"],
                                   COLORS["gold_light"])
        self.card_overdue = KpiCard(kpi, "!", "ПРОСРОЧЕНО ОПЕРАЦИЙ", COLORS["danger"],
                                    COLORS["danger_light"])
        for i, card in enumerate((self.card_findings, self.card_stored,
                                  self.card_claims, self.card_overdue)):
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 7, 0))

        middle = tk.Frame(self, bg=COLORS["bg"])
        middle.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
        middle.grid_columnconfigure(0, weight=3)
        middle.grid_columnconfigure(1, weight=2)

        zone_card = theme.card(middle)
        zone_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        zone_inner = tk.Frame(zone_card, bg=COLORS["card"], padx=18, pady=14)
        zone_inner.pack(fill="both", expand=True)
        head = tk.Frame(zone_inner, bg=COLORS["card"])
        head.pack(fill="x")
        tk.Label(head, text="Загрузка хранилища", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        self.free_label = tk.Label(head, text="", bg=COLORS["card"],
                                   fg=COLORS["muted"], font=(theme.FONT_FAMILY, 8))
        self.free_label.pack(side="right")
        self.zone_rows = tk.Frame(zone_inner, bg=COLORS["card"])
        self.zone_rows.pack(fill="x", pady=(8, 0))

        quick = theme.card(middle)
        quick.grid(row=0, column=1, sticky="nsew")
        quick_inner = tk.Frame(quick, bg=COLORS["card"], padx=16, pady=14)
        quick_inner.pack(fill="both", expand=True)
        tk.Label(quick_inner, text="Быстрые действия", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 12, "bold")).pack(
            fill="x", pady=(0, 8))
        theme.make_button(quick_inner, "+ Новая находка", self.app.new_finding,
                          "primary").pack(fill="x", pady=(0, 6))
        theme.make_button(quick_inner, "+ Новая заявка", self.app.new_claim,
                          "secondary").pack(fill="x", pady=(0, 6))
        theme.make_button(quick_inner, "Сформировать отчёт", self.app.open_reports,
                          "secondary").pack(fill="x")

        bottom = tk.Frame(self, bg=COLORS["bg"])
        bottom.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 14))
        bottom.grid_rowconfigure(0, weight=1)
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)

        find_card = theme.card(bottom)
        find_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        find_card.grid_rowconfigure(1, weight=1)
        find_card.grid_columnconfigure(0, weight=1)
        find_head = tk.Frame(find_card, bg=COLORS["card"], padx=16, pady=10)
        find_head.grid(row=0, column=0, sticky="ew")
        tk.Label(find_head, text="Последние находки", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        theme.make_button(find_head, "Весь журнал  →", lambda: self.app.show_page("findings"),
                          "link").pack(side="right")
        find_frame = tk.Frame(find_card, bg=COLORS["card"])
        find_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        find_frame.grid_rowconfigure(0, weight=1)
        find_frame.grid_columnconfigure(0, weight=1)
        find_cols = [
            ("num", "Номер", 88, "w"),
            ("date", "Дата", 68, "center"),
            ("place", "Место", 68, "w"),
            ("category", "Категория", 82, "w"),
            ("status", "Статус", 124, "w"),
        ]
        self.recent_tree = ttk.Treeview(find_frame, columns=[c[0] for c in find_cols],
                                        show="headings", selectmode="browse")
        for key, text, width, anchor in find_cols:
            self.recent_tree.heading(key, text=text, anchor=anchor)
            self.recent_tree.column(key, width=width, minwidth=45, anchor=anchor,
                                    stretch=key in ("category", "place"))
        fs = ttk.Scrollbar(find_frame, orient="vertical", command=self.recent_tree.yview)
        self.recent_tree.configure(yscrollcommand=fs.set)
        self.recent_tree.grid(row=0, column=0, sticky="nsew")
        fs.grid(row=0, column=1, sticky="ns")
        self.recent_tree.bind("<Double-1>", lambda _e: self.open_recent())
        for status, bg in config.STATUS_BG.items():
            self.recent_tree.tag_configure(f"st_{status}", background=bg,
                                           foreground=config.STATUS_COLORS[status])

        claim_card = theme.card(bottom)
        claim_card.grid(row=0, column=1, sticky="nsew")
        claim_card.grid_rowconfigure(1, weight=1)
        claim_card.grid_columnconfigure(0, weight=1)
        claim_head = tk.Frame(claim_card, bg=COLORS["card"], padx=16, pady=10)
        claim_head.grid(row=0, column=0, sticky="ew")
        tk.Label(claim_head, text="Заявки в работе", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 12, "bold")).pack(side="left")
        theme.make_button(claim_head, "Все заявки  →", lambda: self.app.show_page("claims"),
                          "link").pack(side="right")
        claim_frame = tk.Frame(claim_card, bg=COLORS["card"])
        claim_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        claim_frame.grid_rowconfigure(0, weight=1)
        claim_frame.grid_columnconfigure(0, weight=1)
        claim_cols = [
            ("num", "Заявка", 96, "w"),
            ("guest", "Гость", 150, "w"),
            ("item", "Признаки", 90, "w"),
            ("status", "Статус", 88, "w"),
            ("match", "Совп.", 55, "center"),
        ]
        self.claim_tree = ttk.Treeview(claim_frame, columns=[c[0] for c in claim_cols],
                                       show="headings", selectmode="browse")
        for key, text, width, anchor in claim_cols:
            self.claim_tree.heading(key, text=text, anchor=anchor)
            self.claim_tree.column(key, width=width, minwidth=40, anchor=anchor,
                                   stretch=key == "guest")
        cs = ttk.Scrollbar(claim_frame, orient="vertical", command=self.claim_tree.yview)
        self.claim_tree.configure(yscrollcommand=cs.set)
        self.claim_tree.grid(row=0, column=0, sticky="nsew")
        cs.grid(row=0, column=1, sticky="ns")
        self.claim_tree.bind("<Double-1>", lambda _e: self.open_claim())
        for status, bg in config.CLAIM_STATUS_BG.items():
            self.claim_tree.tag_configure(f"st_{status}", background=bg,
                                          foreground=config.CLAIM_STATUS_COLORS[status])

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        try:
            data = self.service.dashboard()
            findings = self.service.list_findings(sort="date_desc")[:8]
            claims = [c for c in self.service.list_claims()
                      if c["status"] in ("новая", "на проверке")][:6]
            zones = self.service.zone_load()
        except AppError as exc:
            widgets.show_error(self, "Не удалось загрузить обзор", exc.message, exc.hint)
            return

        self.card_findings.set(str(data["findings"]), "зарегистрировано в журнале")
        self.card_stored.set(str(data["stored"]), "активных ячеек хранения")
        self.card_claims.set(str(data["claims"]), "ожидают решения диспетчера")
        overdue = data["overdue"]
        self.card_overdue.set(str(overdue),
                              "операций требуют внимания" if overdue else "всё в порядке")
        self.free_label.configure(text=f"Свободно ячеек: {data.get('free_cells', 5)}")

        for child in self.zone_rows.winfo_children():
            child.destroy()
        for idx, zone in enumerate(zones):
            load = float(zone["load_percent"] or 0)
            row = tk.Frame(self.zone_rows, bg=COLORS["card"])
            row.pack(fill="x", pady=(3, 2))
            tk.Label(row, text=f"Зона {zone['zone']}", bg=COLORS["card"],
                     fg=COLORS["text"], font=(theme.FONT_FAMILY, 9, "bold"),
                     width=8, anchor="w").pack(side="left")
            style = ("LoadDanger.Horizontal.TProgressbar" if load >= 90
                     else "LoadWarn.Horizontal.TProgressbar" if load >= 75
                     else "Load.Horizontal.TProgressbar")
            bar = ttk.Progressbar(row, style=style, maximum=100, value=load)
            bar.pack(side="left", fill="x", expand=True, padx=(4, 8))
            tk.Label(row, text=f"{load:.0f} %", bg=COLORS["card"],
                     fg=COLORS["text"], font=(theme.FONT_FAMILY, 9, "bold"),
                     width=6, anchor="e").pack(side="left")
            tk.Label(row, text=f"{zone['cells_occupied']} / {zone['cells_available']}",
                     bg=COLORS["card"], fg=COLORS["muted"],
                     font=(theme.FONT_FAMILY, 8), width=6, anchor="e").pack(side="left")

        self.recent_rows = findings
        self.recent_tree.delete(*self.recent_tree.get_children())
        for row in findings:
            place = (f"№ {row['room_number']}" if row["location_type"] == "номер"
                     else row["location_type"])
            self.recent_tree.insert(
                "", "end", iid=str(row["finding_id"]),
                values=(row["reg_number"], format_date(row["found_date"]), place,
                        row["category_name"], row["status"]),
                tags=(f"st_{row['status']}",),
            )

        self.claim_rows = claims
        self.claim_tree.delete(*self.claim_tree.get_children())
        for row in claims:
            match = row["best_match"]
            self.claim_tree.insert(
                "", "end", iid=str(row["id"]),
                values=(row["claim_number"], row["guest_name"],
                        f"{row['color']} · {row['size_cm']} см", row["status"],
                        f"{match:.0f}" if match is not None else "—"),
                tags=(f"st_{row['status']}",),
            )

    def open_recent(self) -> None:
        selection = self.recent_tree.selection()
        if selection:
            self.app.open_finding(int(selection[0]))

    def open_claim(self) -> None:
        selection = self.claim_tree.selection()
        if selection:
            self.app.open_claim(int(selection[0]))
