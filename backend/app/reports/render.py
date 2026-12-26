import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape


def _text(value) -> str:
    return "" if value is None else str(value)


def _safe(value):
    """Stop spreadsheet formula injection."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def to_csv(headers, rows) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows([[_safe(_text(v)) for v in r] for r in rows])
    return buffer.getvalue().encode("utf-8-sig")


def to_xlsx(title, headers, rows) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = title[:31]
    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for r in rows:
        sheet.append([_safe(v) for v in r])
    for index, header in enumerate(headers):
        sheet.column_dimensions[sheet.cell(1, index + 1).column_letter].width = max(14, len(header) + 2)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _grid(data, widths=None):
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9cbd8")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeecfb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return table


def to_pdf(title, university, headers, rows) -> bytes:
    buffer, styles = io.BytesIO(), getSampleStyleSheet()
    small = styles["BodyText"].clone("small", fontSize=7, leading=8.5)
    document = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=24, rightMargin=24, title=title)
    cell = lambda v: Paragraph(escape(_text(v)), small)
    width = (landscape(A4)[0] - 48) / len(headers)
    body = [Paragraph(escape(university), styles["Title"]), Paragraph(escape(title), styles["Heading2"]),
            _grid([[cell(h) for h in headers]] + [[cell(v) for v in r] for r in rows], [width] * len(headers))]
    document.build(body)
    return buffer.getvalue()


def salary_slip(university, info: list, earnings: list, deductions: list, totals: list) -> bytes:
    buffer, styles = io.BytesIO(), getSampleStyleSheet()
    document = SimpleDocTemplate(buffer, pagesize=A4, title="Salary slip")
    body = [Paragraph(escape(university), styles["Title"]), Paragraph("Salary slip", styles["Heading2"]),
            _grid([["Detail", ""]] + info, [160, 320]), Spacer(1, 14),
            _grid([["Earnings", "Amount"]] + earnings, [320, 160]), Spacer(1, 14),
            _grid([["Deductions", "Amount"]] + (deductions or [["None", "0.00"]]), [320, 160]), Spacer(1, 14),
            _grid([["Summary", "Amount"]] + totals, [320, 160])]
    document.build(body)
    return buffer.getvalue()
