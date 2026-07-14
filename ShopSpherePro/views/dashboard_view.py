"""
views/dashboard_view.py
========================
The Home Dashboard: animated stat cards, a real-time clock, sales
trend / category distribution charts (matplotlib embedded inside
CustomTkinter), a recent-orders feed, and a low-stock watchlist.
"""

from __future__ import annotations

from datetime import datetime

import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from controllers.dashboard_controller import DashboardController
from controllers.product_controller import ProductController
from utils.helpers import format_currency, format_date
from utils.theme import ThemeManager
from views.components.stat_card import StatCard


class DashboardView(ctk.CTkScrollableFrame):
    """Scrollable dashboard home screen."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self._clock_label: ctk.CTkLabel | None = None
        self._build()
        self._tick_clock()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        self._build_header()
        self._build_stat_cards()
        self._build_charts_row()
        self._build_bottom_row()

    def _build_header(self) -> None:
        colors = self._colors
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 20))

        title = ctk.CTkLabel(header, text="Dashboard Overview", font=("Segoe UI", 24, "bold"), text_color=colors["text"])
        title.pack(side="left")

        self._clock_label = ctk.CTkLabel(header, text="", font=("Segoe UI", 13), text_color=colors["text_muted"])
        self._clock_label.pack(side="right")

    def _tick_clock(self) -> None:
        if self._clock_label and self._clock_label.winfo_exists():
            now = datetime.now().strftime("%A, %d %B %Y  \u2022  %I:%M:%S %p")
            self._clock_label.configure(text=now)
            self.after(1000, self._tick_clock)

    def _build_stat_cards(self) -> None:
        stats = DashboardController.get_summary_stats()

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", pady=(0, 20))
        for col in range(4):
            grid.grid_columnconfigure(col, weight=1, uniform="stats")

        cards_data = [
            ("Today's Sales", format_currency(stats["today_sales"]), "\U0001F4B0", self._colors["success"]),
            ("Monthly Sales", format_currency(stats["monthly_sales"]), "\U0001F4C8", self._colors["primary"]),
            ("Total Orders", str(stats["total_orders"]), "\U0001F4CB", self._colors["warning"]),
            ("Total Customers", str(stats["total_customers"]), "\U0001F465", self._colors["danger"]),
            ("Total Products", str(stats["total_products"]), "\U0001F4E6", self._colors["primary"]),
            ("Pending Orders", str(stats["pending_orders"]), "\u23F3", self._colors["warning"]),
            ("Low Stock Items", str(stats["low_stock_products"]), "\u26A0", self._colors["danger"]),
            ("Est. Profit", format_currency(stats["profit_estimate"]), "\U0001F4B5", self._colors["success"]),
        ]
        for index, (title, value, icon, accent) in enumerate(cards_data):
            row, col = divmod(index, 4)
            card = StatCard(grid, title=title, value=value, icon=icon, accent=accent)
            card.grid(row=row, column=col, sticky="nsew", padx=8, pady=8)

    def _build_charts_row(self) -> None:
        colors = self._colors
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=(0, 20))
        row.grid_columnconfigure(0, weight=2)
        row.grid_columnconfigure(1, weight=1)

        # --- Weekly sales trend (line chart) --------------------------------
        sales_card = ctk.CTkFrame(row, fg_color=colors["surface"], corner_radius=14)
        sales_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(sales_card, text="Sales Trend (Last 7 Days)", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", padx=16, pady=(14, 4))
        self._render_line_chart(sales_card)

        # --- Category distribution (pie chart) -------------------------------
        category_card = ctk.CTkFrame(row, fg_color=colors["surface"], corner_radius=14)
        category_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(category_card, text="Products by Category", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", padx=16, pady=(14, 4))
        self._render_pie_chart(category_card)

    def _render_line_chart(self, parent) -> None:
        colors = self._colors
        trend = DashboardController.get_weekly_sales_trend()
        days = [format_date(day, "%d %b") for day, _ in trend] or ["No data"]
        values = [amount for _, amount in trend] or [0]

        figure = plt.Figure(figsize=(6.4, 3), dpi=100)
        figure.patch.set_facecolor(colors["surface"])
        axis = figure.add_subplot(111)
        axis.set_facecolor(colors["surface"])
        axis.plot(days, values, color=colors["primary"], marker="o", linewidth=2)
        axis.fill_between(range(len(days)), values, color=colors["primary"], alpha=0.15)
        axis.tick_params(colors=colors["text_muted"], labelsize=8)
        for spine in axis.spines.values():
            spine.set_color(colors["surface_alt"])
        axis.set_ylabel("Revenue", color=colors["text_muted"], fontsize=9)
        figure.tight_layout()

        canvas = FigureCanvasTkAgg(figure, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _render_pie_chart(self, parent) -> None:
        colors = self._colors
        distribution = DashboardController.get_category_distribution()
        labels = [item["category"] for item in distribution] or ["No data"]
        values = [item["product_count"] for item in distribution] or [1]

        palette = [colors["primary"], colors["success"], colors["warning"], colors["danger"],
                   colors["primary_hover"], colors["text_muted"]]

        figure = plt.Figure(figsize=(3.6, 3), dpi=100)
        figure.patch.set_facecolor(colors["surface"])
        axis = figure.add_subplot(111)
        axis.pie(
            values, labels=None, colors=[palette[i % len(palette)] for i in range(len(values))],
            autopct=lambda pct: f"{pct:.0f}%" if pct > 5 else "", textprops={"fontsize": 8, "color": "#FFFFFF"},
        )
        axis.legend(labels, loc="upper center", bbox_to_anchor=(0.5, -0.02), fontsize=7,
                    labelcolor=colors["text_muted"], frameon=False, ncol=2)
        figure.tight_layout()

        canvas = FigureCanvasTkAgg(figure, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_bottom_row(self) -> None:
        colors = self._colors
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=(0, 10))
        row.grid_columnconfigure(0, weight=1)
        row.grid_columnconfigure(1, weight=1)

        # --- recent orders --------------------------------------------------
        orders_card = ctk.CTkFrame(row, fg_color=colors["surface"], corner_radius=14)
        orders_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(orders_card, text="Recent Orders", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", padx=16, pady=(14, 8))

        from controllers.order_controller import OrderController
        recent_orders = OrderController.get_recent_orders(6)
        if not recent_orders:
            ctk.CTkLabel(orders_card, text="No orders yet.", text_color=colors["text_muted"]).pack(padx=16, pady=10)
        for order in recent_orders:
            order_row = ctk.CTkFrame(orders_card, fg_color=colors["surface_alt"], corner_radius=8)
            order_row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(order_row, text=f"{order.order_number}", font=("Segoe UI", 11, "bold"), text_color=colors["text"]).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(order_row, text=order.customer_name or "-", font=("Segoe UI", 10), text_color=colors["text_muted"]).pack(side="left", padx=6)
            ctk.CTkLabel(order_row, text=format_currency(order.total_amount), font=("Segoe UI", 11, "bold"), text_color=colors["primary"]).pack(side="right", padx=10)
            ctk.CTkLabel(order_row, text=order.status, font=("Segoe UI", 10), text_color=colors["success"]).pack(side="right", padx=6)
        ctk.CTkLabel(orders_card, text="", height=6).pack()

        # --- low stock -----------------------------------------------------
        stock_card = ctk.CTkFrame(row, fg_color=colors["surface"], corner_radius=14)
        stock_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(stock_card, text="Low Stock Products", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", padx=16, pady=(14, 8))

        low_stock = ProductController.get_low_stock(6)
        if not low_stock:
            ctk.CTkLabel(stock_card, text="All products are well stocked.", text_color=colors["text_muted"]).pack(padx=16, pady=10)
        for product in low_stock:
            product_row = ctk.CTkFrame(stock_card, fg_color=colors["surface_alt"], corner_radius=8)
            product_row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(product_row, text=product.name, font=("Segoe UI", 11, "bold"), text_color=colors["text"]).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(
                product_row, text=f"{product.stock_quantity} left", font=("Segoe UI", 10, "bold"),
                text_color=colors["danger"],
            ).pack(side="right", padx=10)
        ctk.CTkLabel(stock_card, text="", height=6).pack()
