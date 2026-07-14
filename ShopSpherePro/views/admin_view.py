"""
views/admin_view.py
====================
Admin Panel: a tabbed screen combining staff/user management,
category management, coupon management, and activity/audit logs.
Only reachable by Admin/Manager/Staff roles (enforced by the sidebar
and `MainWindow` routing).
"""

from __future__ import annotations

import customtkinter as ctk

from config import USER_ROLES
from controllers.catalog_controller import CategoryController, CouponController
from controllers.user_controller import AuditController, UserController
from services.session_service import SessionService
from utils.helpers import format_date
from utils.theme import ThemeManager
from utils.validators import validate_email, validate_password, validate_required
from views.components.data_table import DataTable
from views.components.toast import show_toast


class AdminView(ctk.CTkFrame):
    """Tabbed Admin Panel."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors

        ctk.CTkLabel(self, text="Admin Panel", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 14))

        self.tabview = ctk.CTkTabview(self, fg_color=colors["surface"])
        self.tabview.pack(fill="both", expand=True)
        for tab_name in ("User Management", "Categories", "Coupons", "Audit Logs"):
            self.tabview.add(tab_name)

        self._build_users_tab(self.tabview.tab("User Management"))
        self._build_categories_tab(self.tabview.tab("Categories"))
        self._build_coupons_tab(self.tabview.tab("Coupons"))
        self._build_audit_tab(self.tabview.tab("Audit Logs"))

    # ------------------------------------------------------------------ #
    # User Management
    # ------------------------------------------------------------------ #
    def _build_users_tab(self, parent) -> None:
        colors = self._colors
        form = ctk.CTkFrame(parent, fg_color="transparent")
        form.pack(fill="x", pady=(10, 10))

        self.staff_name_entry = ctk.CTkEntry(form, placeholder_text="Full Name", width=160)
        self.staff_name_entry.pack(side="left", padx=4)
        self.staff_email_entry = ctk.CTkEntry(form, placeholder_text="Email", width=180)
        self.staff_email_entry.pack(side="left", padx=4)
        self.staff_phone_entry = ctk.CTkEntry(form, placeholder_text="Phone", width=120)
        self.staff_phone_entry.pack(side="left", padx=4)
        self.staff_password_entry = ctk.CTkEntry(form, placeholder_text="Temp Password", width=140, show="\u2022")
        self.staff_password_entry.pack(side="left", padx=4)
        self.staff_role_menu = ctk.CTkOptionMenu(form, values=[r for r in USER_ROLES if r != "Customer"])
        self.staff_role_menu.pack(side="left", padx=4)
        ctk.CTkButton(form, text="+ Add Staff", fg_color=colors["primary"], command=self._add_staff).pack(side="left", padx=6)

        self.users_table = DataTable(parent, columns=[("Name", 2), ("Email", 2), ("Role", 1), ("Status", 1), ("Actions", 2)], height=380)
        self.users_table.pack(fill="both", expand=True, pady=(10, 0))
        self._refresh_users()

    def _refresh_users(self) -> None:
        self.users_table.clear_rows()
        users = UserController.get_staff_users()
        if not users:
            self.users_table.show_empty_state("No staff accounts found.")
            return
        current_user = SessionService.get_current_user()
        for user in users:
            self.users_table.add_row(
                values=[user.full_name, user.email, user.role, "Active" if user.is_active else "Inactive", ""],
                actions=[
                    ("Toggle", lambda u=user: self._toggle_user(u)),
                    ("Delete", lambda u=user: self._delete_user(u, current_user)),
                ],
            )

    def _add_staff(self) -> None:
        name = self.staff_name_entry.get().strip()
        email = self.staff_email_entry.get().strip()
        phone = self.staff_phone_entry.get().strip()
        password = self.staff_password_entry.get()
        role = self.staff_role_menu.get()

        for is_valid, message in [validate_required(name, "Name"), validate_email(email), validate_password(password)]:
            if not is_valid:
                show_toast(self.winfo_toplevel(), message, "error")
                return
        try:
            UserController.create_staff(name, email, phone, password, role)
            show_toast(self.winfo_toplevel(), f"{role} account created for {name}.", "success")
            for entry in (self.staff_name_entry, self.staff_email_entry, self.staff_phone_entry, self.staff_password_entry):
                entry.delete(0, "end")
            self._refresh_users()
        except Exception as exc:  # noqa: BLE001
            show_toast(self.winfo_toplevel(), f"Could not create account: {exc}", "error")

    def _toggle_user(self, user) -> None:
        UserController.set_active(user.user_id, not user.is_active)
        self._refresh_users()

    def _delete_user(self, user, current_user) -> None:
        if current_user and user.user_id == current_user.user_id:
            show_toast(self.winfo_toplevel(), "You cannot delete your own account while logged in.", "warning")
            return
        UserController.delete_user(user.user_id)
        show_toast(self.winfo_toplevel(), f"{user.full_name} removed.", "info")
        self._refresh_users()

    # ------------------------------------------------------------------ #
    # Categories
    # ------------------------------------------------------------------ #
    def _build_categories_tab(self, parent) -> None:
        colors = self._colors
        form = ctk.CTkFrame(parent, fg_color="transparent")
        form.pack(fill="x", pady=(10, 10))
        self.category_name_entry = ctk.CTkEntry(form, placeholder_text="Category name", width=200)
        self.category_name_entry.pack(side="left", padx=4)
        self.category_desc_entry = ctk.CTkEntry(form, placeholder_text="Description", width=280)
        self.category_desc_entry.pack(side="left", padx=4)
        ctk.CTkButton(form, text="+ Add Category", fg_color=colors["primary"], command=self._add_category).pack(side="left", padx=6)

        self.categories_table = DataTable(parent, columns=[("Name", 2), ("Description", 3), ("Products", 1), ("Actions", 1)], height=380)
        self.categories_table.pack(fill="both", expand=True, pady=(10, 0))
        self._refresh_categories()

    def _refresh_categories(self) -> None:
        self.categories_table.clear_rows()
        categories = CategoryController.get_all()
        if not categories:
            self.categories_table.show_empty_state("No categories found.")
            return
        for category in categories:
            self.categories_table.add_row(
                values=[category.name, category.description or "-", category.product_count, ""],
                actions=[("Delete", lambda c=category: self._delete_category(c))],
            )

    def _add_category(self) -> None:
        name = self.category_name_entry.get().strip()
        if not name:
            show_toast(self.winfo_toplevel(), "Category name is required.", "warning")
            return
        CategoryController.create(name, self.category_desc_entry.get().strip())
        self.category_name_entry.delete(0, "end")
        self.category_desc_entry.delete(0, "end")
        show_toast(self.winfo_toplevel(), "Category added.", "success")
        self._refresh_categories()

    def _delete_category(self, category) -> None:
        CategoryController.delete(category.category_id)
        show_toast(self.winfo_toplevel(), "Category removed.", "info")
        self._refresh_categories()

    # ------------------------------------------------------------------ #
    # Coupons
    # ------------------------------------------------------------------ #
    def _build_coupons_tab(self, parent) -> None:
        colors = self._colors
        form = ctk.CTkFrame(parent, fg_color="transparent")
        form.pack(fill="x", pady=(10, 10))
        self.coupon_code_entry = ctk.CTkEntry(form, placeholder_text="Code (blank = auto)", width=140)
        self.coupon_code_entry.pack(side="left", padx=4)
        self.coupon_type_menu = ctk.CTkOptionMenu(form, values=["Percent", "Flat"])
        self.coupon_type_menu.pack(side="left", padx=4)
        self.coupon_value_entry = ctk.CTkEntry(form, placeholder_text="Value", width=80)
        self.coupon_value_entry.pack(side="left", padx=4)
        self.coupon_min_entry = ctk.CTkEntry(form, placeholder_text="Min Order", width=90)
        self.coupon_min_entry.pack(side="left", padx=4)
        self.coupon_max_uses_entry = ctk.CTkEntry(form, placeholder_text="Max Uses", width=90)
        self.coupon_max_uses_entry.pack(side="left", padx=4)
        ctk.CTkButton(form, text="+ Add Coupon", fg_color=colors["primary"], command=self._add_coupon).pack(side="left", padx=6)

        self.coupons_table = DataTable(
            parent, columns=[("Code", 1), ("Type", 1), ("Value", 1), ("Min Order", 1), ("Used/Max", 1), ("Status", 1), ("Actions", 1)],
            height=380,
        )
        self.coupons_table.pack(fill="both", expand=True, pady=(10, 0))
        self._refresh_coupons()

    def _refresh_coupons(self) -> None:
        self.coupons_table.clear_rows()
        coupons = CouponController.get_all()
        if not coupons:
            self.coupons_table.show_empty_state("No coupons created yet.")
            return
        for coupon in coupons:
            self.coupons_table.add_row(
                values=[
                    coupon.code, coupon.discount_type, coupon.discount_value, coupon.min_order_value,
                    f"{coupon.used_count}/{coupon.max_uses}", "Active" if coupon.is_active else "Inactive", "",
                ],
                actions=[("Delete", lambda c=coupon: self._delete_coupon(c))],
            )

    def _add_coupon(self) -> None:
        try:
            CouponController.create({
                "code": self.coupon_code_entry.get().strip(),
                "discount_type": self.coupon_type_menu.get(),
                "discount_value": float(self.coupon_value_entry.get() or 0),
                "min_order_value": float(self.coupon_min_entry.get() or 0),
                "max_uses": int(self.coupon_max_uses_entry.get() or 100),
            })
            for entry in (self.coupon_code_entry, self.coupon_value_entry, self.coupon_min_entry, self.coupon_max_uses_entry):
                entry.delete(0, "end")
            show_toast(self.winfo_toplevel(), "Coupon created.", "success")
            self._refresh_coupons()
        except ValueError:
            show_toast(self.winfo_toplevel(), "Please enter valid numeric values.", "error")

    def _delete_coupon(self, coupon) -> None:
        CouponController.delete(coupon.coupon_id)
        show_toast(self.winfo_toplevel(), "Coupon removed.", "info")
        self._refresh_coupons()

    # ------------------------------------------------------------------ #
    # Audit Logs
    # ------------------------------------------------------------------ #
    def _build_audit_tab(self, parent) -> None:
        self.audit_table = DataTable(parent, columns=[("Time", 2), ("User", 2), ("Action", 2), ("Details", 3)], height=440)
        self.audit_table.pack(fill="both", expand=True, pady=(10, 0))
        logs = AuditController.get_logs(200)
        if not logs:
            self.audit_table.show_empty_state("No activity recorded yet.")
        for log in logs:
            self.audit_table.add_row([
                format_date(log["created_at"]), log["full_name"] or "System", log["action"], log["details"] or "-",
            ])
