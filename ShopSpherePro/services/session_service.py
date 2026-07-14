"""
services/session_service.py
============================
In-memory application session + "Remember Me" persistence to disk.

The session lives for the lifetime of the running process (a desktop app
does not need cookies/JWT - a simple singleton object is enough) while
"Remember Me" writes a small JSON file to disk so the login screen can
pre-fill the email address (and, optionally, auto-login) the next time
the application starts.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from config import REMEMBER_ME_FILE, SESSION_TIMEOUT_MINUTES


@dataclass
class CurrentUser:
    """Lightweight, read-only snapshot of the logged-in user for the UI layer."""
    user_id: int
    full_name: str
    email: str
    role: str
    profile_photo: Optional[str] = None
    loyalty_points: int = 0
    membership_level: str = "Bronze"
    login_time: datetime = field(default_factory=datetime.now)


class SessionService:
    """Singleton holding the currently authenticated user for this process."""

    _current_user: Optional[CurrentUser] = None
    _last_activity: Optional[datetime] = None

    # ------------------------------------------------------------------ #
    # Session lifecycle
    # ------------------------------------------------------------------ #
    @classmethod
    def login(cls, user: CurrentUser) -> None:
        cls._current_user = user
        cls._last_activity = datetime.now()

    @classmethod
    def logout(cls) -> None:
        cls._current_user = None
        cls._last_activity = None

    @classmethod
    def get_current_user(cls) -> Optional[CurrentUser]:
        return cls._current_user

    @classmethod
    def is_authenticated(cls) -> bool:
        return cls._current_user is not None

    @classmethod
    def touch(cls) -> None:
        """Reset the inactivity timer; call this on any user interaction."""
        cls._last_activity = datetime.now()

    @classmethod
    def is_session_expired(cls) -> bool:
        if cls._last_activity is None:
            return False
        elapsed = datetime.now() - cls._last_activity
        return elapsed > timedelta(minutes=SESSION_TIMEOUT_MINUTES)

    @classmethod
    def has_role(cls, *roles: str) -> bool:
        if cls._current_user is None:
            return False
        return cls._current_user.role in roles

    # ------------------------------------------------------------------ #
    # Remember Me persistence
    # ------------------------------------------------------------------ #
    @staticmethod
    def save_remember_me(email: str) -> None:
        with open(REMEMBER_ME_FILE, "w", encoding="utf-8") as handle:
            json.dump({"email": email}, handle)

    @staticmethod
    def load_remember_me() -> Optional[str]:
        if not os.path.exists(REMEMBER_ME_FILE):
            return None
        try:
            with open(REMEMBER_ME_FILE, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data.get("email")
        except (json.JSONDecodeError, OSError):
            return None

    @staticmethod
    def clear_remember_me() -> None:
        if os.path.exists(REMEMBER_ME_FILE):
            os.remove(REMEMBER_ME_FILE)
