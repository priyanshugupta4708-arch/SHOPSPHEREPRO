"""
controllers/report_controller.py
=================================
Compiles headers + rows for each report type (Sales, Revenue, Profit,
Inventory, Customer, Product) across the supported periods (Daily,
Weekly, Monthly, Yearly), ready to hand to `ExportService` or
`ReportService`.
"""

from __future__ import annotations

from database.db_manager import db_manager

_PERIOD_GROUP_EXPR = {
    "Daily": "date(o.placed_at)",
    "Weekly": "strftime('%Y-W%W', o.placed_at)",
    "Monthly": "strftime('%Y-%m', o.placed_at)",
    "Yearly": "strftime('%Y', o.placed_at)",
}


class ReportController:
    """Produces (headers, rows) tuples for each report screen option."""

    @staticmethod
    def sales_report(period: str = "Monthly") -> tuple[list[str], list[list]]:
        group_expr = _PERIOD_GROUP_EXPR.get(period, _PERIOD_GROUP_EXPR["Monthly"])
        rows = db_manager.fetchall(
            f"""SELECT {group_expr} AS period, COUNT(*) AS orders,
                       COALESCE(SUM(o.total_amount), 0) AS revenue
                FROM orders o
                WHERE o.status NOT IN ('Cancelled', 'Refunded')
                GROUP BY period
                ORDER BY period DESC"""
        )
        headers = ["Period", "Orders", "Revenue"]
        data = [[r["period"], r["orders"], round(r["revenue"], 2)] for r in rows]
        return headers, data

    @staticmethod
    def revenue_report(period: str = "Monthly") -> tuple[list[str], list[list]]:
        group_expr = _PERIOD_GROUP_EXPR.get(period, _PERIOD_GROUP_EXPR["Monthly"])
        rows = db_manager.fetchall(
            f"""SELECT {group_expr} AS period,
                       COALESCE(SUM(o.subtotal), 0) AS gross_sales,
                       COALESCE(SUM(o.discount_amount), 0) AS discounts,
                       COALESCE(SUM(o.gst_amount), 0) AS tax_collected,
                       COALESCE(SUM(o.total_amount), 0) AS net_revenue
                FROM orders o
                WHERE o.status NOT IN ('Cancelled', 'Refunded')
                GROUP BY period
                ORDER BY period DESC"""
        )
        headers = ["Period", "Gross Sales", "Discounts", "Tax Collected", "Net Revenue"]
        data = [[r["period"], round(r["gross_sales"], 2), round(r["discounts"], 2),
                  round(r["tax_collected"], 2), round(r["net_revenue"], 2)] for r in rows]
        return headers, data

    @staticmethod
    def profit_report(period: str = "Monthly") -> tuple[list[str], list[list]]:
        group_expr = _PERIOD_GROUP_EXPR.get(period, _PERIOD_GROUP_EXPR["Monthly"]).replace("o.placed_at", "o.placed_at")
        rows = db_manager.fetchall(
            f"""SELECT {group_expr.replace('o.placed_at', 'o.placed_at')} AS period,
                       COALESCE(SUM(oi.unit_price * oi.quantity), 0) AS revenue,
                       COALESCE(SUM(p.cost_price * oi.quantity), 0) AS cost,
                       COALESCE(SUM((oi.unit_price - p.cost_price) * oi.quantity), 0) AS profit
                FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                JOIN products p ON p.product_id = oi.product_id
                WHERE o.status NOT IN ('Cancelled', 'Refunded')
                GROUP BY period
                ORDER BY period DESC"""
        )
        headers = ["Period", "Revenue", "Cost", "Profit"]
        data = [[r["period"], round(r["revenue"], 2), round(r["cost"], 2), round(r["profit"], 2)] for r in rows]
        return headers, data

    @staticmethod
    def inventory_report() -> tuple[list[str], list[list]]:
        rows = db_manager.fetchall(
            """SELECT p.sku, p.name, c.name AS category, p.stock_quantity,
                      p.reorder_level, p.price, (p.stock_quantity * p.cost_price) AS stock_value
               FROM products p
               LEFT JOIN categories c ON c.category_id = p.category_id
               ORDER BY p.stock_quantity ASC"""
        )
        headers = ["SKU", "Product", "Category", "Stock", "Reorder Level", "Price", "Stock Value"]
        data = [[r["sku"], r["name"], r["category"] or "-", r["stock_quantity"],
                  r["reorder_level"], round(r["price"], 2), round(r["stock_value"], 2)] for r in rows]
        return headers, data

    @staticmethod
    def customer_report() -> tuple[list[str], list[list]]:
        rows = db_manager.fetchall(
            """SELECT u.full_name, u.email, u.phone, u.membership_level, u.loyalty_points,
                      COUNT(o.order_id) AS total_orders,
                      COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled','Refunded') THEN o.total_amount ELSE 0 END), 0) AS total_spend
               FROM users u
               LEFT JOIN orders o ON o.user_id = u.user_id
               WHERE u.role = 'Customer'
               GROUP BY u.user_id
               ORDER BY total_spend DESC"""
        )
        headers = ["Name", "Email", "Phone", "Membership", "Loyalty Points", "Orders", "Total Spend"]
        data = [[r["full_name"], r["email"], r["phone"] or "-", r["membership_level"],
                  r["loyalty_points"], r["total_orders"], round(r["total_spend"], 2)] for r in rows]
        return headers, data

    @staticmethod
    def product_report() -> tuple[list[str], list[list]]:
        rows = db_manager.fetchall(
            """SELECT p.sku, p.name, c.name AS category, p.brand, p.price,
                      p.discount_percent, p.stock_quantity, p.rating, p.rating_count
               FROM products p
               LEFT JOIN categories c ON c.category_id = p.category_id
               ORDER BY p.name ASC"""
        )
        headers = ["SKU", "Product", "Category", "Brand", "Price", "Discount %", "Stock", "Rating", "Reviews"]
        data = [[r["sku"], r["name"], r["category"] or "-", r["brand"] or "-", round(r["price"], 2),
                  r["discount_percent"], r["stock_quantity"], r["rating"], r["rating_count"]] for r in rows]
        return headers, data
