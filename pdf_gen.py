import io
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (HRFlowable, Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from catalog import SERVICES, money, price_label

BASE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(BASE, "assets", "logo.png")

pdfmetrics.registerFont(TTFont("F", os.path.join(BASE, "fonts", "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("F-B", os.path.join(BASE, "fonts", "DejaVuSans-Bold.ttf")))

BLUE = colors.HexColor("#2E7BE0")
LIGHT = colors.HexColor("#E8F0FC")


def build_invoice(patient: str, items: dict) -> bytes:
    """items: {название: количество}"""
    now = datetime.now(ZoneInfo("Europe/Moscow"))
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title=f"Счёт {patient}")
    w = A4[0] - 36 * mm

    title = ParagraphStyle("t", fontName="F-B", fontSize=14, leading=18)
    normal = ParagraphStyle("n", fontName="F", fontSize=10, leading=15)
    cell = ParagraphStyle("c", fontName="F", fontSize=9.5, leading=12)
    cell_c = ParagraphStyle("cc", parent=cell, alignment=TA_CENTER)
    head = ParagraphStyle("h", fontName="F-B", fontSize=9.5, leading=12,
                          textColor=colors.white, alignment=TA_CENTER)
    bold_c = ParagraphStyle("bc", parent=cell_c, fontName="F-B")
    bold = ParagraphStyle("b", parent=cell, fontName="F-B")

    story = []

    logo = Image(LOGO, width=45 * mm, height=45 * mm * 600 / 880) if os.path.exists(LOGO) else ""
    top = Table([[Paragraph("СТОМАТОЛОГИЧЕСКАЯ КЛИНИКА", title), logo]],
                colWidths=[w - 55 * mm, 55 * mm])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("ALIGN", (1, 0), (1, 0), "RIGHT")]))
    story += [top, Spacer(1, 3 * mm), HRFlowable(width="100%", thickness=1.5, color=colors.black),
              Spacer(1, 4 * mm)]

    story += [Paragraph(f"Дата: {now:%d.%m.%Y} (МСК)", normal),
              Paragraph(f"Пациент: {patient.replace('&', '&amp;').replace('<', '&lt;')}", normal),
              Spacer(1, 5 * mm)]

    rows = [[Paragraph(x, head) for x in ("№", "Услуга", "Кол-во", "Цена (₽)", "Сумма (₽)")]]
    total = 0
    for i, (name, qty) in enumerate(items.items(), 1):
        price, is_from = SERVICES[name]
        total += price * qty
        rows.append([Paragraph(str(i), cell_c), Paragraph(name, cell), Paragraph(str(qty), cell_c),
                     Paragraph(price_label(price, is_from), cell_c),
                     Paragraph(money(price * qty), cell_c)])
    rows.append(["", Paragraph("ИТОГО", bold), "", "", Paragraph(money(total), bold_c)])

    t = Table(rows, colWidths=[10 * mm, w - 10 * mm - 80 * mm, 20 * mm, 30 * mm, 30 * mm])
    last = len(rows) - 1
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("BACKGROUND", (0, last), (-1, last), LIGHT),
        ("BOX", (0, 0), (-1, -1), 1.2, BLUE),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, BLUE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [t, Spacer(1, 16 * mm)]

    line = "_" * 26
    sign = Table([[Paragraph("Подпись пациента:", cell), Paragraph("Подпись врача:", cell)],
                  [Paragraph(line, cell), Paragraph(line, cell)]],
                 colWidths=[w / 2, w / 2])
    sign.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    story.append(sign)

    doc.build(story)
    return buf.getvalue()
