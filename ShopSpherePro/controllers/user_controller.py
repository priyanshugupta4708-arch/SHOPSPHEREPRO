"""
controllers/user_controller.py
===============================
Admin-facing management of internal user accounts (Admin / Manager /
Staff) - separate from `CustomerController`, which deals with the
`Customer` role. Also exposes the activity/audit log reader used by
the Admin Panel.
"""

from __future__ import annotations

from typing import Optional

from database.db_manager import db_manager
from models.user import User
from services.security_service import SecurityService


class UserController:
    """CRUD for internal (non-customer) staff accounts."""

    @staticmethod
    def get_staff_users() -> list[User]:
        rows = db_manager.fetchall(
            "SELECT * FROM users WHERE role != 'Customer' ORDER BY role ASC, full_name ASC"
        )
        return [User.from_row(row) for row in rows]

    @staticmethod
    def get_by_id(user_id: int) -> Optional[User]:
        row = db_manager.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return User.from_row(row) if row else None

    @staticmethod
    def create_staff(full_name: str, email: str, phone: str, password: str, role: str) -> int:
        salt = SecurityService.generate_salt()
        password_hash = SecurityService.hash_password(password, salt)
        cursor = db_manager.execute(
            """INSERT INTO users (full_name, email, phone, password_hash, salt, role, is_active)
               VALUES (?, ?, ?, ?, ?, ?, 1)""",
            (full_name.strip(), email.strip().lower(), phone.strip(), password_hash, salt, role),
        )
        return db_manager.last_insert_id(cursor)

    @staticmethod
    def update_role(user_id: int, role: str) -> None:
        db_manager.execute(
            "UPDATE users SET role = ?, updated_at = datetime('now') WHERE user_id = ?", (role, user_id)
        )

    @staticmethod
    def set_active(user_id: int, is_active: bool) -> None:
        db_manager.execute(
            "UPDATE users SET is_active = ?, updated_at = datetime('now') WHERE user_id = ?",
            (int(is_active), user_id),
        )

    @staticmethod
    def delete_user(user_id: int) -> None:
        db_manager.execute("DELETE FROM users WHERE user_id = ?", (user_id,))


class AuditController:
    """Read access to the `activity_logs` table."""

    @staticmethod
    def get_logs(limit: int = 200) -> list[dict]:
        rows = db_manager.fetchall(
            """SELECT al.*, u.full_name, u.email
               FROM activity_logs al
               LEFT JOIN users u ON u.user_id = al.user_id
               ORDER BY al.created_at DESC
               LIMIT ?""",
            (limit,),
        )
        return [dict(row) for row in rows]

    @staticmethod
    def log(user_id: Optional[int], action: str, details: str = "") -> None:
        db_manager.execute(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, ?, ?)",
            (user_id, action, details),
        )
