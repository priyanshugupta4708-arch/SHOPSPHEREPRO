"""
controllers/settings_controller.py
===================================
Reads and writes the simple key/value `settings` table (currency, GST
rate, theme, language, shipping charge, auto backup toggle, etc.) and
wraps the database backup/restore operations.
"""

from __future__ import annotations

import os
from datetime import datetime

from config import EXPORTS_DIR
from database.db_manager import db_manager


class SettingsController:
    """Application-wide settings persisted in the `settings` table."""

    @staticmethod
    def get(key: str, default: str = "") -> str:
        row = db_manager.fetchone("SELECT setting_value FROM settings WHERE setting_key = ?", (key,))
        return row["setting_value"] if row else default

    @staticmethod
    def get_all() -> dict[str, str]:
        rows = db_manager.fetchall("SELECT setting_key, setting_value FROM settings")
        return {row["setting_key"]: row["setting_value"] for row in rows}

    @staticmethod
    def set(key: str, value: str) -> None:
        db_manager.execute(
            """INSERT INTO settings (setting_key, setting_value) VALUES (?, ?)
               ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value""",
            (key, str(value)),
        )

    @staticmethod
    def set_many(values: dict[str, str]) -> None:
        for key, value in values.items():
            SettingsController.set(key, value)

    @staticmethod
    def get_float(key: str, default: float = 0.0) -> float:
        try:
            return float(SettingsController.get(key, str(default)))
        except ValueError:
            return default

    # ------------------------------------------------------------------ #
    # Backup / restore
    # ------------------------------------------------------------------ #
    @staticmethod
    def backup_database() -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(EXPORTS_DIR, f"shopsphere_backup_{timestamp}.db")
        db_manager.backup_database(backup_path)
        return backup_path

    @staticmethod
    def restore_database(source_path: str) -> None:
        db_manager.restore_database(source_path)
