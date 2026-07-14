"""
views/components/data_table.py
===============================
A lightweight, scrollable "table" built from CTkFrame rows (CustomTkinter
has no native table widget). Supports per-row action buttons and
zebra-striping for a professional, modern-admin-dashboard look.
"""

from __future__ import annotations

from typing import Callable, Sequence

import customtkinter as ctk

from utils.theme import ThemeManager


class DataTable(ctk.CTkScrollableFrame):
    """Generic tabular list view with configurable columns and row actions."""

    def __init__(
        self,
        master,
        columns: Sequence[tuple[str, int]],
        **kwargs,
    ) -> None:
        """
        Args:
            columns: sequence of (header_label, relative_weight) tuples.
        """
        colors = ThemeManager.colors()
        super().__init__(master, fg_color=colors["surface"], corner_radius=12, **kwargs)
        self._colors = colors
        self._columns = columns
        for index, (_, weight) in enumerate(columns):
            self.grid_columnconfigure(index, weight=weight)
        self._row_index = 0
        self._build_header()

    def _build_header(self) -> None:
        for col_index, (label, _) in enumerate(self._columns):
            header_label = ctk.CTkLabel(
                self, text=label, font=("Segoe UI", 12, "bold"),
                text_color=self._colors["text_muted"], anchor="w",
            )
            header_label.grid(row=0, column=col_index, sticky="w", padx=10, pady=(6, 10))
        self._row_index = 1

    def clear_rows(self) -> None:
        for widget in self.winfo_children():
            info = widget.grid_info()
            if info and int(info.get("row", 0)) > 0:
                widget.destroy()
        self._row_index = 1

    def add_row(self, values: Sequence, actions: Sequence[tuple[str, Callable]] | None = None) -> None:
        row_bg = self._colors["surface"] if self._row_index % 2 == 0 else self._colors["surface_alt"]
        for col_index, value in enumerate(values):
            if col_index == len(self._columns) - 1 and actions:
                action_frame = ctk.CTkFrame(self, fg_color=row_bg)
                action_frame.grid(row=self._row_index, column=col_index, sticky="w", padx=6, pady=6)
                for label, callback in actions:
                    button = ctk.CTkButton(
                        action_frame, text=label, width=64, height=26, font=("Segoe UI", 11),
                        fg_color=self._colors["primary"], hover_color=self._colors["primary_hover"],
                        command=callback,
                    )
                    button.pack(side="left", padx=3)
            else:
                cell = ctk.CTkLabel(
                    self, text=str(value), font=("Segoe UI", 12), text_color=self._colors["text"],
                    anchor="w", fg_color=row_bg,
                )
                cell.grid(row=self._row_index, column=col_index, sticky="ew", padx=10, pady=8)
        self._row_index += 1

    def show_empty_state(self, message: str = "No records found.") -> None:
        label = ctk.CTkLabel(
            self, text=message, font=("Segoe UI", 13), text_color=self._colors["text_muted"],
        )
        label.grid(row=self._row_index, column=0, columnspan=len(self._columns), pady=30)
        self._row_index += 1
