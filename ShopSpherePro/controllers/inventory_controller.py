"""
controllers/inventory_controller.py
====================================
Business logic for warehouse/inventory operations: manual stock in/out
adjustments (with a full audit trail via `stock_movements`), supplier
management, and simple rule-based restock suggestions.
"""

from __future__ import annotations

from database.db_manager import db_manager


class InventoryController:
    """Stock movement, supplier and restock-suggestion operations."""

    # ------------------------------------------------------------------ #
    # Stock movements
    # ------------------------------------------------------------------ #
    @staticmethod
    def stock_in(product_id: int, quantity: int, reason: str = "Manual restock") -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        db_manager.execute(
            "UPDATE products SET stock_quantity = stock_quantity + ?, updated_at = datetime('now') WHERE product_id = ?",
            (quantity, product_id),
        )
        db_manager.execute(
            """INSERT INTO stock_movements (product_id, movement_type, quantity, reason, reference)
               VALUES (?, 'IN', ?, ?, 'MANUAL')""",
            (product_id, quantity, reason),
        )

    @staticmethod
    def stock_out(product_id: int, quantity: int, reason: str = "Manual adjustment") -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        row = db_manager.fetchone("SELECT stock_quantity FROM products WHERE product_id = ?", (product_id,))
        if row is None:
            raise ValueError("Product not found.")
        if row["stock_quantity"] < quantity:
            raise ValueError("Not enough stock available for this adjustment.")
        db_manager.execute(
            "UPDATE products SET stock_quantity = stock_quantity - ?, updated_at = datetime('now') WHERE product_id = ?",
            (quantity, product_id),
        )
        db_manager.execute(
            """INSERT INTO stock_movements (product_id, movement_type, quantity, reason, reference)
               VALUES (?, 'OUT', ?, ?, 'MANUAL')""",
            (product_id, quantity, reason),
        )

    @staticmethod
    def get_movement_history(product_id: int | None = None, limit: int = 100) -> list[dict]:
        query = """
            SELECT sm.*, p.name AS product_name, p.sku
            FROM stock_movements sm
            JOIN products p ON p.product_id = sm.product_id
        """
        params: list = []
        if product_id:
            query += " WHERE sm.product_id = ?"
            params.append(product_id)
        query += " ORDER BY sm.created_at DESC LIMIT ?"
        params.append(limit)
        rows = db_manager.fetchall(query, params)
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------ #
    # Suppliers
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_all_suppliers() -> list[dict]:
        rows = db_manager.fetchall("SELECT * FROM suppliers ORDER BY name ASC")
        return [dict(row) for row in rows]

    @staticmethod
    def add_supplier(data: dict) -> int:
        cursor = db_manager.execute(
            """INSERT INTO suppliers (name, contact_person, phone, email, address)
               VALUES (?, ?, ?, ?, ?)""",
            (data["name"], data.get("contact_person", ""), data.get("phone", ""),
             data.get("email", ""), data.get("address", "")),
        )
        return db_manager.last_insert_id(cursor)

    @staticmethod
    def update_supplier(supplier_id: int, data: dict) -> None:
        db_manager.execute(
            """UPDATE suppliers SET name = ?, contact_person = ?, phone = ?, email = ?, address = ?
               WHERE supplier_id = ?""",
            (data["name"], data.get("contact_person", ""), data.get("phone", ""),
             data.get("email", ""), data.get("address", ""), supplier_id),
        )

    @staticmethod
    def delete_supplier(supplier_id: int) -> None:
        db_manager.execute("DELETE FROM suppliers WHERE supplier_id = ?", (supplier_id,))

    @staticmethod
    def get_purchase_history(supplier_id: int) -> list[dict]:
        rows = db_manager.fetchall(
            """SELECT sm.*, p.name AS product_name
               FROM stock_movements sm
               JOIN products p ON p.product_id = sm.product_id
               WHERE p.supplier_id = ? AND sm.movement_type = 'IN'
               ORDER BY sm.created_at DESC""",
            (supplier_id,),
        )
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------ #
    # Restock suggestions (rule-based)
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_restock_suggestions(limit: int = 15) -> list[dict]:
        """Suggest products to restock, ranked by how far below reorder
        level they are combined with recent sales velocity."""
        rows = db_manager.fetchall(
            """SELECT p.product_id, p.name, p.sku, p.stock_quantity, p.reorder_level,
                      COALESCE((SELECT SUM(oi.quantity) FROM order_items oi
                                JOIN orders o ON o.order_id = oi.order_id
                                WHERE oi.product_id = p.product_id
                                AND o.placed_at >= date('now', '-30 days')), 0) AS recent_sales
               FROM products p
               WHERE p.is_active = 1 AND p.stock_quantity <= p.reorder_level
               ORDER BY recent_sales DESC, p.stock_quantity ASC
               LIMIT ?""",
            (limit,),
        )
        suggestions = []
        for row in rows:
            suggested_qty = max(row["recent_sales"] - row["stock_quantity"], row["reorder_level"] * 2)
            suggestions.append({
                "product_id": row["product_id"],
                "name": row["name"],
                "sku": row["sku"],
                "current_stock": row["stock_quantity"],
                "reorder_level": row["reorder_level"],
                "recent_sales_30d": row["recent_sales"],
                "suggested_restock_qty": int(suggested_qty),
            })
        return suggestions
