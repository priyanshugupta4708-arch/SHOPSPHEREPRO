"""
services/report_service.py
===========================
Generates generic tabular PDF reports (Sales, Revenue, Inventory,
Customer, Product reports) using ReportLab.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Sequence

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from config import APP_NAME, REPORTS_DIR


class ReportService:
    """Builds a titled, tabular PDF report from arbitrary header/row data."""

    @staticmethod
    def generate_report_pdf(
        title: str,
        headers: Sequence[str],
        rows: Sequence[Sequence],
        base_name: str = "report",
        subtitle: str = "",
    ) -> str:
        os.makedirs(REPORTS_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(ch for ch in base_name if ch.isalnum() or ch in ("_", "-")) or "report"
        file_path = os.path.join(REPORTS_DIR, f"{safe_name}_{timestamp}.pdf")

        page_size = landscape(A4) if len(headers) > 6 else A4
        document = SimpleDocTemplate(
            file_path, pagesize=page_size,
            topMargin=15 * mm, bottomMargin=15 * mm, leftMargin=12 * mm, rightMargin=12 * mm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#4F8CFF"),
        )
        subtitle_style = ParagraphStyle("ReportSubtitle", parent=styles["Normal"], textColor=colors.grey)

        elements = [
            Paragraph(f"{APP_NAME}", subtitle_style),
            Paragraph(title, title_style),
        ]
        if subtitle:
            elements.append(Paragraph(subtitle, subtitle_style))
        elements.append(Paragraph(
            f"Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}", subtitle_style
        ))
        elements.append(Spacer(1, 6 * mm))

        table_data = [list(headers)] + [list(row) for row in rows]
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F8CFF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D5DD")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ]))
        elements.append(table)

        document.build(elements)
        return file_path
