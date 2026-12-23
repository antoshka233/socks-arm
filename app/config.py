# -*- coding: utf-8 -*-
"""Общие настройки приложения."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "АРМ «Бюро находок»"
APP_SHORT = "Бюро находок"
APP_VERSION = "1.1.0"
APP_SUBTITLE = "Учёт забытых носков и заявок гостей"

FROZEN = bool(getattr(sys, "frozen", False))
BASE_DIR = Path(__file__).resolve().parent.parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))

if FROZEN:
    _exe_dir = Path(sys.executable).resolve().parent
    try:
        _data = _exe_dir / "data"
        _data.mkdir(parents=True, exist_ok=True)
        _probe = _data / ".write_test"
        _probe.write_text("ok", encoding="utf-8")
        _probe.unlink()
        DATA_DIR = _data
        LOG_DIR = _exe_dir / "logs"
        LOG_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        _root = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SocksFinder"
        DATA_DIR = _root / "data"
        LOG_DIR = _root / "logs"
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LOG_DIR.mkdir(parents=True, exist_ok=True)
else:
    DATA_DIR = BASE_DIR / "data"
    LOG_DIR = BASE_DIR / "logs"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "socks.db"
SCHEMA_PATH = RESOURCE_DIR / "db" / "schema.sql"
SEED_PATH = RESOURCE_DIR / "db" / "seed.sql"
LOG_PATH = LOG_DIR / "app.log"
ASSETS_DIR = RESOURCE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "app.ico"

DATE_FMT = "%d.%m.%Y"
SQL_DATE_FMT = "%Y-%m-%d"

# Срок хранения находки и контрольный срок для проблемного отчёта, дней
STORAGE_DAYS = 90
PROBLEM_DAYS = 60
# Минимальный рейтинг совпадения заявки с находкой, %
MATCH_THRESHOLD = 70

FINDING_STATUSES = (
    "зарегистрирована",
    "на обработке",
    "на хранении",
    "забронирована",
    "выдана",
    "утилизирована",
)

CLAIM_STATUSES = (
    "новая",
    "на проверке",
    "подтверждена",
    "отклонена",
    "выдана",
)

STATUS_COLORS = {
    "зарегистрирована": "#2F6F8F",
    "на обработке": "#B7791F",
    "на хранении": "#0E7490",
    "забронирована": "#7A5AA6",
    "выдана": "#64757F",
    "утилизирована": "#8A5A44",
}

STATUS_BG = {
    "зарегистрирована": "#E6F1F6",
    "на обработке": "#FBF1DC",
    "на хранении": "#E0F2F6",
    "забронирована": "#EFE8F7",
    "выдана": "#EEF2F4",
    "утилизирована": "#F3E8E2",
}

CLAIM_STATUS_COLORS = {
    "новая": "#2F6F8F",
    "на проверке": "#B7791F",
    "подтверждена": "#0E7490",
    "отклонена": "#B24A3F",
    "выдана": "#64757F",
}

CLAIM_STATUS_BG = {
    "новая": "#E6F1F6",
    "на проверке": "#FBF1DC",
    "подтверждена": "#E0F2F6",
    "отклонена": "#F8E7E4",
    "выдана": "#EEF2F4",
}

PROCESSING_STATUS_COLORS = {
    "запланирована": "#2F6F8F",
    "выполнена": "#0E7490",
    "отменена": "#B24A3F",
}

FINDING_TRANSITIONS = {
    "зарегистрирована": ("на обработке",),
    "на обработке": ("на хранении",),
    "на хранении": ("забронирована", "утилизирована"),
    "забронирована": ("выдана", "на хранении"),
    "выдана": (),
    "утилизирована": (),
}

CLAIM_TRANSITIONS = {
    "новая": ("на проверке", "отклонена"),
    "на проверке": ("подтверждена", "отклонена"),
    "подтверждена": ("выдана", "отклонена"),
    "отклонена": (),
    "выдана": (),
}

COLORS = ("чёрный", "белый", "серый", "синий", "красный",
          "зелёный", "бежевый", "пёстрый")
MATERIALS = ("хлопок", "шерсть", "синтетика", "смесовая", "бамбук")
PATTERNS = ("однотонный", "полосатый", "клетчатый", "рисунок", "надпись")
CONDITIONS = ("новый", "хороший", "удовлетворительный", "повреждён")
LOCATION_TYPES = ("номер", "прачечная", "бассейн", "спортзал",
                  "ресепшен", "трансфер", "ресторан")
OPERATIONS = ("стирка", "дезинфекция", "сушка", "фотографирование",
              "ремонт", "утилизация")
DELIVERY_METHODS = ("на ресепшен", "курьер", "почта")

# Автоматический комплект обработки при регистрации находки:
# (операция, срок выполнения в днях от даты находки)
AUTO_OPERATIONS = (
    ("стирка", 1),
    ("дезинфекция", 1),
    ("сушка", 2),
    ("фотографирование", 2),
)


def match_category(value: float | int | None) -> str:
    """Качественная оценка рейтинга совпадения."""
    value = value or 0
    if value >= 90:
        return "точное"
    if value >= 70:
        return "вероятное"
    return "слабое"


def match_color(value: float | int | None) -> str:
    return {
        "точное": "#0E7490",
        "вероятное": "#B7791F",
        "слабое": "#B24A3F",
    }[match_category(value)]
