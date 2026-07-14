"""
utils/validators.py
====================
Reusable form-field validators. Every function returns a tuple of
`(is_valid, error_message)` so calling views can display the error
directly without re-deriving the wording each time.
"""

from __future__ import annotations

import re


def validate_required(value: str, field_name: str = "This field") -> tuple[bool, str]:
    if value is None or str(value).strip() == "":
        return False, f"{field_name} is required."
    return True, ""


def validate_email(email: str) -> tuple[bool, str]:
    if not email:
        return False, "Email is required."
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(pattern, email):
        return False, "Please enter a valid email address."
    return True, ""


def validate_phone(phone: str) -> tuple[bool, str]:
    if not phone:
        return False, "Phone number is required."
    digits = re.sub(r"\D", "", phone)
    if not (10 <= len(digits) <= 13):
        return False, "Please enter a valid phone number."
    return True, ""


def validate_password(password: str, min_length: int = 8) -> tuple[bool, str]:
    if not password or len(password) < min_length:
        return False, f"Password must be at least {min_length} characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain an uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain a lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain a digit."
    return True, ""


def validate_pincode(pincode: str) -> tuple[bool, str]:
    if not pincode or not re.match(r"^\d{4,10}$", pincode.strip()):
        return False, "Please enter a valid pincode."
    return True, ""


def validate_positive_number(value: str, field_name: str = "Value") -> tuple[bool, str]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False, f"{field_name} must be a number."
    if number < 0:
        return False, f"{field_name} cannot be negative."
    return True, ""


def validate_non_negative_int(value: str, field_name: str = "Value") -> tuple[bool, str]:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return False, f"{field_name} must be a whole number."
    if number < 0:
        return False, f"{field_name} cannot be negative."
    return True, ""


def validate_percentage(value: str, field_name: str = "Percentage") -> tuple[bool, str]:
    is_valid, message = validate_positive_number(value, field_name)
    if not is_valid:
        return is_valid, message
    if float(value) > 100:
        return False, f"{field_name} cannot exceed 100."
    return True, ""
