"""
models/cart.py
===============
Data model for a single cart line item, joined with product details for
convenient rendering in the cart view.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class CartItem:
    cart_item_id: int
    user_id: int
    product_id: int
    quantity: int
    saved_for_later: bool
    product_name: str
    price: float
    discount_percent: float
    stock_quantity: int
    image_path: str | None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "CartItem":
        return cls(
            cart_item_id=row["cart_item_id"],
            user_id=row["user_id"],
            product_id=row["product_id"],
            quantity=row["quantity"],
            saved_for_later=bool(row["saved_for_later"]),
            product_name=row["name"],
            price=row["price"],
            discount_percent=row["discount_percent"],
            stock_quantity=row["stock_quantity"],
            image_path=row["image_path"] if "image_path" in row.keys() else None,
        )

    @property
    def unit_price(self) -> float:
        return round(self.price * (1 - self.discount_percent / 100), 2)

    @property
    def line_total(self) -> float:
        return round(self.unit_price * self.quantity, 2)
