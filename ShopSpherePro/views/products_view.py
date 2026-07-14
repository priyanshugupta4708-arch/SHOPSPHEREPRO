"""
views/products_view.py
=======================
Admin-facing Product Management screen: searchable/filterable table of
all products with Add / Edit / Delete actions, barcode display and
stock badges.
"""

from __future__ import annotations

import customtkinter as ctk

from controllers.catalog_controller import CategoryController
from controllers.product_controller import ProductController
from utils.helpers import format_currency
from utils.theme import ThemeManager
from views.components.data_table import DataTable
from views.components.toast import show_toast
from views.product_form import ProductFormDialog


class ProductsView(ctk.CTkFrame):
    """Product Management admin screen."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self._build()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        colors = self._colors
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 14))

        ctk.CTkLabel(header, text="Product Management", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")
        ctk.CTkButton(
            header, text="+ Add Product", height=38, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=self._open_add_dialog,
        ).pack(side="right")

        toolbar = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 14))

        self.search_entry = ctk.CTkEntry(toolbar, placeholder_text="Search by name, SKU, brand or barcode...", height=38, width=280)
        self.search_entry.pack(side="left", padx=12, pady=12)
        self.search_entry.bind("<Return>", lambda _e: self.refresh())

        categories = CategoryController.get_all()
        self._category_map = {"All Categories": None}
        self._category_map.update({c.name: c.category_id for c in categories})
        self.category_menu = ctk.CTkOptionMenu(toolbar, values=list(self._category_map.keys()), command=lambda _v: self.refresh())
        self.category_menu.pack(side="left", padx=6, pady=12)

        self.stock_menu = ctk.CTkOptionMenu(
            toolbar, values=["All Stock", "In Stock Only"], command=lambda _v: self.refresh(),
        )
        self.stock_menu.pack(side="left", padx=6, pady=12)

        self.sort_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["newest", "oldest", "price_low_high", "price_high_low", "rating", "popularity", "alphabetical"],
            command=lambda _v: self.refresh(),
        )
        self.sort_menu.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(toolbar, text="Search", width=90, command=self.refresh).pack(side="left", padx=6, pady=12)

        self.table = DataTable(
            self,
            columns=[
                ("SKU", 1), ("Name", 3), ("Category", 2), ("Price", 1),
                ("Stock", 1), ("Status", 1), ("Actions", 2),
            ],
            height=440,
        )
        self.table.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        keyword = self.search_entry.get().strip()
        category_id = self._category_map.get(self.category_menu.get())
        in_stock_only = self.stock_menu.get() == "In Stock Only"
        sort_by = self.sort_menu.get()

        products = ProductController.search(
            keyword=keyword, category_id=category_id, in_stock_only=in_stock_only, sort_by=sort_by,
        )

        self.table.clear_rows()
        if not products:
            self.table.show_empty_state("No products match your search.")
            return

        for product in products:
            status_text = product.stock_badge
            self.table.add_row(
                values=[
                    product.sku,
                    product.name,
                    product.category_name or "-",
                    format_currency(product.discounted_price),
                    product.stock_quantity,
                    status_text,
                    "",
                ],
                actions=[
                    ("Edit", lambda p=product: self._open_edit_dialog(p)),
                    ("Delete", lambda p=product: self._confirm_delete(p)),
                ],
            )

    # ------------------------------------------------------------------ #
    def _open_add_dialog(self) -> None:
        ProductFormDialog(self, on_saved=self.refresh)

    def _open_edit_dialog(self, product) -> None:
        ProductFormDialog(self, on_saved=self.refresh, product=product)

    def _confirm_delete(self, product) -> None:
        colors = self._colors
        dialog = ctk.CTkToplevel(self)
        dialog.title("Confirm Delete")
        dialog.geometry("360x180")
        dialog.grab_set()
        dialog.configure(fg_color=colors["background"])

        ctk.CTkLabel(
            dialog, text=f"Delete '{product.name}'?", font=("Segoe UI", 14, "bold"), text_color=colors["text"],
        ).pack(pady=(24, 4))
        ctk.CTkLabel(
            dialog, text="This action cannot be undone.", font=("Segoe UI", 11), text_color=colors["text_muted"],
        ).pack(pady=(0, 20))

        button_row = ctk.CTkFrame(dialog, fg_color="transparent")
        button_row.pack(fill="x", padx=24)

        def do_delete() -> None:
            ProductController.delete_product(product.product_id)
            dialog.destroy()
            show_toast(self.winfo_toplevel(), f"'{product.name}' deleted.", "success")
            self.refresh()

        ctk.CTkButton(button_row, text="Cancel", fg_color=colors["surface_alt"], text_color=colors["text"], command=dialog.destroy).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(button_row, text="Delete", fg_color=colors["danger"], hover_color="#B93A2C", command=do_delete).pack(side="left", fill="x", expand=True, padx=(6, 0))
