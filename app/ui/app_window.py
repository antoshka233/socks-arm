# -*- coding: utf-8 -*-
"""Главное окно АРМ «Бюро находок»."""
from __future__ import annotations

import logging
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import messagebox

from .. import config
from ..db import AppError, Database
from ..services import SocksService
from . import (cells_page, claims_page, findings_page, overview_page,
               references_page, reports_page, theme, widgets)
from .theme import COLORS

log = logging.getLogger(__name__)

PAGE_META = {
    "overview": ("Обзор", "Ключевые показатели, загрузка хранилища и быстрые действия"),
    "findings": ("Журнал находок",
                 "Регистрация забытых носков, обработка, хранение и выдача"),
    "claims": ("Заявки гостей",
               "Поиск забытых вещей, подбор совпадений и возврат гостю"),
    "cells": ("Хранилище",
              "Ячейки хранения, загрузка зон и сроки хранения находок"),
    "reports": ("Отчёты",
                "Оперативный, сводный и проблемный отчёты по данным базы"),
    "references": ("Справочники",
                   "Категории, номера, сотрудники, ячейки и гости"),
}

NAV = [
    ("overview", "◫", "Обзор"),
    ("findings", "◉", "Журнал находок"),
    ("claims", "✉", "Заявки гостей"),
    ("cells", "▦", "Хранилище"),
    ("reports", "▤", "Отчёты"),
    ("references", "≡", "Справочники"),
]


class SocksApp(tk.Tk):
    def __init__(self, db_path: Path | str = config.DB_PATH):
        super().__init__()
        self.app_db_path = Path(db_path)
        self.title(f"{config.APP_NAME} — {config.APP_SUBTITLE}")
        try:
            self.tk.call("tk", "scaling", 1.2)
        except tk.TclError:
            pass
        self.geometry("1500x950")
        self.minsize(1200, 760)
        self.configure(bg=COLORS["bg"])
        try:
            if config.ICON_PATH.exists():
                self.iconbitmap(default=str(config.ICON_PATH))
        except Exception:
            log.debug("Не удалось установить иконку окна", exc_info=True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.report_callback_exception = self._handle_exception

        theme.setup_theme(self)
        self.family = theme.FONT_FAMILY

        self.db = Database(self.app_db_path)
        self.service = SocksService(self.db)
        try:
            self.db.connect()
        except AppError as exc:
            messagebox.showerror(
                config.APP_NAME,
                f"{exc.message}\n{exc.hint}\n\n"
                "Пересоздайте базу командой: python db/build_db.py --force",
            )
            raise SystemExit(1)

        self.pages: dict[str, tk.Frame] = {}
        self.nav_buttons: dict[str, tk.Button] = {}
        self.nav_holders: dict[str, tk.Frame] = {}
        self.nav_badges: dict[str, tk.Label] = {}
        self.current_page = ""
        self._status_timer = None
        self._clock_timer = None

        self._build_statusbar()
        self._build_sidebar()
        self._build_main()
        self.show_page("overview")
        self.after(100, self.refresh_status)
        self._tick_clock()

    # ------------------------------------------------------------------
    def _build_sidebar(self) -> None:
        sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=254)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo = tk.Frame(sidebar, bg=COLORS["sidebar"], padx=18, pady=18)
        logo.pack(fill="x")
        mark = tk.Frame(logo, bg=COLORS["accent"], width=42, height=42)
        mark.pack(side="left")
        mark.pack_propagate(False)
        tk.Label(mark, text="БН", bg=COLORS["accent"], fg="#FFFFFF",
                 font=(self.family, 14, "bold")).pack(expand=True)
        text = tk.Frame(logo, bg=COLORS["sidebar"])
        text.pack(side="left", padx=(11, 0))
        tk.Label(text, text="БЮРО НАХОДОК", bg=COLORS["sidebar"], fg="#FFFFFF",
                 font=(self.family, 11, "bold"), anchor="w").pack(fill="x")
        tk.Label(text, text="служба забытых вещей", bg=COLORS["sidebar"],
                 fg=COLORS["sidebar_muted"], font=(self.family, 7), anchor="w").pack(fill="x")

        user = tk.Frame(sidebar, bg=COLORS["sidebar_card"], padx=12, pady=9)
        user.pack(fill="x", padx=12, pady=(0, 12))
        avatar = tk.Label(user, text="М", bg=COLORS["accent"], fg="#FFFFFF",
                          width=3, height=1, font=(self.family, 10, "bold"))
        avatar.pack(side="left")
        data = tk.Frame(user, bg=COLORS["sidebar_card"])
        data.pack(side="left", padx=(9, 0), fill="x", expand=True)
        tk.Label(data, text="Малич А. В.", bg=COLORS["sidebar_card"], fg="#FFFFFF",
                 font=(self.family, 8, "bold"), anchor="w").pack(fill="x")
        tk.Label(data, text="диспетчер службы", bg=COLORS["sidebar_card"],
                 fg=COLORS["sidebar_muted"], font=(self.family, 7), anchor="w").pack(fill="x")

        tk.Label(sidebar, text="РАБОТА", bg=COLORS["sidebar"], fg=COLORS["sidebar_muted"],
                 font=(self.family, 7, "bold"), anchor="w").pack(fill="x", padx=22, pady=(2, 6))

        for key, icon, label in NAV:
            holder = tk.Frame(sidebar, bg=COLORS["sidebar"])
            holder.pack(fill="x", padx=10, pady=1)
            btn = tk.Button(
                holder, text=f"  {icon}   {label}", command=lambda k=key: self.show_page(k),
                bg=COLORS["sidebar"], fg=COLORS["sidebar_text"],
                activebackground=COLORS["sidebar_hover"],
                activeforeground="#FFFFFF", bd=0, relief="flat", anchor="w",
                padx=14, pady=10, font=(self.family, 10), cursor="hand2",
            )
            btn.pack(side="left", fill="x", expand=True)
            badge = tk.Label(holder, text="", bg=COLORS["sidebar"], fg="#FFFFFF",
                             font=(self.family, 7, "bold"), padx=6, pady=1)
            badge.pack(side="right", padx=(0, 8))
            badge.bind("<Button-1>", lambda _e, k=key: self.show_page(k))
            btn.bind("<Enter>", lambda e, b=btn, k=key: self._nav_hover(b, k, True))
            btn.bind("<Leave>", lambda e, b=btn, k=key: self._nav_hover(b, k, False))
            self.nav_buttons[key] = btn
            self.nav_holders[key] = holder
            self.nav_badges[key] = badge

        spacer = tk.Frame(sidebar, bg=COLORS["sidebar"])
        spacer.pack(fill="both", expand=True)

        db_box = tk.Frame(sidebar, bg=COLORS["sidebar_card"], padx=14, pady=12)
        db_box.pack(fill="x", padx=12, pady=8)
        tk.Label(db_box, text="БАЗА ДАННЫХ", bg=COLORS["sidebar_card"],
                 fg=COLORS["sidebar_muted"], font=(self.family, 7, "bold"),
                 anchor="w").pack(fill="x")
        status_row = tk.Frame(db_box, bg=COLORS["sidebar_card"])
        status_row.pack(fill="x", pady=(5, 0))
        tk.Label(status_row, text="●", bg=COLORS["sidebar_card"], fg="#5DD3B0",
                 font=(self.family, 9)).pack(side="left")
        tk.Label(status_row, text="SQLite · подключена", bg=COLORS["sidebar_card"],
                 fg="#D7E7EE", font=(self.family, 8), anchor="w").pack(side="left", padx=(5, 0))
        tk.Label(db_box, text="data/socks.db", bg=COLORS["sidebar_card"],
                 fg=COLORS["sidebar_muted"], font=(self.family, 7),
                 anchor="w").pack(fill="x", pady=(3, 0))
        tk.Label(db_box, text=f"версия {config.APP_VERSION}", bg=COLORS["sidebar_card"],
                 fg=COLORS["sidebar_muted"], font=(self.family, 7),
                 anchor="w").pack(fill="x", pady=(1, 0))

        about = tk.Button(sidebar, text="О программе", command=self.show_about,
                          bg=COLORS["sidebar"], fg=COLORS["sidebar_muted"],
                          activebackground=COLORS["sidebar_hover"],
                          activeforeground="#FFFFFF", bd=0, relief="flat",
                          font=(self.family, 9), cursor="hand2")
        about.pack(fill="x", padx=18, pady=(0, 14))

    def _nav_hover(self, btn: tk.Button, key: str, entering: bool) -> None:
        if key == self.current_page:
            return
        btn.configure(bg=COLORS["sidebar_hover"] if entering else COLORS["sidebar"])

    def _build_main(self) -> None:
        main = tk.Frame(self, bg=COLORS["bg"])
        main.pack(side="left", fill="both", expand=True)
        main.grid_rowconfigure(2, weight=1)
        main.grid_columnconfigure(0, weight=1)

        header = tk.Frame(main, bg=COLORS["header"], padx=24, pady=12,
                          highlightbackground=COLORS["border"], highlightthickness=1)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        breadcrumb = tk.Label(header, text="ГЛАВНАЯ  /  ОБЗОР", bg=COLORS["header"],
                              fg=COLORS["accent"], font=(self.family, 8, "bold"),
                              anchor="w")
        breadcrumb.grid(row=0, column=0, sticky="w")
        self.breadcrumb = breadcrumb
        self.page_title = tk.Label(header, text="", bg=COLORS["header"],
                                   fg=COLORS["text"], font=(self.family, 21, "bold"),
                                   anchor="w")
        self.page_title.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.page_subtitle = tk.Label(header, text="", bg=COLORS["header"],
                                      fg=COLORS["muted"], font=(self.family, 9),
                                      anchor="w")
        self.page_subtitle.grid(row=2, column=0, sticky="w", pady=(2, 0))

        right = tk.Frame(header, bg=COLORS["header"])
        right.grid(row=0, column=1, rowspan=3, sticky="e")
        clock_box = tk.Frame(right, bg=COLORS["header"])
        clock_box.pack(anchor="e")
        self.date_label = tk.Label(clock_box, text=date.today().strftime("%d.%m.%Y"),
                                   bg=COLORS["header"], fg=COLORS["text"],
                                   font=(self.family, 10, "bold"))
        self.date_label.pack(side="left")
        self.time_label = tk.Label(clock_box, text=datetime.now().strftime("%H:%M"),
                                   bg=COLORS["header"], fg=COLORS["muted"],
                                   font=(self.family, 10))
        self.time_label.pack(side="left", padx=(8, 0))
        chips = tk.Frame(right, bg=COLORS["header"])
        chips.pack(anchor="e", pady=(6, 0))
        self.chip_claims = tk.Label(chips, text="Заявки: 0", bg=COLORS["accent_light"],
                                    fg=COLORS["accent"], font=(self.family, 8, "bold"),
                                    padx=8, pady=3)
        self.chip_claims.pack(side="left", padx=(0, 5))
        self.chip_overdue = tk.Label(chips, text="Просрочено: 0",
                                     bg=COLORS["danger_light"], fg=COLORS["danger"],
                                     font=(self.family, 8, "bold"), padx=8, pady=3)
        self.chip_overdue.pack(side="left")

        tk.Frame(main, bg=COLORS["accent"], height=3).grid(row=1, column=0, sticky="ew")

        self.page_host = tk.Frame(main, bg=COLORS["bg"])
        self.page_host.grid(row=2, column=0, sticky="nsew")
        self.page_host.grid_rowconfigure(0, weight=1)
        self.page_host.grid_columnconfigure(0, weight=1)

    def _build_statusbar(self) -> None:
        bar = tk.Frame(self, bg="#E7F0F4", height=28)
        bar.pack(side="bottom", fill="x")
        self.status_left = tk.Label(bar, text="Готово", bg="#E7F0F4",
                                    fg=COLORS["muted"], font=(self.family, 8),
                                    anchor="w", padx=18)
        self.status_left.pack(side="left", fill="y")
        self.status_right = tk.Label(bar, text="", bg="#E7F0F4", fg=COLORS["muted"],
                                     font=(self.family, 8), anchor="e", padx=18)
        self.status_right.pack(side="right", fill="y")

    # ------------------------------------------------------------------
    def show_page(self, key: str) -> None:
        if key == self.current_page and key in self.pages:
            return
        if self.current_page and self.current_page in self.pages:
            self.pages[self.current_page].pack_forget()
        page = self.pages.get(key)
        if page is None:
            page = self._create_page(key)
            self.pages[key] = page
        page.pack(fill="both", expand=True)
        self.current_page = key
        title, subtitle = PAGE_META[key]
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)
        self.breadcrumb.configure(text=f"ГЛАВНАЯ  /  {title.upper()}")
        for name, btn in self.nav_buttons.items():
            active = name == key
            btn.configure(bg=COLORS["sidebar_active"] if active else COLORS["sidebar"],
                          fg="#FFFFFF" if active else COLORS["sidebar_text"],
                          font=(self.family, 10, "bold" if active else "normal"))
            self.nav_holders[name].configure(
                bg=COLORS["sidebar_active"] if active else COLORS["sidebar"])
            badge = self.nav_badges[name]
            badge.configure(bg=COLORS["sidebar_active"] if active else COLORS["sidebar"])
        if hasattr(page, "refresh"):
            try:
                page.refresh()
            except Exception:
                log.exception("Ошибка обновления страницы %s", key)
        self.refresh_status()

    def _create_page(self, key: str) -> tk.Frame:
        if key == "overview":
            return overview_page.OverviewPage(self.page_host, self, self.service)
        if key == "findings":
            return findings_page.FindingsPage(self.page_host, self, self.service)
        if key == "claims":
            return claims_page.ClaimsPage(self.page_host, self, self.service)
        if key == "cells":
            return cells_page.CellsPage(self.page_host, self, self.service)
        if key == "reports":
            return reports_page.ReportsPage(self.page_host, self, self.service)
        if key == "references":
            return references_page.ReferencesPage(self.page_host, self, self.service)
        raise ValueError(key)

    # ------------------------------------------------------------------
    def refresh_status(self) -> None:
        try:
            data = self.service.dashboard()
        except Exception:
            log.exception("Не удалось обновить строку состояния")
            return
        self.status_right.configure(
            text=(f"Находок: {data['findings']}  ·  на хранении: {data['stored']}  ·  "
                  f"заявок в работе: {data['claims']}  ·  занято ячеек: {data['cells']}  ·  "
                  f"просрочено операций: {data['overdue']}"),
        )
        self.chip_claims.configure(text=f"Заявки: {data['claims']}")
        self.chip_overdue.configure(text=f"Просрочено: {data['overdue']}")
        self._set_badge("claims", data["claims"], COLORS["gold"])
        self._set_badge("cells", data["free_cells"], COLORS["accent"])
        self._set_badge("findings", data["stored"], COLORS["accent"])

    def _set_badge(self, key: str, value: int, color: str) -> None:
        badge = self.nav_badges.get(key)
        if not badge:
            return
        if value:
            badge.configure(text=str(value), bg=color, fg="#FFFFFF")
        else:
            badge.configure(text="", bg=COLORS["sidebar_active"]
                            if key == self.current_page else COLORS["sidebar"])

    def _tick_clock(self) -> None:
        try:
            self.time_label.configure(text=datetime.now().strftime("%H:%M"))
        except Exception:
            return
        self._clock_timer = self.after(30000, self._tick_clock)

    def set_status(self, text: str, timeout: int = 5000) -> None:
        self.status_left.configure(text=text)
        if self._status_timer:
            self.after_cancel(self._status_timer)
        self._status_timer = self.after(
            timeout, lambda: self.status_left.configure(text="Готово"))

    # ------------------------------------------------------------------
    def open_finding(self, finding_id: int) -> None:
        self.show_page("findings")
        page = self.pages.get("findings")
        if page is not None and hasattr(page, "refresh"):
            page.refresh(finding_id)

    def open_claim(self, claim_id: int) -> None:
        self.show_page("claims")
        page = self.pages.get("claims")
        if page is not None and hasattr(page, "refresh"):
            page.refresh(claim_id)

    def new_finding(self) -> None:
        self.show_page("findings")
        page = self.pages.get("findings")
        if page is not None:
            page.create_finding()

    def new_claim(self) -> None:
        self.show_page("claims")
        page = self.pages.get("claims")
        if page is not None:
            page.create_claim()

    def open_reports(self) -> None:
        self.show_page("reports")

    def show_about(self) -> None:
        widgets.show_info(
            self, "О программе",
            f"{config.APP_NAME} версия {config.APP_VERSION}\n\n"
            f"{config.APP_SUBTITLE}.\n\n"
            "Настольное приложение для регистрации забытых носков, контроля обработки "
            "и хранения, подбора совпадений по заявкам гостей и формирования отчётов.\n\n"
            f"База данных: {self.app_db_path}\n"
            "СУБД: SQLite 3 · интерфейс: Python 3 / Tkinter",
        )

    def _handle_exception(self, exc_type, exc_value, exc_tb) -> None:
        log.exception("Непредвиденная ошибка", exc_info=(exc_type, exc_value, exc_tb))
        message = str(exc_value) if exc_value else "Неизвестная ошибка"
        try:
            widgets.show_error(self, "Непредвиденная ошибка",
                               "Операция не выполнена. Данные не изменены.",
                               message)
        except Exception:
            pass

    def _on_close(self) -> None:
        try:
            self.db.close()
        finally:
            self.destroy()
