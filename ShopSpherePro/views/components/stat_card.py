"""
views/components/stat_card.py
==============================
A rounded "stat card" widget for the dashboard (e.g. Today's Sales,
Total Orders). Includes a small count-up animation the first time a
value is set, giving the dashboard a lively, "commercial software"
feel without any external animation library.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.theme import ThemeManager


class StatCard(ctk.CTkFrame):
    """Rounded card showing an icon, a label and a big animated value."""

    def __init__(
        self,
        master,
        title: str,
        value: str,
        icon: str = "\U0001F4CA",
        accent: str | None = None,
        subtitle: str = "",
        **kwargs,
    ) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["surface"], corner_radius=14, **kwargs)
        self._colors = colors
        self._accent = accent or colors["primary"]
        self._target_value = value
        self._subtitle = subtitle

        self._build(title, icon)
        self.animate_to(value)

    def _build(self, title: str, icon: str) -> None:
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.pack(fill="x", padx=18, pady=(16, 4))

        icon_badge = ctk.CTkLabel(
            top_row, text=icon, font=("Segoe UI", 20),
            fg_color=self._accent, text_color="#FFFFFF",
            width=40, height=40, corner_radius=10,
        )
        icon_badge.pack(side="left")

        title_label = ctk.CTkLabel(
            top_row, text=title, font=("Segoe UI", 12), text_color=self._colors["text_muted"],
        )
        title_label.pack(side="left", padx=(10, 0))

        self._value_label = ctk.CTkLabel(
            self, text="0", font=("Segoe UI", 26, "bold"), text_color=self._colors["text"], anchor="w",
        )
        self._value_label.pack(fill="x", padx=18, pady=(4, 2))

        if self._subtitle:
            subtitle_label = ctk.CTkLabel(
                self, text=self._subtitle, font=("Segoe UI", 10), text_color=self._colors["text_muted"], anchor="w",
            )
            subtitle_label.pack(fill="x", padx=18, pady=(0, 14))
        else:
            ctk.CTkLabel(self, text="", height=6).pack(fill="x")

    def animate_to(self, value: str, steps: int = 12, delay_ms: int = 18) -> None:
        """Animate the displayed value counting up to `value` when the
        value is purely numeric; otherwise sets it immediately."""
        self._target_value = value
        numeric_part, prefix, suffix = self._split_numeric(value)
        if numeric_part is None:
            self._value_label.configure(text=value)
            return

        self._animate_step(0, numeric_part, prefix, suffix, steps, delay_ms)

    def _animate_step(self, step: int, target: float, prefix: str, suffix: str, steps: int, delay_ms: int) -> None:
        if step > steps:
            self._value_label.configure(text=self._target_value)
            return
        current = target * (step / steps)
        display_value = f"{current:,.0f}" if target == int(target) else f"{current:,.2f}"
        self._value_label.configure(text=f"{prefix}{display_value}{suffix}")
        self.after(delay_ms, lambda: self._animate_step(step + 1, target, prefix, suffix, steps, delay_ms))

    @staticmethod
    def _split_numeric(value: str) -> tuple[float | None, str, str]:
        stripped = value.strip()
        prefix = ""
        index = 0
        while index < len(stripped) and not (stripped[index].isdigit() or stripped[index] == "-"):
            prefix += stripped[index]
            index += 1
        numeric_str = ""
        while index < len(stripped) and (stripped[index].isdigit() or stripped[index] in ".,-"):
            numeric_str += stripped[index]
            index += 1
        suffix = stripped[index:]
        numeric_str = numeric_str.replace(",", "")
        try:
            return float(numeric_str), prefix, suffix
        except ValueError:
            return None, "", ""
