"""
views/login_view.py
====================
Modern split-panel login screen: branding panel on the left, login
form on the right. Supports Remember Me, Show Password, inline
validation, account lockout messaging, and links out to Register and
Forgot Password screens.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from config import APP_NAME, APP_SUBTITLE
from controllers.auth_controller import AuthController
from services.session_service import SessionService, CurrentUser
from utils.theme import ThemeManager
from views.components.toast import show_toast


class LoginView(ctk.CTkFrame):
    """Full-window login screen."""

    def __init__(self, master, on_login_success: Callable[[], None], on_show_register: Callable[[], None],
                 on_show_forgot_password: Callable[[], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self.on_login_success = on_login_success
        self.on_show_register = on_show_register
        self.on_show_forgot_password = on_show_forgot_password
        self._password_visible = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_branding_panel()
        self._build_form_panel()
        self._prefill_remember_me()

    # ------------------------------------------------------------------ #
    def _build_branding_panel(self) -> None:
        colors = ThemeManager.colors()
        panel = ctk.CTkFrame(self, fg_color=colors["primary"], corner_radius=0)
        panel.grid(row=0, column=0, sticky="nsew")

        content = ctk.CTkFrame(panel, fg_color="transparent")
        content.place(relx=0.5, rely=0.5, anchor="center")

        icon_label = ctk.CTkLabel(content, text="\U0001F6CD", font=("Segoe UI", 64))
        icon_label.pack(pady=(0, 10))

        title_label = ctk.CTkLabel(
            content, text=APP_NAME, font=("Segoe UI", 30, "bold"), text_color="#FFFFFF",
        )
        title_label.pack()

        subtitle_label = ctk.CTkLabel(
            content, text=APP_SUBTITLE, font=("Segoe UI", 13), text_color="#EAF0FF",
        )
        subtitle_label.pack(pady=(6, 30))

        for feature in ["Real-time Sales Analytics", "Smart Inventory Management",
                        "Seamless Order Fulfilment", "Enterprise-grade Security"]:
            feature_row = ctk.CTkLabel(
                content, text=f"\u2713  {feature}", font=("Segoe UI", 12), text_color="#EAF0FF", anchor="w",
            )
            feature_row.pack(fill="x", pady=3)

    def _build_form_panel(self) -> None:
        colors = ThemeManager.colors()
        panel = ctk.CTkFrame(self, fg_color=colors["background"], corner_radius=0)
        panel.grid(row=0, column=1, sticky="nsew")

        form = ctk.CTkFrame(panel, fg_color="transparent", width=380)
        form.place(relx=0.5, rely=0.5, anchor="center")

        heading = ctk.CTkLabel(form, text="Welcome Back", font=("Segoe UI", 24, "bold"), text_color=colors["text"])
        heading.pack(anchor="w")

        subheading = ctk.CTkLabel(
            form, text="Sign in to continue to your dashboard", font=("Segoe UI", 12),
            text_color=colors["text_muted"],
        )
        subheading.pack(anchor="w", pady=(2, 24))

        ctk.CTkLabel(form, text="Email Address", font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        self.email_entry = ctk.CTkEntry(form, placeholder_text="you@example.com", height=42, width=380)
        self.email_entry.pack(fill="x", pady=(4, 14))

        ctk.CTkLabel(form, text="Password", font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        password_row = ctk.CTkFrame(form, fg_color="transparent")
        password_row.pack(fill="x", pady=(4, 4))
        self.password_entry = ctk.CTkEntry(password_row, placeholder_text="Enter your password", height=42, show="\u2022")
        self.password_entry.pack(side="left", fill="x", expand=True)
        self.show_password_btn = ctk.CTkButton(
            password_row, text="Show", width=56, height=42, fg_color=colors["surface_alt"],
            hover_color=colors["primary_hover"], text_color=colors["text"], command=self._toggle_password,
        )
        self.show_password_btn.pack(side="left", padx=(6, 0))

        options_row = ctk.CTkFrame(form, fg_color="transparent")
        options_row.pack(fill="x", pady=(6, 4))
        self.remember_me_var = ctk.BooleanVar(value=False)
        remember_check = ctk.CTkCheckBox(
            options_row, text="Remember Me", variable=self.remember_me_var, font=("Segoe UI", 11),
            text_color=colors["text"],
        )
        remember_check.pack(side="left")

        forgot_button = ctk.CTkButton(
            options_row, text="Forgot Password?", fg_color="transparent", hover_color=colors["surface_alt"],
            text_color=colors["primary"], font=("Segoe UI", 11), command=self.on_show_forgot_password,
        )
        forgot_button.pack(side="right")

        self.error_label = ctk.CTkLabel(form, text="", font=("Segoe UI", 11), text_color=colors["danger"], anchor="w")
        self.error_label.pack(fill="x", pady=(4, 0))

        login_button = ctk.CTkButton(
            form, text="Sign In", height=44, font=("Segoe UI", 14, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"], command=self._handle_login,
        )
        login_button.pack(fill="x", pady=(16, 10))

        self.password_entry.bind("<Return>", lambda _event: self._handle_login())

        divider_row = ctk.CTkFrame(form, fg_color="transparent")
        divider_row.pack(fill="x", pady=(10, 10))
        ctk.CTkLabel(divider_row, text="New to ShopSphere Pro?", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(side="left")
        register_button = ctk.CTkButton(
            divider_row, text="Create an account", fg_color="transparent", hover_color=colors["surface_alt"],
            text_color=colors["primary"], font=("Segoe UI", 11, "bold"), command=self.on_show_register,
        )
        register_button.pack(side="left", padx=(6, 0))

        demo_hint = ctk.CTkLabel(
            form, text="Demo Admin \u2192 admin@shopsphere.com / Admin@123", font=("Segoe UI", 10),
            text_color=colors["text_muted"],
        )
        demo_hint.pack(anchor="w", pady=(18, 0))

    # ------------------------------------------------------------------ #
    def _toggle_password(self) -> None:
        self._password_visible = not self._password_visible
        self.password_entry.configure(show="" if self._password_visible else "\u2022")
        self.show_password_btn.configure(text="Hide" if self._password_visible else "Show")

    def _prefill_remember_me(self) -> None:
        remembered_email = SessionService.load_remember_me()
        if remembered_email:
            self.email_entry.insert(0, remembered_email)
            self.remember_me_var.set(True)

    def _handle_login(self) -> None:
        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            self.error_label.configure(text="Please enter both email and password.")
            return

        result = AuthController.login(email, password)
        if not result.success:
            self.error_label.configure(text=result.message)
            show_toast(self.winfo_toplevel(), result.message, "error")
            return

        self.error_label.configure(text="")
        user = result.user
        SessionService.login(CurrentUser(
            user_id=user.user_id, full_name=user.full_name, email=user.email, role=user.role,
            profile_photo=user.profile_photo, loyalty_points=user.loyalty_points,
            membership_level=user.membership_level,
        ))

        if self.remember_me_var.get():
            SessionService.save_remember_me(email)
        else:
            SessionService.clear_remember_me()

        show_toast(self.winfo_toplevel(), f"Welcome back, {user.full_name.split()[0]}!", "success")
        self.on_login_success()
