"""
controllers/customer_controller.py
===================================
Business logic for customer profiles: listing/searching customers with
purchase statistics, managing saved addresses and the wishlist.
"""

from __future__ import annotations

from typing import Optional

from database.db_manager import db_manager
from models.customer import Customer


class CustomerController:
    """Customer profile, address book and wishlist management."""

    # ------------------------------------------------------------------ #
    # Listing / search
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_all_customers(keyword: str = "") -> list[Customer]:
        query = """
            SELECT u.*, COUNT(o.order_id) AS total_orders,
                   COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled','Refunded') THEN o.total_amount ELSE 0 END), 0) AS total_spend
            FROM users u
            LEFT JOIN orders o ON o.user_id = u.user_id
            WHERE u.role = 'Customer'
        """
        params: list = []
        if keyword:
            query += " AND (u.full_name LIKE ? OR u.email LIKE ? OR u.phone LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like, like])
        query += " GROUP BY u.user_id ORDER BY u.created_at DESC"
        rows = db_manager.fetchall(query, params)
        return [Customer.from_row(row) for row in rows]

    @staticmethod
    def get_customer_by_id(user_id: int) -> Optional[Customer]:
        row = db_manager.fetchone(
            """SELECT u.*, COUNT(o.order_id) AS total_orders,
                      COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled','Refunded') THEN o.total_amount ELSE 0 END), 0) AS total_spend
               FROM users u
               LEFT JOIN orders o ON o.user_id = u.user_id
               WHERE u.user_id = ?
               GROUP BY u.user_id""",
            (user_id,),
        )
        return Customer.from_row(row) if row else None

    @staticmethod
    def count_customers() -> int:
        row = db_manager.fetchone("SELECT COUNT(*) AS cnt FROM users WHERE role = 'Customer'")
        return row["cnt"] if row else 0

    @staticmethod
    def count_new_customers_this_month() -> int:
        row = db_manager.fetchone(
            "SELECT COUNT(*) AS cnt FROM users WHERE role = 'Customer' "
            "AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')"
        )
        return row["cnt"] if row else 0

    @staticmethod
    def set_active(user_id: int, is_active: bool) -> None:
        db_manager.execute(
            "UPDATE users SET is_active = ?, updated_at = datetime('now') WHERE user_id = ?",
            (int(is_active), user_id),
        )

    # ------------------------------------------------------------------ #
    # Addresses
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_addresses(user_id: int) -> list[dict]:
        rows = db_manager.fetchall(
            "SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, address_id DESC",
            (user_id,),
        )
        return [dict(row) for row in rows]

    @staticmethod
    def add_address(user_id: int, data: dict) -> int:
        if data.get("is_default"):
            db_manager.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        cursor = db_manager.execute(
            """INSERT INTO addresses
               (user_id, label, full_name, phone, line1, line2, city, state, pincode, country, is_default)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id, data.get("label", "Home"), data["full_name"], data["phone"],
                data["line1"], data.get("line2", ""), data["city"], data["state"],
                data["pincode"], data.get("country", "India"), int(bool(data.get("is_default", False))),
            ),
        )
        return db_manager.last_insert_id(cursor)

    @staticmethod
    def delete_address(address_id: int) -> None:
        db_manager.execute("DELETE FROM addresses WHERE address_id = ?", (address_id,))

    # ------------------------------------------------------------------ #
    # Wishlist
    # ------------------------------------------------------------------ #
    @staticmethod
    def add_to_wishlist(user_id: int, product_id: int) -> None:
        db_manager.execute(
            "INSERT OR IGNORE INTO wishlist (user_id, product_id) VALUES (?, ?)", (user_id, product_id)
        )

    @staticmethod
    def remove_from_wishlist(user_id: int, product_id: int) -> None:
        db_manager.execute(
            "DELETE FROM wishlist WHERE user_id = ? AND product_id = ?", (user_id, product_id)
        )

    @staticmethod
    def is_in_wishlist(user_id: int, product_id: int) -> bool:
        row = db_manager.fetchone(
            "SELECT 1 FROM wishlist WHERE user_id = ? AND product_id = ?", (user_id, product_id)
        )
        return row is not None

    @staticmethod
    def get_wishlist_products(user_id: int) -> list:
        from models.product import Product  # local import avoids circular import at module load

        rows = db_manager.fetchall(
            """SELECT p.*, c.name AS category_name
               FROM wishlist w
               JOIN products p ON p.product_id = w.product_id
               LEFT JOIN categories c ON c.category_id = p.category_id
               WHERE w.user_id = ?
               ORDER BY w.added_at DESC""",
            (user_id,),
        )
        return [Product.from_row(row) for row in rows]

    # ------------------------------------------------------------------ #
    # Recently viewed
    # ------------------------------------------------------------------ #
    @staticmethod
    def record_view(user_id: int, product_id: int) -> None:
        db_manager.execute(
            "DELETE FROM recently_viewed WHERE user_id = ? AND product_id = ?", (user_id, product_id)
        )
        db_manager.execute(
            "INSERT INTO recently_viewed (user_id, product_id) VALUES (?, ?)", (user_id, product_id)
        )
        db_manager.execute(
            """DELETE FROM recently_viewed WHERE view_id IN (
                   SELECT view_id FROM recently_viewed WHERE user_id = ?
                   ORDER BY viewed_at DESC LIMIT -1 OFFSET 20
               )""",
            (user_id,),
        )

    @staticmethod
    def get_recently_viewed(user_id: int, limit: int = 10) -> list:
        from models.product import Product

        rows = db_manager.fetchall(
            """SELECT p.*, c.name AS category_name
               FROM recently_viewed rv
               JOIN products p ON p.product_id = rv.product_id
               LEFT JOIN categories c ON c.category_id = p.category_id
               WHERE rv.user_id = ?
               ORDER BY rv.viewed_at DESC
               LIMIT ?""",
            (user_id, limit),
        )
        return [Product.from_row(row) for row in rows]
