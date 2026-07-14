"""
views/components/sidebar.py
============================
Modern collapsible-style sidebar navigation used by `MainWindow`.
Highlights the active menu item and adapts the visible menu entries to
the logged-in user's role.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import APP_NAME, APP_VERSION
from services.session_service import SessionService
from utils.theme import ThemeManager


NAV_ITEMS_ADMIN = [
    ("Dashboard", "\U0001F3E0"),
    ("Products", "\U0001F4E6"),
    ("Shop", "\U0001F6CD"),
    ("Cart", "\U0001F6D2"),
    ("Orders", "\U0001F4CB"),
    ("Inventory", "\U0001F4CA"),
    ("Customers", "\U0001F465"),
    ("Reports", "\U0001F4C8"),
    ("Admin Panel", "\U0001F6E1"),
    ("Settings", "\u2699"),
]

NAV_ITEMS_CUSTOMER = [
    ("Shop", "\U0001F6CD"),
    ("Cart", "\U0001F6D2"),
    ("Orders", "\U0001F4CB"),
    ("Wishlist", "\u2764"),
    ("Settings", "\u2699"),
]


class Sidebar(ctk.CTkFrame):
    """Left-hand navigation rail."""

    def __init__(self, master, on_navigate: Callable[[str], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["sidebar"], corner_radius=0, width=230, **kwargs)
        self.grid_propagate(False)
        self.on_navigate = on_navigate
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._active_item: str = "Dashboard"

        self._build_header()
        self._build_menu()
        self._build_footer()

    # ------------------------------------------------------------------ #
    def _build_header(self) -> None:
        colors = ThemeManager.colors()
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(24, 18))

        logo_label = ctk.CTkLabel(
            header, text="\U0001F6CD  " + APP_NAME, font=("Segoe UI", 18, "bold"),
            text_color=colors["primary"], anchor="w",
        )
        logo_label.pack(fill="x")

        subtitle = ctk.CTkLabel(
            header, text="Enterprise Commerce Suite", font=("Segoe UI", 11),
            text_color=colors["text_muted"], anchor="w",
        )
        subtitle.pack(fill="x", pady=(2, 0))

    def _build_menu(self) -> None:
        user = SessionService.get_current_user()
        is_admin_area = user is not None and user.role in ("Admin", "Manager", "Staff")
        items = NAV_ITEMS_ADMIN if is_admin_area else NAV_ITEMS_CUSTOMER

        menu_frame = ctk.CTkFrame(self, fg_color="transparent")
        menu_frame.pack(fill="both", expand=True, padx=12)

        for name, icon in items:
            button = self._create_nav_button(menu_frame, name, icon)
            button.pack(fill="x", pady=3)
            self._nav_buttons[name] = button

        self.set_active(items[0][0])

    def _create_nav_button(self, parent, name: str, icon: str) -> ctk.CTkButton:
        colors = ThemeManager.colors()
        return ctk.CTkButton(
            parent,
            text=f"  {icon}   {name}",
            anchor="w",
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color=colors["surface_alt"],
            text_color=colors["text"],
            corner_radius=8,
            height=40,
            command=lambda n=name: self._handle_click(n),
        )

    def _build_footer(self) -> None:
        colors = ThemeManager.colors()
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom", padx=18, pady=18)

        user = SessionService.get_current_user()
        if user:
            name_label = ctk.CTkLabel(
                footer, text=user.full_name, font=("Segoe UI", 12, "bold"),
                text_color=colors["text"], anchor="w",
            )
            name_label.pack(fill="x")
            role_label = ctk.CTkLabel(
                footer, text=f"{user.role} \u2022 {user.membership_level}", font=("Segoe UI", 10),
                text_color=colors["text_muted"], anchor="w",
            )
            role_label.pack(fill="x")

        version_label = ctk.CTkLabel(
            footer, text=f"v{APP_VERSION}", font=("Segoe UI", 9),
            text_color=colors["text_muted"], anchor="w",
        )
        version_label.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------------ #
    def _handle_click(self, name: str) -> None:
        self.set_active(name)
        self.on_navigate(name)

    def set_active(self, name: str) -> None:
        colors = ThemeManager.colors()
        self._active_item = name
        for item_name, button in self._nav_buttons.items():
            if item_name == name:
                button.configure(fg_color=colors["primary"], text_color="#FFFFFF")
            else:
                button.configure(fg_color="transparent", text_color=colors["text"])
