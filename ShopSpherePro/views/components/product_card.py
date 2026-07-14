"""
views/components/product_card.py
=================================
A rounded "product card" used by the Shop grid: image placeholder,
name, price with discount strike-through, rating stars, stock/best
seller badges and quick Add-to-Cart / Wishlist buttons.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from models.product import Product
from utils.helpers import format_currency, truncate
from utils.theme import ThemeManager


class ProductCard(ctk.CTkFrame):
    """Card widget summarising a single product inside a grid layout."""

    def __init__(
        self,
        master,
        product: Product,
        on_add_to_cart: Callable[[Product], None],
        on_view: Callable[[Product], None],
        on_wishlist: Callable[[Product], None] | None = None,
        is_wishlisted: bool = False,
        **kwargs,
    ) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["surface"], corner_radius=14, width=230, height=320, **kwargs)
        self.grid_propagate(False)
        self._colors = colors
        self._product = product

        self._build(on_add_to_cart, on_view, on_wishlist, is_wishlisted)

    def _build(self, on_add_to_cart, on_view, on_wishlist, is_wishlisted) -> None:
        product = self._product
        colors = self._colors

        # --- image placeholder area ------------------------------------
        image_frame = ctk.CTkFrame(self, fg_color=colors["surface_alt"], corner_radius=10, height=140)
        image_frame.pack(fill="x", padx=12, pady=(12, 8))
        image_frame.pack_propagate(False)

        placeholder = ctk.CTkLabel(image_frame, text="\U0001F4E6", font=("Segoe UI", 40))
        placeholder.pack(expand=True)

        # --- badges -------------------------------------------------------
        badge_frame = ctk.CTkFrame(image_frame, fg_color="transparent")
        badge_frame.place(relx=0.03, rely=0.05)
        if product.is_out_of_stock:
            self._badge(badge_frame, "Out of Stock", colors["danger"])
        elif product.rating_count > 20 and product.rating >= 4.3:
            self._badge(badge_frame, "Best Seller", colors["success"])
        elif product.is_trending:
            self._badge(badge_frame, "Trending", colors["warning"])

        if product.discount_percent > 0:
            discount_badge = ctk.CTkLabel(
                image_frame, text=f"-{product.discount_percent:.0f}%", font=("Segoe UI", 11, "bold"),
                fg_color=colors["danger"], text_color="#FFFFFF", corner_radius=6,
            )
            discount_badge.place(relx=0.98, rely=0.05, anchor="ne")

        # --- name -----------------------------------------------------------
        name_label = ctk.CTkLabel(
            self, text=truncate(product.name, 32), font=("Segoe UI", 13, "bold"),
            text_color=colors["text"], anchor="w", justify="left",
        )
        name_label.pack(fill="x", padx=14)

        brand_label = ctk.CTkLabel(
            self, text=product.brand or " ", font=("Segoe UI", 10), text_color=colors["text_muted"], anchor="w",
        )
        brand_label.pack(fill="x", padx=14)

        # --- rating -------------------------------------------------------
        stars = "\u2605" * int(round(product.rating)) + "\u2606" * (5 - int(round(product.rating)))
        rating_label = ctk.CTkLabel(
            self, text=f"{stars}  ({product.rating_count})", font=("Segoe UI", 10),
            text_color=colors["warning"], anchor="w",
        )
        rating_label.pack(fill="x", padx=14, pady=(2, 0))

        # --- price ----------------------------------------------------------
        price_frame = ctk.CTkFrame(self, fg_color="transparent")
        price_frame.pack(fill="x", padx=14, pady=(6, 8))

        current_price = ctk.CTkLabel(
            price_frame, text=format_currency(product.discounted_price), font=("Segoe UI", 15, "bold"),
            text_color=colors["primary"],
        )
        current_price.pack(side="left")

        if product.discount_percent > 0:
            original_price = ctk.CTkLabel(
                price_frame, text=format_currency(product.price), font=("Segoe UI", 11),
                text_color=colors["text_muted"],
            )
            original_price.pack(side="left", padx=(8, 0))

        # --- action buttons ---------------------------------------------
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(fill="x", padx=12, pady=(0, 12), side="bottom")

        view_button = ctk.CTkButton(
            action_frame, text="View", width=70, height=32, font=("Segoe UI", 11),
            fg_color=colors["surface_alt"], hover_color=colors["primary_hover"], text_color=colors["text"],
            command=lambda: on_view(product),
        )
        view_button.pack(side="left")

        cart_button = ctk.CTkButton(
            action_frame, text="Add to Cart", height=32, font=("Segoe UI", 11, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"],
            state="disabled" if product.is_out_of_stock else "normal",
            command=lambda: on_add_to_cart(product),
        )
        cart_button.pack(side="left", padx=(6, 0), fill="x", expand=True)

        if on_wishlist:
            heart = "\u2764" if is_wishlisted else "\U0001F90D"
            wishlist_button = ctk.CTkButton(
                action_frame, text=heart, width=32, height=32, font=("Segoe UI", 13),
                fg_color=colors["surface_alt"], hover_color=colors["danger"],
                command=lambda: on_wishlist(product),
            )
            wishlist_button.pack(side="left", padx=(6, 0))

    def _badge(self, parent, text: str, color: str) -> None:
        badge = ctk.CTkLabel(
            parent, text=text, font=("Segoe UI", 9, "bold"), fg_color=color,
            text_color="#FFFFFF", corner_radius=6,
        )
        badge.pack(anchor="w", pady=1)
