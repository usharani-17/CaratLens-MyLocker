"""
Insurance Report PDF Generator
--------------------------------
Builds a branded, downloadable PDF summarizing a single jewellery item's
purchase details, current valuation, and Insurance Readiness Score —
generated live from the item's real database record, not a static template.
"""

import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# Brand palette (mirrors static/css/style.css tokens)
OBSIDIAN = HexColor('#14120f')
GOLD = HexColor('#c9a961')
GOLD_DEEP = HexColor('#a5813f')
IVORY = HexColor('#f8f4ea')
MIST = HexColor('#6f6a5c')
SUCCESS = HexColor('#5c8a63')
AMBER = HexColor('#a5813f')
ERROR = HexColor('#b5544a')

TIER_COLORS = {'ready': SUCCESS, 'nearly': AMBER, 'needs-work': ERROR}


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name='BrandTitle', fontName='Helvetica-Bold', fontSize=22,
        textColor=GOLD_DEEP, alignment=TA_LEFT, spaceAfter=0
    ))
    styles.add(ParagraphStyle(
        name='BrandSub', fontName='Helvetica', fontSize=9,
        textColor=MIST, alignment=TA_LEFT, spaceAfter=0
    ))
    styles.add(ParagraphStyle(
        name='DocTitle', fontName='Helvetica-Bold', fontSize=16,
        textColor=OBSIDIAN, spaceBefore=18, spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        name='SectionHeading', fontName='Helvetica-Bold', fontSize=12,
        textColor=OBSIDIAN, spaceBefore=16, spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name='BodySmall', fontName='Helvetica', fontSize=9.5,
        textColor=HexColor('#1c1a16'), leading=14
    ))
    styles.add(ParagraphStyle(
        name='MutedSmall', fontName='Helvetica-Oblique', fontSize=8.5,
        textColor=MIST, leading=12
    ))
    styles.add(ParagraphStyle(
        name='ScoreNumber', fontName='Helvetica-Bold', fontSize=30,
        textColor=OBSIDIAN, alignment=TA_CENTER
    ))
    styles.add(ParagraphStyle(
        name='TierLabel', fontName='Helvetica-Bold', fontSize=11,
        alignment=TA_CENTER
    ))
    return styles


def build_insurance_pdf(item, report):
    """Returns a BytesIO buffer containing the finished PDF."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=22 * mm, bottomMargin=18 * mm,
        leftMargin=20 * mm, rightMargin=20 * mm,
        title=f"Insurance Readiness Report - {item.name}"
    )
    styles = _styles()
    story = []

    # ---- Brand header ----
    story.append(Paragraph("CARATLENS", styles['BrandTitle']))
    story.append(Paragraph("MYLOCKER &nbsp;&middot;&nbsp; INSURANCE READINESS REPORT", styles['BrandSub']))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1, color=GOLD, spaceAfter=10))

    # ---- Item title ----
    story.append(Paragraph(item.name, styles['DocTitle']))
    story.append(Paragraph(
        f"{item.category} &middot; {item.purity} &middot; {item.weight_grams} g &middot; Order {item.order_id}",
        styles['MutedSmall']
    ))
    story.append(Spacer(1, 10))

    # ---- Purchase details table ----
    story.append(Paragraph("Purchase Details", styles['SectionHeading']))
    details_data = [
        ['Customer', item.customer.name],
        ['Order ID', item.order_id],
        ['Purchase Date', item.purchase_date.strftime('%d %B %Y')],
        ['Purchase Price', f"Rs. {item.purchase_price:,.0f}"],
        ['Current Estimated Value', f"Rs. {item.current_value:,.0f}"],
        ['Order Status', item.status],
    ]
    details_table = Table(details_data, colWidths=[55 * mm, 100 * mm])
    details_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9.5),
        ('TEXTCOLOR', (0, 0), (0, -1), MIST),
        ('TEXTCOLOR', (1, 0), (1, -1), OBSIDIAN),
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, HexColor('#e5e0d3')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(details_table)

    # ---- Insurance readiness score ----
    story.append(Paragraph("Insurance Readiness Score", styles['SectionHeading']))

    tier_color = TIER_COLORS.get(report['tier'], GOLD)
    score_block = Table(
        [[Paragraph(f"{report['score']}<font size=10>/100</font>", styles['ScoreNumber'])],
         [Paragraph(report['tier_label'],
                    ParagraphStyle('TierLabelColored', parent=styles['TierLabel'], textColor=tier_color))]],
        colWidths=[40 * mm],
        style=TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 1), (-1, 1), 8),
        ])
    )

    checklist_rows = []
    for c in report['criteria']:
        mark = 'YES' if c['met'] else 'NO'
        mark_color = SUCCESS.hexval() if c['met'] else MIST.hexval()
        checklist_rows.append([
            Paragraph(f'<font color="{mark_color}"><b>{mark}</b></font>', styles['BodySmall']),
            Paragraph(f"<b>{c['label']}</b><br/><font size=8 color='{MIST.hexval()}'>{c['hint']}</font>",
                      styles['BodySmall']),
        ])
    checklist_table = Table(checklist_rows, colWidths=[10 * mm, 115 * mm])
    checklist_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LINEBELOW', (0, 0), (-1, -2), 0.4, HexColor('#efe9d9')),
    ]))

    outer = Table(
        [[score_block, checklist_table]],
        colWidths=[42 * mm, 113 * mm]
    )
    outer.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (0, 0), 0.6, HexColor('#e5e0d3')),
        ('BACKGROUND', (0, 0), (0, 0), IVORY),
        ('TOPPADDING', (0, 0), (0, 0), 10),
        ('BOTTOMPADDING', (0, 0), (0, 0), 10),
    ]))
    story.append(outer)

    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.6, color=HexColor('#e5e0d3'), spaceAfter=8))
    story.append(Paragraph(
        "This report is generated from records held in the customer's CaratLens MyLocker account. "
        "The estimated current value is calculated from weight, purity, and the prevailing gold rate "
        "at the time of generation; it is an indicative estimate and not a guaranteed resale, "
        "buy-back, or formally appraised insurance value. Please consult a certified appraiser and "
        "your insurance provider before finalizing a policy.",
        styles['MutedSmall']
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"Generated on {datetime.utcnow().strftime('%d %B %Y, %I:%M %p UTC')} via CaratLens MyLocker.",
        styles['MutedSmall']
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer
