"""
utils/helpers.py
=================
Small, stateless helper functions shared across controllers and views:
currency formatting, ID/reference generation, date formatting, and a
lightweight rule-based "AI recommendation" helper.
"""

from __future__ import annotations

import random
import string
import uuid
from datetime import datetime

from config import CURRENCY_SYMBOL


def format_currency(amount: float) -> str:
    """Format a number as an Indian-style currency string, e.g. 1,234.50."""
    try:
        formatted = f"{amount:,.2f}"
    except (TypeError, ValueError):
        formatted = "0.00"
    return f"{CURRENCY_SYMBOL}{formatted}"


def format_date(date_string: str | None, fmt_out: str = "%d %b %Y, %I:%M %p") -> str:
    """Convert a SQLite `datetime('now')` string into a friendlier format."""
    if not date_string:
        return "-"
    for fmt_in in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(date_string, fmt_in)
            return parsed.strftime(fmt_out)
        except ValueError:
            continue
    return date_string


def generate_order_number() -> str:
    """Generate a human-readable, unique order number, e.g. SSP-20260713-A1B2C3."""
    today = datetime.now().strftime("%Y%m%d")
    unique_part = uuid.uuid4().hex[:6].upper()
    return f"SSP-{today}-{unique_part}"


def generate_sku(name: str, category: str = "GEN") -> str:
    """Generate a simple, readable SKU from a product name and category."""
    prefix = "".join(ch for ch in category.upper() if ch.isalnum())[:3] or "GEN"
    name_part = "".join(ch for ch in name.upper() if ch.isalnum())[:4] or "PROD"
    suffix = "".join(random.choices(string.digits, k=4))
    return f"{prefix}-{name_part}-{suffix}"


def generate_barcode_number() -> str:
    """Generate a 12-digit numeric barcode value (EAN-13 style, no checksum)."""
    return "".join(random.choices(string.digits, k=12))


def generate_coupon_code(prefix: str = "SAVE") -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"{prefix}{suffix}"


def truncate(text: str | None, max_length: int = 60) -> str:
    if not text:
        return ""
    return text if len(text) <= max_length else text[: max_length - 1].rstrip() + "\u2026"


def calculate_gst(amount: float, gst_percent: float) -> float:
    return round(amount * (gst_percent / 100), 2)


def calculate_membership_level(loyalty_points: int) -> str:
    """Simple rule-based tiering used for the customer loyalty system."""
    if loyalty_points >= 5000:
        return "Platinum"
    if loyalty_points >= 2000:
        return "Gold"
    if loyalty_points >= 500:
        return "Silver"
    return "Bronze"


def recommend_products_rule_based(
    viewed_category_ids: list[int],
    candidate_products: list,
    limit: int = 6,
) -> list:
    """A rule-based ("AI") recommender: score candidate products higher when
    their category matches a category the user recently viewed, then by
    rating and trending flag. This intentionally avoids any ML dependency
    while still producing a personalised ordering.
    """
    def score(product) -> tuple:
        category_match = 1 if product.category_id in viewed_category_ids else 0
        return (category_match, product.is_trending, product.rating, product.rating_count)

    ranked = sorted(candidate_products, key=score, reverse=True)
    return ranked[:limit]


def forecast_next_period_sales(historical_totals: list[float]) -> float:
    """Very small moving-average based forecast used for the 'Sales
    Forecast' bonus feature - no external ML library required."""
    if not historical_totals:
        return 0.0
    window = historical_totals[-3:] if len(historical_totals) >= 3 else historical_totals
    return round(sum(window) / len(window), 2)
