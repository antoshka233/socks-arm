# -*- coding: utf-8 -*-
"""Страница заявок гостей и подбора находок."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import ttk

from .. import config
from ..db import AppError
from ..services import SocksService, format_date, format_datetime
from . import claim_dialog, theme, widgets
from .theme import COLORS


class ClaimsPage(tk.Frame):
    def __init__(self, parent: tk.Misc, app, service: SocksService):
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app
        self.service = service
        self.rows: list[dict] = []
        self.candidates: list[dict] = []
        self.selected_id: int | None = None
        self.current: dict | None = None
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        filter_card = theme.card(self)
        filter_card.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 10))
        filter_card.grid_columnconfigure(0, weight=1)
        for idx, text in enumerate(("ПОИСК", "СТАТУС", "ПЕРИОД С", "ПО")):
            tk.Label(filter_card, text=text, bg=COLORS["card"], fg=COLORS["muted"],
                     font=(theme.FONT_FAMILY, 8, "bold"), anchor="w").grid(
                row=0, column=idx, sticky="w", padx=(0, 10), pady=(8, 3))
        self.search_var = tk.StringVar()
        self.search = widgets.SearchEntry(filter_card, self.search_var,
                                          "Номер заявки, гость, находка", width=28)
        self.search.grid(row=1, column=0, sticky="ew", padx=(0, 14), pady=(0, 12))
        self.search.bind("<Return>", lambda _e: self.refresh())
        self.status_var = tk.StringVar(value="Все статусы")
        status_combo = ttk.Combobox(filter_card, textvariable=self.status_var,
                                    state="readonly", width=14,
                                    values=("Все статусы",) + config.CLAIM_STATUSES)
        status_combo.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 12))
        status_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        self.date_from_var = tk.StringVar()
        self.date_to_var = tk.StringVar()
        date_from = ttk.Entry(filter_card, textvariable=self.date_from_var, width=10)
        date_from.grid(row=1, column=2, sticky="w", padx=(0, 8), pady=(0, 12))
        date_to = ttk.Entry(filter_card, textvariable=self.date_to_var, width=10)
        date_to.grid(row=1, column=3, sticky="w", padx=(0, 10), pady=(0, 12))
        for entry in (date_from, date_to):
            entry.bind("<Return>", lambda _e: self.refresh())
        buttons = tk.Frame(filter_card, bg=COLORS["card"])
        buttons.grid(row=1, column=4, sticky="e", pady=(0, 12))
        theme.make_button(buttons, "Найти", self.refresh, "primary").pack(
            side="left", padx=(0, 6))
        theme.make_button(buttons, "Сбросить", self.reset_filters, "ghost").pack(side="left")

        paned = tk.PanedWindow(self, orient="horizontal", bg=COLORS["bg"],
                               sashwidth=8, sashrelief="flat", bd=0)
        paned.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        self.paned = paned
        self.after(120, lambda: paned.sash_place(0, 710, 0))

        left = tk.Frame(paned, bg=COLORS["bg"])
        paned.add(left, minsize=600, stretch="always")
        list_card = theme.card(left)
        list_card.pack(fill="both", expand=True)
        list_card.grid_rowconfigure(1, weight=1)
        list_card.grid_columnconfigure(0, weight=1)
        list_header = tk.Frame(list_card, bg=COLORS["card"], padx=16, pady=12)
        list_header.grid(row=0, column=0, sticky="ew")
        tk.Label(list_header, text="Заявки гостей", bg=COLORS["card"],
                 fg=COLORS["text"], font=(theme.FONT_FAMILY, 13, "bold")).pack(side="left")
        self.count_label = tk.Label(list_header, text="", bg=COLORS["card"],
                                    fg=COLORS["muted"], font=(theme.FONT_FAMILY, 9))
        self.count_label.pack(side="left", padx=(10, 0))
        theme.make_button(list_header, "+ Новая заявка", self.create_claim,
                          "primary").pack(side="right")

        tree_frame = tk.Frame(list_card, bg=COLORS["card"])
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        columns = [
            ("num", "Номер", 78, "w"),
            ("date", "Дата", 62, "center"),
            ("guest", "Гость", 130, "w"),
            ("room", "№", 40, "center"),
            ("item", "Признаки", 92, "w"),
            ("status", "Статус", 94, "w"),
            ("finding", "Находка", 92, "w"),
        ]
        self.tree = ttk.Treeview(tree_frame, columns=[c[0] for c in columns],
                                 show="headings", selectmode="browse")
        for key, text, width, anchor in columns:
            self.tree.heading(key, text=text, anchor=anchor)
            self.tree.column(key, width=width, minwidth=40, anchor=anchor,
                             stretch=key in ("guest", "item"))
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda _e: self.edit_claim())
        for status, bg in config.CLAIM_STATUS_BG.items():
            self.tree.tag_configure(f"st_{status}", background=bg,
                                    foreground=config.CLAIM_STATUS_COLORS[status])
        self.empty_list = widgets.EmptyState(
            tree_frame, "Заявки не найдены",
            "Измените условия поиска или создайте новую заявку.", "⌕")
        tk.Label(list_card, text="Двойной щелчок открывает карточку заявки",
                 bg=COLORS["card"], fg=COLORS["muted"],
                 font=(theme.FONT_FAMILY, 8), anchor="w").grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 10))

        self.detail_card = theme.card(paned)
        paned.add(self.detail_card, minsize=480, stretch="always")
        self.detail_card.grid_columnconfigure(0, weight=1)
        self.detail_card.grid_rowconfigure(3, weight=1)

        header = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18, pady=14)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        self.detail_title = tk.Label(header, text="Выберите заявку", bg=COLORS["card"],
                                     fg=COLORS["text"], font=(theme.FONT_FAMILY, 14, "bold"),
                                     anchor="w", justify="left", wraplength=330)
        self.detail_title.grid(row=0, column=0, sticky="w")
        self.detail_sub = tk.Label(header, text="", bg=COLORS["card"], fg=COLORS["muted"],
                                   font=(theme.FONT_FAMILY, 9), anchor="w", justify="left")
        self.detail_sub.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.status_pill = widgets.ClaimStatusPill(header, "")
        self.status_pill.grid(row=0, column=1, sticky="ne", padx=(8, 0))

        info = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18)
        info.grid(row=1, column=0, sticky="ew")
        self.info_labels: dict[str, tk.Label] = {}
        fields = [
            ("created", "Создана", 0, 0), ("room", "Номер", 0, 1),
            ("delivery", "Возврат", 0, 2),
            ("item", "Признаки", 1, 0), ("category", "Категория", 1, 1),
            ("finding", "Находка", 1, 2),
        ]
        for key, label, row, col in fields:
            info.grid_columnconfigure(col, weight=1)
            self.info_labels[key] = widgets.labeled_value(
                info, label, "—", row=row, column=col, wraplength=155)

        metrics = tk.Frame(self.detail_card, bg=COLORS["card"], padx=18, pady=2)
        metrics.grid(row=2, column=0, sticky="ew")
        for i in range(3):
            metrics.grid_columnconfigure(i, weight=1)
        self.card_days = widgets.StatCard(metrics, "ДНЕЙ В РАБОТЕ", "—")
        self.card_best = widgets.StatCard(metrics, "ЛУЧШЕЕ СОВПАДЕНИЕ", "—",
                                          accent=COLORS["accent"])
        self.card_candidates = widgets.StatCard(metrics, "КАНДИДАТОВ", "—",
                                                accent=COLORS["info"])
        for i, card in enumerate((self.card_days, self.card_best, self.card_candidates)):
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 0))

        notebook = ttk.Notebook(self.detail_card)
        notebook.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 8))
        cand_tab = tk.Frame(notebook, bg=COLORS["card"], padx=8, pady=8)
        cand_tab.grid_rowconfigure(0, weight=1)
        cand_tab.grid_columnconfigure(0, weight=1)
        notebook.add(cand_tab, text="  Подбор находок  ")
        cand_frame = tk.Frame(cand_tab, bg=COLORS["card"])
        cand_frame.grid(row=0, column=0, sticky="nsew")
        cand_frame.grid_rowconfigure(0, weight=1)
        cand_frame.grid_columnconfigure(0, weight=1)
        cand_columns = [
            ("score", "Совп., %", 52, "center"),
            ("reg", "Находка", 92, "w"),
            ("category", "Категория", 100, "w"),
            ("color", "Цвет", 54, "w"),
            ("size", "Разм.", 38, "center"),
            ("cell", "Ячейка", 52, "center"),
        ]
        self.cand_tree = ttk.Treeview(cand_frame, columns=[c[0] for c in cand_columns],
                                      show="headings", selectmode="browse", height=7)
        for key, text, width, anchor in cand_columns:
            self.cand_tree.heading(key, text=text, anchor=anchor)
            self.cand_tree.column(key, width=width, minwidth=36, anchor=anchor,
                                  stretch=key in ("category", "reg"))
        cand_scroll = ttk.Scrollbar(cand_frame, orient="vertical",
                                    command=self.cand_tree.yview)
        cand_scroll.grid(row=0, column=1, sticky="ns")
        self.cand_tree.configure(yscrollcommand=cand_scroll.set)
        self.cand_tree.grid(row=0, column=0, sticky="nsew")
        self.cand_tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())
        self.cand_tree.tag_configure("high", foreground=COLORS["success"])
        self.cand_tree.tag_configure("mid", foreground=COLORS["warning"])

        desc_tab = tk.Frame(notebook, bg=COLORS["card"], padx=12, pady=10)
        notebook.add(desc_tab, text="  Сведения  ")
        self.desc_text = tk.Text(desc_tab, wrap="word", font=(theme.FONT_FAMILY, 10),
                                 bg=COLORS["card"], fg=COLORS["text"], relief="flat",
                                 bd=0, height=8)
        self.desc_text.pack(fill="both", expand=True)

        actions = tk.Frame(self.detail_card, bg=COLORS["card"], padx=16, pady=8)
        actions.grid(row=4, column=0, sticky="ew")
        primary = tk.Frame(actions, bg=COLORS["card"])
        primary.pack(fill="x")
        self.btn_take = theme.make_button(primary, "Взять в работу", self.take_claim,
                                          "secondary")
        self.btn_take.pack(side="left", padx=(0, 4))
        self.btn_confirm = theme.make_button(primary, "Подтвердить", self.confirm_claim,
                                             "primary")
        self.btn_confirm.pack(side="left", padx=(0, 4))
        self.btn_issue = theme.make_button(primary, "Выдать", self.issue_claim, "primary")
        self.btn_issue.pack(side="left", padx=(0, 4))
        self.btn_reject = theme.make_button(primary, "Отклонить", self.reject_claim, "ghost")
        self.btn_reject.pack(side="left")
        secondary = tk.Frame(actions, bg=COLORS["card"])
        secondary.pack(fill="x", pady=(4, 0))
        self.btn_edit = theme.make_button(secondary, "Изменить", self.edit_claim, "secondary")
        self.btn_edit.pack(side="left")
        self.btn_delete = theme.make_button(secondary, "Удалить", self.delete_claim, "danger")
        self.btn_delete.pack(side="right")
        for button in (self.btn_take, self.btn_confirm, self.btn_issue,
                       self.btn_reject, self.btn_edit, self.btn_delete):
            button.configure(padding=(6, 4))

        self.detail_empty = widgets.EmptyState(
            self.detail_card, "Заявка не выбрана",
            "Выберите запись в списке слева, чтобы открыть карточку.", "◫")
        self.detail_empty.place(relx=0.5, rely=0.5, anchor="center")
        self._set_enabled(False)

    # ------------------------------------------------------------------
    def refresh(self, select_id: int | None = None) -> None:
        status = "" if self.status_var.get() == "Все статусы" else self.status_var.get()
        try:
            self.rows = self.service.list_claims(
                search=self.search.value(), status=status,
                date_from=self.date_from_var.get().strip(),
                date_to=self.date_to_var.get().strip(),
            )
        except AppError as exc:
            widgets.show_error(self, "Не удалось загрузить заявки", exc.message, exc.hint)
            return
        self.tree.delete(*self.tree.get_children())
        for row in self.rows:
            self.tree.insert(
                "", "end", iid=str(row["id"]),
                values=(row["claim_number"], format_date(row["created_date"]),
                        row["guest_name"], row["room_number"] or "—",
                        f"{row['color']} · {row['size_cm']} см", row["status"],
                        row["reg_number"] or "—"),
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
            first = str(self.rows[0]["id"])
            self.tree.selection_set(first)
            self.tree.focus(first)
            self._load_detail(int(first))
        else:
            self.selected_id = None
            self.current = None
            self.detail_empty.place(relx=0.5, rely=0.5, anchor="center")
            self._set_enabled(False)

    def reset_filters(self) -> None:
        self.search_var.set("")
        self.search.clear()
        self.status_var.set("Все статусы")
        self.date_from_var.set("")
        self.date_to_var.set("")
        self.refresh()

    def _on_select(self, _event=None) -> None:
        selection = self.tree.selection()
        if selection:
            self._load_detail(int(selection[0]))

    def _load_detail(self, claim_id: int) -> None:
        try:
            claim = self.service.get_claim(claim_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось открыть заявку", exc.message, exc.hint)
            return
        self.selected_id = claim_id
        self.current = claim
        self.detail_empty.place_forget()
        self.detail_title.configure(text=claim["claim_number"])
        self.detail_sub.configure(text=f"{claim['guest_name']} · {claim['guest_phone']}")
        self.status_pill.set(claim["status"])
        self.info_labels["created"].configure(
            text=f"{format_date(claim['created_date'])}")
        self.info_labels["room"].configure(text=claim["room_number"] or "не указан")
        self.info_labels["delivery"].configure(text=claim["delivery_method"])
        self.info_labels["item"].configure(
            text=f"{claim['color']} · {claim['size_cm']} см")
        self.info_labels["category"].configure(text=claim["category_name"] or "не указана")
        self.info_labels["finding"].configure(
            text=(f"{claim['reg_number']} · {claim['cell_code']}"
                  if claim["reg_number"] else "не подобрана"))
        days = (date.today() - date.fromisoformat(claim["created_date"])).days
        self.card_days.set(str(days), "дней с регистрации")
        best = claim["best_match"]
        self.card_best.set(f"{best:.0f} %" if best is not None else "—",
                           "рейтинг совпадения",
                           accent=config.match_color(best) if best is not None else COLORS["muted"])
        try:
            candidates = self.service.claim_candidates(claim_id)
        except AppError:
            candidates = []
        self.candidates = candidates
        self.card_candidates.set(str(len(candidates)), "находок на хранении")
        self.cand_tree.delete(*self.cand_tree.get_children())
        for item in candidates:
            score = item["match_percent"] or 0
            tag = "high" if score >= 90 else "mid" if score >= 70 else ""
            self.cand_tree.insert(
                "", "end", iid=str(item["finding_id"]),
                values=(f"{score:.0f}", item["reg_number"], item["category_name"],
                        item["color"], item["size_cm"], item["cell_code"] or "—"),
                tags=(tag,) if tag else ())
        self.desc_text.configure(state="normal")
        self.desc_text.delete("1.0", "end")
        description = claim.get("description") or "Комментарий не указан."
        self.desc_text.insert("1.0", description)
        self.desc_text.configure(state="disabled")
        self._update_buttons()

    def _update_buttons(self) -> None:
        if not self.current:
            self._set_enabled(False)
            return
        status = self.current["status"]
        self._set_enabled(True)
        self.btn_take.configure(state="normal" if status == "новая" else "disabled")
        self.btn_edit.configure(state="normal" if status in ("новая", "на проверке")
                                else "disabled")
        can_confirm = status in ("новая", "на проверке") and bool(self.cand_tree.selection())
        self.btn_confirm.configure(state="normal" if can_confirm else "disabled")
        self.btn_issue.configure(state="normal" if status == "подтверждена" else "disabled")
        self.btn_reject.configure(state="normal" if status in ("новая", "на проверке",
                                                               "подтверждена") else "disabled")
        self.btn_delete.configure(state="normal" if status in ("новая", "отклонена")
                                  else "disabled")
        if status in ("подтверждена", "выдана") and self.current.get("finding_id"):
            finding_iid = str(self.current["finding_id"])
            if not self.cand_tree.selection() and self.cand_tree.exists(finding_iid):
                self.cand_tree.selection_set(finding_iid)

    def _set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for button in (self.btn_take, self.btn_confirm, self.btn_issue,
                       self.btn_reject, self.btn_delete, self.btn_edit):
            button.configure(state=state)

    # ------------------------------------------------------------------
    def create_claim(self) -> None:
        dialog = claim_dialog.ClaimDialog(self, self.service)
        result = dialog.show_modal()
        if result:
            self.refresh(result)
            self.app.set_status("Заявка зарегистрирована")

    def edit_claim(self) -> None:
        if not self.current:
            return
        dialog = claim_dialog.ClaimDialog(self, self.service, self.current)
        result = dialog.show_modal()
        if result:
            self.refresh(result)
            self.app.set_status("Заявка обновлена")

    def take_claim(self) -> None:
        if not self.selected_id:
            return
        try:
            self.service.take_claim(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось взять заявку", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Заявка взята в работу")

    def confirm_claim(self) -> None:
        selection = self.cand_tree.selection()
        if not selection or not self.selected_id:
            widgets.show_info(self, "Находка не выбрана",
                              "Выберите находку в таблице кандидатов и повторите.")
            return
        finding_id = int(selection[0])
        if not widgets.ask_confirm(
            self, "Подтвердить совпадение",
            "Заявка будет подтверждена, а находка закреплена за гостем. "
            "Другие заявки больше не смогут претендовать на эту находку.",
            "Подтвердить",
        ):
            return
        try:
            self.service.confirm_claim(self.selected_id, finding_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось подтвердить заявку", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Совпадение подтверждено")

    def issue_claim(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(
            self, "Выдать находку",
            "Заявка будет закрыта, находка получит статус «Выдана». "
            "Действие сохраняется в истории.",
            "Выдать",
        ):
            return
        try:
            self.service.issue_claim(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось выдать находку", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Находка выдана гостю")

    def reject_claim(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(
            self, "Отклонить заявку",
            "Заявка получит статус «Отклонена». Если находка была закреплена, "
            "она вернётся на хранение.",
            "Отклонить", danger=True,
        ):
            return
        try:
            self.service.reject_claim(self.selected_id, "Отклонено диспетчером")
        except AppError as exc:
            widgets.show_error(self, "Не удалось отклонить заявку", exc.message, exc.hint)
            return
        self.refresh(self.selected_id)
        self.app.set_status("Заявка отклонена")

    def delete_claim(self) -> None:
        if not self.selected_id:
            return
        if not widgets.ask_confirm(
            self, "Удалить заявку",
            "Заявка будет удалена безвозвратно. Удалить можно только новую "
            "или отклонённую заявку.",
            "Удалить", danger=True,
        ):
            return
        try:
            self.service.delete_claim(self.selected_id)
        except AppError as exc:
            widgets.show_error(self, "Не удалось удалить заявку", exc.message, exc.hint)
            return
        self.selected_id = None
        self.refresh()
        self.app.set_status("Заявка удалена")
