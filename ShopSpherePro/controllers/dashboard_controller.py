"""
controllers/dashboard_controller.py
====================================
Aggregates statistics from every other controller/table into the
shapes needed by the Home Dashboard screen (stat cards, charts,
recent activity lists).
"""

from __future__ import annotations

from database.db_manager import db_manager
from controllers.order_controller import OrderController
from controllers.product_controller import ProductController
from controllers.customer_controller import CustomerController
from utils.helpers import forecast_next_period_sales


class DashboardController:
    """Read-only aggregation layer feeding the dashboard view."""

    @staticmethod
    def get_summary_stats() -> dict:
        return {
            "today_sales": OrderController.total_revenue("today"),
            "monthly_sales": OrderController.total_revenue("month"),
            "total_revenue": OrderController.total_revenue("all"),
            "today_orders": OrderController.order_count("today"),
            "total_orders": OrderController.order_count("all"),
            "pending_orders": OrderController.count_by_status("Pending"),
            "cancelled_orders": OrderController.count_by_status("Cancelled"),
            "total_customers": CustomerController.count_customers(),
            "new_customers_month": CustomerController.count_new_customers_this_month(),
            "total_products": ProductController.count_all(),
            "low_stock_products": ProductController.count_low_stock(),
            "out_of_stock_products": ProductController.count_out_of_stock(),
            "profit_estimate": DashboardController._estimate_profit(),
        }

    @staticmethod
    def _estimate_profit() -> float:
        row = db_manager.fetchone(
            """SELECT COALESCE(SUM((oi.unit_price - p.cost_price) * oi.quantity), 0) AS profit
               FROM order_items oi
               JOIN products p ON p.product_id = oi.product_id
               JOIN orders o ON o.order_id = oi.order_id
               WHERE o.status NOT IN ('Cancelled', 'Refunded')"""
        )
        return round(row["profit"], 2) if row else 0.0

    @staticmethod
    def get_category_distribution() -> list[dict]:
        rows = db_manager.fetchall(
            """SELECT c.name AS category, COUNT(p.product_id) AS product_count
               FROM categories c
               LEFT JOIN products p ON p.category_id = c.category_id
               GROUP BY c.category_id
               HAVING product_count > 0
               ORDER BY product_count DESC"""
        )
        return [dict(row) for row in rows]

    @staticmethod
    def get_weekly_sales_trend() -> list[tuple[str, float]]:
        return OrderController.daily_sales_last_n_days(7)

    @staticmethod
    def get_monthly_comparison(months: int = 6) -> list[dict]:
        rows = db_manager.fetchall(
            """SELECT strftime('%Y-%m', placed_at) AS month,
                      COALESCE(SUM(total_amount), 0) AS revenue,
                      COUNT(*) AS order_count
               FROM orders
               WHERE status NOT IN ('Cancelled', 'Refunded')
                 AND placed_at >= date('now', ?)
               GROUP BY month
               ORDER BY month ASC""",
            (f"-{months} months",),
        )
        return [dict(row) for row in rows]

    @staticmethod
    def get_sales_forecast() -> float:
        trend = OrderController.daily_sales_last_n_days(14)
        totals = [amount for _, amount in trend]
        return forecast_next_period_sales(totals)

    @staticmethod
    def get_unread_notifications(user_id: int | None, limit: int = 10) -> list[dict]:
        if user_id is None:
            rows = db_manager.fetchall(
                "SELECT * FROM notifications WHERE is_read = 0 ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        else:
            rows = db_manager.fetchall(
                """SELECT * FROM notifications WHERE is_read = 0
                   AND (user_id = ? OR user_id IS NULL) ORDER BY created_at DESC LIMIT ?""",
                (user_id, limit),
            )
        return [dict(row) for row in rows]

    @staticmethod
    def mark_notification_read(notification_id: int) -> None:
        db_manager.execute(
            "UPDATE notifications SET is_read = 1 WHERE notification_id = ?", (notification_id,)
        )

    @staticmethod
    def create_notification(title: str, message: str, category: str = "info", user_id: int | None = None) -> None:
        db_manager.execute(
            "INSERT INTO notifications (user_id, title, message, category) VALUES (?, ?, ?, ?)",
            (user_id, title, message, category),
        )
