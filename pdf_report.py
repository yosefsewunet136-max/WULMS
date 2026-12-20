from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER


def _styles():
    base = getSampleStyleSheet()
    title = ParagraphStyle("wt", parent=base["Heading1"], fontSize=18,
                           textColor=colors.HexColor("#1f4e79"),
                           alignment=TA_CENTER, spaceAfter=4)
    sub = ParagraphStyle("ws", parent=base["Normal"], fontSize=10,
                         textColor=colors.HexColor("#666666"),
                         alignment=TA_CENTER, spaceAfter=10)
    h2 = ParagraphStyle("wh", parent=base["Heading2"], fontSize=13,
                        textColor=colors.HexColor("#1f4e79"),
                        spaceBefore=10, spaceAfter=4)
    return title, sub, h2


def _table_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#f2f2f2")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


def _a(s):
    if s is None:
        return ""
    return str(s).encode("ascii", "ignore").decode("ascii")


def _doc(buf):
    return SimpleDocTemplate(buf, pagesize=A4,
                             leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                             topMargin=1.5 * cm, bottomMargin=1.5 * cm)


def generate_full_report():
    from database import get_all_equipment, get_all_chemicals, get_all_consumables
    buf = BytesIO()
    doc = _doc(buf)
    ts, ss, hs = _styles()
    story = []
    story.append(Paragraph("Wollo University Laboratory", ts))
    story.append(Paragraph("Laboratory Management System - Full Inventory Report", ss))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ss))
    story.append(Spacer(1, 0.4 * cm))

    equipment = get_all_equipment()
    story.append(Paragraph(f"Equipment ({len(equipment)} items)", hs))
    if equipment:
        rows = [["ID", "Name", "Laboratory", "Qty", "Condition"]]
        for r in equipment:
            rows.append([_a(r["equipment_id"]), _a(r["equipment_name"]),
                         _a(r["laboratory"]), str(r["quantity"]), _a(r["condition"])])
        t = Table(rows, colWidths=[2.5*cm, 4*cm, 4.5*cm, 1.5*cm, 3*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No equipment registered.", ss))
    story.append(Spacer(1, 0.4 * cm))

    chemicals = get_all_chemicals()
    story.append(Paragraph(f"Chemicals ({len(chemicals)} items)", hs))
    if chemicals:
        rows = [["ID", "Name", "Lab", "Qty", "Hazard", "Condition"]]
        for r in chemicals:
            rows.append([_a(r["chemical_id"]), _a(r["chemical_name"]),
                         _a(r["laboratory"]), f"{r['quantity']} {_a(r['unit'])}",
                         _a(r["hazard_level"]), _a(r["condition"])])
        t = Table(rows, colWidths=[2.2*cm, 3.5*cm, 3.5*cm, 2*cm, 2.3*cm, 2.5*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No chemicals registered.", ss))
    story.append(Spacer(1, 0.4 * cm))

    consumables = get_all_consumables()
    story.append(Paragraph(f"Consumables ({len(consumables)} items)", hs))
    if consumables:
        rows = [["ID", "Name", "Lab", "Category", "Qty", "Condition"]]
        for r in consumables:
            rows.append([_a(r["consumable_id"]), _a(r["consumable_name"]),
                         _a(r["laboratory"]), _a(r["category"]),
                         f"{r['quantity']} {_a(r['unit'])}", _a(r["condition"])])
        t = Table(rows, colWidths=[2*cm, 3.5*cm, 3.5*cm, 2.5*cm, 2*cm, 2.5*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No consumables registered.", ss))

    doc.build(story)
    return buf.getvalue()


def generate_stock_report():
    from database import get_all_chemicals, get_all_consumables
    buf = BytesIO()
    doc = _doc(buf)
    ts, ss, hs = _styles()
    story = []
    story.append(Paragraph("Wollo University Laboratory", ts))
    story.append(Paragraph("Stock Status Report", ss))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ss))
    story.append(Spacer(1, 0.4 * cm))

    chemicals = get_all_chemicals()
    story.append(Paragraph(f"Chemical Stock ({len(chemicals)} items)", hs))
    if chemicals:
        def ch_st(r):
            q = float(r["quantity"])
            ms = float(r["min_stock"]) if r["min_stock"] is not None else 5.0
            if r["condition"] == "Expired":
                return "Expired"
            if q <= 0:
                return "Out of Stock"
            if q <= ms:
                return "Low Stock"
            return "OK"
        rows = [["ID", "Name", "Lab", "Stock", "Min", "Status"]]
        for r in chemicals:
            ms = r["min_stock"] if r["min_stock"] is not None else 5.0
            rows.append([_a(r["chemical_id"]), _a(r["chemical_name"]),
                         _a(r["laboratory"]), f"{r['quantity']} {_a(r['unit'])}",
                         f"{ms} {_a(r['unit'])}", ch_st(r)])
        t = Table(rows, colWidths=[2.2*cm, 3.5*cm, 3.5*cm, 2.2*cm, 2*cm, 2.5*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No chemicals registered.", ss))
    story.append(Spacer(1, 0.4 * cm))

    consumables = get_all_consumables()
    story.append(Paragraph(f"Consumable Stock ({len(consumables)} items)", hs))
    if consumables:
        def cn_st(r):
            q = float(r["quantity"])
            ms = float(r["min_stock"]) if r["min_stock"] is not None else 10.0
            if q <= 0:
                return "Out of Stock"
            if q <= ms:
                return "Low Stock"
            return "OK"
        rows = [["ID", "Name", "Category", "Stock", "Min", "Status"]]
        for r in consumables:
            ms = r["min_stock"] if r["min_stock"] is not None else 10.0
            rows.append([_a(r["consumable_id"]), _a(r["consumable_name"]),
                         _a(r["category"]), f"{r['quantity']} {_a(r['unit'])}",
                         f"{ms} {_a(r['unit'])}", cn_st(r)])
        t = Table(rows, colWidths=[2.2*cm, 3.5*cm, 2.8*cm, 2.2*cm, 2*cm, 2.5*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No consumables registered.", ss))

    doc.build(story)
    return buf.getvalue()


def generate_activity_report():
    from database import get_all_activities
    buf = BytesIO()
    doc = _doc(buf)
    ts, ss, hs = _styles()
    story = []
    story.append(Paragraph("Wollo University Laboratory", ts))
    story.append(Paragraph("Laboratory Activities Report", ss))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ss))
    story.append(Spacer(1, 0.4 * cm))

    activities = get_all_activities()
    story.append(Paragraph(f"Activities ({len(activities)} logged)", hs))
    if activities:
        rows = [["Date", "Code", "Title", "Researcher", "Status"]]
        for r in activities:
            rows.append([_a(r["activity_date"]), _a(r["activity_code"]),
                         _a(r["activity_title"]), _a(r["researcher"]),
                         _a(r["status"])])
        t = Table(rows, colWidths=[2.3*cm, 2.3*cm, 5*cm, 3*cm, 2.8*cm], repeatRows=1)
        t.setStyle(_table_style())
        story.append(t)
    else:
        story.append(Paragraph("No activities logged.", ss))

    doc.build(story)
    return buf.getvalue()
