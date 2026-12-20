import os
import shutil
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

DOC_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
BK_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_PRE_FINANCE_20261220.docx"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
TEAL = RGBColor(0x0D, 0x73, 0x77)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY_DARK = RGBColor(0x1E, 0x29, 0x3B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=50, bottom=50, left=65, right=65):
    tcPr = cell._tc.get_or_add_tcPr()
    for ex in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(ex)
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1"):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0F2B46"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def set_col_widths(table, widths_in):
    table.autofit = False
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    total_dxa = sum(int(round(w * 1440)) for w in widths_in)
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    for old in table._tbl.findall(qn("w:tblGrid")):
        table._tbl.remove(old)
    tblGrid = OxmlElement("w:tblGrid")
    for w in widths_in:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(round(w * 1440))))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)

    for row in table.rows:
        for ci, w in enumerate(widths_in):
            dxa = int(round(w * 1440))
            tcPr = row.cells[ci]._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(dxa))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def build_styled_table(parent, insert_after_el, headers, rows, widths_in, aligns, highlight_rows=None, category_rows=None, font_size=8.3):
    highlight_rows = highlight_rows or set()
    category_rows = category_rows or set()
    tbl = parent.add_table(rows=1 + len(rows), cols=len(headers), width=Inches(sum(widths_in)))
    insert_after_el.addnext(tbl._tbl)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    set_col_widths(tbl, widths_in)

    hdr_row = tbl.rows[0]
    hdr_row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for ci, h in enumerate(headers):
        c = hdr_row.cells[ci]
        set_cell_shading(c, "0F2B46")
        set_cell_margins(c, top=52, bottom=52, left=60, right=60)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.alignment = aligns[ci]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.font.name = "Calibri"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for ri, rdata in enumerate(rows):
        row = tbl.rows[ri + 1]
        is_cat = ri in category_rows
        is_hl = ri in highlight_rows
        bg = "E0F2FE" if is_cat else ("E2E8F0" if is_hl else ("F8FAFC" if ri % 2 == 1 else "FFFFFF"))
        for ci, val in enumerate(rdata):
            c = row.cells[ci]
            set_cell_shading(c, bg)
            set_cell_margins(c, top=38 if not is_cat else 44, bottom=38 if not is_cat else 44, left=60, right=60)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.alignment = aligns[ci]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.04
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            if is_cat or is_hl or ci == 0:
                r.font.bold = True
                r.font.color.rgb = NAVY
            else:
                r.font.color.rgb = BODY_DARK
    return tbl


def main():
    shutil.copy2(DOC_PATH, BK_PATH)
    doc = docx.Document(DOC_PATH)

    # Locate old Section 3.6 Financial WBS table
    old_tbl = None
    for tbl in doc.tables:
        if tbl.rows and "WBS Details" in " ".join(c.text for c in tbl.rows[0].cells):
            old_tbl = tbl
            break
    if old_tbl is None:
        raise RuntimeError("Could not locate old Section 3.6 WBS table!")

    prev_el = old_tbl._tbl.getprevious()
    parent = doc._body
    old_tbl._tbl.getparent().remove(old_tbl._tbl)

    # Verify exact math
    hardware_actual = 240.00 + 210.30 + 82.20 + 154.60  # 687.10
    online_est = 250.00
    hardware_subtotal = hardware_actual + online_est   # 937.10
    base_subtotal = 4000.00 + 4000.00 + hardware_subtotal + 400.00 + 500.00  # 9837.10
    contingency = round(base_subtotal * 0.20, 2)       # 1967.42
    grand_total = round(base_subtotal + contingency, 2)  # 11804.52
    assert hardware_actual == 687.10
    assert hardware_subtotal == 937.10
    assert grand_total == 11804.52

    # Helper to insert paragraph directly after an XML element
    def add_p_after(el, text="", space_before=4, space_after=3, bold=False, italic=False, size=9.3, color=NAVY, keep_next=False, font_name="Calibri"):
        pe = OxmlElement("w:p")
        el.addnext(pe)
        p = docx.text.paragraph.Paragraph(pe, parent)
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.keep_with_next = keep_next
        p.paragraph_format.line_spacing = 1.1
        if text:
            r = p.add_run(text)
            r.font.name = font_name
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
        return p

    # Intro paragraph
    p_intro = add_p_after(
        prev_el,
        "Table 3.6.1 summarizes the overall SmartRiver Command Work Breakdown Structure (WBS) budget, "
        "distinguishing estimated project overheads from RM 687.10 of actual hardware, enclosure, wiring, "
        "and assembly tool expenditures verified by 14 official retail receipts (itemized in Table 3.6.2 "
        "and archived in SmartRiver_All_Hardware_Receipts_Merged.pdf).",
        space_before=3, space_after=5, bold=False, size=10.5, color=BODY_DARK, font_name="Times New Roman",
    )

    # Caption Table 3.6.1
    p_c1 = add_p_after(
        p_intro._p,
        "Table 3.6.1: Project Cost Estimates & Verified Hardware Expenditure (WBS)",
        space_before=4, space_after=3, bold=True, size=9.5, color=NAVY, keep_next=True,
    )

    wbs_rows = [
        ["Project Management", "", "", "", "", ""],
        ["1", "Project Manager & AI/Hardware Programmer (Est.)", "1", "4,000.00", "4,000.00", "4,000.00"],
        ["Computing & Testing Devices", "", "", "", "", ""],
        ["2", "Development Laptop (Core i5, 16GB RAM, 512GB SSD)", "1", "3,000.00", "3,000.00", ""],
        ["3", "Smartphone (Android/iOS for Mobile PWA Field Testing)", "1", "1,000.00", "1,000.00", "4,000.00"],
        ["Edge Hardware, Enclosure & Tools (Actual + Online)", "", "", "", "", ""],
        ["4", "Microcontroller, Sensors & Camera (Receipts #01, #02, #04, #13)", "Actual", "240.00", "240.00", ""],
        ["5", "Power Supply, Battery & Wiring (Receipts #02, #03, #09, #11, #12)", "Actual", "210.30", "210.30", ""],
        ["6", "Weatherproof Enclosure, Mounting & Padlock (Receipts #05–#08, #10)", "Actual", "82.20", "82.20", ""],
        ["7", "Assembly, Soldering & Diagnostic Tools (Receipts #09, #12, #14)", "Actual", "154.60", "154.60", ""],
        ["8", "Online Kit: 18V Solar, PWM Controller, 4G MiFi, Sharp Dust (Est.)", "1 Set", "250.00", "250.00", "937.10"],
        ["Software & Cloud Infrastructure", "", "", "", "", ""],
        ["9", "Cloud Stack (Supabase, Vercel, AWS EC2 AI Host) — Est.", "1", "400.00", "400.00", "400.00"],
        ["Training & Field Support", "", "", "", "", ""],
        ["10", "Field Worker Mobile App Training & Support Fee (Est.)", "1", "500.00", "500.00", "500.00"],
        ["Subtotal (Before Contingency Reserve)", "", "", "", "9,837.10", "9,837.10"],
        ["11", "Contingency Reserve (20% of RM 9,837.10)", "—", "—", "1,967.42", "1,967.42"],
        ["Total", "Total Project Cost Estimate (incl. RM 687.10 Verified Receipts)", "", "", "", "RM 11,804.52"],
    ]
    tbl1 = build_styled_table(
        parent,
        p_c1._p,
        ["S/N", "WBS Details", "Qty/Type", "Unit (RM)", "Subtotal (RM)", "Total (RM)"],
        wbs_rows,
        [0.45, 3.05, 0.65, 0.72, 0.80, 0.83],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT],
        highlight_rows={15, 17},
        category_rows={0, 2, 5, 11, 13},
        font_size=8.0,
    )

    # Caption Table 3.6.2
    p_c2 = add_p_after(
        tbl1._tbl,
        "Table 3.6.2: Itemized Actual Hardware & Materials Expenditure (14 Official Retail Receipts — RM 687.10)",
        space_before=8, space_after=3, bold=True, size=9.5, color=NAVY, keep_next=True,
    )

    rec_rows = [
        ["#01", "10/09/2026", "Hitectrons Sdn Bhd",              "SINV197000",          "DHT11 (8.00), MQ-2 (10.00), ESP32-CAM w/ USB (65.00)", "83.00"],
        ["#02", "10/09/2026", "GW Electric Sdn Bhd",             "T01-030500",          "XL6009 (25.00), LM2596 (25.00), 3.7V Batt (38.00), Cables x3 (45.00), ESP32 (40.00)", "173.00"],
        ["#03", "12/10/2026", "T.E. Electric Sdn Bhd",           "26/92539",            "GP 12V 7.2Ah SLA Battery (48.00), BF250 Disconnects x4 (1.20)", "49.20"],
        ["#04", "13/10/2026", "Popular / Harris AEON Tebrau",    "0000211904000046175", "Mercusys MC200 RTSP Camera (99.00)", "99.00"],
        ["#05", "02/12/2026", "BJ One Electrical Sdn Bhd",       "CS-851976",           "TC 9\"x12\"x2 Weatherproof Enclosure Box (25.00)", "25.00"],
        ["#06", "06/12/2026", "Sing Hardware",                   "03386",               "Mounting Screws (0.80)", "0.80"],
        ["#07", "06/12/2026", "BS Chee Hardware & Trading",      "20914",               "PVC Pipe 5 ft (15.00), ST Screw (1.50), Steel Band (15.00)", "31.50"],
        ["#08", "06/12/2026", "MR D.I.Y. (Puteri Mart)",         "T2 R001204821",       "Tapes x3 (7.90), 30mm Padlock (8.90), HD Brackets x2 (4.60)", "21.40"],
        ["#09", "07/12/2026", "MR D.I.Y. (Mydin Pelangi Indah)", "T3 R000014620",       "Screwdriver (2.30), Screw Set (3.00), 27W Cable (11.90), Type-C Cable (4.90)", "22.10"],
        ["#10", "10/12/2026", "MR D.I.Y. (Puteri Mart)",         "T1 R001407878",       "Sand Paper 80# (3.50)", "3.50"],
        ["#11", "10/12/2026", "Giant ACE Hardware (Toppen)",     "17138263441700120",   "10A 2P Connectors 6pcs (3.90)", "3.90"],
        ["#12", "10/12/2026", "Hitectrons Sdn Bhd",              "SINV198623",          "1x40W Housing x2 (5.40), Donut Board (2.00), Solder Paste (5.50), Soldering Gun (30.00)", "42.90"],
        ["#13", "11/12/2026", "Hitectrons Sdn Bhd",              "SINV198635",          "Spare MQ-2 Gas Sensor (10.00), Spare DHT11 Sensor (8.00)", "18.00"],
        ["#14", "11/12/2026", "Giant ACE Hardware (Toppen)",     "17138263451700117",   "Desoldering Pump AX108 (23.90), Digital Multimeter 551000 (89.90)", "113.80"],
        ["Total", "—", "14 Verified Official Receipts", "—", "All items archived in SmartRiver_All_Hardware_Receipts_Merged.pdf", "RM 687.10"],
    ]
    tbl2 = build_styled_table(
        parent,
        p_c2._p,
        ["#", "Date", "Vendor", "Inv/Ref No.", "Key Items Purchased", "RM"],
        rec_rows,
        [0.42, 0.72, 1.38, 1.05, 2.28, 0.65],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT],
        highlight_rows={14},
        font_size=7.4,
    )

    add_p_after(
        tbl2._tbl,
        "Note: Total verified retail hardware spending (RM 687.10) includes RM 154.60 in reusable soldering/diagnostic tools "
        "and RM 18.00 in spare replacement sensors (MQ-2 & DHT11). Scanned copies of all 14 official receipts are compiled "
        "chronologically in the companion archive SmartRiver_All_Hardware_Receipts_Merged.pdf (8 pages).",
        space_before=3, space_after=5, italic=True, size=8.5, color=SLATE,
    )

    doc.save(DOC_PATH)
    print(f"SECTION 3.6 UPDATED -> {DOC_PATH} (Receipts: RM 687.10 | Total WBS: RM 11,804.52)")


if __name__ == "__main__":
    main()
