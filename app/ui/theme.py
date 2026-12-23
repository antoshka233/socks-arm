# -*- coding: utf-8 -*-
"""Единая визуальная тема приложения."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

COLORS = {
    "bg": "#F2F6F8",
    "card": "#FFFFFF",
    "sidebar": "#102A3A",
    "sidebar_active": "#17465C",
    "sidebar_hover": "#153B4E",
    "sidebar_text": "#D7E7EE",
    "sidebar_muted": "#8FB0BF",
    "sidebar_line": "#1E4152",
    "sidebar_card": "#0C2230",
    "accent": "#0E7490",
    "accent_hover": "#0A5E76",
    "accent_light": "#E0F2F6",
    "accent_soft": "#F0F8FA",
    "gold": "#D99A2B",
    "gold_light": "#FBF1DC",
    "text": "#172A35",
    "muted": "#667A85",
    "border": "#D9E4EA",
    "border_strong": "#BDD0D9",
    "danger": "#B24A3F",
    "danger_light": "#F8E7E4",
    "warning": "#B7791F",
    "warning_light": "#FBF1DC",
    "info": "#2F6F8F",
    "info_light": "#E6F1F6",
    "success": "#0E7490",
    "success_light": "#E0F2F6",
    "row_alt": "#F7FAFB",
    "selection": "#D6ECF2",
    "header": "#FFFFFF",
}

FONT_FAMILY = "Segoe UI"


def _pick_font(root: tk.Misc) -> str:
    families = set(tkfont.families(root))
    for candidate in ("Segoe UI", "Arial", "Tahoma"):
        if candidate in families:
            return candidate
    return "TkDefaultFont"


def setup_theme(root: tk.Tk) -> str:
    family = _pick_font(root)
    root.option_add("*Font", (family, 10))
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=(family, 10), background=COLORS["bg"],
                    foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"])
    style.configure("Header.TFrame", background=COLORS["header"])
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TLabel", background=COLORS["card"], foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["bg"], foreground=COLORS["muted"])
    style.configure("CardMuted.TLabel", background=COLORS["card"],
                    foreground=COLORS["muted"])
    style.configure("H1.TLabel", background=COLORS["header"], foreground=COLORS["text"],
                    font=(family, 21, "bold"))
    style.configure("H2.TLabel", background=COLORS["card"], foreground=COLORS["text"],
                    font=(family, 14, "bold"))
    style.configure("H3.TLabel", background=COLORS["card"], foreground=COLORS["text"],
                    font=(family, 11, "bold"))

    # Кнопки
    style.configure("Primary.TButton", font=(family, 10, "bold"), padding=(14, 8),
                    background=COLORS["accent"], foreground="#FFFFFF", borderwidth=0,
                    focuscolor=COLORS["accent"])
    style.map("Primary.TButton",
              background=[("active", COLORS["accent_hover"]),
                          ("disabled", "#A9C6CE")],
              foreground=[("disabled", "#F2F7F8")])
    style.configure("Secondary.TButton", font=(family, 10), padding=(12, 7),
                    background=COLORS["card"], foreground=COLORS["text"],
                    bordercolor=COLORS["border_strong"], borderwidth=1)
    style.map("Secondary.TButton",
              background=[("active", COLORS["accent_soft"])],
              bordercolor=[("active", COLORS["accent"])])
    style.configure("Danger.TButton", font=(family, 10), padding=(12, 7),
                    background=COLORS["danger_light"], foreground=COLORS["danger"],
                    bordercolor="#E7C4BE", borderwidth=1)
    style.map("Danger.TButton", background=[("active", "#F2D5D0")])
    style.configure("Ghost.TButton", font=(family, 10), padding=(10, 6),
                    background=COLORS["card"], foreground=COLORS["accent"],
                    borderwidth=0)
    style.map("Ghost.TButton", background=[("active", COLORS["accent_light"])])
    style.configure("Link.TButton", font=(family, 10), padding=(2, 2),
                    background=COLORS["card"], foreground=COLORS["accent"],
                    borderwidth=0)
    style.map("Link.TButton", background=[("active", COLORS["card"])])

    # Поля ввода
    style.configure("TEntry", padding=(8, 6), fieldbackground="#FFFFFF",
                    bordercolor=COLORS["border_strong"],
                    lightcolor=COLORS["border_strong"],
                    darkcolor=COLORS["border_strong"])
    style.map("TEntry", bordercolor=[("focus", COLORS["accent"])])
    style.configure("TCombobox", padding=(8, 6), fieldbackground="#FFFFFF",
                    bordercolor=COLORS["border_strong"], arrowsize=14)
    style.map("TCombobox", bordercolor=[("focus", COLORS["accent"])])
    style.configure("TSpinbox", padding=(6, 5), fieldbackground="#FFFFFF",
                    bordercolor=COLORS["border_strong"])
    style.configure("TCheckbutton", background=COLORS["card"],
                    foreground=COLORS["text"])
    style.map("TCheckbutton", background=[("active", COLORS["card"])])
    style.configure("TRadiobutton", background=COLORS["card"],
                    foreground=COLORS["text"])

    # Таблицы
    style.configure("Treeview", font=(family, 9), rowheight=31,
                    background=COLORS["card"], fieldbackground=COLORS["card"],
                    foreground=COLORS["text"], borderwidth=0)
    style.configure("Treeview.Heading", font=(family, 9, "bold"),
                    background="#E8F2F6", foreground=COLORS["text"],
                    relief="flat", padding=(8, 8))
    style.map("Treeview.Heading", background=[("active", "#D9EBF1")])
    style.map("Treeview",
              background=[("selected", COLORS["selection"])],
              foreground=[("selected", COLORS["text"])])
    style.configure("Treeview", bordercolor=COLORS["border"],
                    lightcolor=COLORS["border"], darkcolor=COLORS["border"])

    # Вкладки
    style.configure("TNotebook", background=COLORS["bg"], borderwidth=0,
                    tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", font=(family, 10), padding=(16, 8),
                    background="#E4EEF2", foreground=COLORS["muted"], borderwidth=0)
    style.map("TNotebook.Tab",
              background=[("selected", COLORS["card"]), ("active", "#EDF5F7")],
              foreground=[("selected", COLORS["accent"]),
                          ("active", COLORS["text"])])

    style.configure("TSeparator", background=COLORS["border"])
    style.configure("TScrollbar", background="#D5E3E8", troughcolor=COLORS["bg"],
                    bordercolor=COLORS["bg"], arrowcolor=COLORS["muted"])
    style.configure("TLabelframe", background=COLORS["card"],
                    bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["card"],
                    foreground=COLORS["muted"], font=(family, 9, "bold"))

    # Индикаторы загрузки
    style.configure("Load.Horizontal.TProgressbar", troughcolor="#E8F0F3",
                    background=COLORS["accent"], bordercolor="#E8F0F3",
                    lightcolor=COLORS["accent"], darkcolor=COLORS["accent"],
                    thickness=8)
    style.configure("LoadWarn.Horizontal.TProgressbar", troughcolor="#E8F0F3",
                    background=COLORS["gold"], bordercolor="#E8F0F3",
                    lightcolor=COLORS["gold"], darkcolor=COLORS["gold"],
                    thickness=8)
    style.configure("LoadDanger.Horizontal.TProgressbar", troughcolor="#E8F0F3",
                    background=COLORS["danger"], bordercolor="#E8F0F3",
                    lightcolor=COLORS["danger"], darkcolor=COLORS["danger"],
                    thickness=8)
    return family


def font(size: int = 10, bold: bool = False, italic: bool = False) -> tuple:
    style = "bold" if bold and not italic else "italic" if italic and not bold else "bold italic" if bold and italic else "normal"
    return (FONT_FAMILY, size, style)


def make_button(parent: tk.Misc, text: str, command, kind: str = "primary",
                width: int | None = None, **kwargs) -> ttk.Button:
    style = {
        "primary": "Primary.TButton",
        "secondary": "Secondary.TButton",
        "danger": "Danger.TButton",
        "ghost": "Ghost.TButton",
        "link": "Link.TButton",
    }.get(kind, "Secondary.TButton")
    btn = ttk.Button(parent, text=text, command=command, style=style,
                     cursor="hand2", **kwargs)
    if width:
        btn.configure(width=width)
    return btn


def card(parent: tk.Misc, **kwargs) -> tk.Frame:
    frame = tk.Frame(parent, bg=COLORS["card"],
                     highlightbackground=COLORS["border"],
                     highlightthickness=1, bd=0, **kwargs)
    return frame


def separator(parent: tk.Misc, bg: str | None = None) -> tk.Frame:
    return tk.Frame(parent, bg=bg or COLORS["border"], height=1)
