"""
models/product.py
==================
OOP data model representing a row in the `products` table, plus small
computed convenience properties used heavily by the UI layer.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class Product:
    """Plain data object mirroring the `products` table."""

    product_id: Optional[int]
    sku: str
    barcode: Optional[str]
    name: str
    description: Optional[str]
    category_id: Optional[int]
    brand: Optional[str]
    color: Optional[str]
    size: Optional[str]
    price: float
    cost_price: float
    discount_percent: float
    stock_quantity: int
    reorder_level: int
    rating: float
    rating_count: int
    is_featured: bool
    is_trending: bool
    is_active: bool
    supplier_id: Optional[int]
    category_name: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Product":
        keys = row.keys()
        return cls(
            product_id=row["product_id"],
            sku=row["sku"],
            barcode=row["barcode"],
            name=row["name"],
            description=row["description"],
            category_id=row["category_id"],
            brand=row["brand"],
            color=row["color"],
            size=row["size"],
            price=row["price"],
            cost_price=row["cost_price"],
            discount_percent=row["discount_percent"],
            stock_quantity=row["stock_quantity"],
            reorder_level=row["reorder_level"],
            rating=row["rating"],
            rating_count=row["rating_count"],
            is_featured=bool(row["is_featured"]),
            is_trending=bool(row["is_trending"]),
            is_active=bool(row["is_active"]),
            supplier_id=row["supplier_id"],
            category_name=row["category_name"] if "category_name" in keys else None,
            created_at=row["created_at"] if "created_at" in keys else None,
            updated_at=row["updated_at"] if "updated_at" in keys else None,
        )

    # ------------------------------------------------------------------ #
    # Computed properties
    # ------------------------------------------------------------------ #
    @property
    def discounted_price(self) -> float:
        """Final selling price after applying `discount_percent`."""
        return round(self.price * (1 - self.discount_percent / 100), 2)

    @property
    def is_out_of_stock(self) -> bool:
        return self.stock_quantity <= 0

    @property
    def is_low_stock(self) -> bool:
        return 0 < self.stock_quantity <= self.reorder_level

    @property
    def profit_margin(self) -> float:
        if self.price <= 0:
            return 0.0
        return round(((self.price - self.cost_price) / self.price) * 100, 2)

    @property
    def stock_badge(self) -> str:
        if self.is_out_of_stock:
            return "Out of Stock"
        if self.is_low_stock:
            return "Low Stock"
        return "In Stock"
