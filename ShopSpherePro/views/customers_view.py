"""
views/customers_view.py
========================
Admin-facing Customer Management screen: searchable customer list with
purchase statistics, and a profile dialog showing order history,
saved addresses and loyalty details.
"""

from __future__ import annotations

import customtkinter as ctk

from controllers.customer_controller import CustomerController
from controllers.order_controller import OrderController
from utils.helpers import format_currency, format_date
from utils.theme import ThemeManager
from views.components.data_table import DataTable
from views.components.toast import show_toast


class CustomersView(ctk.CTkFrame):
    """Customer Management admin screen."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self._build()
        self.refresh()

    def _build(self) -> None:
        colors = self._colors
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 14))
        ctk.CTkLabel(header, text="Customer Management", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")

        toolbar = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 14))
        self.search_entry = ctk.CTkEntry(toolbar, placeholder_text="Search by name, email or phone...", height=38, width=300)
        self.search_entry.pack(side="left", padx=12, pady=12)
        self.search_entry.bind("<Return>", lambda _e: self.refresh())
        ctk.CTkButton(toolbar, text="Search", width=90, command=self.refresh).pack(side="left", padx=6, pady=12)

        self.table = DataTable(
            self, columns=[("Name", 2), ("Email", 2), ("Phone", 1), ("Membership", 1), ("Orders", 1), ("Total Spend", 1), ("Actions", 1)],
            height=460,
        )
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        keyword = self.search_entry.get().strip()
        customers = CustomerController.get_all_customers(keyword)
        self.table.clear_rows()
        if not customers:
            self.table.show_empty_state("No customers found.")
            return
        for customer in customers:
            self.table.add_row(
                values=[
                    customer.full_name, customer.email, customer.phone or "-",
                    customer.membership_level, customer.total_orders, format_currency(customer.total_spend), "",
                ],
                actions=[
                    ("View", lambda c=customer: self._open_profile(c)),
                    ("Block" if customer.is_active else "Unblock", lambda c=customer: self._toggle_active(c)),
                ],
            )

    def _toggle_active(self, customer) -> None:
        CustomerController.set_active(customer.user_id, not customer.is_active)
        show_toast(self.winfo_toplevel(), f"{customer.full_name} {'unblocked' if not customer.is_active else 'blocked'}.", "info")
        self.refresh()

    def _open_profile(self, customer) -> None:
        CustomerProfileDialog(self, customer)


class CustomerProfileDialog(ctk.CTkToplevel):
    """Read-only profile detail dialog for a single customer."""

    def __init__(self, master, customer) -> None:
        super().__init__(master)
        colors = ThemeManager.colors()
        self.title(customer.full_name)
        self.geometry("520x600")
        self.configure(fg_color=colors["background"])
        self.grab_set()

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(scroll, text=customer.full_name, font=("Segoe UI", 20, "bold"), text_color=colors["text"]).pack(anchor="w")
        ctk.CTkLabel(scroll, text=customer.email, font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(anchor="w")
        ctk.CTkLabel(scroll, text=customer.phone or "No phone on file", font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(anchor="w", pady=(0, 14))

        stats_row = ctk.CTkFrame(scroll, fg_color=colors["surface"], corner_radius=12)
        stats_row.pack(fill="x", pady=(0, 14))
        for label, value in [
            ("Membership", customer.membership_level),
            ("Loyalty Points", str(customer.loyalty_points)),
            ("Total Orders", str(customer.total_orders)),
            ("Total Spend", format_currency(customer.total_spend)),
            ("Joined", format_date(customer.created_at, "%d %b %Y")),
        ]:
            row = ctk.CTkFrame(stats_row, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=6)
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 11), text_color=colors["text_muted"], width=140, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=("Segoe UI", 11, "bold"), text_color=colors["text"], anchor="w").pack(side="left")

        ctk.CTkLabel(scroll, text="Saved Addresses", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(6, 8))
        addresses = CustomerController.get_addresses(customer.user_id)
        if not addresses:
            ctk.CTkLabel(scroll, text="No saved addresses.", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(anchor="w")
        for address in addresses:
            address_text = f"{address['label']}: {address['line1']}, {address['city']}, {address['state']} - {address['pincode']}"
            ctk.CTkLabel(scroll, text=address_text, font=("Segoe UI", 11), text_color=colors["text_muted"], wraplength=440, justify="left").pack(anchor="w", pady=2)

        ctk.CTkLabel(scroll, text="Order History", font=("Segoe UI", 14, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(16, 8))
        orders = OrderController.get_orders_for_user(customer.user_id)
        if not orders:
            ctk.CTkLabel(scroll, text="No orders placed yet.", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(anchor="w")
        for order in orders[:15]:
            row = ctk.CTkFrame(scroll, fg_color=colors["surface_alt"], corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=order.order_number, font=("Segoe UI", 11, "bold"), text_color=colors["text"]).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(row, text=order.status, font=("Segoe UI", 10), text_color=colors["primary"]).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=format_currency(order.total_amount), font=("Segoe UI", 11, "bold"), text_color=colors["success"]).pack(side="right", padx=10)
