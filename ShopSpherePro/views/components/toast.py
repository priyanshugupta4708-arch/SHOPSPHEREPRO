"""
views/components/toast.py
==========================
Self-dismissing toast notifications rendered as a top-level overlay
window anchored to the bottom-right corner of the main application
window, used for success/error/info/warning feedback throughout the
app instead of blocking modal dialogs wherever possible.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.theme import ThemeManager

_ICONS = {
    "success": "\u2705",
    "error": "\u274C",
    "warning": "\u26A0",
    "info": "\u2139",
}


class Toast(ctk.CTkToplevel):
    """A borderless, auto-closing notification popup."""

    def __init__(self, master, message: str, category: str = "info", duration_ms: int = 3000) -> None:
        super().__init__(master)
        colors = ThemeManager.colors()
        accent = {
            "success": colors["success"],
            "error": colors["danger"],
            "warning": colors["warning"],
            "info": colors["primary"],
        }.get(category, colors["primary"])

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=colors["surface"])

        container = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=10, border_width=2, border_color=accent)
        container.pack(fill="both", expand=True)

        icon = _ICONS.get(category, "\u2139")
        label = ctk.CTkLabel(
            container, text=f"{icon}  {message}", font=("Segoe UI", 12),
            text_color=colors["text"], wraplength=320, justify="left",
        )
        label.pack(padx=16, pady=12)

        self.update_idletasks()
        self._position(master)
        self.after(duration_ms, self._fade_out)

    def _position(self, master) -> None:
        master.update_idletasks()
        master_x = master.winfo_rootx()
        master_y = master.winfo_rooty()
        master_width = master.winfo_width()
        master_height = master.winfo_height()

        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        x = master_x + master_width - width - 30
        y = master_y + master_height - height - 60
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _fade_out(self) -> None:
        try:
            self.destroy()
        except Exception:
            pass


def show_toast(master, message: str, category: str = "info", duration_ms: int = 3000) -> None:
    """Convenience function: show_toast(self, 'Saved!', 'success')."""
    try:
        Toast(master, message, category, duration_ms)
    except Exception:
        # Never let a notification failure crash the app.
        pass
