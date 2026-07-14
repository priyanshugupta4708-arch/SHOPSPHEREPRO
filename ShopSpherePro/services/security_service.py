"""
services/security_service.py
=============================
Password hashing, salting and strength evaluation.

Uses PBKDF2-HMAC-SHA256 (via the standard-library `hashlib`) instead of a
third-party dependency such as bcrypt so the project runs with zero extra
native build tooling on any platform, while still being a slow,
purpose-built password hash (not a fast general hash like plain SHA-256).
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re

from config import PBKDF2_ITERATIONS


class SecurityService:
    """Static helper methods for authentication-related cryptography."""

    # ------------------------------------------------------------------ #
    # Password hashing
    # ------------------------------------------------------------------ #
    @staticmethod
    def generate_salt() -> str:
        """Return a new random 32-character hex salt."""
        return os.urandom(16).hex()

    @staticmethod
    def hash_password(plain_password: str, salt: str) -> str:
        """Derive a PBKDF2-HMAC-SHA256 hash for `plain_password` using `salt`."""
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            PBKDF2_ITERATIONS,
        )
        return derived.hex()

    @staticmethod
    def verify_password(plain_password: str, salt: str, expected_hash: str) -> bool:
        """Constant-time comparison of a freshly computed hash vs. the stored one."""
        candidate = SecurityService.hash_password(plain_password, salt)
        return hmac.compare_digest(candidate, expected_hash)

    # ------------------------------------------------------------------ #
    # Password strength
    # ------------------------------------------------------------------ #
    @staticmethod
    def password_strength(password: str) -> tuple[int, str]:
        """Score a password from 0-4 and return (score, label).

        Scoring criteria (one point each):
            - length >= 8
            - contains a lowercase letter
            - contains an uppercase letter
            - contains a digit
            - contains a special character
        The final score is clamped to 0-4 and mapped to a friendly label.
        """
        score = 0
        if len(password) >= 8:
            score += 1
        if re.search(r"[a-z]", password):
            score += 1
        if re.search(r"[A-Z]", password):
            score += 1
        if re.search(r"\d", password):
            score += 1
        if re.search(r"[^A-Za-z0-9]", password):
            score += 1

        score = min(score, 4)
        labels = {
            0: "Very Weak",
            1: "Weak",
            2: "Fair",
            3: "Good",
            4: "Strong",
        }
        return score, labels[score]

    # ------------------------------------------------------------------ #
    # Validation helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def is_valid_email(email: str) -> bool:
        pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
        return re.match(pattern, email) is not None

    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        digits = re.sub(r"\D", "", phone)
        return 10 <= len(digits) <= 13
