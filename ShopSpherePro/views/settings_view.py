"""
views/settings_view.py
=======================
Application settings screen: theme switcher (Dark/Light/Blue/Green/
Red), language & currency selection, business settings (GST %,
shipping charge, free shipping threshold), backup/restore database,
auto-backup toggle, and change password.
"""

from __future__ import annotations

from tkinter import filedialog
from typing import Callable

import customtkinter as ctk

from config import THEMES
from controllers.auth_controller import AuthController
from controllers.settings_controller import SettingsController
from services.session_service import SessionService
from utils.theme import ThemeManager
from utils.validators import validate_password
from views.components.toast import show_toast


class SettingsView(ctk.CTkFrame):
    """Settings & preferences screen."""

    def __init__(self, master, on_theme_changed: Callable[[str], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self.on_theme_changed = on_theme_changed

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(scroll, text="Settings", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 20))

        self._build_theme_section(scroll)
        self._build_business_section(scroll)
        self._build_security_section(scroll)
        self._build_backup_section(scroll)

    # ------------------------------------------------------------------ #
    def _card(self, parent, title: str) -> ctk.CTkFrame:
        colors = self._colors
        card = ctk.CTkFrame(parent, fg_color=colors["surface"], corner_radius=14)
        card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(card, text=title, font=("Segoe UI", 15, "bold"), text_color=colors["text"]).pack(anchor="w", padx=18, pady=(16, 10))
        return card

    def _build_theme_section(self, parent) -> None:
        colors = self._colors
        card = self._card(parent, "Appearance")

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 16))
        ctk.CTkLabel(row, text="Theme", font=("Segoe UI", 12), text_color=colors["text"]).pack(side="left")
        theme_menu = ctk.CTkOptionMenu(row, values=list(THEMES.keys()), command=self._apply_theme)
        theme_menu.set(ThemeManager.current_theme_name())
        theme_menu.pack(side="right")

        lang_row = ctk.CTkFrame(card, fg_color="transparent")
        lang_row.pack(fill="x", padx=18, pady=(0, 18))
        ctk.CTkLabel(lang_row, text="Language", font=("Segoe UI", 12), text_color=colors["text"]).pack(side="left")
        language_menu = ctk.CTkOptionMenu(
            lang_row, values=["English", "Hindi", "Spanish", "French", "German"],
            command=lambda value: SettingsController.set("language", value),
        )
        language_menu.set(SettingsController.get("language", "English"))
        language_menu.pack(side="right")

    def _apply_theme(self, theme_name: str) -> None:
        SettingsController.set("theme", theme_name)
        self.on_theme_changed(theme_name)

    def _build_business_section(self, parent) -> None:
        colors = self._colors
        card = self._card(parent, "Business Settings")

        self.currency_menu = self._setting_row(card, "Currency", ctk.CTkOptionMenu, values=["INR", "USD", "EUR", "GBP"])
        self.currency_menu.set(SettingsController.get("currency", "INR"))

        self.gst_entry = self._setting_row(card, "GST Percentage", ctk.CTkEntry)
        self.gst_entry.insert(0, SettingsController.get("gst_percent", "18"))

        self.shipping_entry = self._setting_row(card, "Standard Shipping Charge", ctk.CTkEntry)
        self.shipping_entry.insert(0, SettingsController.get("shipping_charge", "49"))

        self.free_shipping_entry = self._setting_row(card, "Free Shipping Threshold", ctk.CTkEntry)
        self.free_shipping_entry.insert(0, SettingsController.get("free_shipping_threshold", "999"))

        ctk.CTkButton(
            card, text="Save Business Settings", fg_color=colors["primary"], hover_color=colors["primary_hover"],
            command=self._save_business_settings,
        ).pack(fill="x", padx=18, pady=(4, 18))

    def _setting_row(self, parent, label: str, widget_cls, **widget_kwargs):
        colors = self._colors
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=6)
        ctk.CTkLabel(row, text=label, font=("Segoe UI", 12), text_color=colors["text"], width=220, anchor="w").pack(side="left")
        widget = widget_cls(row, width=160, **widget_kwargs)
        widget.pack(side="right")
        return widget

    def _save_business_settings(self) -> None:
        SettingsController.set_many({
            "currency": self.currency_menu.get(),
            "gst_percent": self.gst_entry.get().strip() or "0",
            "shipping_charge": self.shipping_entry.get().strip() or "0",
            "free_shipping_threshold": self.free_shipping_entry.get().strip() or "0",
        })
        show_toast(self.winfo_toplevel(), "Business settings saved.", "success")

    def _build_security_section(self, parent) -> None:
        colors = self._colors
        card = self._card(parent, "Change Password")

        self.old_password_entry = ctk.CTkEntry(card, placeholder_text="Current password", show="\u2022", height=38)
        self.old_password_entry.pack(fill="x", padx=18, pady=4)
        self.new_password_entry = ctk.CTkEntry(card, placeholder_text="New password", show="\u2022", height=38)
        self.new_password_entry.pack(fill="x", padx=18, pady=4)
        self.confirm_password_entry = ctk.CTkEntry(card, placeholder_text="Confirm new password", show="\u2022", height=38)
        self.confirm_password_entry.pack(fill="x", padx=18, pady=4)

        self.password_status_label = ctk.CTkLabel(card, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        self.password_status_label.pack(anchor="w", padx=18)

        ctk.CTkButton(
            card, text="Update Password", fg_color=colors["primary"], hover_color=colors["primary_hover"],
            command=self._change_password,
        ).pack(fill="x", padx=18, pady=(6, 18))

    def _change_password(self) -> None:
        user = SessionService.get_current_user()
        if not user:
            return
        old_password = self.old_password_entry.get()
        new_password = self.new_password_entry.get()
        confirm_password = self.confirm_password_entry.get()

        is_valid, message = validate_password(new_password)
        if not is_valid:
            self.password_status_label.configure(text=message)
            return
        if new_password != confirm_password:
            self.password_status_label.configure(text="New passwords do not match.")
            return

        result = AuthController.change_password(user.user_id, old_password, new_password)
        color = self._colors["success"] if result.success else self._colors["danger"]
        self.password_status_label.configure(text=result.message, text_color=color)
        if result.success:
            for entry in (self.old_password_entry, self.new_password_entry, self.confirm_password_entry):
                entry.delete(0, "end")

    def _build_backup_section(self, parent) -> None:
        colors = self._colors
        user = SessionService.get_current_user()
        if user is None or user.role != "Admin":
            return

        card = self._card(parent, "Database Backup & Restore")

        auto_backup_var = ctk.BooleanVar(value=SettingsController.get("auto_backup", "1") == "1")
        auto_backup_check = ctk.CTkCheckBox(
            card, text="Enable Auto Backup Reminder", variable=auto_backup_var, font=("Segoe UI", 11),
            command=lambda: SettingsController.set("auto_backup", "1" if auto_backup_var.get() else "0"),
        )
        auto_backup_check.pack(anchor="w", padx=18, pady=(0, 12))

        button_row = ctk.CTkFrame(card, fg_color="transparent")
        button_row.pack(fill="x", padx=18, pady=(0, 18))
        ctk.CTkButton(button_row, text="Backup Now", fg_color=colors["success"], command=self._backup_now).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(button_row, text="Restore from File", fg_color=colors["warning"], command=self._restore_from_file).pack(side="left", fill="x", expand=True, padx=(6, 0))

    def _backup_now(self) -> None:
        try:
            path = SettingsController.backup_database()
            show_toast(self.winfo_toplevel(), f"Backup saved to {path}", "success")
        except Exception as exc:  # noqa: BLE001
            show_toast(self.winfo_toplevel(), f"Backup failed: {exc}", "error")

    def _restore_from_file(self) -> None:
        path = filedialog.askopenfilename(title="Select backup file", filetypes=[("SQLite Database", "*.db")])
        if not path:
            return
        try:
            SettingsController.restore_database(path)
            show_toast(self.winfo_toplevel(), "Database restored. Please restart the application.", "success")
        except Exception as exc:  # noqa: BLE001
            show_toast(self.winfo_toplevel(), f"Restore failed: {exc}", "error")
