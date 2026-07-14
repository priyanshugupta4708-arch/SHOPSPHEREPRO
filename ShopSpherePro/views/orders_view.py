"""
views/orders_view.py
=====================
Dual-purpose Orders screen:
  * Customers see their own order history with tracking / timeline /
    cancel / reprint invoice actions.
  * Admin/Manager/Staff see every order with status filters, search,
    and the ability to advance an order's status (Pending -> Packed ->
    Shipped -> Delivered) or mark it Cancelled/Returned/Refunded.
"""

from __future__ import annotations

import os

import customtkinter as ctk

from config import ORDER_STATUSES
from controllers.order_controller import OrderController
from services.invoice_service import InvoiceService
from services.session_service import SessionService
from utils.helpers import format_currency, format_date
from utils.theme import ThemeManager
from views.components.toast import show_toast

_STATUS_COLOR_KEYS = {
    "Pending": "warning", "Packed": "primary", "Shipped": "primary",
    "Delivered": "success", "Cancelled": "danger", "Returned": "danger", "Refunded": "danger",
}


class OrdersView(ctk.CTkFrame):
    """Order history (customer) / order management (staff) screen."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self._build()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        colors = self._colors
        user = SessionService.get_current_user()
        self._is_staff = user is not None and user.role in ("Admin", "Manager", "Staff")

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 14))
        ctk.CTkLabel(header, text="Order Management" if self._is_staff else "My Orders",
                     font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")

        toolbar = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 14))

        if self._is_staff:
            self.search_entry = ctk.CTkEntry(toolbar, placeholder_text="Search order #, customer name/email...", height=38, width=280)
            self.search_entry.pack(side="left", padx=12, pady=12)
            self.search_entry.bind("<Return>", lambda _e: self.refresh())
            ctk.CTkButton(toolbar, text="Search", width=90, command=self.refresh).pack(side="left", padx=6, pady=12)

        self.status_menu = ctk.CTkOptionMenu(toolbar, values=["All"] + list(ORDER_STATUSES), command=lambda _v: self.refresh())
        self.status_menu.pack(side="left", padx=6, pady=12)

        self.scroll_area = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_area.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        for widget in self.scroll_area.winfo_children():
            widget.destroy()

        user = SessionService.get_current_user()
        if not user:
            ctk.CTkLabel(self.scroll_area, text="Please log in to view orders.", text_color=self._colors["text_muted"]).pack(pady=40)
            return

        status_filter = self.status_menu.get()

        if self._is_staff:
            keyword = self.search_entry.get().strip()
            orders = OrderController.get_all_orders(status=status_filter, keyword=keyword)
        else:
            orders = OrderController.get_orders_for_user(user.user_id)
            if status_filter != "All":
                orders = [order for order in orders if order.status == status_filter]

        if not orders:
            ctk.CTkLabel(self.scroll_area, text="No orders found.", text_color=self._colors["text_muted"]).pack(pady=40)
            return

        for order in orders:
            self._render_order_card(order)

    def _render_order_card(self, order) -> None:
        colors = self._colors
        card = ctk.CTkFrame(self.scroll_area, fg_color=colors["surface"], corner_radius=14)
        card.pack(fill="x", pady=6)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(14, 6))

        left_info = ctk.CTkFrame(top_row, fg_color="transparent")
        left_info.pack(side="left")
        ctk.CTkLabel(left_info, text=order.order_number, font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w")
        subtitle = order.customer_name if self._is_staff else format_date(order.placed_at)
        ctk.CTkLabel(left_info, text=subtitle or "", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(anchor="w")

        status_color = colors.get(_STATUS_COLOR_KEYS.get(order.status, "primary"), colors["primary"])
        status_badge = ctk.CTkLabel(
            top_row, text=order.status, font=("Segoe UI", 11, "bold"), fg_color=status_color,
            text_color="#FFFFFF", corner_radius=8, width=90, height=26,
        )
        status_badge.pack(side="right")

        ctk.CTkLabel(top_row, text=format_currency(order.total_amount), font=("Segoe UI", 14, "bold"), text_color=colors["primary"]).pack(side="right", padx=12)

        items_summary = ", ".join(f"{item.product_name} x{item.quantity}" for item in order.items[:3])
        if len(order.items) > 3:
            items_summary += f" +{len(order.items) - 3} more"
        ctk.CTkLabel(card, text=items_summary, font=("Segoe UI", 11), text_color=colors["text_muted"], anchor="w", wraplength=700, justify="left").pack(fill="x", padx=16)

        action_row = ctk.CTkFrame(card, fg_color="transparent")
        action_row.pack(fill="x", padx=16, pady=(10, 14))

        ctk.CTkButton(action_row, text="View Timeline", width=120, height=30, fg_color=colors["surface_alt"], text_color=colors["text"],
                      command=lambda: self._show_timeline(order)).pack(side="left", padx=(0, 6))
        ctk.CTkButton(action_row, text="Invoice PDF", width=110, height=30, fg_color=colors["surface_alt"], text_color=colors["text"],
                      command=lambda: self._print_invoice(order)).pack(side="left", padx=6)

        if self._is_staff:
            self.status_advance_menu = ctk.CTkOptionMenu(
                action_row, values=list(ORDER_STATUSES), width=130,
                command=lambda new_status, o=order: self._change_status(o, new_status),
            )
            self.status_advance_menu.set(order.status)
            self.status_advance_menu.pack(side="right")
        else:
            if order.status not in ("Delivered", "Cancelled", "Returned", "Refunded"):
                ctk.CTkButton(action_row, text="Cancel Order", width=110, height=30, fg_color=colors["danger"], hover_color="#B93A2C",
                              command=lambda o=order: self._cancel_order(o)).pack(side="right")

    # ------------------------------------------------------------------ #
    def _show_timeline(self, order) -> None:
        colors = self._colors
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Timeline - {order.order_number}")
        dialog.geometry("380x420")
        dialog.grab_set()
        dialog.configure(fg_color=colors["background"])

        ctk.CTkLabel(dialog, text=f"Order Timeline", font=("Segoe UI", 16, "bold"), text_color=colors["text"]).pack(pady=(20, 4))
        ctk.CTkLabel(dialog, text=order.order_number, font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(pady=(0, 14))

        scroll = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        timeline = OrderController.get_timeline(order.order_id)
        for entry in timeline:
            row = ctk.CTkFrame(scroll, fg_color=colors["surface_alt"], corner_radius=8)
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=entry["status"], font=("Segoe UI", 12, "bold"), text_color=colors["primary"], anchor="w").pack(fill="x", padx=10, pady=(8, 0))
            ctk.CTkLabel(row, text=entry.get("note") or "", font=("Segoe UI", 10), text_color=colors["text"], anchor="w", wraplength=300, justify="left").pack(fill="x", padx=10)
            ctk.CTkLabel(row, text=format_date(entry["changed_at"]), font=("Segoe UI", 9), text_color=colors["text_muted"], anchor="w").pack(fill="x", padx=10, pady=(0, 8))

    def _print_invoice(self, order) -> None:
        try:
            path = InvoiceService.generate_invoice_pdf(order)
            show_toast(self.winfo_toplevel(), f"Invoice saved to {os.path.basename(path)}", "success")
            try:
                os.startfile(path)  # type: ignore[attr-defined]
            except AttributeError:
                pass  # not on Windows; file is still saved to disk
        except Exception as exc:  # noqa: BLE001
            show_toast(self.winfo_toplevel(), f"Could not generate invoice: {exc}", "error")

    def _change_status(self, order, new_status: str) -> None:
        if new_status == order.status:
            return
        try:
            OrderController.update_status(order.order_id, new_status)
            show_toast(self.winfo_toplevel(), f"Order {order.order_number} updated to '{new_status}'.", "success")
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            show_toast(self.winfo_toplevel(), str(exc), "error")

    def _cancel_order(self, order) -> None:
        try:
            OrderController.cancel_order(order.order_id)
            show_toast(self.winfo_toplevel(), f"Order {order.order_number} cancelled.", "info")
            self.refresh()
        except ValueError as exc:
            show_toast(self.winfo_toplevel(), str(exc), "error")
