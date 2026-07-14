"""
models/customer.py
===================
Data model for a customer-facing view of a `users` row, enriched with
purchase statistics gathered by the controller layer (total orders,
total spend etc.) - these are NOT columns on the table, they are
computed on demand, hence the plain (non-frozen) dataclass with
default values.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class Customer:
    user_id: int
    full_name: str
    email: str
    phone: Optional[str]
    profile_photo: Optional[str]
    loyalty_points: int
    membership_level: str
    created_at: Optional[str]
    is_active: bool
    total_orders: int = 0
    total_spend: float = 0.0

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Customer":
        keys = row.keys()
        return cls(
            user_id=row["user_id"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            profile_photo=row["profile_photo"],
            loyalty_points=row["loyalty_points"],
            membership_level=row["membership_level"],
            created_at=row["created_at"],
            is_active=bool(row["is_active"]),
            total_orders=row["total_orders"] if "total_orders" in keys else 0,
            total_spend=row["total_spend"] if "total_spend" in keys else 0.0,
        )
