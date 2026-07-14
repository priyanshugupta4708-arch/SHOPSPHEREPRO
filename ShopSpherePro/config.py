"""
config.py
=========
Central configuration module for ShopSphere Pro.

Holds filesystem paths, application constants, default settings and
theme colour palettes used throughout the application. Keeping these
values in a single module avoids "magic numbers/strings" scattered
across the codebase and makes the app easy to re-brand or re-configure.
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------------- #
# Base paths
# --------------------------------------------------------------------------- #
BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
DATABASE_DIR: str = os.path.join(BASE_DIR, "database")
DATABASE_PATH: str = os.path.join(DATABASE_DIR, "shopsphere.db")
SCHEMA_PATH: str = os.path.join(DATABASE_DIR, "schema.sql")

ASSETS_DIR: str = os.path.join(BASE_DIR, "assets")
ICONS_DIR: str = os.path.join(ASSETS_DIR, "icons")
IMAGES_DIR: str = os.path.join(ASSETS_DIR, "images")

EXPORTS_DIR: str = os.path.join(BASE_DIR, "exports")
REPORTS_DIR: str = os.path.join(BASE_DIR, "reports")
LOGS_DIR: str = os.path.join(BASE_DIR, "logs")
LOG_FILE: str = os.path.join(LOGS_DIR, "app.log")
SESSION_FILE: str = os.path.join(BASE_DIR, "session.json")
REMEMBER_ME_FILE: str = os.path.join(BASE_DIR, "remember_me.json")

for _directory in (DATABASE_DIR, ASSETS_DIR, ICONS_DIR, IMAGES_DIR,
                    EXPORTS_DIR, REPORTS_DIR, LOGS_DIR):
    os.makedirs(_directory, exist_ok=True)

# --------------------------------------------------------------------------- #
# Application meta information
# --------------------------------------------------------------------------- #
APP_NAME: str = "ShopSphere Pro"
APP_SUBTITLE: str = "Enterprise E-Commerce Management System"
APP_VERSION: str = "1.0.0"
APP_AUTHOR: str = "ShopSphere Technologies"

WINDOW_WIDTH: int = 1366
WINDOW_HEIGHT: int = 800
WINDOW_MIN_WIDTH: int = 1100
WINDOW_MIN_HEIGHT: int = 650

# --------------------------------------------------------------------------- #
# Security / session settings
# --------------------------------------------------------------------------- #
MAX_LOGIN_ATTEMPTS: int = 5
ACCOUNT_LOCK_MINUTES: int = 15
SESSION_TIMEOUT_MINUTES: int = 30
PASSWORD_MIN_LENGTH: int = 8
PBKDF2_ITERATIONS: int = 200_000

# --------------------------------------------------------------------------- #
# Business settings (editable at runtime through Settings screen, these
# are just factory defaults seeded into the `settings` table)
# --------------------------------------------------------------------------- #
DEFAULT_CURRENCY: str = "INR"
CURRENCY_SYMBOL: str = "\u20b9"
DEFAULT_GST_PERCENT: float = 18.0
DEFAULT_SHIPPING_CHARGE: float = 49.0
FREE_SHIPPING_THRESHOLD: float = 999.0
LOW_STOCK_THRESHOLD: int = 10

ORDER_STATUSES: tuple[str, ...] = (
    "Pending", "Packed", "Shipped", "Delivered", "Cancelled", "Returned", "Refunded",
)

PAYMENT_METHODS: tuple[str, ...] = (
    "Cash on Delivery", "UPI", "Debit Card", "Credit Card", "Net Banking", "Wallet",
)

USER_ROLES: tuple[str, ...] = ("Admin", "Manager", "Staff", "Customer")

# --------------------------------------------------------------------------- #
# Theme palettes
# --------------------------------------------------------------------------- #
THEMES: dict[str, dict[str, str]] = {
    "Dark": {
        "mode": "Dark",
        "primary": "#4F8CFF",
        "primary_hover": "#3A6FE0",
        "sidebar": "#161B22",
        "background": "#0D1117",
        "surface": "#1B212B",
        "surface_alt": "#232A35",
        "text": "#E6E6E6",
        "text_muted": "#9BA3AF",
        "success": "#2ECC71",
        "danger": "#E74C3C",
        "warning": "#F1C40F",
    },
    "Light": {
        "mode": "Light",
        "primary": "#3E6BFF",
        "primary_hover": "#2C4FE0",
        "sidebar": "#F4F6FA",
        "background": "#FFFFFF",
        "surface": "#F7F9FC",
        "surface_alt": "#EEF1F8",
        "text": "#1B1F27",
        "text_muted": "#6B7280",
        "success": "#22A65A",
        "danger": "#D64545",
        "warning": "#D69E2E",
    },
    "Blue": {
        "mode": "Dark",
        "primary": "#1E88E5",
        "primary_hover": "#1565C0",
        "sidebar": "#0B1E33",
        "background": "#0A1929",
        "surface": "#122A44",
        "surface_alt": "#173453",
        "text": "#E8F1FB",
        "text_muted": "#9FB8D1",
        "success": "#26A69A",
        "danger": "#EF5350",
        "warning": "#FFB300",
    },
    "Green": {
        "mode": "Dark",
        "primary": "#2ECC71",
        "primary_hover": "#25A25A",
        "sidebar": "#0F2419",
        "background": "#0B1D13",
        "surface": "#132A1D",
        "surface_alt": "#193523",
        "text": "#E5F5EA",
        "text_muted": "#9BC2A9",
        "success": "#2ECC71",
        "danger": "#E74C3C",
        "warning": "#F1C40F",
    },
    "Red": {
        "mode": "Dark",
        "primary": "#E74C3C",
        "primary_hover": "#C0392B",
        "sidebar": "#280E0E",
        "background": "#1C0A0A",
        "surface": "#2A1212",
        "surface_alt": "#331616",
        "text": "#F8E8E8",
        "text_muted": "#CBA0A0",
        "success": "#2ECC71",
        "danger": "#E74C3C",
        "warning": "#F1C40F",
    },
}

DEFAULT_THEME: str = "Dark"

FONT_FAMILY: str = "Segoe UI"
FONT_FAMILY_MONO: str = "Consolas"
