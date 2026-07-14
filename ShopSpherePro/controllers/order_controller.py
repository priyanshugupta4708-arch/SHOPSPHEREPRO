"""
controllers/order_controller.py
================================
Business logic for placing and managing orders: checkout (turns a cart
into an order + reduces stock), order history/tracking, status
transitions with a recorded timeline, and cancellation with stock
restoration.
"""

from __future__ import annotations

from typing import Optional

from config import ORDER_STATUSES
from database.db_manager import db_manager
from models.cart import CartItem
from models.coupon import Coupon
from models.order import Order, OrderItem
from utils.helpers import generate_order_number, calculate_membership_level


_ORDER_SELECT = """
    SELECT o.*, u.full_name AS customer_name, u.email AS customer_email
    FROM orders o
    JOIN users u ON u.user_id = o.user_id
"""


class OrderController:
    """Order placement, retrieval, status management and cancellation."""

    # ------------------------------------------------------------------ #
    # Checkout
    # ------------------------------------------------------------------ #
    @staticmethod
    def place_order(
        user_id: int,
        cart_items: list[CartItem],
        billing_address: str,
        shipping_address: str,
        delivery_method: str,
        payment_method: str,
        summary: dict,
        coupon: Optional[Coupon] = None,
    ) -> Order:
        if not cart_items:
            raise ValueError("Cannot place an order with an empty cart.")

        for item in cart_items:
            if item.quantity > item.stock_quantity:
                raise ValueError(f"'{item.product_name}' only has {item.stock_quantity} unit(s) left in stock.")

        order_number = generate_order_number()
        cursor = db_manager.execute(
            """INSERT INTO orders
               (order_number, user_id, billing_address, shipping_address, delivery_method,
                payment_method, subtotal, discount_amount, coupon_code, gst_amount,
                shipping_charge, total_amount, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')""",
            (
                order_number, user_id, billing_address, shipping_address, delivery_method,
                payment_method, summary["subtotal"], summary["discount"],
                coupon.code if coupon else None, summary["gst_amount"],
                summary["shipping_charge"], summary["total"],
            ),
        )
        order_id = db_manager.last_insert_id(cursor)

        for item in cart_items:
            db_manager.execute(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, unit_price, quantity, line_total)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (order_id, item.product_id, item.product_name, item.unit_price,
                 item.quantity, item.line_total),
            )
            db_manager.execute(
                "UPDATE products SET stock_quantity = stock_quantity - ? WHERE product_id = ?",
                (item.quantity, item.product_id),
            )
            db_manager.execute(
                """INSERT INTO stock_movements (product_id, movement_type, quantity, reason, reference)
                   VALUES (?, 'OUT', ?, 'Order placed', ?)""",
                (item.product_id, item.quantity, order_number),
            )

        db_manager.execute(
            "INSERT INTO order_timeline (order_id, status, note) VALUES (?, 'Pending', 'Order placed by customer')",
            (order_id,),
        )
        db_manager.execute("DELETE FROM cart_items WHERE user_id = ? AND saved_for_later = 0", (user_id,))

        if coupon:
            db_manager.execute("UPDATE coupons SET used_count = used_count + 1 WHERE code = ?", (coupon.code,))

        # Loyalty points: 1 point per 100 currency units spent
        points_earned = int(summary["total"] // 100)
        if points_earned:
            db_manager.execute(
                "UPDATE users SET loyalty_points = loyalty_points + ? WHERE user_id = ?",
                (points_earned, user_id),
            )
            row = db_manager.fetchone("SELECT loyalty_points FROM users WHERE user_id = ?", (user_id,))
            new_level = calculate_membership_level(row["loyalty_points"])
            db_manager.execute("UPDATE users SET membership_level = ? WHERE user_id = ?", (new_level, user_id))

        db_manager.execute(
            """INSERT INTO notifications (user_id, title, message, category)
               VALUES (?, 'Order Placed!', ?, 'success')""",
            (user_id, f"Your order {order_number} has been placed successfully."),
        )

        return OrderController.get_order_by_id(order_id)  # type: ignore[return-value]

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_order_by_id(order_id: int) -> Optional[Order]:
        row = db_manager.fetchone(f"{_ORDER_SELECT} WHERE o.order_id = ?", (order_id,))
        if row is None:
            return None
        order = Order.from_row(row)
        item_rows = db_manager.fetchall(
            "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
        )
        order.items = [OrderItem.from_row(r) for r in item_rows]
        return order

    @staticmethod
    def get_orders_for_user(user_id: int) -> list[Order]:
        rows = db_manager.fetchall(
            f"{_ORDER_SELECT} WHERE o.user_id = ? ORDER BY o.placed_at DESC", (user_id,)
        )
        return [Order.from_row(row) for row in rows]

    @staticmethod
    def get_all_orders(status: Optional[str] = None, keyword: str = "") -> list[Order]:
        query = _ORDER_SELECT + " WHERE 1 = 1"
        params: list = []
        if status and status != "All":
            query += " AND o.status = ?"
            params.append(status)
        if keyword:
            query += " AND (o.order_number LIKE ? OR u.full_name LIKE ? OR u.email LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like, like])
        query += " ORDER BY o.placed_at DESC"
        rows = db_manager.fetchall(query, params)
        return [Order.from_row(row) for row in rows]

    @staticmethod
    def get_recent_orders(limit: int = 8) -> list[Order]:
        rows = db_manager.fetchall(f"{_ORDER_SELECT} ORDER BY o.placed_at DESC LIMIT ?", (limit,))
        return [Order.from_row(row) for row in rows]

    @staticmethod
    def get_timeline(order_id: int) -> list[dict]:
        rows = db_manager.fetchall(
            "SELECT status, note, changed_at FROM order_timeline WHERE order_id = ? ORDER BY changed_at ASC",
            (order_id,),
        )
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------ #
    # Status transitions
    # ------------------------------------------------------------------ #
    @staticmethod
    def update_status(order_id: int, new_status: str, note: str = "") -> None:
        if new_status not in ORDER_STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        db_manager.execute(
            "UPDATE orders SET status = ?, updated_at = datetime('now') WHERE order_id = ?",
            (new_status, order_id),
        )
        db_manager.execute(
            "INSERT INTO order_timeline (order_id, status, note) VALUES (?, ?, ?)",
            (order_id, new_status, note or f"Status changed to {new_status}"),
        )
        order = OrderController.get_order_by_id(order_id)
        if order:
            db_manager.execute(
                """INSERT INTO notifications (user_id, title, message, category)
                   VALUES (?, 'Order Update', ?, 'info')""",
                (order.user_id, f"Your order {order.order_number} is now '{new_status}'."),
            )

    @staticmethod
    def cancel_order(order_id: int, reason: str = "Cancelled by customer") -> None:
        order = OrderController.get_order_by_id(order_id)
        if order is None:
            raise ValueError("Order not found.")
        if order.status in ("Delivered", "Cancelled", "Refunded"):
            raise ValueError(f"Order cannot be cancelled while status is '{order.status}'.")
        for item in order.items:
            db_manager.execute(
                "UPDATE products SET stock_quantity = stock_quantity + ? WHERE product_id = ?",
                (item.quantity, item.product_id),
            )
            db_manager.execute(
                """INSERT INTO stock_movements (product_id, movement_type, quantity, reason, reference)
                   VALUES (?, 'IN', ?, 'Order cancelled', ?)""",
                (item.product_id, item.quantity, order.order_number),
            )
        OrderController.update_status(order_id, "Cancelled", reason)

    # ------------------------------------------------------------------ #
    # Analytics helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def count_by_status(status: str) -> int:
        row = db_manager.fetchone("SELECT COUNT(*) AS cnt FROM orders WHERE status = ?", (status,))
        return row["cnt"] if row else 0

    @staticmethod
    def total_revenue(period: str = "all") -> float:
        period_filters = {
            "today": "date(placed_at) = date('now')",
            "month": "strftime('%Y-%m', placed_at) = strftime('%Y-%m', 'now')",
            "year": "strftime('%Y', placed_at) = strftime('%Y', 'now')",
            "all": "1 = 1",
        }
        condition = period_filters.get(period, "1 = 1")
        row = db_manager.fetchone(
            f"SELECT COALESCE(SUM(total_amount), 0) AS total FROM orders "
            f"WHERE status NOT IN ('Cancelled', 'Refunded') AND {condition}"
        )
        return row["total"] if row else 0.0

    @staticmethod
    def order_count(period: str = "all") -> int:
        period_filters = {
            "today": "date(placed_at) = date('now')",
            "month": "strftime('%Y-%m', placed_at) = strftime('%Y-%m', 'now')",
            "year": "strftime('%Y', placed_at) = strftime('%Y', 'now')",
            "all": "1 = 1",
        }
        condition = period_filters.get(period, "1 = 1")
        row = db_manager.fetchone(f"SELECT COUNT(*) AS cnt FROM orders WHERE {condition}")
        return row["cnt"] if row else 0

    @staticmethod
    def daily_sales_last_n_days(n: int = 7) -> list[tuple[str, float]]:
        rows = db_manager.fetchall(
            """SELECT date(placed_at) AS day, COALESCE(SUM(total_amount), 0) AS total
               FROM orders
               WHERE placed_at >= date('now', ?) AND status NOT IN ('Cancelled', 'Refunded')
               GROUP BY date(placed_at)
               ORDER BY day ASC""",
            (f"-{n} days",),
        )
        return [(row["day"], row["total"]) for row in rows]

    @staticmethod
    def top_selling_products(limit: int = 5) -> list[dict]:
        rows = db_manager.fetchall(
            """SELECT oi.product_name, SUM(oi.quantity) AS total_qty, SUM(oi.line_total) AS total_revenue
               FROM order_items oi
               JOIN orders o ON o.order_id = oi.order_id
               WHERE o.status NOT IN ('Cancelled', 'Refunded')
               GROUP BY oi.product_id
               ORDER BY total_qty DESC
               LIMIT ?""",
            (limit,),
        )
        return [dict(row) for row in rows]
