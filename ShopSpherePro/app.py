"""
app.py
======
Application entry point for ShopSphere Pro.

Boots a CustomTkinter root window, shows an animated splash screen
while the database initialises, then routes between the unauthenticated
screens (Login / Register / Forgot Password) and the authenticated
`MainWindow` shell based on the current `SessionService` state.

Run with:
    python app.py
"""

from __future__ import annotations

import sys

import customtkinter as ctk

from config import (
    APP_NAME, APP_SUBTITLE, APP_VERSION, WINDOW_WIDTH, WINDOW_HEIGHT,
    WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT, DEFAULT_THEME,
)
from controllers.settings_controller import SettingsController
from database.db_manager import db_manager  # noqa: F401 - triggers schema bootstrap on import
from services.session_service import SessionService
from utils.theme import ThemeManager

ctk.set_default_color_theme("blue")


class ShopSphereApp(ctk.CTk):
    """Root application window and screen router."""

    def __init__(self) -> None:
        super().__init__()

        saved_theme = SettingsController.get("theme", DEFAULT_THEME)
        ThemeManager.set_theme(saved_theme)

        self.title(f"{APP_NAME} \u2014 {APP_SUBTITLE}")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(fg_color=ThemeManager.color("background"))

        try:
            self.state("zoomed")
        except Exception:
            pass  # not all platforms/window managers support a "zoomed" state

        self._current_screen: ctk.CTkBaseClass | None = None
        self._show_splash_then_login()

    # ------------------------------------------------------------------ #
    def _show_splash_then_login(self) -> None:
        from views.components.splash_view import SplashView
        splash = SplashView(self, on_finished=self._show_login)
        splash.pack(fill="both", expand=True)
        self._current_screen = splash

    def _clear_screen(self) -> None:
        if self._current_screen is not None:
            self._current_screen.destroy()
            self._current_screen = None

    # ------------------------------------------------------------------ #
    def _show_login(self) -> None:
        from views.login_view import LoginView
        self._clear_screen()
        screen = LoginView(
            self,
            on_login_success=self._show_main_window,
            on_show_register=self._show_register,
            on_show_forgot_password=self._show_forgot_password,
        )
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _show_register(self) -> None:
        from views.register_view import RegisterView
        self._clear_screen()
        screen = RegisterView(self, on_register_success=self._show_login, on_show_login=self._show_login)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _show_forgot_password(self) -> None:
        from views.forgot_password_view import ForgotPasswordView
        self._clear_screen()
        screen = ForgotPasswordView(self, on_done=self._show_login)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen

    def _show_main_window(self) -> None:
        from views.main_window import MainWindow
        self._clear_screen()
        screen = MainWindow(self, on_logout=self._show_login)
        screen.pack(fill="both", expand=True)
        self._current_screen = screen
        screen.bind_activity_tracking()

    # ------------------------------------------------------------------ #
    def on_close(self) -> None:
        try:
            db_manager.close()
        finally:
            self.destroy()


def main() -> None:
    """Application bootstrap."""
    app = ShopSphereApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - last-resort guard so the user sees *something*
        print(f"Fatal error while starting {APP_NAME} v{APP_VERSION}: {exc}", file=sys.stderr)
        raise
