"""
models/user.py
===============
OOP data model representing a row in the `users` table.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    """Plain data object mirroring the `users` table.

    Model classes in this project intentionally do NOT talk to the
    database themselves (that responsibility lives in the controllers).
    This keeps the MVC boundaries clean: Models = data shape,
    Controllers = business logic + persistence, Views = presentation.
    """

    user_id: Optional[int]
    full_name: str
    email: str
    phone: Optional[str]
    password_hash: str
    salt: str
    role: str
    security_question: Optional[str] = None
    security_answer_hash: Optional[str] = None
    profile_photo: Optional[str] = None
    failed_attempts: int = 0
    locked_until: Optional[str] = None
    is_active: bool = True
    loyalty_points: int = 0
    membership_level: str = "Bronze"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "User":
        """Build a `User` instance from a `sqlite3.Row` result."""
        return cls(
            user_id=row["user_id"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            password_hash=row["password_hash"],
            salt=row["salt"],
            role=row["role"],
            security_question=row["security_question"],
            security_answer_hash=row["security_answer_hash"],
            profile_photo=row["profile_photo"],
            failed_attempts=row["failed_attempts"],
            locked_until=row["locked_until"],
            is_active=bool(row["is_active"]),
            loyalty_points=row["loyalty_points"],
            membership_level=row["membership_level"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @property
    def is_admin(self) -> bool:
        return self.role == "Admin"

    @property
    def is_staff_or_above(self) -> bool:
        return self.role in ("Admin", "Manager", "Staff")
