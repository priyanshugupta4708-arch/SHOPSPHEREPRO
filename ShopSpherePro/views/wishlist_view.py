"""
views/wishlist_view.py
=======================
Customer Wishlist screen: grid of saved products with quick add-to-cart
and remove actions, reusing the `ProductCard` component.
"""

from __future__ import annotations

import customtkinter as ctk

from controllers.cart_controller import CartController
from controllers.customer_controller import CustomerController
from services.session_service import SessionService
from utils.theme import ThemeManager
from views.components.product_card import ProductCard
from views.components.toast import show_toast


class WishlistView(ctk.CTkFrame):
    """Grid view of the current customer's wishlist."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors

        ctk.CTkLabel(self, text="My Wishlist", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 14))

        self.scroll_area = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_area.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        for widget in self.scroll_area.winfo_children():
            widget.destroy()

        user = SessionService.get_current_user()
        colors = self._colors
        if not user:
            ctk.CTkLabel(self.scroll_area, text="Please log in to view your wishlist.", text_color=colors["text_muted"]).pack(pady=40)
            return

        products = CustomerController.get_wishlist_products(user.user_id)
        if not products:
            ctk.CTkLabel(self.scroll_area, text="Your wishlist is empty. Tap the heart icon on any product to save it here.",
                         text_color=colors["text_muted"], wraplength=400).pack(pady=40)
            return

        grid = ctk.CTkFrame(self.scroll_area, fg_color="transparent")
        grid.pack(fill="x")
        columns = 4
        for col in range(columns):
            grid.grid_columnconfigure(col, weight=1, uniform="wishlist")

        for index, product in enumerate(products):
            row, col = divmod(index, columns)
            card = ProductCard(
                grid, product=product,
                on_add_to_cart=self._add_to_cart,
                on_view=lambda p: None,
                on_wishlist=self._remove_from_wishlist,
                is_wishlisted=True,
            )
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

    def _add_to_cart(self, product) -> None:
        user = SessionService.get_current_user()
        if not user:
            return
        CartController.add_to_cart(user.user_id, product.product_id, 1)
        show_toast(self.winfo_toplevel(), f"Added '{product.name}' to cart.", "success")

    def _remove_from_wishlist(self, product) -> None:
        user = SessionService.get_current_user()
        if not user:
            return
        CustomerController.remove_from_wishlist(user.user_id, product.product_id)
        show_toast(self.winfo_toplevel(), "Removed from wishlist.", "info")
        self.refresh()
