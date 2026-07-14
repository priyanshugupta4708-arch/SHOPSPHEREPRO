"""
services/export_service.py
===========================
CSV and Excel (.xlsx) export helpers used by the Reports screen.
Takes a list of column headers and a list of row tuples/lists so any
controller's query result can be exported without extra glue code.
"""

from __future__ import annotations

import csv
import os
from datetime import datetime
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from config import EXPORTS_DIR


class ExportService:
    """Writes tabular data to CSV or XLSX files inside `EXPORTS_DIR`."""

    @staticmethod
    def _build_path(base_name: str, extension: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(ch for ch in base_name if ch.isalnum() or ch in ("_", "-")) or "export"
        filename = f"{safe_name}_{timestamp}.{extension}"
        return os.path.join(EXPORTS_DIR, filename)

    @staticmethod
    def export_csv(headers: Sequence[str], rows: Sequence[Sequence], base_name: str = "report") -> str:
        path = ExportService._build_path(base_name, "csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(headers)
            writer.writerows(rows)
        return path

    @staticmethod
    def export_excel(
        headers: Sequence[str],
        rows: Sequence[Sequence],
        base_name: str = "report",
        sheet_title: str = "Report",
    ) -> str:
        path = ExportService._build_path(base_name, "xlsx")
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = sheet_title[:31] or "Report"

        header_fill = PatternFill(start_color="4F8CFF", end_color="4F8CFF", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for col_index, header in enumerate(headers, start=1):
            cell = sheet.cell(row=1, column=col_index, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for row_index, row_data in enumerate(rows, start=2):
            for col_index, value in enumerate(row_data, start=1):
                sheet.cell(row=row_index, column=col_index, value=value)

        for col_index, header in enumerate(headers, start=1):
            column_letter = get_column_letter(col_index)
            max_length = max(
                [len(str(header))] + [len(str(row[col_index - 1])) for row in rows if len(row) >= col_index]
            ) if rows else len(str(header))
            sheet.column_dimensions[column_letter].width = min(max(max_length + 2, 12), 40)

        sheet.freeze_panes = "A2"
        workbook.save(path)
        return path
