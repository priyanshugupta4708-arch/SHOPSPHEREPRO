"""
controllers/catalog_controller.py
==================================
Business logic for catalogue-adjacent entities: categories and coupons.
Grouped together because both are small, admin-managed reference
tables that products and orders relate to.
"""

from __future__ import annotations

from typing import Optional

from database.db_manager import db_manager
from models.category import Category
from models.coupon import Coupon
from utils.helpers import generate_coupon_code


class CategoryController:
    """CRUD for product categories."""

    @staticmethod
    def get_all(active_only: bool = False) -> list[Category]:
        query = """
            SELECT c.*, COUNT(p.product_id) AS product_count
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.category_id
        """
        if active_only:
            query += " WHERE c.is_active = 1"
        query += " GROUP BY c.category_id ORDER BY c.name ASC"
        rows = db_manager.fetchall(query)
        return [Category.from_row(row) for row in rows]

    @staticmethod
    def get_by_id(category_id: int) -> Optional[Category]:
        row = db_manager.fetchone("SELECT * FROM categories WHERE category_id = ?", (category_id,))
        return Category.from_row(row) if row else None

    @staticmethod
    def create(name: str, description: str = "") -> int:
        cursor = db_manager.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)", (name.strip(), description.strip())
        )
        return db_manager.last_insert_id(cursor)

    @staticmethod
    def update(category_id: int, name: str, description: str, is_active: bool) -> None:
        db_manager.execute(
            "UPDATE categories SET name = ?, description = ?, is_active = ? WHERE category_id = ?",
            (name.strip(), description.strip(), int(is_active), category_id),
        )

    @staticmethod
    def delete(category_id: int) -> None:
        db_manager.execute("DELETE FROM categories WHERE category_id = ?", (category_id,))


class CouponController:
    """CRUD + generation for discount coupons."""

    @staticmethod
    def get_all() -> list[Coupon]:
        rows = db_manager.fetchall("SELECT * FROM coupons ORDER BY coupon_id DESC")
        return [Coupon.from_row(row) for row in rows]

    @staticmethod
    def create(data: dict) -> int:
        code = data.get("code", "").strip().upper() or generate_coupon_code()
        cursor = db_manager.execute(
            """INSERT INTO coupons
               (code, description, discount_type, discount_value, min_order_value,
                max_uses, valid_from, valid_until, is_active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                code, data.get("description", ""), data.get("discount_type", "Percent"),
                float(data.get("discount_value", 0)), float(data.get("min_order_value", 0)),
                int(data.get("max_uses", 100)), data.get("valid_from"), data.get("valid_until"),
                int(bool(data.get("is_active", True))),
            ),
        )
        return db_manager.last_insert_id(cursor)

    @staticmethod
    def update(coupon_id: int, data: dict) -> None:
        db_manager.execute(
            """UPDATE coupons SET description = ?, discount_type = ?, discount_value = ?,
               min_order_value = ?, max_uses = ?, valid_from = ?, valid_until = ?, is_active = ?
               WHERE coupon_id = ?""",
            (
                data.get("description", ""), data.get("discount_type", "Percent"),
                float(data.get("discount_value", 0)), float(data.get("min_order_value", 0)),
                int(data.get("max_uses", 100)), data.get("valid_from"), data.get("valid_until"),
                int(bool(data.get("is_active", True))), coupon_id,
            ),
        )

    @staticmethod
    def delete(coupon_id: int) -> None:
        db_manager.execute("DELETE FROM coupons WHERE coupon_id = ?", (coupon_id,))
