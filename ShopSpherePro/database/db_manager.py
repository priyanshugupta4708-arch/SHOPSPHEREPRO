"""
database/db_manager.py
=======================
Singleton SQLite connection manager for ShopSphere Pro.

Responsibilities
----------------
* Open a single shared SQLite connection (with foreign keys enforced).
* Run the schema (`schema.sql`) on first launch - acts as an
  "auto migration" for a fresh database file.
* Seed sensible default data (an admin account, categories, settings)
  so the application is usable immediately after installation.
* Provide small convenience helpers (`execute`, `fetchone`, `fetchall`,
  `executemany`) used by every model/controller in the project so raw
  SQL boilerplate does not leak into business logic.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any, Iterable, Optional, Sequence

from config import DATABASE_PATH, SCHEMA_PATH, DEFAULT_GST_PERCENT, \
    DEFAULT_SHIPPING_CHARGE, FREE_SHIPPING_THRESHOLD, DEFAULT_CURRENCY, \
    DEFAULT_THEME
from services.security_service import SecurityService


class DatabaseManager:
    """Thread-safe-ish singleton wrapper around a single SQLite connection.

    CustomTkinter applications are single-threaded from the DB's point of
    view (all calls happen on the Tk main loop), so a single shared
    connection with `check_same_thread=False` is sufficient and keeps the
    implementation simple while still allowing background `after()` style
    callbacks to touch the database safely.
    """

    _instance: Optional["DatabaseManager"] = None

    def __new__(cls) -> "DatabaseManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._connection: sqlite3.Connection = sqlite3.connect(
            DATABASE_PATH, check_same_thread=False
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON;")
        self._bootstrap()
        self._initialized = True

    # ------------------------------------------------------------------ #
    # Bootstrap: schema + seed data
    # ------------------------------------------------------------------ #
    def _bootstrap(self) -> None:
        """Create tables if they do not exist and seed default data."""
        with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
            schema_sql = schema_file.read()
        self._connection.executescript(schema_sql)
        self._connection.commit()
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        """Populate the database with default settings, categories and an
        administrator account, but only if they do not already exist."""
        cursor = self._connection.cursor()

        # --- default settings -------------------------------------------------
        default_settings = {
            "currency": DEFAULT_CURRENCY,
            "gst_percent": str(DEFAULT_GST_PERCENT),
            "shipping_charge": str(DEFAULT_SHIPPING_CHARGE),
            "free_shipping_threshold": str(FREE_SHIPPING_THRESHOLD),
            "theme": DEFAULT_THEME,
            "language": "English",
            "store_name": "ShopSphere Pro",
            "auto_backup": "1",
        }
        for key, value in default_settings.items():
            cursor.execute(
                "INSERT OR IGNORE INTO settings (setting_key, setting_value) VALUES (?, ?)",
                (key, value),
            )

        # --- default categories -------------------------------------------------
        default_categories = [
            ("Electronics", "Phones, laptops, gadgets and accessories"),
            ("Fashion", "Men's and women's clothing, footwear"),
            ("Home & Kitchen", "Furniture, appliances, decor"),
            ("Beauty & Personal Care", "Cosmetics, grooming, wellness"),
            ("Sports & Fitness", "Sportswear, equipment, gym gear"),
            ("Books & Stationery", "Books, notebooks, office supplies"),
            ("Toys & Baby", "Toys, baby care, kids essentials"),
            ("Groceries", "Daily essentials and packaged food"),
        ]
        for name, description in default_categories:
            cursor.execute(
                "INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)",
                (name, description),
            )

        # --- default admin account ----------------------------------------------
        cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'Admin'")
        if cursor.fetchone()["cnt"] == 0:
            salt = SecurityService.generate_salt()
            password_hash = SecurityService.hash_password("Admin@123", salt)
            answer_hash = SecurityService.hash_password("blue", salt)
            cursor.execute(
                """INSERT INTO users
                   (full_name, email, phone, password_hash, salt, role,
                    security_question, security_answer_hash, is_active)
                   VALUES (?, ?, ?, ?, ?, 'Admin', ?, ?, 1)""",
                (
                    "System Administrator",
                    "admin@shopsphere.com",
                    "9999999999",
                    password_hash,
                    salt,
                    "What is your favourite colour?",
                    answer_hash,
                ),
            )

        # --- default coupons ------------------------------------------------------
        cursor.execute("SELECT COUNT(*) AS cnt FROM coupons")
        if cursor.fetchone()["cnt"] == 0:
            cursor.executemany(
                """INSERT INTO coupons
                   (code, description, discount_type, discount_value,
                    min_order_value, max_uses, is_active)
                   VALUES (?, ?, ?, ?, ?, ?, 1)""",
                [
                    ("WELCOME10", "10% off on your first order", "Percent", 10, 500, 1000),
                    ("FLAT100", "Flat \u20b9100 off on orders above \u20b91000", "Flat", 100, 1000, 500),
                    ("FESTIVE20", "Festival season 20% off", "Percent", 20, 1500, 300),
                ],
            )

        self._connection.commit()

    # ------------------------------------------------------------------ #
    # Public data-access helpers
    # ------------------------------------------------------------------ #
    @property
    def connection(self) -> sqlite3.Connection:
        return self._connection

    def execute(self, query: str, params: Sequence[Any] = ()) -> sqlite3.Cursor:
        """Execute a single INSERT/UPDATE/DELETE/DDL statement and commit."""
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        self._connection.commit()
        return cursor

    def executemany(self, query: str, seq_of_params: Iterable[Sequence[Any]]) -> sqlite3.Cursor:
        cursor = self._connection.cursor()
        cursor.executemany(query, seq_of_params)
        self._connection.commit()
        return cursor

    def fetchone(self, query: str, params: Sequence[Any] = ()) -> Optional[sqlite3.Row]:
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()

    def fetchall(self, query: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()

    def last_insert_id(self, cursor: sqlite3.Cursor) -> int:
        return int(cursor.lastrowid)

    def backup_database(self, destination_path: str) -> None:
        """Create a full backup of the live database to `destination_path`."""
        dest_conn = sqlite3.connect(destination_path)
        with dest_conn:
            self._connection.backup(dest_conn)
        dest_conn.close()

    def restore_database(self, source_path: str) -> None:
        """Restore the live database from a previously created backup file."""
        if not os.path.exists(source_path):
            raise FileNotFoundError(f"Backup file not found: {source_path}")
        source_conn = sqlite3.connect(source_path)
        with self._connection:
            source_conn.backup(self._connection)
        source_conn.close()

    def close(self) -> None:
        self._connection.close()


# A single, module-level instance used everywhere in the app.
db_manager = DatabaseManager()
