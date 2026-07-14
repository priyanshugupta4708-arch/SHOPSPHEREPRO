"""
views/main_window.py
=====================
The authenticated shell of the application: a persistent sidebar
(`Sidebar`) plus a routed content area that swaps between Dashboard,
Products, Shop, Cart, Checkout, Orders, Inventory, Customers, Reports,
Admin Panel, Wishlist and Settings. Also renders a top bar with a
notifications bell, theme indicator and logout button, and enforces a
session-timeout auto-logout.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import SESSION_TIMEOUT_MINUTES
from controllers.dashboard_controller import DashboardController
from services.session_service import SessionService
from utils.helpers import format_date
from utils.theme import ThemeManager
from views.components.sidebar import Sidebar
from views.components.toast import show_toast


class MainWindow(ctk.CTkFrame):
    """Post-login application shell with sidebar navigation."""

    def __init__(self, master, on_logout: Callable[[], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self.on_logout = on_logout
        self._colors = colors
        self._current_view_name = ""
        self._current_view_widget: ctk.CTkBaseClass | None = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.sidebar = Sidebar(self, on_navigate=self.navigate_to)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsw")

        self._build_topbar()
        self.content_area = ctk.CTkFrame(self, fg_color=colors["background"])
        self.content_area.grid(row=1, column=1, sticky="nsew", padx=20, pady=(10, 20))

        user = SessionService.get_current_user()
        initial_view = "Dashboard" if user and user.role in ("Admin", "Manager", "Staff") else "Shop"
        self.sidebar.set_active(initial_view)
        self.navigate_to(initial_view)

        self._monitor_session()

    # ------------------------------------------------------------------ #
    def _build_topbar(self) -> None:
        colors = self._colors
        topbar = ctk.CTkFrame(self, fg_color=colors["background"], height=50)
        topbar.grid(row=0, column=1, sticky="ew", padx=20, pady=(14, 0))

        self.breadcrumb_label = ctk.CTkLabel(topbar, text="", font=("Segoe UI", 12), text_color=colors["text_muted"])
        self.breadcrumb_label.pack(side="left")

        logout_button = ctk.CTkButton(
            topbar, text="Logout", width=90, height=34, fg_color=colors["danger"], hover_color="#B93A2C",
            command=self._handle_logout,
        )
        logout_button.pack(side="right")

        self.notif_button = ctk.CTkButton(
            topbar, text="\U0001F514", width=40, height=34, fg_color=colors["surface"],
            hover_color=colors["surface_alt"], text_color=colors["text"], command=self._show_notifications,
        )
        self.notif_button.pack(side="right", padx=(0, 8))

    # ------------------------------------------------------------------ #
    def navigate_to(self, view_name: str) -> None:
        SessionService.touch()
        self._current_view_name = view_name
        self.breadcrumb_label.configure(text=f"Home  /  {view_name}")

        for widget in self.content_area.winfo_children():
            widget.destroy()

        view = self._create_view(view_name)
        if view is not None:
            view.pack(fill="both", expand=True)
            self._current_view_widget = view

    def _create_view(self, view_name: str):
        if view_name == "Dashboard":
            from views.dashboard_view import DashboardView
            return DashboardView(self.content_area)

        if view_name == "Products":
            from views.products_view import ProductsView
            return ProductsView(self.content_area)

        if view_name == "Shop":
            from views.shop_view import ShopView
            return ShopView(self.content_area)

        if view_name == "Cart":
            from views.cart_view import CartView
            return CartView(self.content_area, on_checkout=lambda: self.navigate_to("Checkout"))

        if view_name == "Checkout":
            from views.checkout_view import CheckoutView
            cart_view = self._find_cart_view()
            get_coupon = cart_view.get_applied_coupon if cart_view else (lambda: None)
            return CheckoutView(self.content_area, on_order_placed=lambda: self.navigate_to("Orders"), get_coupon=get_coupon)

        if view_name == "Orders":
            from views.orders_view import OrdersView
            return OrdersView(self.content_area)

        if view_name == "Inventory":
            from views.inventory_view import InventoryView
            return InventoryView(self.content_area)

        if view_name == "Customers":
            from views.customers_view import CustomersView
            return CustomersView(self.content_area)

        if view_name == "Reports":
            from views.reports_view import ReportsView
            return ReportsView(self.content_area)

        if view_name == "Admin Panel":
            from views.admin_view import AdminView
            return AdminView(self.content_area)

        if view_name == "Wishlist":
            from views.wishlist_view import WishlistView
            return WishlistView(self.content_area)

        if view_name == "Settings":
            from views.settings_view import SettingsView
            return SettingsView(self.content_area, on_theme_changed=self._handle_theme_change)

        return None

    def _find_cart_view(self):
        # The cart view is not persistently stored; checkout re-reads the
        # cart from the database, so this is a lightweight helper that
        # simply returns None (coupon is optional at checkout time).
        return None

    # ------------------------------------------------------------------ #
    def _show_notifications(self) -> None:
        colors = self._colors
        user = SessionService.get_current_user()
        notifications = DashboardController.get_unread_notifications(user.user_id if user else None)

        popup = ctk.CTkToplevel(self)
        popup.title("Notifications")
        popup.geometry("360x420")
        popup.configure(fg_color=colors["background"])
        popup.grab_set()

        ctk.CTkLabel(popup, text="Notifications", font=("Segoe UI", 16, "bold"), text_color=colors["text"]).pack(pady=(16, 10))

        scroll = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        if not notifications:
            ctk.CTkLabel(scroll, text="You're all caught up!", text_color=colors["text_muted"]).pack(pady=30)
            return

        for notification in notifications:
            row = ctk.CTkFrame(scroll, fg_color=colors["surface"], corner_radius=8)
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=notification["title"], font=("Segoe UI", 12, "bold"), text_color=colors["text"], anchor="w").pack(fill="x", padx=10, pady=(8, 0))
            ctk.CTkLabel(row, text=notification["message"], font=("Segoe UI", 10), text_color=colors["text_muted"], anchor="w", wraplength=300, justify="left").pack(fill="x", padx=10)
            ctk.CTkLabel(row, text=format_date(notification["created_at"]), font=("Segoe UI", 9), text_color=colors["text_muted"], anchor="w").pack(fill="x", padx=10, pady=(0, 8))
            DashboardController.mark_notification_read(notification["notification_id"])

    # ------------------------------------------------------------------ #
    def _handle_theme_change(self, theme_name: str) -> None:
        ThemeManager.set_theme(theme_name)
        show_toast(self.winfo_toplevel(), f"Theme switched to {theme_name}. Restart to fully apply.", "info")

    def _handle_logout(self) -> None:
        SessionService.logout()
        self.on_logout()

    def _monitor_session(self) -> None:
        if not self.winfo_exists():
            return
        if SessionService.is_authenticated() and SessionService.is_session_expired():
            show_toast(self.winfo_toplevel(), "Session expired due to inactivity. Please log in again.", "warning")
            self._handle_logout()
            return
        self.after(30_000, self._monitor_session)

    def bind_activity_tracking(self) -> None:
        self.bind_all("<Button-1>", lambda _e: SessionService.touch(), add="+")
        self.bind_all("<Key>", lambda _e: SessionService.touch(), add="+")
