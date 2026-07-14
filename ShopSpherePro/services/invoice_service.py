"""
services/invoice_service.py
============================
Generates a professional PDF invoice for a placed order using
ReportLab's Platypus layout engine.
"""

from __future__ import annotations

import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER

from config import APP_NAME, REPORTS_DIR, CURRENCY_SYMBOL
from models.order import Order
from utils.helpers import format_date


class InvoiceService:
    """Builds a printable PDF invoice for a given `Order`."""

    @staticmethod
    def generate_invoice_pdf(order: Order) -> str:
        os.makedirs(REPORTS_DIR, exist_ok=True)
        file_path = os.path.join(REPORTS_DIR, f"Invoice_{order.order_number}.pdf")

        document = SimpleDocTemplate(
            file_path, pagesize=A4,
            topMargin=18 * mm, bottomMargin=18 * mm,
            leftMargin=18 * mm, rightMargin=18 * mm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "InvoiceTitle", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#4F8CFF"),
        )
        normal_style = styles["Normal"]
        right_style = ParagraphStyle("Right", parent=normal_style, alignment=TA_RIGHT)
        center_style = ParagraphStyle("Center", parent=normal_style, alignment=TA_CENTER)

        elements = []

        # --- Header ---------------------------------------------------------
        header_table = Table(
            [[
                Paragraph(f"<b>{APP_NAME}</b>", title_style),
                Paragraph(f"<b>INVOICE</b><br/>{order.order_number}", right_style),
            ]],
            colWidths=[100 * mm, 70 * mm],
        )
        header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements.append(header_table)
        elements.append(Spacer(1, 4 * mm))
        elements.append(HRFlowable(width="100%", color=colors.HexColor("#4F8CFF"), thickness=1.2))
        elements.append(Spacer(1, 6 * mm))

        # --- Billing / shipping / order info ---------------------------------
        info_table = Table(
            [[
                Paragraph(
                    f"<b>Billed To:</b><br/>{order.customer_name or ''}<br/>"
                    f"{order.customer_email or ''}<br/>{order.billing_address.replace(chr(10), '<br/>')}",
                    normal_style,
                ),
                Paragraph(
                    f"<b>Ship To:</b><br/>{order.shipping_address.replace(chr(10), '<br/>')}",
                    normal_style,
                ),
                Paragraph(
                    f"<b>Order Date:</b><br/>{format_date(order.placed_at)}<br/><br/>"
                    f"<b>Payment Method:</b><br/>{order.payment_method}<br/><br/>"
                    f"<b>Status:</b><br/>{order.status}",
                    normal_style,
                ),
            ]],
            colWidths=[60 * mm, 55 * mm, 55 * mm],
        )
        info_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements.append(info_table)
        elements.append(Spacer(1, 8 * mm))

        # --- Line items ---------------------------------------------------
        item_rows = [["#", "Product", "Unit Price", "Qty", "Line Total"]]
        for index, item in enumerate(order.items, start=1):
            item_rows.append([
                str(index),
                item.product_name,
                f"{CURRENCY_SYMBOL}{item.unit_price:,.2f}",
                str(item.quantity),
                f"{CURRENCY_SYMBOL}{item.line_total:,.2f}",
            ])

        items_table = Table(item_rows, colWidths=[10 * mm, 80 * mm, 30 * mm, 15 * mm, 35 * mm])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F8CFF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (3, 0), (3, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D5DD")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(items_table)
        elements.append(Spacer(1, 6 * mm))

        # --- Totals ---------------------------------------------------------
        totals_rows = [
            ["Subtotal", f"{CURRENCY_SYMBOL}{order.subtotal:,.2f}"],
            ["Discount", f"-{CURRENCY_SYMBOL}{order.discount_amount:,.2f}"],
            ["GST", f"{CURRENCY_SYMBOL}{order.gst_amount:,.2f}"],
            ["Shipping", f"{CURRENCY_SYMBOL}{order.shipping_charge:,.2f}"],
            ["Grand Total", f"{CURRENCY_SYMBOL}{order.total_amount:,.2f}"],
        ]
        totals_table = Table(totals_rows, colWidths=[130 * mm, 40 * mm])
        totals_table.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, -1), (-1, -1), 11),
            ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#4F8CFF")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(totals_table)
        elements.append(Spacer(1, 12 * mm))
        elements.append(Paragraph(
            "Thank you for shopping with ShopSphere Pro! This is a system generated invoice.",
            center_style,
        ))

        document.build(elements)
        return file_path
