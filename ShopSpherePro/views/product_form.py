"""
views/product_form.py
======================
Modal dialog used to Add or Edit a product. Handles image attachment
(file picker, copies into assets/images), category selection, pricing,
stock, variants (color/size) and feature flags.
"""

from __future__ import annotations

import os
import shutil
import uuid
from typing import Callable, Optional

import customtkinter as ctk
from tkinter import filedialog

from config import IMAGES_DIR
from controllers.catalog_controller import CategoryController
from controllers.product_controller import ProductController
from models.product import Product
from utils.theme import ThemeManager
from utils.validators import validate_required, validate_positive_number, validate_non_negative_int, validate_percentage
from views.components.toast import show_toast


class ProductFormDialog(ctk.CTkToplevel):
    """Modal Add/Edit Product dialog."""

    def __init__(self, master, on_saved: Callable[[], None], product: Optional[Product] = None) -> None:
        super().__init__(master)
        colors = ThemeManager.colors()
        self.on_saved = on_saved
        self.product = product
        self._image_paths: list[str] = []

        self.title("Edit Product" if product else "Add New Product")
        self.geometry("620x720")
        self.configure(fg_color=colors["background"])
        self.grab_set()

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=24, pady=20)

        self._build_form()
        if product:
            self._populate(product)

    # ------------------------------------------------------------------ #
    def _build_form(self) -> None:
        colors = ThemeManager.colors()
        heading = "Edit Product" if self.product else "Add New Product"
        ctk.CTkLabel(self._scroll, text=heading, font=("Segoe UI", 20, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(0, 16))

        self.name_entry = self._field("Product Name *")
        self.description_box = self._textbox("Description")

        row1 = ctk.CTkFrame(self._scroll, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))
        categories = CategoryController.get_all()
        self._category_map = {c.name: c.category_id for c in categories}
        ctk.CTkLabel(row1, text="Category", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=0, sticky="w")
        self.category_menu = ctk.CTkOptionMenu(row1, values=list(self._category_map.keys()) or ["General"])
        self.category_menu.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(row1, text="Brand", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=1, sticky="w")
        self.brand_entry = ctk.CTkEntry(row1, placeholder_text="e.g. Samsung")
        self.brand_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        row1.grid_columnconfigure(0, weight=1)
        row1.grid_columnconfigure(1, weight=1)

        row2 = ctk.CTkFrame(self._scroll, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(row2, text="Color", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=0, sticky="w")
        self.color_entry = ctk.CTkEntry(row2, placeholder_text="e.g. Black")
        self.color_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(row2, text="Size", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=1, sticky="w")
        self.size_entry = ctk.CTkEntry(row2, placeholder_text="e.g. M / 256GB")
        self.size_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        row2.grid_columnconfigure(0, weight=1)
        row2.grid_columnconfigure(1, weight=1)

        row3 = ctk.CTkFrame(self._scroll, fg_color="transparent")
        row3.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(row3, text="Selling Price *", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=0, sticky="w")
        self.price_entry = ctk.CTkEntry(row3, placeholder_text="0.00")
        self.price_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(row3, text="Cost Price *", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=1, sticky="w")
        self.cost_entry = ctk.CTkEntry(row3, placeholder_text="0.00")
        self.cost_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        row3.grid_columnconfigure(0, weight=1)
        row3.grid_columnconfigure(1, weight=1)

        row4 = ctk.CTkFrame(self._scroll, fg_color="transparent")
        row4.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(row4, text="Discount %", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=0, sticky="w")
        self.discount_entry = ctk.CTkEntry(row4, placeholder_text="0")
        self.discount_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(row4, text="Stock Quantity *", font=("Segoe UI", 12), text_color=colors["text"]).grid(row=0, column=1, sticky="w")
        self.stock_entry = ctk.CTkEntry(row4, placeholder_text="0")
        self.stock_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        row4.grid_columnconfigure(0, weight=1)
        row4.grid_columnconfigure(1, weight=1)

        self.reorder_entry = self._field("Reorder Level (Low Stock Alert Threshold)")
        self.reorder_entry.insert(0, "10")

        flags_row = ctk.CTkFrame(self._scroll, fg_color="transparent")
        flags_row.pack(fill="x", pady=(4, 12))
        self.featured_var = ctk.BooleanVar(value=False)
        self.trending_var = ctk.BooleanVar(value=False)
        self.active_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(flags_row, text="Featured", variable=self.featured_var).pack(side="left", padx=(0, 16))
        ctk.CTkCheckBox(flags_row, text="Trending", variable=self.trending_var).pack(side="left", padx=(0, 16))
        ctk.CTkCheckBox(flags_row, text="Active", variable=self.active_var).pack(side="left")

        image_row = ctk.CTkFrame(self._scroll, fg_color="transparent")
        image_row.pack(fill="x", pady=(0, 12))
        ctk.CTkButton(image_row, text="\U0001F5BC  Attach Images", command=self._pick_images).pack(side="left")
        self.image_status_label = ctk.CTkLabel(image_row, text="No images selected", font=("Segoe UI", 10), text_color=colors["text_muted"])
        self.image_status_label.pack(side="left", padx=10)

        self.error_label = ctk.CTkLabel(self._scroll, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        self.error_label.pack(fill="x", pady=(4, 0))

        button_row = ctk.CTkFrame(self._scroll, fg_color="transparent")
        button_row.pack(fill="x", pady=(16, 0))
        ctk.CTkButton(
            button_row, text="Cancel", fg_color=colors["surface_alt"], hover_color=colors["danger"],
            text_color=colors["text"], command=self.destroy,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            button_row, text="Save Product", fg_color=colors["primary"], hover_color=colors["primary_hover"],
            command=self._save,
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

    def _field(self, label: str) -> ctk.CTkEntry:
        colors = ThemeManager.colors()
        ctk.CTkLabel(self._scroll, text=label, font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        entry = ctk.CTkEntry(self._scroll, height=38)
        entry.pack(fill="x", pady=(4, 12))
        return entry

    def _textbox(self, label: str) -> ctk.CTkTextbox:
        colors = ThemeManager.colors()
        ctk.CTkLabel(self._scroll, text=label, font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        box = ctk.CTkTextbox(self._scroll, height=70)
        box.pack(fill="x", pady=(4, 12))
        return box

    # ------------------------------------------------------------------ #
    def _pick_images(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select product images",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.webp")],
        )
        if not paths:
            return
        os.makedirs(IMAGES_DIR, exist_ok=True)
        stored_paths = []
        for source_path in paths:
            extension = os.path.splitext(source_path)[1]
            destination_name = f"{uuid.uuid4().hex}{extension}"
            destination_path = os.path.join(IMAGES_DIR, destination_name)
            try:
                shutil.copy(source_path, destination_path)
                stored_paths.append(destination_path)
            except OSError:
                continue
        self._image_paths.extend(stored_paths)
        self.image_status_label.configure(text=f"{len(self._image_paths)} image(s) attached")

    def _populate(self, product: Product) -> None:
        self.name_entry.insert(0, product.name)
        if product.description:
            self.description_box.insert("1.0", product.description)
        if product.category_name and product.category_name in self._category_map:
            self.category_menu.set(product.category_name)
        self.brand_entry.insert(0, product.brand or "")
        self.color_entry.insert(0, product.color or "")
        self.size_entry.insert(0, product.size or "")
        self.price_entry.insert(0, str(product.price))
        self.cost_entry.insert(0, str(product.cost_price))
        self.discount_entry.insert(0, str(product.discount_percent))
        self.stock_entry.insert(0, str(product.stock_quantity))
        self.stock_entry.configure(state="disabled")  # stock changes go through Inventory module
        self.reorder_entry.delete(0, "end")
        self.reorder_entry.insert(0, str(product.reorder_level))
        self.featured_var.set(product.is_featured)
        self.trending_var.set(product.is_trending)
        self.active_var.set(product.is_active)

    # ------------------------------------------------------------------ #
    def _save(self) -> None:
        name = self.name_entry.get().strip()
        price = self.price_entry.get().strip()
        cost = self.cost_entry.get().strip()
        discount = self.discount_entry.get().strip() or "0"
        stock = self.stock_entry.get().strip() or "0"
        reorder = self.reorder_entry.get().strip() or "10"

        for is_valid, message in [
            validate_required(name, "Product name"),
            validate_positive_number(price, "Selling price"),
            validate_positive_number(cost, "Cost price"),
            validate_percentage(discount, "Discount"),
            validate_non_negative_int(stock, "Stock quantity"),
            validate_non_negative_int(reorder, "Reorder level"),
        ]:
            if not is_valid:
                self.error_label.configure(text=message)
                return

        data = {
            "name": name,
            "description": self.description_box.get("1.0", "end").strip(),
            "category_id": self._category_map.get(self.category_menu.get()),
            "brand": self.brand_entry.get().strip(),
            "color": self.color_entry.get().strip(),
            "size": self.size_entry.get().strip(),
            "price": float(price),
            "cost_price": float(cost),
            "discount_percent": float(discount),
            "stock_quantity": int(stock),
            "reorder_level": int(reorder),
            "is_featured": self.featured_var.get(),
            "is_trending": self.trending_var.get(),
            "is_active": self.active_var.get(),
            "images": self._image_paths,
        }

        try:
            if self.product:
                data["new_images"] = self._image_paths
                ProductController.update_product(self.product.product_id, data)
                show_toast(self.master, "Product updated successfully!", "success")
            else:
                ProductController.create_product(data)
                show_toast(self.master, "Product added successfully!", "success")
            self.on_saved()
            self.destroy()
        except Exception as exc:  # noqa: BLE001 - surface any DB error to the user
            self.error_label.configure(text=f"Could not save product: {exc}")
