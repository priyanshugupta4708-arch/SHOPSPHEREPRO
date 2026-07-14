"""
views/inventory_view.py
========================
Warehouse / Inventory screen with three tabs: Stock Movements (manual
IN/OUT adjustments + audit trail), Suppliers (CRUD + purchase
history), and Restock Suggestions (rule-based reorder recommendations).
"""

from __future__ import annotations

import customtkinter as ctk

from controllers.inventory_controller import InventoryController
from controllers.product_controller import ProductController
from utils.helpers import format_date
from utils.theme import ThemeManager
from views.components.data_table import DataTable
from views.components.toast import show_toast


class InventoryView(ctk.CTkFrame):
    """Inventory management screen with tabbed sub-sections."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors

        ctk.CTkLabel(self, text="Inventory Management", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 14))

        self.tabview = ctk.CTkTabview(self, fg_color=colors["surface"])
        self.tabview.pack(fill="both", expand=True)
        self.tabview.add("Stock Movements")
        self.tabview.add("Suppliers")
        self.tabview.add("Restock Suggestions")

        self._build_stock_tab(self.tabview.tab("Stock Movements"))
        self._build_suppliers_tab(self.tabview.tab("Suppliers"))
        self._build_restock_tab(self.tabview.tab("Restock Suggestions"))

    # ------------------------------------------------------------------ #
    # Tab 1: Stock movements
    # ------------------------------------------------------------------ #
    def _build_stock_tab(self, parent) -> None:
        colors = self._colors
        form_row = ctk.CTkFrame(parent, fg_color="transparent")
        form_row.pack(fill="x", pady=(10, 10))

        products = ProductController.get_all()
        self._product_map = {f"{p.name} ({p.sku})": p.product_id for p in products}

        self.product_menu = ctk.CTkOptionMenu(form_row, values=list(self._product_map.keys()) or ["No products"], width=260)
        self.product_menu.pack(side="left", padx=(0, 8))

        self.movement_qty_entry = ctk.CTkEntry(form_row, placeholder_text="Quantity", width=100)
        self.movement_qty_entry.pack(side="left", padx=8)

        self.reason_entry = ctk.CTkEntry(form_row, placeholder_text="Reason (optional)", width=200)
        self.reason_entry.pack(side="left", padx=8)

        ctk.CTkButton(form_row, text="Stock In", fg_color=colors["success"], command=self._stock_in).pack(side="left", padx=(8, 4))
        ctk.CTkButton(form_row, text="Stock Out", fg_color=colors["danger"], hover_color="#B93A2C", command=self._stock_out).pack(side="left", padx=4)

        self.movements_table = DataTable(
            parent, columns=[("Date", 2), ("Product", 3), ("Type", 1), ("Qty", 1), ("Reason", 3), ("Reference", 2)], height=380,
        )
        self.movements_table.pack(fill="both", expand=True, pady=(10, 0))
        self._refresh_movements()

    def _refresh_movements(self) -> None:
        self.movements_table.clear_rows()
        movements = InventoryController.get_movement_history(limit=100)
        if not movements:
            self.movements_table.show_empty_state("No stock movements recorded yet.")
            return
        for movement in movements:
            self.movements_table.add_row([
                format_date(movement["created_at"]),
                movement["product_name"],
                movement["movement_type"],
                movement["quantity"],
                movement["reason"] or "-",
                movement["reference"] or "-",
            ])

    def _stock_in(self) -> None:
        self._perform_movement(is_in=True)

    def _stock_out(self) -> None:
        self._perform_movement(is_in=False)

    def _perform_movement(self, is_in: bool) -> None:
        product_label = self.product_menu.get()
        product_id = self._product_map.get(product_label)
        quantity_text = self.movement_qty_entry.get().strip()
        reason = self.reason_entry.get().strip() or ("Manual restock" if is_in else "Manual adjustment")

        if product_id is None:
            show_toast(self.winfo_toplevel(), "Please select a product.", "warning")
            return
        try:
            quantity = int(quantity_text)
            if is_in:
                InventoryController.stock_in(product_id, quantity, reason)
            else:
                InventoryController.stock_out(product_id, quantity, reason)
            show_toast(self.winfo_toplevel(), "Stock updated successfully.", "success")
            self.movement_qty_entry.delete(0, "end")
            self._refresh_movements()
        except (ValueError, TypeError) as exc:
            show_toast(self.winfo_toplevel(), str(exc), "error")

    # ------------------------------------------------------------------ #
    # Tab 2: Suppliers
    # ------------------------------------------------------------------ #
    def _build_suppliers_tab(self, parent) -> None:
        colors = self._colors
        form_frame = ctk.CTkFrame(parent, fg_color="transparent")
        form_frame.pack(fill="x", pady=(10, 10))

        self.supplier_name_entry = ctk.CTkEntry(form_frame, placeholder_text="Supplier Name", width=180)
        self.supplier_name_entry.pack(side="left", padx=4)
        self.supplier_contact_entry = ctk.CTkEntry(form_frame, placeholder_text="Contact Person", width=150)
        self.supplier_contact_entry.pack(side="left", padx=4)
        self.supplier_phone_entry = ctk.CTkEntry(form_frame, placeholder_text="Phone", width=130)
        self.supplier_phone_entry.pack(side="left", padx=4)
        self.supplier_email_entry = ctk.CTkEntry(form_frame, placeholder_text="Email", width=180)
        self.supplier_email_entry.pack(side="left", padx=4)
        ctk.CTkButton(form_frame, text="+ Add Supplier", fg_color=colors["primary"], command=self._add_supplier).pack(side="left", padx=8)

        self.suppliers_table = DataTable(parent, columns=[("Name", 2), ("Contact", 2), ("Phone", 2), ("Email", 2), ("Actions", 1)], height=380)
        self.suppliers_table.pack(fill="both", expand=True, pady=(10, 0))
        self._refresh_suppliers()

    def _refresh_suppliers(self) -> None:
        self.suppliers_table.clear_rows()
        suppliers = InventoryController.get_all_suppliers()
        if not suppliers:
            self.suppliers_table.show_empty_state("No suppliers added yet.")
            return
        for supplier in suppliers:
            self.suppliers_table.add_row(
                values=[supplier["name"], supplier["contact_person"] or "-", supplier["phone"] or "-", supplier["email"] or "-", ""],
                actions=[("Delete", lambda s=supplier: self._delete_supplier(s))],
            )

    def _add_supplier(self) -> None:
        name = self.supplier_name_entry.get().strip()
        if not name:
            show_toast(self.winfo_toplevel(), "Supplier name is required.", "warning")
            return
        InventoryController.add_supplier({
            "name": name,
            "contact_person": self.supplier_contact_entry.get().strip(),
            "phone": self.supplier_phone_entry.get().strip(),
            "email": self.supplier_email_entry.get().strip(),
        })
        for entry in (self.supplier_name_entry, self.supplier_contact_entry, self.supplier_phone_entry, self.supplier_email_entry):
            entry.delete(0, "end")
        show_toast(self.winfo_toplevel(), "Supplier added.", "success")
        self._refresh_suppliers()

    def _delete_supplier(self, supplier) -> None:
        InventoryController.delete_supplier(supplier["supplier_id"])
        show_toast(self.winfo_toplevel(), "Supplier removed.", "info")
        self._refresh_suppliers()

    # ------------------------------------------------------------------ #
    # Tab 3: Restock suggestions
    # ------------------------------------------------------------------ #
    def _build_restock_tab(self, parent) -> None:
        colors = self._colors
        ctk.CTkLabel(
            parent, text="Rule-based suggestions ranked by 30-day sales velocity vs. current stock.",
            font=("Segoe UI", 11), text_color=colors["text_muted"],
        ).pack(anchor="w", pady=(10, 10))

        self.restock_table = DataTable(
            parent, columns=[("SKU", 1), ("Product", 3), ("Current Stock", 1), ("Reorder Level", 1),
                              ("30-Day Sales", 1), ("Suggested Qty", 1)], height=380,
        )
        self.restock_table.pack(fill="both", expand=True)

        suggestions = InventoryController.get_restock_suggestions()
        if not suggestions:
            self.restock_table.show_empty_state("No products currently need restocking.")
        for item in suggestions:
            self.restock_table.add_row([
                item["sku"], item["name"], item["current_stock"], item["reorder_level"],
                item["recent_sales_30d"], item["suggested_restock_qty"],
            ])
