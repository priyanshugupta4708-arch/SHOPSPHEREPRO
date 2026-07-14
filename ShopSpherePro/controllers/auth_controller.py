"""
controllers/auth_controller.py
===============================
Business logic for authentication: registration, login, account
lockout after repeated failures, simulated OTP verification and
password reset via a security question.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Optional

from config import MAX_LOGIN_ATTEMPTS, ACCOUNT_LOCK_MINUTES
from database.db_manager import db_manager
from models.user import User
from services.security_service import SecurityService


class AuthResult:
    """Simple result object returned by authentication operations."""

    def __init__(self, success: bool, message: str, user: Optional[User] = None) -> None:
        self.success = success
        self.message = message
        self.user = user


class AuthController:
    """Handles every authentication-related use case in the application."""

    # In-memory OTP store: {email: (otp_code, expiry_datetime)}
    _otp_store: dict[str, tuple[str, datetime]] = {}

    # ------------------------------------------------------------------ #
    # Registration
    # ------------------------------------------------------------------ #
    @staticmethod
    def register(
        full_name: str,
        email: str,
        phone: str,
        password: str,
        role: str = "Customer",
        security_question: str = "",
        security_answer: str = "",
    ) -> AuthResult:
        email = email.strip().lower()
        existing = db_manager.fetchone("SELECT user_id FROM users WHERE email = ?", (email,))
        if existing is not None:
            return AuthResult(False, "An account with this email already exists.")

        salt = SecurityService.generate_salt()
        password_hash = SecurityService.hash_password(password, salt)
        answer_hash = (
            SecurityService.hash_password(security_answer.strip().lower(), salt)
            if security_answer
            else None
        )

        cursor = db_manager.execute(
            """INSERT INTO users
               (full_name, email, phone, password_hash, salt, role,
                security_question, security_answer_hash, is_active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)""",
            (full_name.strip(), email, phone.strip(), password_hash, salt,
             role, security_question, answer_hash),
        )
        user_id = db_manager.last_insert_id(cursor)
        db_manager.execute(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, ?, ?)",
            (user_id, "REGISTER", f"New {role} account created for {email}"),
        )
        db_manager.execute(
            """INSERT INTO notifications (user_id, title, message, category)
               VALUES (?, 'Welcome to ShopSphere Pro!', ?, 'success')""",
            (user_id, f"Hi {full_name.split()[0]}, thanks for joining ShopSphere Pro!"),
        )
        row = db_manager.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return AuthResult(True, "Account created successfully.", User.from_row(row))

    # ------------------------------------------------------------------ #
    # Login
    # ------------------------------------------------------------------ #
    @staticmethod
    def login(email: str, password: str) -> AuthResult:
        email = email.strip().lower()
        row = db_manager.fetchone("SELECT * FROM users WHERE email = ?", (email,))
        if row is None:
            return AuthResult(False, "No account found with this email.")

        user = User.from_row(row)

        if not user.is_active:
            return AuthResult(False, "This account has been deactivated. Contact support.")

        if user.locked_until:
            locked_until_dt = datetime.strptime(user.locked_until, "%Y-%m-%d %H:%M:%S")
            if datetime.now() < locked_until_dt:
                remaining = int((locked_until_dt - datetime.now()).total_seconds() // 60) + 1
                return AuthResult(
                    False,
                    f"Account locked due to multiple failed attempts. "
                    f"Try again in {remaining} minute(s).",
                )
            else:
                db_manager.execute(
                    "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE user_id = ?",
                    (user.user_id,),
                )
                user.failed_attempts = 0
                user.locked_until = None

        if not SecurityService.verify_password(password, user.salt, user.password_hash):
            new_attempts = user.failed_attempts + 1
            if new_attempts >= MAX_LOGIN_ATTEMPTS:
                lock_until = (datetime.now() + timedelta(minutes=ACCOUNT_LOCK_MINUTES)).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                db_manager.execute(
                    "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE user_id = ?",
                    (new_attempts, lock_until, user.user_id),
                )
                return AuthResult(
                    False,
                    f"Too many failed attempts. Account locked for {ACCOUNT_LOCK_MINUTES} minutes.",
                )
            db_manager.execute(
                "UPDATE users SET failed_attempts = ? WHERE user_id = ?",
                (new_attempts, user.user_id),
            )
            remaining_attempts = MAX_LOGIN_ATTEMPTS - new_attempts
            return AuthResult(False, f"Incorrect password. {remaining_attempts} attempt(s) remaining.")

        # Successful login: reset failure counters, log activity
        db_manager.execute(
            "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE user_id = ?",
            (user.user_id,),
        )
        db_manager.execute(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, 'LOGIN', 'User logged in')",
            (user.user_id,),
        )
        return AuthResult(True, "Login successful.", user)

    # ------------------------------------------------------------------ #
    # OTP simulation
    # ------------------------------------------------------------------ #
    @classmethod
    def send_otp(cls, email: str) -> str:
        """Simulate sending an OTP: generate + store it, return it so the UI
        can display it directly (since there is no real email backend)."""
        otp_code = f"{random.randint(0, 999999):06d}"
        cls._otp_store[email.strip().lower()] = (otp_code, datetime.now() + timedelta(minutes=5))
        return otp_code

    @classmethod
    def verify_otp(cls, email: str, otp_code: str) -> bool:
        email = email.strip().lower()
        record = cls._otp_store.get(email)
        if record is None:
            return False
        stored_code, expiry = record
        if datetime.now() > expiry:
            del cls._otp_store[email]
            return False
        if stored_code == otp_code.strip():
            del cls._otp_store[email]
            return True
        return False

    # ------------------------------------------------------------------ #
    # Password reset via security question
    # ------------------------------------------------------------------ #
    @staticmethod
    def get_security_question(email: str) -> Optional[str]:
        row = db_manager.fetchone(
            "SELECT security_question FROM users WHERE email = ?", (email.strip().lower(),)
        )
        return row["security_question"] if row else None

    @staticmethod
    def verify_security_answer(email: str, answer: str) -> bool:
        row = db_manager.fetchone(
            "SELECT salt, security_answer_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        )
        if row is None or row["security_answer_hash"] is None:
            return False
        return SecurityService.verify_password(answer.strip().lower(), row["salt"], row["security_answer_hash"])

    @staticmethod
    def reset_password(email: str, new_password: str) -> AuthResult:
        row = db_manager.fetchone("SELECT user_id, salt FROM users WHERE email = ?", (email.strip().lower(),))
        if row is None:
            return AuthResult(False, "Account not found.")
        new_salt = SecurityService.generate_salt()
        new_hash = SecurityService.hash_password(new_password, new_salt)
        db_manager.execute(
            """UPDATE users SET password_hash = ?, salt = ?, failed_attempts = 0,
               locked_until = NULL, updated_at = datetime('now') WHERE user_id = ?""",
            (new_hash, new_salt, row["user_id"]),
        )
        db_manager.execute(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, 'PASSWORD_RESET', 'Password reset via security question')",
            (row["user_id"],),
        )
        return AuthResult(True, "Password reset successfully. Please log in.")

    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> AuthResult:
        row = db_manager.fetchone("SELECT salt, password_hash FROM users WHERE user_id = ?", (user_id,))
        if row is None:
            return AuthResult(False, "User not found.")
        if not SecurityService.verify_password(old_password, row["salt"], row["password_hash"]):
            return AuthResult(False, "Current password is incorrect.")
        new_salt = SecurityService.generate_salt()
        new_hash = SecurityService.hash_password(new_password, new_salt)
        db_manager.execute(
            "UPDATE users SET password_hash = ?, salt = ?, updated_at = datetime('now') WHERE user_id = ?",
            (new_hash, new_salt, user_id),
        )
        return AuthResult(True, "Password changed successfully.")
