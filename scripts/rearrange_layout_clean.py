import os
import re
import shutil
import docx
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

DOC_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
BK_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_PRE_LAYOUT_20261220.docx"

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def set_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def set_tbl_header(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def set_row_keep_with_next(row, val=True):
    for cell in row.cells:
        for p in cell.paragraphs:
            p.paragraph_format.keep_with_next = val
            p.paragraph_format.keep_together = True


def tighten_table_padding(tbl, top=34, bottom=34):
    for row in tbl.rows:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            for tcMar in tcPr.findall(qn("w:tcMar")):
                for side in tcMar:
                    if side.tag in (qn("w:top"), qn("w:bottom")):
                        side.set(qn("w:w"), str(top if side.tag == qn("w:top") else bottom))


def has_image(p):
    return p._element.find(f".//{A_NS}blip") is not None


def has_break_or_sect(p):
    return (
        p._element.find(f".//{W_NS}sectPr") is not None
        or p._element.find(f".//{W_NS}br") is not None
    )


def main():
    shutil.copy2(DOC_PATH, BK_PATH)
    doc = docx.Document(DOC_PATH)
    stats = {
        "cant_split_rows": 0,
        "tbl_headers": 0,
        "kept_whole_tables": 0,
        "headings_kwn": 0,
        "captions_kwn": 0,
        "images_kwn": 0,
        "collapsed_blanks": 0,
    }

    # Tables intentionally allowed to span pages (too tall for 1 page), still with cantSplit + tblHeader:
    # T[0..2] front-matter forms, T[3] large 8-row comparison matrix, T[6] 31-row Gantt chart, T[24] 15-row Black Box table
    allow_multi_page = {0, 1, 2, 3, 6, 24}
    skip_header_repeat = {0, 1, 21, 22, 23, 32}

    # 1 & 2. Table row cantSplit, repeating header rows, and keep-whole-table intact
    for ti, tbl in enumerate(doc.tables):
        for row in tbl.rows:
            set_cant_split(row)
            stats["cant_split_rows"] += 1

        if ti not in skip_header_repeat and len(tbl.rows) >= 2:
            set_tbl_header(tbl.rows[0])
            stats["tbl_headers"] += 1

        if ti not in allow_multi_page and len(tbl.rows) >= 2:
            # Keep every row glued to the next so short/medium tables stay 100% on ONE page!
            for ri in range(len(tbl.rows) - 1):
                set_row_keep_with_next(tbl.rows[ri], True)
            # For Use Case metadata tables (T[9], T[11], T[13], T[15], T[17]), glue last row to Event table too!
            if ti in (9, 11, 13, 15, 17):
                set_row_keep_with_next(tbl.rows[-1], True)
            else:
                set_row_keep_with_next(tbl.rows[-1], False)
            stats["kept_whole_tables"] += 1
        elif ti in (21, 22, 23, 32):
            # Single-cell code/attachment boxes stay intact
            set_row_keep_with_next(tbl.rows[0], False)
            for cell in tbl.rows[0].cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_together = True

    # Slightly tighten vertical padding on Table 3.6.1 (T[7]) and Table 3.6.2 (T[8]) so each fits comfortably on 1 page
    tighten_table_padding(doc.tables[7], top=32, bottom=32)
    tighten_table_padding(doc.tables[8], top=28, bottom=28)

    # Also keep Use Case tables compact vertically so Title + Metadata + Event/Response fit cleanly on 1 page!
    for ti in range(9, 19):
        tighten_table_padding(doc.tables[ti], top=34, bottom=34)

    # 3. Eliminate orphaned headings, orphaned captions, and separated figure+caption pairs
    started_body = False
    paras = doc.paragraphs
    for i, p in enumerate(paras):
        t = p.text.strip()
        if t == "Abstract":
            started_body = True
        if not started_body:
            continue

        p.paragraph_format.widow_control = True

        # Headings: always stay attached to following content
        if p.style.name.startswith("Heading") and t:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            stats["headings_kwn"] += 1

        # Sub-labels, Table/Snippet/UseCase/Phase captions stay glued to next block
        if t and (
            re.match(r"^(Table \d|Code Snippet \d|Use Case \d|Phase \d|Section [AB]:)", t)
            or t in (
                "3.4.1 Hardware", "3.4.2 Software",
                "2.2.1 Libelium Smart Water IoT Platform",
                "2.2.2 Water Reporter",
                "2.2.3 Proteus Water Quality Sensor",
                "2.4.1 Supabase", "2.4.2 PWA",
                "2.4.3 Ultralytics YOLO11n & Computer Vision (Upgraded from TensorFlow)",
                "2.4.4 ESP32 Microcontroller",
                "2.4.5 Leaflet and OpenStreetMap (Geospatial Mapping & Geofencing)",
                "Level 0 Context Diagram", "Level 1 Data Flow Diagram",
                "Descriptive Comparison",
                "H.1 Accessing the System & Role-Based Sign-In",
                "H.2 HQ Administrator Quick Operations",
                "H.3 Field Technician Mobile PWA & 100 m GPS Padlock Vault",
                "Edge Sensor Telemetry & Threshold Alert Logic",
                "100-Meter GPS Proximity Geofence Calculation",
                "Inventory Stock Deduction & SHA-256 Audit Chain Logging",
            )
            or re.match(r"^\d+\.\d+\.\d+\s+", t)
        ):
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            stats["captions_kwn"] += 1

        # Embedded images stay glued to their caption right below
        if has_image(p):
            p.paragraph_format.keep_with_next = True
            stats["images_kwn"] += 1

    # Give Use Case 1–5 clean spacing & slight Table 3.6.2 keep-together clarity
    for p in paras:
        t = p.text.strip()
        if t.startswith("Table 3.6.2:"):
            p.paragraph_format.page_break_before = False
            p.paragraph_format.keep_with_next = True
        if t.startswith("Use Case ") and ":" in t and len(t) < 70:
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True

    # Ensure Appendix H.1/H.2/H.3 & images stay neatly grouped; clean extra trailing empty paras in body
    # 4. Collapse runs of 2+ consecutive pure-empty paragraphs starting after Chapter 1
    in_ch1 = False
    empty_run = 0
    to_remove = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("Chapter 1: Introduction"):
            in_ch1 = True
        if not in_ch1:
            continue
        if not t and not has_image(p) and not has_break_or_sect(p):
            empty_run += 1
            if empty_run >= 2:
                to_remove.append(p)
        else:
            empty_run = 0

    for p in to_remove:
        p._element.getparent().remove(p._element)
        stats["collapsed_blanks"] += 1

    doc.save(DOC_PATH)
    print(f"CLEAN LAYOUT SAVED -> {DOC_PATH}")
    for k, v in stats.items():
        print(f"  - {k}: {v}")


if __name__ == "__main__":
    main()
