"""
controllers/product_controller.py
==================================
Business logic and persistence for products: CRUD, search/filter,
image attachment, stock badges, featured/trending flags and barcode
generation.
"""

from __future__ import annotations

from typing import Optional

from database.db_manager import db_manager
from models.product import Product
from utils.helpers import generate_sku, generate_barcode_number


_BASE_SELECT = """
    SELECT p.*, c.name AS category_name
    FROM products p
    LEFT JOIN categories c ON c.category_id = p.category_id
"""


class ProductController:
    """CRUD + search operations for the `products` table."""

    # ------------------------------------------------------------------ #
    # Create
    # ------------------------------------------------------------------ #
    @staticmethod
    def create_product(data: dict) -> int:
        category_row = None
        if data.get("category_id"):
            category_row = db_manager.fetchone(
                "SELECT name FROM categories WHERE category_id = ?", (data["category_id"],)
            )
        category_name = category_row["name"] if category_row else "GEN"

        sku = data.get("sku") or generate_sku(data["name"], category_name)
        barcode = data.get("barcode") or generate_barcode_number()

        cursor = db_manager.execute(
            """INSERT INTO products
               (sku, barcode, name, description, category_id, brand, color, size,
                price, cost_price, discount_percent, stock_quantity, reorder_level,
                is_featured, is_trending, is_active, supplier_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sku, barcode, data["name"], data.get("description", ""),
                data.get("category_id"), data.get("brand", ""), data.get("color", ""),
                data.get("size", ""), float(data.get("price", 0)), float(data.get("cost_price", 0)),
                float(data.get("discount_percent", 0)), int(data.get("stock_quantity", 0)),
                int(data.get("reorder_level", 10)), int(bool(data.get("is_featured", False))),
                int(bool(data.get("is_trending", False))), int(bool(data.get("is_active", True))),
                data.get("supplier_id"),
            ),
        )
        product_id = db_manager.last_insert_id(cursor)

        for index, image_path in enumerate(data.get("images", [])):
            db_manager.execute(
                "INSERT INTO product_images (product_id, image_path, is_primary) VALUES (?, ?, ?)",
                (product_id, image_path, 1 if index == 0 else 0),
            )

        if data.get("stock_quantity", 0):
            db_manager.execute(
                """INSERT INTO stock_movements (product_id, movement_type, quantity, reason, reference)
                   VALUES (?, 'IN', ?, 'Initial stock', 'PRODUCT_CREATE')""",
                (product_id, int(data.get("stock_quantity", 0))),
            )
        return product_id

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_by_id(product_id: int) -> Optional[Product]:
        row = db_manager.fetchone(f"{_BASE_SELECT} WHERE p.product_id = ?", (product_id,))
        return Product.from_row(row) if row else None

    @staticmethod
    def get_all(active_only: bool = False) -> list[Product]:
        query = _BASE_SELECT
        if active_only:
            query += " WHERE p.is_active = 1"
        query += " ORDER BY p.created_at DESC"
        rows = db_manager.fetchall(query)
        return [Product.from_row(row) for row in rows]

    @staticmethod
    def search(
        keyword: str = "",
        category_id: Optional[int] = None,
        brand: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock_only: bool = False,
        sort_by: str = "newest",
    ) -> list[Product]:
        query = _BASE_SELECT + " WHERE 1 = 1"
        params: list = []

        if keyword:
            query += " AND (p.name LIKE ? OR p.sku LIKE ? OR p.brand LIKE ? OR p.barcode LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like, like, like])
        if category_id:
            query += " AND p.category_id = ?"
            params.append(category_id)
        if brand:
            query += " AND p.brand = ?"
            params.append(brand)
        if min_price is not None:
            query += " AND p.price >= ?"
            params.append(min_price)
        if max_price is not None:
            query += " AND p.price <= ?"
            params.append(max_price)
        if in_stock_only:
            query += " AND p.stock_quantity > 0"

        sort_map = {
            "newest": "p.created_at DESC",
            "oldest": "p.created_at ASC",
            "price_low_high": "p.price ASC",
            "price_high_low": "p.price DESC",
            "rating": "p.rating DESC",
            "popularity": "p.rating_count DESC",
            "alphabetical": "p.name ASC",
        }
        query += f" ORDER BY {sort_map.get(sort_by, 'p.created_at DESC')}"

        rows = db_manager.fetchall(query, params)
        return [Product.from_row(row) for row in rows]

    @staticmethod
    def get_featured(limit: int = 10) -> list[Product]:
        rows = db_manager.fetchall(
            f"{_BASE_SELECT} WHERE p.is_featured = 1 AND p.is_active = 1 LIMIT ?", (limit,)
        )
        return [Product.from_row(row) for row in rows]

    @staticmethod
    def get_trending(limit: int = 10) -> list[Product]:
        rows = db_manager.fetchall(
            f"{_BASE_SELECT} WHERE p.is_trending = 1 AND p.is_active = 1 LIMIT ?", (limit,)
        )
        return [Product.from_row(row) for row in rows]

    @staticmethod
    def get_low_stock(limit: int = 20) -> list[Product]:
        rows = db_manager.fetchall(
            f"{_BASE_SELECT} WHERE p.stock_quantity <= p.reorder_level AND p.stock_quantity > 0 "
            f"AND p.is_active = 1 ORDER BY p.stock_quantity ASC LIMIT ?",
            (limit,),
        )
        return [Product.from_row(row) for row in rows]

    @staticmethod
    def get_images(product_id: int) -> list[str]:
        rows = db_manager.fetchall(
            "SELECT image_path FROM product_images WHERE product_id = ? ORDER BY is_primary DESC",
            (product_id,),
        )
        return [row["image_path"] for row in rows]

    @staticmethod
    def get_all_brands() -> list[str]:
        rows = db_manager.fetchall(
            "SELECT DISTINCT brand FROM products WHERE brand IS NOT NULL AND brand != '' ORDER BY brand"
        )
        return [row["brand"] for row in rows]

    # ------------------------------------------------------------------ #
    # Update
    # ------------------------------------------------------------------ #
    @staticmethod
    def update_product(product_id: int, data: dict) -> None:
        db_manager.execute(
            """UPDATE products SET
               name = ?, description = ?, category_id = ?, brand = ?, color = ?, size = ?,
               price = ?, cost_price = ?, discount_percent = ?, reorder_level = ?,
               is_featured = ?, is_trending = ?, is_active = ?, supplier_id = ?,
               updated_at = datetime('now')
               WHERE product_id = ?""",
            (
                data["name"], data.get("description", ""), data.get("category_id"),
                data.get("brand", ""), data.get("color", ""), data.get("size", ""),
                float(data.get("price", 0)), float(data.get("cost_price", 0)),
                float(data.get("discount_percent", 0)), int(data.get("reorder_level", 10)),
                int(bool(data.get("is_featured", False))), int(bool(data.get("is_trending", False))),
                int(bool(data.get("is_active", True))), data.get("supplier_id"), product_id,
            ),
        )
        if "new_images" in data and data["new_images"]:
            for image_path in data["new_images"]:
                db_manager.execute(
                    "INSERT INTO product_images (product_id, image_path, is_primary) VALUES (?, ?, 0)",
                    (product_id, image_path),
                )

    @staticmethod
    def adjust_rating(product_id: int, new_rating: int) -> None:
        row = db_manager.fetchone(
            "SELECT rating, rating_count FROM products WHERE product_id = ?", (product_id,)
        )
        if row is None:
            return
        old_total = row["rating"] * row["rating_count"]
        new_count = row["rating_count"] + 1
        new_average = round((old_total + new_rating) / new_count, 2)
        db_manager.execute(
            "UPDATE products SET rating = ?, rating_count = ? WHERE product_id = ?",
            (new_average, new_count, product_id),
        )

    # ------------------------------------------------------------------ #
    # Delete
    # ------------------------------------------------------------------ #
    @staticmethod
    def delete_product(product_id: int) -> None:
        db_manager.execute("DELETE FROM products WHERE product_id = ?", (product_id,))

    @staticmethod
    def deactivate_product(product_id: int) -> None:
        db_manager.execute(
            "UPDATE products SET is_active = 0, updated_at = datetime('now') WHERE product_id = ?",
            (product_id,),
        )

    # ------------------------------------------------------------------ #
    # Counters
    # ------------------------------------------------------------------ #
    @staticmethod
    def count_all() -> int:
        row = db_manager.fetchone("SELECT COUNT(*) AS cnt FROM products")
        return row["cnt"] if row else 0

    @staticmethod
    def count_low_stock() -> int:
        row = db_manager.fetchone(
            "SELECT COUNT(*) AS cnt FROM products WHERE stock_quantity <= reorder_level AND stock_quantity > 0"
        )
        return row["cnt"] if row else 0

    @staticmethod
    def count_out_of_stock() -> int:
        row = db_manager.fetchone("SELECT COUNT(*) AS cnt FROM products WHERE stock_quantity = 0")
        return row["cnt"] if row else 0
