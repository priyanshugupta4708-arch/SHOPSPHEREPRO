"""
utils/theme.py
===============
Runtime theme management. Wraps the colour dictionaries defined in
`config.THEMES` and exposes a single `ThemeManager` used by every view to
fetch colours, so switching theme only requires updating one place and
re-rendering the currently visible screen.
"""

from __future__ import annotations

import customtkinter as ctk

from config import THEMES, DEFAULT_THEME


class ThemeManager:
    """Singleton-style holder for the application's active colour palette."""

    _active_theme_name: str = DEFAULT_THEME

    @classmethod
    def set_theme(cls, theme_name: str) -> None:
        if theme_name not in THEMES:
            theme_name = DEFAULT_THEME
        cls._active_theme_name = theme_name
        palette = THEMES[theme_name]
        ctk.set_appearance_mode(palette["mode"])

    @classmethod
    def current_theme_name(cls) -> str:
        return cls._active_theme_name

    @classmethod
    def colors(cls) -> dict[str, str]:
        return THEMES[cls._active_theme_name]

    @classmethod
    def color(cls, key: str) -> str:
        return THEMES[cls._active_theme_name].get(key, "#000000")
