"""
models/order.py
================
Data models for orders and their line items.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class OrderItem:
    order_item_id: Optional[int]
    order_id: int
    product_id: int
    product_name: str
    unit_price: float
    quantity: int
    line_total: float

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "OrderItem":
        return cls(
            order_item_id=row["order_item_id"],
            order_id=row["order_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            unit_price=row["unit_price"],
            quantity=row["quantity"],
            line_total=row["line_total"],
        )


@dataclass
class Order:
    order_id: Optional[int]
    order_number: str
    user_id: int
    billing_address: str
    shipping_address: str
    delivery_method: str
    payment_method: str
    subtotal: float
    discount_amount: float
    coupon_code: Optional[str]
    gst_amount: float
    shipping_charge: float
    total_amount: float
    status: str
    placed_at: Optional[str] = None
    updated_at: Optional[str] = None
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    items: list[OrderItem] = field(default_factory=list)

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Order":
        keys = row.keys()
        return cls(
            order_id=row["order_id"],
            order_number=row["order_number"],
            user_id=row["user_id"],
            billing_address=row["billing_address"],
            shipping_address=row["shipping_address"],
            delivery_method=row["delivery_method"],
            payment_method=row["payment_method"],
            subtotal=row["subtotal"],
            discount_amount=row["discount_amount"],
            coupon_code=row["coupon_code"],
            gst_amount=row["gst_amount"],
            shipping_charge=row["shipping_charge"],
            total_amount=row["total_amount"],
            status=row["status"],
            placed_at=row["placed_at"],
            updated_at=row["updated_at"],
            customer_name=row["customer_name"] if "customer_name" in keys else None,
            customer_email=row["customer_email"] if "customer_email" in keys else None,
        )
