"""
views/components/splash_view.py
================================
A short animated splash screen (logo + progress bar) shown while the
database bootstraps, giving the app a "loading commercial software"
feel instead of an abrupt jump straight to the login screen.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import APP_NAME, APP_SUBTITLE, APP_VERSION
from utils.theme import ThemeManager


class SplashView(ctk.CTkFrame):
    """Full-window splash screen with a progress bar animation."""

    def __init__(self, master, on_finished: Callable[[], None], duration_ms: int = 1400, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["primary"], **kwargs)
        self.on_finished = on_finished
        self.duration_ms = duration_ms

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(container, text="\U0001F6CD", font=("Segoe UI", 72)).pack()
        ctk.CTkLabel(container, text=APP_NAME, font=("Segoe UI", 28, "bold"), text_color="#FFFFFF").pack(pady=(10, 2))
        ctk.CTkLabel(container, text=APP_SUBTITLE, font=("Segoe UI", 12), text_color="#EAF0FF").pack()

        self.progress_bar = ctk.CTkProgressBar(container, width=280, height=8, progress_color="#FFFFFF")
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(28, 6))

        self.status_label = ctk.CTkLabel(container, text="Initialising database...", font=("Segoe UI", 10), text_color="#EAF0FF")
        self.status_label.pack()

        ctk.CTkLabel(self, text=f"v{APP_VERSION}", font=("Segoe UI", 9), text_color="#EAF0FF").place(relx=0.98, rely=0.97, anchor="se")

        self._steps = [
            (0.25, "Loading configuration..."),
            (0.5, "Connecting to database..."),
            (0.75, "Preparing your dashboard..."),
            (1.0, "Almost ready..."),
        ]
        self._animate(0)

    def _animate(self, index: int) -> None:
        if index >= len(self._steps):
            self.after(200, self.on_finished)
            return
        progress, message = self._steps[index]
        self.progress_bar.set(progress)
        self.status_label.configure(text=message)
        self.after(self.duration_ms // len(self._steps), lambda: self._animate(index + 1))
