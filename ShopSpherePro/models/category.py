"""
models/category.py
===================
Data model for a product category.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class Category:
    category_id: Optional[int]
    name: str
    description: Optional[str]
    is_active: bool
    product_count: int = 0

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Category":
        keys = row.keys()
        return cls(
            category_id=row["category_id"],
            name=row["name"],
            description=row["description"],
            is_active=bool(row["is_active"]),
            product_count=row["product_count"] if "product_count" in keys else 0,
        )
