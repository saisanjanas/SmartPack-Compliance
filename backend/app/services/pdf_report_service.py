from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)


def safe_text(value):
    if value is None:
        return "Not available"

    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=True, indent=2)

    return str(value)


def make_paragraph(value, style):
    text = escape(safe_text(value)).replace("\n", "<br/>")
    return Paragraph(text, style)


def generate_inspection_pdf(inspection, product, results):
    """Generate a PDF inspection report and return its bytes."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=8
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6
    )

    normal_style = ParagraphStyle(
        "ReportNormal",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11
    )

    cell_style = ParagraphStyle(
        "TableCell",
        parent=normal_style,
        fontSize=7,
        leading=9
    )

    story = []

    story.append(Paragraph("SMARTPACK COMPLIANCE", title_style))
    story.append(Paragraph("Product Inspection Report", styles["Heading2"]))
    story.append(Spacer(1, 5))

    generated_at = datetime.now(ZoneInfo("Asia/Kolkata")).strftime(
        "%d-%m-%Y %H:%M IST"
    )

    inspection_info = [
        ["Inspection ID", safe_text(inspection.get("id"))],
        ["Product ID", safe_text(inspection.get("product_id"))],
        ["Inspected By", safe_text(inspection.get("inspected_by"))],
        ["Inspection Status", safe_text(inspection.get("status"))],
        ["Compliance Status", safe_text(
            inspection.get("compliance_status")
        )],
        ["OCR Confidence", safe_text(inspection.get("ocr_confidence"))],
        ["Generated At", generated_at]
    ]

    story.append(Paragraph("Inspection Information", heading_style))
    story.append(Table(
        inspection_info,
        colWidths=[42 * mm, 125 * mm],
        style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
        ])
    ))

    product_fields = [
        ("Product Name", "product_name"),
        ("Brand", "brand"),
        ("Category", "category"),
        ("Manufacturer", "manufacturer"),
        ("Packer", "packer"),
        ("Marketer", "marketer"),
        ("Batch Number", "batch_number"),
        ("Manufacturing Date", "manufacture_date"),
        ("Packing Date", "packing_date"),
        ("Expiry Date", "expiry_date"),
        ("Best Before", "best_before"),
        ("MRP", "mrp"),
        ("Net Quantity", "net_quantity"),
        ("Ingredients", "ingredients"),
        ("Nutrition Information", "nutrition_info"),
        ("Allergens", "allergens"),
        ("FSSAI Licence", "fssai_license_no"),
        ("Country of Origin", "country_of_origin")
    ]

    story.append(Paragraph("Product Information", heading_style))

    product_rows = []
    for label, key in product_fields:
        product_rows.append([
            label,
            make_paragraph(product.get(key), cell_style)
        ])

    product_table = Table(
        product_rows,
        colWidths=[42 * mm, 125 * mm],
        repeatRows=0
    )

    product_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
    ]))

    story.append(product_table)

    story.append(Paragraph("Compliance Check Results", heading_style))

    result_rows = [[
        "Field",
        "Extracted Value",
        "Expected Value",
        "Result",
        "Explanation / Evidence"
    ]]

    for item in results:
        explanation = safe_text(item.get("explanation"))
        evidence = safe_text(item.get("evidence"))

        result_rows.append([
            make_paragraph(item.get("field_checked"), cell_style),
            make_paragraph(item.get("extracted_value"), cell_style),
            make_paragraph(item.get("expected_value"), cell_style),
            make_paragraph(item.get("result"), cell_style),
            make_paragraph(
                explanation + "\nEvidence: " + evidence,
                cell_style
            )
        ])

    if len(result_rows) == 1:
        result_rows.append([
            "No results recorded", "-", "-", "-", "-"
        ])

    results_table = Table(
        result_rows,
        colWidths=[
            28 * mm,
            34 * mm,
            30 * mm,
            22 * mm,
            53 * mm
        ],
        repeatRows=1
    )

    results_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263B53")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
    ]))

    story.append(results_table)

    raw_ocr = inspection.get("raw_ocr_text")
    if raw_ocr:
        story.append(Paragraph("Raw OCR Text", heading_style))
        story.append(make_paragraph(raw_ocr, normal_style))

    extracted_data = inspection.get("extracted_data")
    if extracted_data:
        story.append(Paragraph("Extracted Inspection Data", heading_style))
        story.append(make_paragraph(extracted_data, normal_style))

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "This report contains data recorded by the SmartPack Compliance "
        "system. OCR and automated extraction may require manual "
        "verification. Compliance decisions should be based on verified "
        "information and applicable legal rules.",
        normal_style
    ))

    document.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes
