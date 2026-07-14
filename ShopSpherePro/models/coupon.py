"""
models/coupon.py
=================
Data model for a discount coupon / gift voucher.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class Coupon:
    coupon_id: Optional[int]
    code: str
    description: Optional[str]
    discount_type: str  # 'Percent' or 'Flat'
    discount_value: float
    min_order_value: float
    max_uses: int
    used_count: int
    valid_from: Optional[str]
    valid_until: Optional[str]
    is_active: bool

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Coupon":
        return cls(
            coupon_id=row["coupon_id"],
            code=row["code"],
            description=row["description"],
            discount_type=row["discount_type"],
            discount_value=row["discount_value"],
            min_order_value=row["min_order_value"],
            max_uses=row["max_uses"],
            used_count=row["used_count"],
            valid_from=row["valid_from"],
            valid_until=row["valid_until"],
            is_active=bool(row["is_active"]),
        )

    def calculate_discount(self, subtotal: float) -> float:
        """Return the discount amount this coupon grants for `subtotal`."""
        if subtotal < self.min_order_value:
            return 0.0
        if self.discount_type == "Percent":
            return round(subtotal * (self.discount_value / 100), 2)
        return min(self.discount_value, subtotal)

    @property
    def is_exhausted(self) -> bool:
        return self.used_count >= self.max_uses
