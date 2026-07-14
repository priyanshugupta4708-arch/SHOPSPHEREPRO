"""
views/forgot_password_view.py
==============================
Three-step password recovery flow: (1) enter email, (2) answer the
security question configured at registration, (3) set a new password.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from controllers.auth_controller import AuthController
from utils.theme import ThemeManager
from utils.validators import validate_email, validate_password
from views.components.toast import show_toast


class ForgotPasswordView(ctk.CTkFrame):
    """Full-window password recovery screen."""

    def __init__(self, master, on_done: Callable[[], None], **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self.on_done = on_done
        self._email: str = ""

        self._container = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=16, width=420)
        self._container.place(relx=0.5, rely=0.5, anchor="center")
        self._inner = ctk.CTkFrame(self._container, fg_color="transparent")
        self._inner.pack(padx=36, pady=34)

        self._show_step_email()

    def _clear(self) -> None:
        for widget in self._inner.winfo_children():
            widget.destroy()

    # ------------------------------------------------------------------ #
    # Step 1: email
    # ------------------------------------------------------------------ #
    def _show_step_email(self) -> None:
        self._clear()
        colors = ThemeManager.colors()
        ctk.CTkLabel(self._inner, text="\U0001F511 Reset Password", font=("Segoe UI", 22, "bold"), text_color=colors["text"]).pack(anchor="w")
        ctk.CTkLabel(self._inner, text="Enter the email linked to your account", font=("Segoe UI", 12), text_color=colors["text_muted"]).pack(anchor="w", pady=(2, 20))

        email_entry = ctk.CTkEntry(self._inner, placeholder_text="you@example.com", height=42, width=340)
        email_entry.pack(fill="x", pady=(0, 8))

        error_label = ctk.CTkLabel(self._inner, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        error_label.pack(anchor="w")

        def proceed() -> None:
            email = email_entry.get().strip().lower()
            is_valid, message = validate_email(email)
            if not is_valid:
                error_label.configure(text=message)
                return
            question = AuthController.get_security_question(email)
            if question is None:
                error_label.configure(text="No account found with this email.")
                return
            self._email = email
            self._show_step_question(question)

        ctk.CTkButton(
            self._inner, text="Continue", height=42, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=proceed,
        ).pack(fill="x", pady=(14, 8))

        ctk.CTkButton(
            self._inner, text="Back to Login", fg_color="transparent", hover_color=colors["surface_alt"],
            text_color=colors["primary"], command=self.on_done,
        ).pack(fill="x")

    # ------------------------------------------------------------------ #
    # Step 2: security question
    # ------------------------------------------------------------------ #
    def _show_step_question(self, question: str) -> None:
        self._clear()
        colors = ThemeManager.colors()
        ctk.CTkLabel(self._inner, text="\U0001F510 Security Check", font=("Segoe UI", 22, "bold"), text_color=colors["text"]).pack(anchor="w")
        ctk.CTkLabel(self._inner, text=question, font=("Segoe UI", 13, "bold"), text_color=colors["text"], wraplength=340).pack(anchor="w", pady=(10, 10))

        answer_entry = ctk.CTkEntry(self._inner, placeholder_text="Your answer", height=42, width=340)
        answer_entry.pack(fill="x", pady=(0, 8))

        error_label = ctk.CTkLabel(self._inner, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        error_label.pack(anchor="w")

        def proceed() -> None:
            if AuthController.verify_security_answer(self._email, answer_entry.get()):
                self._show_step_reset()
            else:
                error_label.configure(text="Incorrect answer. Please try again.")

        ctk.CTkButton(
            self._inner, text="Verify", height=42, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=proceed,
        ).pack(fill="x", pady=(14, 8))

    # ------------------------------------------------------------------ #
    # Step 3: new password
    # ------------------------------------------------------------------ #
    def _show_step_reset(self) -> None:
        self._clear()
        colors = ThemeManager.colors()
        ctk.CTkLabel(self._inner, text="\U0001F195 Set New Password", font=("Segoe UI", 22, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(0, 16))

        new_password_entry = ctk.CTkEntry(self._inner, placeholder_text="New password", height=42, width=340, show="\u2022")
        new_password_entry.pack(fill="x", pady=(0, 8))
        confirm_entry = ctk.CTkEntry(self._inner, placeholder_text="Confirm new password", height=42, width=340, show="\u2022")
        confirm_entry.pack(fill="x", pady=(0, 8))

        error_label = ctk.CTkLabel(self._inner, text="", font=("Segoe UI", 11), text_color=colors["danger"])
        error_label.pack(anchor="w")

        def submit() -> None:
            password = new_password_entry.get()
            is_valid, message = validate_password(password)
            if not is_valid:
                error_label.configure(text=message)
                return
            if password != confirm_entry.get():
                error_label.configure(text="Passwords do not match.")
                return
            result = AuthController.reset_password(self._email, password)
            if result.success:
                show_toast(self.winfo_toplevel(), result.message, "success")
                self.on_done()
            else:
                error_label.configure(text=result.message)

        ctk.CTkButton(
            self._inner, text="Reset Password", height=42, fg_color=colors["primary"],
            hover_color=colors["primary_hover"], command=submit,
        ).pack(fill="x", pady=(14, 8))
