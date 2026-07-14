"""
views/reports_view.py
======================
Reports & Analytics screen: choose a report type + period, preview the
results in a table, and export to CSV, Excel or PDF.
"""

from __future__ import annotations

import os

import customtkinter as ctk

from controllers.report_controller import ReportController
from services.export_service import ExportService
from services.report_service import ReportService
from utils.theme import ThemeManager
from views.components.data_table import DataTable
from views.components.toast import show_toast

REPORT_TYPES = ["Sales Report", "Revenue Report", "Profit Report", "Inventory Report", "Customer Report", "Product Report"]
PERIODS = ["Daily", "Weekly", "Monthly", "Yearly"]


class ReportsView(ctk.CTkFrame):
    """Report generation & export screen."""

    def __init__(self, master, **kwargs) -> None:
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["background"], **kwargs)
        self._colors = colors
        self._current_headers: list[str] = []
        self._current_rows: list[list] = []
        self._build()
        self._generate()

    def _build(self) -> None:
        colors = self._colors
        ctk.CTkLabel(self, text="Reports & Analytics", font=("Segoe UI", 24, "bold"), text_color=colors["text"]).pack(anchor="w", pady=(10, 14))

        toolbar = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 14))

        self.report_menu = ctk.CTkOptionMenu(toolbar, values=REPORT_TYPES, command=lambda _v: self._generate())
        self.report_menu.pack(side="left", padx=12, pady=12)

        self.period_menu = ctk.CTkOptionMenu(toolbar, values=PERIODS, command=lambda _v: self._generate())
        self.period_menu.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(toolbar, text="Refresh", width=90, command=self._generate).pack(side="left", padx=6, pady=12)

        ctk.CTkButton(toolbar, text="Export CSV", width=100, fg_color=colors["success"], command=self._export_csv).pack(side="right", padx=6, pady=12)
        ctk.CTkButton(toolbar, text="Export Excel", width=110, fg_color=colors["primary"], command=self._export_excel).pack(side="right", padx=6, pady=12)
        ctk.CTkButton(toolbar, text="Generate PDF", width=110, fg_color=colors["warning"], command=self._export_pdf).pack(side="right", padx=6, pady=12)

        self.table_container = ctk.CTkFrame(self, fg_color="transparent")
        self.table_container.pack(fill="both", expand=True)

    def _uses_period(self) -> bool:
        return self.report_menu.get() in ("Sales Report", "Revenue Report", "Profit Report")

    def _generate(self) -> None:
        report_type = self.report_menu.get()
        period = self.period_menu.get()
        self.period_menu.configure(state="normal" if self._uses_period() else "disabled")

        handlers = {
            "Sales Report": lambda: ReportController.sales_report(period),
            "Revenue Report": lambda: ReportController.revenue_report(period),
            "Profit Report": lambda: ReportController.profit_report(period),
            "Inventory Report": ReportController.inventory_report,
            "Customer Report": ReportController.customer_report,
            "Product Report": ReportController.product_report,
        }
        headers, rows = handlers[report_type]()
        self._current_headers = headers
        self._current_rows = rows

        for widget in self.table_container.winfo_children():
            widget.destroy()

        table = DataTable(self.table_container, columns=[(h, 1) for h in headers], height=440)
        table.pack(fill="both", expand=True)
        if not rows:
            table.show_empty_state("No data available for this report.")
        for row in rows:
            table.add_row(row)

    def _base_name(self) -> str:
        return self.report_menu.get().replace(" ", "_")

    def _export_csv(self) -> None:
        if not self._current_rows:
            show_toast(self.winfo_toplevel(), "No data to export.", "warning")
            return
        path = ExportService.export_csv(self._current_headers, self._current_rows, self._base_name())
        show_toast(self.winfo_toplevel(), f"Exported to {os.path.basename(path)}", "success")

    def _export_excel(self) -> None:
        if not self._current_rows:
            show_toast(self.winfo_toplevel(), "No data to export.", "warning")
            return
        path = ExportService.export_excel(self._current_headers, self._current_rows, self._base_name(), self.report_menu.get())
        show_toast(self.winfo_toplevel(), f"Exported to {os.path.basename(path)}", "success")

    def _export_pdf(self) -> None:
        if not self._current_rows:
            show_toast(self.winfo_toplevel(), "No data to export.", "warning")
            return
        path = ReportService.generate_report_pdf(
            self.report_menu.get(), self._current_headers, self._current_rows, self._base_name(),
            subtitle=f"Period: {self.period_menu.get()}" if self._uses_period() else "",
        )
        show_toast(self.winfo_toplevel(), f"PDF report saved as {os.path.basename(path)}", "success")
