"""
views/cart_view.py
===================
Modern shopping cart screen: quantity increment/decrement, remove,
save-for-later / move-to-cart, coupon application, GST + shipping
computed summary, and a "Proceed to Checkout" action.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import DEFAULT_GST_PERCENT, DEFAULT_SHIPPING_CHARGE, FREE_SHIPPING_THRESHOLD
from controllers.cart_controller import CartController
from controllers.settings_controller import SettingsController
from services.session_service import SessionService
from utils.helpers import format_currency
from utils.theme import ThemeManager
from views.components.toast import show_toast


class CartView(ctk.CTkFrame):
    """Shopping cart screen."""

    def __init__(self, master, on_checkout: Callable[[], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self.on_checkout = on_checkout
        self._applied_coupon = None
        self._build()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        colors = self._colors
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 14))
        ctk.CTkLabel(header, text="Shopping Cart", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.items_frame = ctk.CTkScrollableFrame(body, fg_color=colors["surface"], corner_radius=14)
        self.items_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.summary_frame = ctk.CTkFrame(body, fg_color=colors["surface"], corner_radius=14)
        self.summary_frame.grid(row=0, column=1, sticky="nsew")

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        for widget in self.items_frame.winfo_children():
            widget.destroy()
        for widget in self.summary_frame.winfo_children():
            widget.destroy()

        user = SessionService.get_current_user()
        if not user:
            self._render_login_prompt()
            return

        cart_items = CartController.get_cart_items(user.user_id)
        saved_items = CartController.get_saved_for_later(user.user_id)

        if not cart_items:
            self._render_empty_cart()
        else:
            for item in cart_items:
                self._render_cart_row(item)

        if saved_items:
            colors = self._colors
            ctk.CTkLabel(self.items_frame, text="Saved for Later", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", padx=16, pady=(16, 8))
            for item in saved_items:
                self._render_saved_row(item)

        self._render_summary(cart_items)

    def _render_login_prompt(self) -> None:
        colors = self._colors
        ctk.CTkLabel(self.items_frame, text="Please log in to view your cart.", font=("Segoe UI", 13), text_color=colors["text_muted"]).pack(pady=40)

    def _render_empty_cart(self) -> None:
        colors = self._colors
        empty_frame = ctk.CTkFrame(self.items_frame, fg_color="transparent")
        empty_frame.pack(pady=60)
        ctk.CTkLabel(empty_frame, text="\U0001F6D2", font=("Segoe UI", 48)).pack()
        ctk.CTkLabel(empty_frame, text="Your cart is empty", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(pady=(10, 0))
        ctk.CTkLabel(empty_frame, text="Browse the shop and add products you love!", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack()

    def _render_cart_row(self, item) -> None:
        colors = self._colors
        row = ctk.CTkFrame(self.items_frame, fg_color=colors["surface_alt"], corner_radius=10)
        row.pack(fill="x", padx=14, pady=6)

        info_col = ctk.CTkFrame(row, fg_color="transparent")
        info_col.pack(side="left", fill="both", expand=True, padx=12, pady=10)
        ctk.CTkLabel(info_col, text=item.product_name, font=("Segoe UI", 13, "bold"), text_color=colors["text"], anchor="w").pack(fill="x")
        ctk.CTkLabel(info_col, text=f"{format_currency(item.unit_price)} each", font=("Segoe UI", 11), text_color=colors["text_muted"], anchor="w").pack(fill="x")

        qty_col = ctk.CTkFrame(row, fg_color="transparent")
        qty_col.pack(side="left", padx=10)
        ctk.CTkButton(qty_col, text="-", width=28, height=28, command=lambda: self._update_qty(item, -1)).pack(side="left")
        ctk.CTkLabel(qty_col, text=str(item.quantity), width=30, font=("Segoe UI", 12, "bold"), text_color=colors["text"]).pack(side="left", padx=6)
        ctk.CTkButton(qty_col, text="+", width=28, height=28, command=lambda: self._update_qty(item, 1)).pack(side="left")

        ctk.CTkLabel(row, text=format_currency(item.line_total), font=("Segoe UI", 13, "bold"), text_color=colors["primary"], width=90).pack(side="left", padx=10)

        action_col = ctk.CTkFrame(row, fg_color="transparent")
        action_col.pack(side="left", padx=10)
        ctk.CTkButton(action_col, text="Save", width=60, height=28, fg_color=colors["surface"], text_color=colors["text"],
                      command=lambda: self._save_for_later(item)).pack(side="left", padx=2)
        ctk.CTkButton(action_col, text="Remove", width=70, height=28, fg_color=colors["danger"], hover_color="#B93A2C",
                      command=lambda: self._remove(item)).pack(side="left", padx=2)

    def _render_saved_row(self, item) -> None:
        colors = self._colors
        row = ctk.CTkFrame(self.items_frame, fg_color=colors["surface_alt"], corner_radius=10)
        row.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(row, text=item.product_name, font=("Segoe UI", 12), text_color=colors["text"]).pack(side="left", padx=12, pady=8)
        ctk.CTkButton(row, text="Move to Cart", width=110, height=28, fg_color=colors["primary"],
                      command=lambda: self._move_to_cart(item)).pack(side="right", padx=10)

    def _render_summary(self, cart_items) -> None:
        colors = self._colors
        ctk.CTkLabel(self.summary_frame, text="Order Summary", font=("Segoe UI", 16, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(18, 12))

        coupon_row = ctk.CTkFrame(self.summary_frame, fg_color="transparent")
        coupon_row.pack(fill="x", padx=18, pady=(0, 10))
        self.coupon_entry = ctk.CTkEntry(coupon_row, placeholder_text="Coupon code", height=36)
        self.coupon_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(coupon_row, text="Apply", width=70, height=36, command=lambda: self._apply_coupon(cart_items)).pack(side="left", padx=(6, 0))

        self.coupon_status_label = ctk.CTkLabel(self.summary_frame, text="", font=("Segoe UI", 10), text_color=colors["success"], wraplength=240)
        self.coupon_status_label.pack(anchor="w", padx=18)

        gst_percent = SettingsController.get_float("gst_percent", DEFAULT_GST_PERCENT)
        shipping_charge = SettingsController.get_float("shipping_charge", DEFAULT_SHIPPING_CHARGE)
        free_shipping_threshold = SettingsController.get_float("free_shipping_threshold", FREE_SHIPPING_THRESHOLD)

        summary = CartController.calculate_summary(
            cart_items, coupon=self._applied_coupon, gst_percent=gst_percent,
            shipping_charge=shipping_charge, free_shipping_threshold=free_shipping_threshold,
        )

        self._summary_lines_frame = ctk.CTkFrame(self.summary_frame, fg_color="transparent")
        self._summary_lines_frame.pack(fill="x", padx=18, pady=(10, 0))
        self._render_summary_lines(summary)

        ctk.CTkButton(
            self.summary_frame, text="Proceed to Checkout", height=44, font=("Segoe UI", 13, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"],
            state="disabled" if not cart_items else "normal",
            command=self.on_checkout,
        ).pack(fill="x", padx=18, pady=20)

    def _render_summary_lines(self, summary: dict) -> None:
        colors = self._colors
        for widget in self._summary_lines_frame.winfo_children():
            widget.destroy()

        lines = [
            ("Subtotal", summary["subtotal"], colors["text"]),
            ("Discount", -summary["discount"], colors["success"]),
            ("GST", summary["gst_amount"], colors["text"]),
            ("Shipping", summary["shipping_charge"], colors["text"]),
        ]
        for label, amount, color in lines:
            row = ctk.CTkFrame(self._summary_lines_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(side="left")
            ctk.CTkLabel(row, text=format_currency(amount), font=("Segoe UI", 12), text_color=color).pack(side="right")

        total_row = ctk.CTkFrame(self._summary_lines_frame, fg_color="transparent")
        total_row.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(total_row, text="Total", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(side="left")
        ctk.CTkLabel(total_row, text=format_currency(summary["total"]), font=("Segoe UI", 15, "bold"), text_color=colors["primary"]).pack(side="right")

    # ------------------------------------------------------------------ #
    def _update_qty(self, item, delta: int) -> None:
        new_quantity = item.quantity + delta
        if new_quantity > item.stock_quantity:
            show_toast(self.winfo_toplevel(), "Cannot exceed available stock.", "warning")
            return
        CartController.update_quantity(item.cart_item_id, new_quantity)
        self.refresh()

    def _remove(self, item) -> None:
        CartController.remove_item(item.cart_item_id)
        show_toast(self.winfo_toplevel(), "Item removed from cart.", "info")
        self.refresh()

    def _save_for_later(self, item) -> None:
        CartController.save_for_later(item.cart_item_id)
        self.refresh()

    def _move_to_cart(self, item) -> None:
        CartController.move_to_cart(item.cart_item_id)
        self.refresh()

    def _apply_coupon(self, cart_items) -> None:
        code = self.coupon_entry.get().strip()
        if not code:
            return
        subtotal = sum(item.line_total for item in cart_items)
        coupon, message = CartController.validate_coupon(code, subtotal)
        self._applied_coupon = coupon
        color = self._colors["success"] if coupon else self._colors["danger"]
        self.coupon_status_label.configure(text=message, text_color=color)

        gst_percent = SettingsController.get_float("gst_percent", DEFAULT_GST_PERCENT)
        shipping_charge = SettingsController.get_float("shipping_charge", DEFAULT_SHIPPING_CHARGE)
        free_shipping_threshold = SettingsController.get_float("free_shipping_threshold", FREE_SHIPPING_THRESHOLD)
        summary = CartController.calculate_summary(
            cart_items, coupon=self._applied_coupon, gst_percent=gst_percent,
            shipping_charge=shipping_charge, free_shipping_threshold=free_shipping_threshold,
        )
        self._render_summary_lines(summary)

    def get_applied_coupon(self):
        return self._applied_coupon
