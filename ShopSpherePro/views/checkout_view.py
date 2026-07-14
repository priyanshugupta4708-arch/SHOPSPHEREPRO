"""
views/checkout_view.py
=======================
Checkout screen: billing/shipping address (pick a saved address or
enter a new one), delivery method, payment method selection, final
order summary and order placement (which generates the invoice PDF).
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import DEFAULT_GST_PERCENT, DEFAULT_SHIPPING_CHARGE, FREE_SHIPPING_THRESHOLD, PAYMENT_METHODS
from controllers.cart_controller import CartController
from controllers.customer_controller import CustomerController
from controllers.order_controller import OrderController
from controllers.settings_controller import SettingsController
from services.invoice_service import InvoiceService
from services.session_service import SessionService
from utils.helpers import format_currency
from utils.theme import ThemeManager
from utils.validators import validate_required, validate_phone, validate_pincode
from views.components.toast import show_toast


class CheckoutView(ctk.CTkFrame):
    """Checkout screen shown after 'Proceed to Checkout'."""

    def __init__(self, master, on_order_placed: Callable[[], None], get_coupon: Callable, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self.on_order_placed = on_order_placed
        self.get_coupon = get_coupon
        self._use_same_address = ctk.BooleanVar(value=True)
        self._build()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        colors = self._colors
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 14))
        ctk.CTkLabel(header, text="Checkout", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        self._build_address_section(body)
        self._build_delivery_section(body)
        self._build_payment_section(body)
        self._build_summary_section(body)

        self.error_label = ctk.CTkLabel(body, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        self.error_label.pack(anchor="w", pady=(8, 0))

        ctk.CTkButton(
            body, text="Place Order", height=46, font=("Segoe UI", 14, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"], command=self._place_order,
        ).pack(fill="x", pady=(16, 30))

    def _build_address_section(self, parent) -> None:
        colors = self._colors
        card = ctk.CTkFrame(parent, fg_color=colors["surface"], corner_radius=14)
        card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(card, text="Shipping Address", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(16, 8))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=(0, 16))

        self.name_entry = self._field(inner, "Full Name", 0, 0)
        self.phone_entry = self._field(inner, "Phone", 0, 1)
        self.line1_entry = self._field(inner, "Address Line 1", 1, 0, columnspan=2)
        self.line2_entry = self._field(inner, "Address Line 2 (optional)", 2, 0, columnspan=2)
        self.city_entry = self._field(inner, "City", 3, 0)
        self.state_entry = self._field(inner, "State", 3, 1)
        self.pincode_entry = self._field(inner, "Pincode", 4, 0)

        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=1)

        same_billing_check = ctk.CTkCheckBox(
            card, text="Billing address same as shipping", variable=self._use_same_address, font=("Segoe UI", 11),
        )
        same_billing_check.pack(anchor="w", padx=18, pady=(0, 16))

    def _field(self, parent, label: str, row: int, col: int, columnspan: int = 1) -> ctk.CTkEntry:
        colors = self._colors
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.grid(row=row * 2, column=col, columnspan=columnspan, sticky="ew", padx=4, pady=(6, 0))
        ctk.CTkLabel(wrapper, text=label, font=("Segoe UI", 11), text_color=colors["text"], anchor="w").pack(fill="x")
        entry = ctk.CTkEntry(parent, height=38)
        entry.grid(row=row * 2 + 1, column=col, columnspan=columnspan, sticky="ew", padx=4, pady=(0, 6))
        return entry

    def _build_delivery_section(self, parent) -> None:
        colors = self._colors
        card = ctk.CTkFrame(parent, fg_color=colors["surface"], corner_radius=14)
        card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(card, text="Delivery Method", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(16, 8))

        self.delivery_var = ctk.StringVar(value="Standard (3-5 days)")
        for option in ["Standard (3-5 days)", "Express (1-2 days)", "Same Day Delivery"]:
            ctk.CTkRadioButton(card, text=option, variable=self.delivery_var, value=option).pack(anchor="w", padx=18, pady=4)
        ctk.CTkLabel(card, text="", height=8).pack()

    def _build_payment_section(self, parent) -> None:
        colors = self._colors
        card = ctk.CTkFrame(parent, fg_color=colors["surface"], corner_radius=14)
        card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(card, text="Payment Method", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(16, 8))

        self.payment_var = ctk.StringVar(value=PAYMENT_METHODS[0])
        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=18, pady=(0, 16))
        for index, method in enumerate(PAYMENT_METHODS):
            row, col = divmod(index, 2)
            ctk.CTkRadioButton(grid, text=method, variable=self.payment_var, value=method).grid(row=row, column=col, sticky="w", padx=6, pady=6)

        self.qr_label = ctk.CTkLabel(card, text="", font=("Segoe UI", 10), text_color=colors["text_muted"])
        self.qr_label.pack(anchor="w", padx=18, pady=(0, 12))

        def on_payment_change(*_args) -> None:
            if self.payment_var.get() == "UPI":
                self.qr_label.configure(text="\U0001F4F1 Scan the UPI QR code shown at payment (simulated).")
            else:
                self.qr_label.configure(text="")
        self.payment_var.trace_add("write", on_payment_change)

    def _build_summary_section(self, parent) -> None:
        colors = self._colors
        self.summary_card = ctk.CTkFrame(parent, fg_color=colors["surface"], corner_radius=14)
        self.summary_card.pack(fill="x")
        ctk.CTkLabel(self.summary_card, text="Order Summary", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(16, 8))
        self.summary_lines_frame = ctk.CTkFrame(self.summary_card, fg_color="transparent")
        self.summary_lines_frame.pack(fill="x", padx=18, pady=(0, 16))
        self.refresh_summary()

    def refresh_summary(self) -> None:
        for widget in self.summary_lines_frame.winfo_children():
            widget.destroy()

        user = SessionService.get_current_user()
        colors = self._colors
        if not user:
            ctk.CTkLabel(self.summary_lines_frame, text="Please log in.", text_color=colors["text_muted"]).pack()
            return

        cart_items = CartController.get_cart_items(user.user_id)
        coupon = self.get_coupon()
        gst_percent = SettingsController.get_float("gst_percent", DEFAULT_GST_PERCENT)
        shipping_charge = SettingsController.get_float("shipping_charge", DEFAULT_SHIPPING_CHARGE)
        free_shipping_threshold = SettingsController.get_float("free_shipping_threshold", FREE_SHIPPING_THRESHOLD)
        summary = CartController.calculate_summary(
            cart_items, coupon=coupon, gst_percent=gst_percent,
            shipping_charge=shipping_charge, free_shipping_threshold=free_shipping_threshold,
        )
        self._current_summary = summary
        self._current_items = cart_items
        self._current_coupon = coupon

        for label, amount in [
            ("Items", f"{sum(i.quantity for i in cart_items)}"),
            ("Subtotal", format_currency(summary["subtotal"])),
            ("Discount", f"-{format_currency(summary['discount'])}"),
            ("GST", format_currency(summary["gst_amount"])),
            ("Shipping", format_currency(summary["shipping_charge"])),
        ]:
            row = ctk.CTkFrame(self.summary_lines_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(side="left")
            ctk.CTkLabel(row, text=str(amount), font=("Segoe UI", 12), text_color=colors["text"]).pack(side="right")

        total_row = ctk.CTkFrame(self.summary_lines_frame, fg_color="transparent")
        total_row.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(total_row, text="Grand Total", font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(side="left")
        ctk.CTkLabel(total_row, text=format_currency(summary["total"]), font=("Segoe UI", 15, "bold"), text_color=colors["primary"]).pack(side="right")

    # ------------------------------------------------------------------ #
    def _place_order(self) -> None:
        user = SessionService.get_current_user()
        if not user:
            self.error_label.configure(text="Please log in to place an order.")
            return

        full_name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        line1 = self.line1_entry.get().strip()
        line2 = self.line2_entry.get().strip()
        city = self.city_entry.get().strip()
        state = self.state_entry.get().strip()
        pincode = self.pincode_entry.get().strip()

        for is_valid, message in [
            validate_required(full_name, "Full name"),
            validate_phone(phone),
            validate_required(line1, "Address line 1"),
            validate_required(city, "City"),
            validate_required(state, "State"),
            validate_pincode(pincode),
        ]:
            if not is_valid:
                self.error_label.configure(text=message)
                return

        address_text = f"{full_name}\n{phone}\n{line1}\n{line2}\n{city}, {state} - {pincode}"
        cart_items = CartController.get_cart_items(user.user_id)
        if not cart_items:
            self.error_label.configure(text="Your cart is empty.")
            return

        coupon = self.get_coupon()
        gst_percent = SettingsController.get_float("gst_percent", DEFAULT_GST_PERCENT)
        shipping_charge = SettingsController.get_float("shipping_charge", DEFAULT_SHIPPING_CHARGE)
        free_shipping_threshold = SettingsController.get_float("free_shipping_threshold", FREE_SHIPPING_THRESHOLD)
        summary = CartController.calculate_summary(
            cart_items, coupon=coupon, gst_percent=gst_percent,
            shipping_charge=shipping_charge, free_shipping_threshold=free_shipping_threshold,
        )

        try:
            order = OrderController.place_order(
                user_id=user.user_id,
                cart_items=cart_items,
                billing_address=address_text,
                shipping_address=address_text,
                delivery_method=self.delivery_var.get(),
                payment_method=self.payment_var.get(),
                summary=summary,
                coupon=coupon,
            )
        except ValueError as exc:
            self.error_label.configure(text=str(exc))
            return

        try:
            InvoiceService.generate_invoice_pdf(order)
        except Exception:
            pass  # invoice generation failure should never block order confirmation

        self.error_label.configure(text="")
        show_toast(self.winfo_toplevel(), f"Order {order.order_number} placed successfully!", "success")
        self._show_confirmation(order)

    def _show_confirmation(self, order) -> None:
        colors = self._colors
        dialog = ctk.CTkToplevel(self)
        dialog.title("Order Confirmed")
        dialog.geometry("400x320")
        dialog.grab_set()
        dialog.configure(fg_color=colors["background"])

        ctk.CTkLabel(dialog, text="\u2705", font=("Segoe UI", 48)).pack(pady=(30, 6))
        ctk.CTkLabel(dialog, text="Order Placed Successfully!", font=("Segoe UI", 16, "bold"), text_color=colors["text"]).pack()
        ctk.CTkLabel(dialog, text=f"Order Number: {order.order_number}", font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(pady=(6, 0))
        ctk.CTkLabel(dialog, text=f"Total: {format_currency(order.total_amount)}", font=("Segoe UI", 13, "bold"), text_color=colors["primary"]).pack(pady=(4, 20))

        def close_and_navigate() -> None:
            dialog.destroy()
            self.on_order_placed()

        ctk.CTkButton(
            dialog, text="View My Orders", height=42, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=close_and_navigate,
        ).pack(fill="x", padx=30, pady=(0, 10))
