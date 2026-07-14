"""
views/register_view.py
=======================
Account creation screen: full validation, live password-strength
meter, security question setup (used later for password reset) and a
simulated OTP verification step before the account is actually
created.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from controllers.auth_controller import AuthController
from services.security_service import SecurityService
from utils.theme import ThemeManager
from utils.validators import validate_email, validate_phone, validate_password, validate_required
from views.components.toast import show_toast


SECURITY_QUESTIONS = [
    "What is your favourite colour?",
    "What was the name of your first pet?",
    "What city were you born in?",
    "What is your mother's maiden name?",
]

STRENGTH_COLORS = {0: "#E74C3C", 1: "#E74C3C", 2: "#F1C40F", 3: "#3498DB", 4: "#2ECC71"}


class RegisterView(ctk.CTkFrame):
    """Full-window registration screen with an inline OTP step."""

    def __init__(self, master, on_register_success: Callable[[], None], on_show_login: Callable[[], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self.on_register_success = on_register_success
        self.on_show_login = on_show_login
        self._pending_data: dict = {}
        self._generated_otp: str = ""

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=40, pady=30)

        self._build_form()

    # ------------------------------------------------------------------ #
    def _build_form(self) -> None:
        colors = ThemeManager.colors()
        container = ctk.CTkFrame(self._scroll, fg_color=colors["surface"], corner_radius=16)
        container.pack(fill="x", pady=10, padx=200 if self.winfo_screenwidth() > 1200 else 10)

        inner = ctk.CTkFrame(container, fg_color="transparent")
        inner.pack(fill="both", padx=36, pady=30)

        ctk.CTkLabel(inner, text="Create Your Account", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w")
        ctk.CTkLabel(inner, text="Join ShopSphere Pro in less than a minute", font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(anchor="w", pady=(2, 20))

        self.name_entry = self._labeled_entry(inner, "Full Name", "John Doe")
        self.email_entry = self._labeled_entry(inner, "Email Address", "you@example.com")
        self.phone_entry = self._labeled_entry(inner, "Phone Number", "9876543210")

        ctk.CTkLabel(inner, text="Password", font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        self.password_entry = ctk.CTkEntry(inner, placeholder_text="Create a strong password", height=42, show="\u2022")
        self.password_entry.pack(fill="x", pady=(4, 6))
        self.password_entry.bind("<KeyRelease>", self._update_strength_meter)

        self.strength_bar = ctk.CTkProgressBar(inner, height=8)
        self.strength_bar.set(0)
        self.strength_bar.pack(fill="x", pady=(0, 2))
        self.strength_label = ctk.CTkLabel(inner, text="", font=("Segoe UI", 10), text_color=colors["text_muted"], anchor="w")
        self.strength_label.pack(fill="x", pady=(0, 14))

        self.confirm_entry = self._labeled_entry(inner, "Confirm Password", "Re-enter your password", show="\u2022")

        ctk.CTkLabel(inner, text="Security Question (for password recovery)", font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        self.question_menu = ctk.CTkOptionMenu(inner, values=SECURITY_QUESTIONS)
        self.question_menu.pack(fill="x", pady=(4, 14))

        self.answer_entry = self._labeled_entry(inner, "Your Answer", "Enter your answer")

        self.error_label = ctk.CTkLabel(inner, text="", font=("Segoe UI", 11), text_color=colors["danger"], anchor="w")
        self.error_label.pack(fill="x", pady=(4, 0))

        register_button = ctk.CTkButton(
            inner, text="Send OTP & Continue", height=44, font=("Segoe UI", 14, "bold"),
            fg_color=colors["primary"], hover_color=colors["primary_hover"], command=self._handle_submit,
        )
        register_button.pack(fill="x", pady=(16, 10))

        footer_row = ctk.CTkFrame(inner, fg_color="transparent")
        footer_row.pack(fill="x")
        ctk.CTkLabel(footer_row, text="Already have an account?", font=("Segoe UI", 11), text_color=colors["text_muted"]).pack(side="left")
        login_button = ctk.CTkButton(
            footer_row, text="Sign in", fg_color="transparent", hover_color=colors["surface_alt"],
            text_color=colors["primary"], font=("Segoe UI", 11, "bold"), command=self.on_show_login,
        )
        login_button.pack(side="left", padx=(6, 0))

    def _labeled_entry(self, parent, label: str, placeholder: str, show: str | None = None) -> ctk.CTkEntry:
        colors = ThemeManager.colors()
        ctk.CTkLabel(parent, text=label, font=("Segoe UI", 12), text_color=colors["text"], anchor="w").pack(fill="x")
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, height=42, show=show or "")
        entry.pack(fill="x", pady=(4, 14))
        return entry

    # ------------------------------------------------------------------ #
    def _update_strength_meter(self, _event=None) -> None:
        password = self.password_entry.get()
        score, label = SecurityService.password_strength(password)
        self.strength_bar.set(score / 4)
        self.strength_bar.configure(progress_color=STRENGTH_COLORS[score])
        self.strength_label.configure(text=f"Password strength: {label}" if password else "")

    # ------------------------------------------------------------------ #
    def _handle_submit(self) -> None:
        full_name = self.name_entry.get().strip()
        email = self.email_entry.get().strip().lower()
        phone = self.phone_entry.get().strip()
        password = self.password_entry.get()
        confirm = self.confirm_entry.get()
        question = self.question_menu.get()
        answer = self.answer_entry.get().strip()

        for is_valid, message in [
            validate_required(full_name, "Full name"),
            validate_email(email),
            validate_phone(phone),
            validate_password(password),
            validate_required(answer, "Security answer"),
        ]:
            if not is_valid:
                self.error_label.configure(text=message)
                return

        if password != confirm:
            self.error_label.configure(text="Passwords do not match.")
            return

        self.error_label.configure(text="")
        self._pending_data = {
            "full_name": full_name, "email": email, "phone": phone, "password": password,
            "security_question": question, "security_answer": answer,
        }
        self._generated_otp = AuthController.send_otp(email)
        self._show_otp_dialog()

    def _show_otp_dialog(self) -> None:
        colors = ThemeManager.colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title("OTP Verification")
        dialog.geometry("380x280")
        dialog.grab_set()
        dialog.configure(fg_color=colors["background"])

        ctk.CTkLabel(dialog, text="\U0001F4F2 OTP Verification", font=("Segoe UI", 18, "bold"), text_color=colors["text"]).pack(pady=(24, 4))
        ctk.CTkLabel(
            dialog, text=f"A 6-digit code was sent to {self._pending_data['email']}",
            font=("Segoe UI", 11), text_color=colors["text_muted"], wraplength=320,
        ).pack(pady=(0, 4))
        ctk.CTkLabel(
            dialog, text=f"(Simulated OTP: {self._generated_otp})", font=("Segoe UI", 11, "bold"),
            text_color=colors["primary"],
        ).pack(pady=(0, 16))

        otp_entry = ctk.CTkEntry(dialog, placeholder_text="Enter 6-digit OTP", height=42, justify="center")
        otp_entry.pack(fill="x", padx=30, pady=(0, 8))

        status_label = ctk.CTkLabel(dialog, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        status_label.pack()

        def verify() -> None:
            code = otp_entry.get().strip()
            if AuthController.verify_otp(self._pending_data["email"], code):
                result = AuthController.register(**self._pending_data)
                if result.success:
                    dialog.destroy()
                    show_toast(self.winfo_toplevel(), "Account created successfully! Please sign in.", "success")
                    self.on_register_success()
                else:
                    status_label.configure(text=result.message)
            else:
                status_label.configure(text="Invalid or expired OTP. Please try again.")

        verify_button = ctk.CTkButton(
            dialog, text="Verify & Create Account", height=42, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=verify,
        )
        verify_button.pack(fill="x", padx=30, pady=(10, 20))
