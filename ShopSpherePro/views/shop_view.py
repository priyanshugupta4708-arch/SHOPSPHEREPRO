"""
views/shop_view.py
===================
Customer-facing shopping screen: searchable/filterable product grid,
quick-view dialog with full description and reviews, add-to-cart /
wishlist actions, "Recently Viewed" and rule-based "Recommended for
You" rails.
"""

from __future__ import annotations

import customtkinter as ctk

from controllers.cart_controller import CartController
from controllers.catalog_controller import CategoryController
from controllers.customer_controller import CustomerController
from controllers.product_controller import ProductController
from models.product import Product
from services.session_service import SessionService
from utils.helpers import format_currency, format_date, recommend_products_rule_based
from utils.theme import ThemeManager
from views.components.product_card import ProductCard
from views.components.toast import show_toast


class ShopView(ctk.CTkFrame):
    """Product browsing / shopping screen for customers (and staff previewing the store)."""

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
        ctk.CTkLabel(header, text="Shop", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(side="left")

        toolbar = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 14))

        self.search_entry = ctk.CTkEntry(toolbar, placeholder_text="Search products...", height=38, width=260)
        self.search_entry.pack(side="left", padx=12, pady=12)
        self.search_entry.bind("<Return>", lambda _e: self.refresh())

        categories = CategoryController.get_all(active_only=True)
        self._category_map = {"All Categories": None}
        self._category_map.update({c.name: c.category_id for c in categories})
        self.category_menu = ctk.CTkOptionMenu(toolbar, values=list(self._category_map.keys()), command=lambda _v: self.refresh())
        self.category_menu.pack(side="left", padx=6, pady=12)

        self.sort_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["newest", "price_low_high", "price_high_low", "rating", "popularity", "alphabetical"],
            command=lambda _v: self.refresh(),
        )
        self.sort_menu.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(toolbar, text="Search", width=90, command=self.refresh).pack(side="left", padx=6, pady=12)

        self.scroll_area = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_area.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        for widget in self.scroll_area.winfo_children():
            widget.destroy()

        user = SessionService.get_current_user()

        self._render_section_title("Recommended for You" if user else "Featured Products")
        self._render_recommendations(user)

        keyword = self.search_entry.get().strip()
        category_id = self._category_map.get(self.category_menu.get())
        sort_by = self.sort_menu.get()
        products = ProductController.search(
            keyword=keyword, category_id=category_id, sort_by=sort_by, in_stock_only=False,
        )

        self._render_section_title(f"All Products ({len(products)})")
        self._render_grid(products, user)

    def _render_section_title(self, text: str) -> None:
        colors = self._colors
        ctk.CTkLabel(self.scroll_area, text=text, font=("Segoe UI", 16, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 8))

    def _render_recommendations(self, user) -> None:
        if user:
            recently_viewed = CustomerController.get_recently_viewed(user.user_id, limit=10)
            viewed_category_ids = [p.category_id for p in recently_viewed if p.category_id]
            candidates = ProductController.get_all(active_only=True)
            recommended = recommend_products_rule_based(viewed_category_ids, candidates, limit=6)
        else:
            recommended = ProductController.get_featured(6)

        if not recommended:
            recommended = ProductController.get_trending(6)

        self._render_grid(recommended, user, wrap_length=None)

    def _render_grid(self, products: list[Product], user, wrap_length: int | None = 4) -> None:
        colors = self._colors
        if not products:
            ctk.CTkLabel(self.scroll_area, text="No products found.", text_color=colors["text_muted"]).pack(pady=20)
            return

        grid_frame = ctk.CTkFrame(self.scroll_area, fg_color="transparent")
        grid_frame.pack(fill="x", pady=(0, 10))
        columns = 4
        for col in range(columns):
            grid_frame.grid_columnconfigure(col, weight=1, uniform="shop")

        wishlisted_ids = set()
        if user:
            wishlisted_ids = {p.product_id for p in CustomerController.get_wishlist_products(user.user_id)}

        for index, product in enumerate(products):
            row, col = divmod(index, columns)
            card = ProductCard(
                grid_frame, product=product,
                on_add_to_cart=self._handle_add_to_cart,
                on_view=self._handle_view,
                on_wishlist=self._handle_wishlist if user else None,
                is_wishlisted=product.product_id in wishlisted_ids,
            )
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

    # ------------------------------------------------------------------ #
    def _handle_add_to_cart(self, product: Product) -> None:
        user = SessionService.get_current_user()
        if not user:
            show_toast(self.winfo_toplevel(), "Please log in to add items to your cart.", "warning")
            return
        CartController.add_to_cart(user.user_id, product.product_id, 1)
        show_toast(self.winfo_toplevel(), f"Added '{product.name}' to cart.", "success")

    def _handle_wishlist(self, product: Product) -> None:
        user = SessionService.get_current_user()
        if not user:
            return
        if CustomerController.is_in_wishlist(user.user_id, product.product_id):
            CustomerController.remove_from_wishlist(user.user_id, product.product_id)
            show_toast(self.winfo_toplevel(), "Removed from wishlist.", "info")
        else:
            CustomerController.add_to_wishlist(user.user_id, product.product_id)
            show_toast(self.winfo_toplevel(), "Added to wishlist.", "success")
        self.refresh()

    def _handle_view(self, product: Product) -> None:
        user = SessionService.get_current_user()
        if user:
            CustomerController.record_view(user.user_id, product.product_id)
        ProductQuickViewDialog(self, product, on_add_to_cart=self._handle_add_to_cart)


class ProductQuickViewDialog(ctk.CTkToplevel):
    """Modal dialog showing full product details, reviews and rating."""

    def __init__(self, master, product: Product, on_add_to_cart) -> None:
        super().__init__(master)
        colors = ThemeManager.colors()
        self.title(product.name)
        self.geometry("520x620")
        self.configure(fg_color=colors["background"])
        self.grab_set()

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        image_placeholder = ctk.CTkFrame(scroll, fg_color=colors["surface_alt"], corner_radius=12, height=180)
        image_placeholder.pack(fill="x", pady=(0, 14))
        image_placeholder.pack_propagate(False)
        ctk.CTkLabel(image_placeholder, text="\U0001F4E6", font=("Segoe UI", 56)).pack(expand=True)

        ctk.CTkLabel(scroll, text=product.name, font=("Segoe UI", 20, "bold"), text_color=colors["text"], wraplength=460, justify="left").pack(anchor="w")
        ctk.CTkLabel(scroll, text=f"{product.brand or ''}  \u2022  {product.category_name or ''}", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(anchor="w", pady=(2, 10))

        stars = "\u2605" * int(round(product.rating)) + "\u2606" * (5 - int(round(product.rating)))
        ctk.CTkLabel(scroll, text=f"{stars}  {product.rating:.1f} ({product.rating_count} reviews)", font=("Segoe UI", 12), text_color=colors["warning"]).pack(anchor="w", pady=(0, 10))

        price_row = ctk.CTkFrame(scroll, fg_color="transparent")
        price_row.pack(anchor="w", pady=(0, 10))
        ctk.CTkLabel(price_row, text=format_currency(product.discounted_price), font=("Segoe UI", 22, "bold"), text_color=colors["primary"]).pack(side="left")
        if product.discount_percent > 0:
            ctk.CTkLabel(price_row, text=format_currency(product.price), font=("Segoe UI", 13), text_color=colors["text_muted"]).pack(side="left", padx=(10, 0))
            ctk.CTkLabel(price_row, text=f"{product.discount_percent:.0f}% OFF", font=("Segoe UI", 12, "bold"), text_color=colors["success"]).pack(side="left", padx=(10, 0))

        ctk.CTkLabel(scroll, text=product.stock_badge, font=("Segoe UI", 11, "bold"),
                     text_color=colors["success"] if not product.is_out_of_stock else colors["danger"]).pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(scroll, text="Description", font=("Segoe UI", 13, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(6, 4))
        ctk.CTkLabel(
            scroll, text=product.description or "No description available.", font=("Segoe UI", 11),
            text_color=colors["text_muted"], wraplength=460, justify="left",
        ).pack(anchor="w", pady=(0, 14))

        specs = [("SKU", product.sku), ("Barcode", product.barcode or "-"),
                 ("Color", product.color or "-"), ("Size", product.size or "-")]
        for label, value in specs:
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x")
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 11), text_color=colors["text_muted"], width=100, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=("Segoe UI", 11, "bold"), text_color=colors["text"], anchor="w").pack(side="left")

        quantity_row = ctk.CTkFrame(scroll, fg_color="transparent")
        quantity_row.pack(fill="x", pady=(18, 8))
        ctk.CTkLabel(quantity_row, text="Quantity", font=("Segoe UI", 12), text_color=colors["text"]).pack(side="left")
        self.quantity_var = ctk.IntVar(value=1)
        ctk.CTkButton(quantity_row, text="-", width=32, command=lambda: self._change_qty(-1)).pack(side="left", padx=(10, 4))
        self.quantity_label = ctk.CTkLabel(quantity_row, text="1", font=("Segoe UI", 12, "bold"), text_color=colors["text"], width=30)
        self.quantity_label.pack(side="left")
        ctk.CTkButton(quantity_row, text="+", width=32, command=lambda: self._change_qty(1)).pack(side="left", padx=(4, 0))

        ctk.CTkButton(
            scroll, text="Add to Cart", height=44, font=("Segoe UI", 13, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"],
            state="disabled" if product.is_out_of_stock else "normal",
            command=lambda: self._add(product, on_add_to_cart),
        ).pack(fill="x", pady=(14, 0))

    def _change_qty(self, delta: int) -> None:
        new_value = max(1, self.quantity_var.get() + delta)
        self.quantity_var.set(new_value)
        self.quantity_label.configure(text=str(new_value))

    def _add(self, product: Product, on_add_to_cart) -> None:
        user = SessionService.get_current_user()
        if not user:
            show_toast(self.master, "Please log in to add items to your cart.", "warning")
            return
        CartController.add_to_cart(user.user_id, product.product_id, self.quantity_var.get())
        show_toast(self.master, f"Added {self.quantity_var.get()} x '{product.name}' to cart.", "success")
        self.destroy()
