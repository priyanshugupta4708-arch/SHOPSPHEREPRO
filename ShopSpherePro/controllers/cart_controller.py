"""
controllers/cart_controller.py
===============================
Business logic for the shopping cart: add / remove / update quantity,
save-for-later, and coupon calculation. All monetary math funnels
through here so the UI layer never re-implements pricing rules.
"""

from __future__ import annotations

from typing import Optional

from config import DEFAULT_GST_PERCENT, DEFAULT_SHIPPING_CHARGE, FREE_SHIPPING_THRESHOLD
from database.db_manager import db_manager
from models.cart import CartItem
from models.coupon import Coupon


_CART_SELECT = """
    SELECT ci.*, p.name, p.price, p.discount_percent, p.stock_quantity
    FROM cart_items ci
    JOIN products p ON p.product_id = ci.product_id
    WHERE ci.user_id = ? AND ci.saved_for_later = ?
    ORDER BY ci.added_at DESC
"""


class CartController:
    """CRUD + pricing operations for a user's shopping cart."""

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_cart_items(user_id: int) -> list[CartItem]:
        rows = db_manager.fetchall(_CART_SELECT, (user_id, 0))
        return [CartItem.from_row(row) for row in rows]

    @staticmethod
    def get_saved_for_later(user_id: int) -> list[CartItem]:
        rows = db_manager.fetchall(_CART_SELECT, (user_id, 1))
        return [CartItem.from_row(row) for row in rows]

    @staticmethod
    def count_items(user_id: int) -> int:
        row = db_manager.fetchone(
            "SELECT COALESCE(SUM(quantity), 0) AS total FROM cart_items WHERE user_id = ? AND saved_for_later = 0",
            (user_id,),
        )
        return row["total"] if row else 0

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #
    @staticmethod
    def add_to_cart(user_id: int, product_id: int, quantity: int = 1) -> None:
        existing = db_manager.fetchone(
            "SELECT cart_item_id, quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user_id, product_id),
        )
        if existing:
            new_quantity = existing["quantity"] + quantity
            db_manager.execute(
                "UPDATE cart_items SET quantity = ?, saved_for_later = 0 WHERE cart_item_id = ?",
                (new_quantity, existing["cart_item_id"]),
            )
        else:
            db_manager.execute(
                "INSERT INTO cart_items (user_id, product_id, quantity, saved_for_later) VALUES (?, ?, ?, 0)",
                (user_id, product_id, quantity),
            )

    @staticmethod
    def update_quantity(cart_item_id: int, quantity: int) -> None:
        if quantity <= 0:
            CartController.remove_item(cart_item_id)
            return
        db_manager.execute(
            "UPDATE cart_items SET quantity = ? WHERE cart_item_id = ?", (quantity, cart_item_id)
        )

    @staticmethod
    def remove_item(cart_item_id: int) -> None:
        db_manager.execute("DELETE FROM cart_items WHERE cart_item_id = ?", (cart_item_id,))

    @staticmethod
    def clear_cart(user_id: int) -> None:
        db_manager.execute("DELETE FROM cart_items WHERE user_id = ? AND saved_for_later = 0", (user_id,))

    @staticmethod
    def save_for_later(cart_item_id: int) -> None:
        db_manager.execute("UPDATE cart_items SET saved_for_later = 1 WHERE cart_item_id = ?", (cart_item_id,))

    @staticmethod
    def move_to_cart(cart_item_id: int) -> None:
        db_manager.execute("UPDATE cart_items SET saved_for_later = 0 WHERE cart_item_id = ?", (cart_item_id,))

    # ------------------------------------------------------------------ #
    # Coupons
    # ------------------------------------------------------------------ #
    @staticmethod
    def validate_coupon(code: str, subtotal: float) -> tuple[Optional[Coupon], str]:
        row = db_manager.fetchone("SELECT * FROM coupons WHERE code = ?", (code.strip().upper(),))
        if row is None:
            return None, "Invalid coupon code."
        coupon = Coupon.from_row(row)
        if not coupon.is_active:
            return None, "This coupon is no longer active."
        if coupon.is_exhausted:
            return None, "This coupon has reached its usage limit."
        if subtotal < coupon.min_order_value:
            return None, f"Minimum order value for this coupon is {coupon.min_order_value:.2f}."
        return coupon, "Coupon applied successfully!"

    @staticmethod
    def mark_coupon_used(code: str) -> None:
        db_manager.execute(
            "UPDATE coupons SET used_count = used_count + 1 WHERE code = ?", (code.strip().upper(),)
        )

    # ------------------------------------------------------------------ #
    # Order summary calculation
    # ------------------------------------------------------------------ #
    @staticmethod
    def calculate_summary(
        items: list[CartItem],
        coupon: Optional[Coupon] = None,
        gst_percent: float = DEFAULT_GST_PERCENT,
        shipping_charge: float = DEFAULT_SHIPPING_CHARGE,
        free_shipping_threshold: float = FREE_SHIPPING_THRESHOLD,
    ) -> dict:
        subtotal = round(sum(item.line_total for item in items), 2)
        discount = coupon.calculate_discount(subtotal) if coupon else 0.0
        taxable_amount = max(subtotal - discount, 0)
        gst_amount = round(taxable_amount * (gst_percent / 100), 2)
        final_shipping = 0.0 if subtotal >= free_shipping_threshold else shipping_charge
        total = round(taxable_amount + gst_amount + final_shipping, 2)
        return {
            "subtotal": subtotal,
            "discount": discount,
            "gst_amount": gst_amount,
            "shipping_charge": final_shipping,
            "total": total,
        }
