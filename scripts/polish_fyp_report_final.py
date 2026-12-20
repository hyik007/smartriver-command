import copy
import os
import re
import shutil
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

DOC_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
BACKUP_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_PRE_POLISH_20261220.docx"
AUDIT_IMG = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\assets\captures\05_audit_log.png"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
TEAL = RGBColor(0x0D, 0x73, 0x77)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY_DARK = RGBColor(0x1E, 0x29, 0x3B)

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def insert_paragraph_after(paragraph, text="", style=None, align=None, space_before=2, space_after=6, italic=False, bold=False, font_size=9.5, color=SLATE, font_name="Calibri"):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    p = docx.text.paragraph.Paragraph(new_p, paragraph._parent)
    if style:
        p.style = style
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        r = p.add_run(text)
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.italic = italic
        r.font.bold = bold
        if color:
            r.font.color.rgb = color
    return p


def insert_paragraph_before(paragraph, text="", style=None, align=None, space_before=2, space_after=6, italic=False, bold=False, font_size=9.5, color=SLATE, font_name="Calibri"):
    p = paragraph.insert_paragraph_before("")
    if style:
        p.style = style
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        r = p.add_run(text)
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.italic = italic
        r.font.bold = bold
        if color:
            r.font.color.rgb = color
    return p


def replace_in_paragraph_keep_format(p, old, new):
    """Replace text across runs cleanly when possible."""
    changed = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            changed = True
    if not changed and old in p.text:
        # Preserve first run's font style if we must consolidate text across runs
        f_name = p.runs[0].font.name if p.runs else None
        f_size = p.runs[0].font.size if p.runs else None
        f_bold = p.runs[0].font.bold if p.runs else None
        f_italic = p.runs[0].font.italic if p.runs else None
        f_color = p.runs[0].font.color.rgb if (p.runs and p.runs[0].font.color and p.runs[0].font.color.rgb) else None
        full_new = p.text.replace(old, new)
        p.clear()
        nr = p.add_run(full_new)
        if f_name:
            nr.font.name = f_name
        if f_size:
            nr.font.size = f_size
        if f_bold is not None:
            nr.font.bold = f_bold
        if f_italic is not None:
            nr.font.italic = f_italic
        if f_color:
            nr.font.color.rgb = f_color
        changed = True
    return changed


def set_cell_margins(cell, top=65, bottom=65, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    for existing in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(existing)
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_col_widths(table, widths_in):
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

    # Rebuild tblGrid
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
            if ci < len(row.cells):
                dxa = int(round(w * 1440))
                cell = row.cells[ci]
                tcPr = cell._tc.get_or_add_tcPr()
                for old in tcPr.findall(qn("w:tcW")):
                    tcPr.remove(old)
                tcW = OxmlElement("w:tcW")
                tcW.set(qn("w:w"), str(dxa))
                tcW.set(qn("w:type"), "dxa")
                tcPr.append(tcW)


def add_toc_field_paragraph(container_parent, insert_before_el, instr='TOC \\o "1-2" \\h \\z \\u', placeholder_text="Right-click and select Update Field to populate table."):
    p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:after"), "120")
    pPr.append(sp)
    p.append(pPr)

    r_begin = OxmlElement("w:r")
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    fc_begin.set(qn("w:dirty"), "true")
    r_begin.append(fc_begin)
    p.append(r_begin)

    r_instr = OxmlElement("w:r")
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = f" {instr} "
    r_instr.append(it)
    p.append(r_instr)

    r_sep = OxmlElement("w:r")
    fc_sep = OxmlElement("w:fldChar")
    fc_sep.set(qn("w:fldCharType"), "separate")
    r_sep.append(fc_sep)
    p.append(r_sep)

    r_txt = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = placeholder_text
    r_txt.append(t)
    p.append(r_txt)

    r_end = OxmlElement("w:r")
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end.append(fc_end)
    p.append(r_end)

    insert_before_el.addprevious(p)
    return p


def main():
    # Always start from the clean pre-polish backup if it exists
    src = BACKUP_PATH if os.path.exists(BACKUP_PATH) else DOC_PATH
    doc = docx.Document(src)
    log = []

    # -----------------------------------------------------------------
    # 1. Declaration of Responsible AI: untick Level 0 (NO AI Use)
    # -----------------------------------------------------------------
    t2 = doc.tables[2]
    lvl0_cell = t2.rows[1].cells[0]
    for p in lvl0_cell.paragraphs:
        for r in p.runs:
            r.text = ""
        p.text = ""
    log.append("Unticked Level 0 (NO AI Use) in Declaration of Responsible AI (T[2]).")

    # -----------------------------------------------------------------
    # 2. Front-matter & Body Typos
    # -----------------------------------------------------------------
    # T[1]: Certifid by: -> Certified by:
    for row in doc.tables[1].rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                if replace_in_paragraph_keep_format(p, "Certifid by:", "Certified by:"):
                    log.append("Fixed T[1]: 'Certifid by:' -> 'Certified by:'.")

    for p in doc.paragraphs:
        if "Proactive Action." in p.text and "A Smart River Surveillance Dashboard" in p.text:
            if replace_in_paragraph_keep_format(p, "Proactive Action", "Predictive Action"):
                log.append("Fixed Abstract title: 'Proactive Action' -> 'Predictive Action'.")
        if "novel non-contact Design an automated" in p.text:
            replace_in_paragraph_keep_format(p, "novel non-contact Design an automated", "novel non-contact automated")
            log.append("Fixed Ch 1.1: 'novel non-contact Design an automated' -> 'novel non-contact automated'.")
        if "either a dedicated microcontroller camera module or each smartphone" in p.text:
            replace_in_paragraph_keep_format(
                p,
                "either a dedicated microcontroller camera module or each smartphone",
                "a dedicated 4G RTSP dome camera module or field smartphone",
            )
            log.append("Fixed Ch 1.4: camera wording updated to 4G RTSP dome camera module.")
        if "this prototype having the physical limitation is being heavily base on camera" in p.text:
            replace_in_paragraph_keep_format(
                p,
                "this prototype having the physical limitation is being heavily base on camera, the AI accuracy also base on the light conditions",
                "Because this prototype relies heavily on optical camera input, AI accuracy depends on ambient lighting conditions",
            )
            log.append("Fixed Ch 1.4: grammar & capitalization fix.")
        if "Settins (" in p.text or "administator" in p.text:
            replace_in_paragraph_keep_format(p, "Settins (", "Settings (")
            replace_in_paragraph_keep_format(p, "administator", "administrator")
            log.append("Fixed Ch 5.2.4 item 7: 'Settins'/'administator'.")

    # -----------------------------------------------------------------
    # 3. Update outdated Section 2.4.3 TensorFlow -> Ultralytics YOLO11n
    # -----------------------------------------------------------------
    for p in doc.paragraphs:
        t = p.text.strip()
        if t == "2.4.3 TensorFlow":
            p.clear()
            r = p.add_run("2.4.3 Ultralytics YOLO11n & Computer Vision (Upgraded from TensorFlow)")
            r.font.bold = True
            log.append("Updated heading 2.4.3 to Ultralytics YOLO11n.")
        elif t == "Figure 2.4.3: TensorFlow":
            p.clear()
            r = p.add_run("Figure 2.4.3: Computer Vision Stack Evolution — TensorFlow (FYP1 Prototype) to Ultralytics YOLO11n (FYP2 Production)")
            r.font.name = "Times New Roman"
            r.font.size = Pt(10)
            r.font.italic = True
            log.append("Updated Figure 2.4.3 caption.")
        elif t.startswith("TensorFlow, the leading open source library developed by Google"):
            p.clear()
            r = p.add_run(
                "During initial FYP1 prototyping, TensorFlow and Keras were evaluated for classifying static "
                "ESP32-CAM snapshots. In the final FYP2 production deployment (SmartRiver-AI v2.0), the system "
                "upgraded to Ultralytics YOLO11n paired with an OpenCV CIE-Lab water-colour baseline hosted on "
                "AWS EC2 to process the live 4G RTSP dome camera stream. Trained on 456 labeled riverbank images "
                "(including 175 empty-river hard negatives) and calibrated with 173 CIE-Lab water samples, "
                "YOLO11n achieves 97.43% mAP@50, 94.50% precision, 96.92% recall, 28.28 ms/frame inference "
                "latency, and a 0.0% false-murky rate."
            )
            r.font.name = "Times New Roman"
            r.font.size = Pt(11.5)
            log.append("Updated Section 2.4.3 body text to explain FYP1->FYP2 YOLO11n upgrade.")

    # -----------------------------------------------------------------
    # 4. Fix Figure 3.0 SDLC floating anchor wrap -> clean inline centered
    # -----------------------------------------------------------------
    for i, p in enumerate(doc.paragraphs):
        if "wp:anchor" in p._element.xml and i >= 395 and i <= 410:
            blips = p._element.findall(f".//{{{A_NS}}}blip")
            if blips:
                rid = blips[0].get(f"{{{R_NS}}}embed")
                img_blob = doc.part.related_parts[rid].blob
                tmp_sdlc = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\sdlc_inline.png"
                with open(tmp_sdlc, "wb") as f:
                    f.write(img_blob)
                # Clear anchor XML cleanly and re-insert inline centered
                p.clear()
                p.style = doc.styles["Normal"]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                p.add_run().add_picture(tmp_sdlc, width=Inches(3.2))
                log.append(f"Converted floating SDLC Figure 3.0 anchor at P[{i}] to centered inline image.")
                break

    # -----------------------------------------------------------------
    # 5. Missing captions, mismatched IDs, clean audit screenshot & Table 5.3 fixes
    # -----------------------------------------------------------------
    # Find paragraphs by content snapshots before inserting new paragraphs
    p_sys_arch = None
    p_seq_diag = None
    p_ronda_img = None
    p_audit_img = None
    p_settings_img = None
    p_fig56_cap = None
    p_fig57_cap = None
    p_fig58_cap = None
    p_fig511_cap = None
    p_fig511b_cap = None
    p_fig511c_cap = None
    p_fig512_cap = None
    p_fig513_cap = None
    p_fig513b_cap = None
    p_sec535_intro = None
    p_tbl53_ai = None
    p_tbl53b_cap = None
    p_figF1_cap = None

    all_p = doc.paragraphs
    for i, p in enumerate(all_p):
        t = p.text.strip()
        if t.startswith("Architecture of SmartRiver is depicted in Figure 4.4"):
            p_sys_arch = p
        elif t == "Sequence Diagram" and i > 580 and i < 605:
            p_seq_diag = p
        elif t.startswith("Figure 5.6:") and "MSN-11563" in t:
            p_fig56_cap = p
        elif t.startswith("Figure 5.7:") and "Inventory Catalog" in t:
            p_fig57_cap = p
        elif t.startswith("Figure 5.8:") and "Leaflet GIS Map" in t:
            p_fig58_cap = p
        elif t.startswith("Figure 5.11:") and "Field Worker Mobile PWA Portal" in t:
            p_fig511_cap = p
        elif t.startswith("Figure 5.11b:"):
            p_fig511b_cap = p
        elif t.startswith("Figure 5.11c:"):
            p_fig511c_cap = p
        elif t.startswith("Figure 5.12:") and "Sungai Johor" in t:
            p_fig512_cap = p
        elif t.startswith("Figure 5.13:") and "Sungai Skudai" in t:
            p_fig513_cap = p
        elif t.startswith("Figure 5.13b:"):
            p_fig513b_cap = p
        elif "Figures 5.12 and 5.13 present photographic hardware" in t:
            p_sec535_intro = p
        elif t.startswith("Table 5.3 summarizes the verified SmartRiver-AI v2.0"):
            p_tbl53_ai = p
        elif t.startswith("Table 5.3b: Field Data Capture Summary"):
            p_tbl53b_cap = p
        elif t.startswith("Figure F.1:"):
            p_figF1_cap = p

        # Locate uncaptioned screenshots in Ch 5.2.4
        if i >= 655 and i <= 676:
            imgs = len(p._element.findall(f".//{{{A_NS}}}blip"))
            if imgs == 1:
                prev_txt = " ".join(all_p[j].text.strip() for j in range(max(0, i-3), i))
                if "Rondas Routine" in prev_txt and p_ronda_img is None:
                    p_ronda_img = p
                elif "Tracking & Audit" in prev_txt and p_audit_img is None:
                    p_audit_img = p
                elif ("Settins" in prev_txt or "Settings" in prev_txt or "Add Operator" in prev_txt) and p_settings_img is None:
                    p_settings_img = p

    # System Architecture caption (Figure 4.4)
    if p_sys_arch is not None:
        # Image is inside p_sys_arch before its text; separate image cleanly if combined
        blips = p_sys_arch._element.findall(f".//{{{A_NS}}}blip")
        if blips and p_sys_arch.text.strip():
            # Insert caption paragraph right BEFORE p_sys_arch? No, copy the drawing element to a centered image paragraph before caption
            drawings = p_sys_arch._element.findall(f".//{{{W_NS}}}drawing")
            if drawings:
                d_el = copy.deepcopy(drawings[0])
                # Remove drawing from original text paragraph
                for old_d in drawings:
                    parent_r = old_d.getparent()
                    if parent_r is not None:
                        parent_r.remove(old_d)
                p_img = insert_paragraph_before(p_sys_arch, style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2)
                r_img = p_img.add_run()
                r_img._r.append(d_el)
                p_img.paragraph_format.keep_with_next = True
                insert_paragraph_after(p_img, "Figure 4.4: Four-Layer System Architecture of SmartRiver Command.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
                log.append("Separated System Architecture image & added Figure 4.4 caption.")
        else:
            insert_paragraph_before(p_sys_arch, "Figure 4.4: Four-Layer System Architecture of SmartRiver Command.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
            log.append("Added Figure 4.4 caption.")

    # Sequence Diagram caption (Figure 4.5)
    if p_seq_diag is not None:
        drawings = p_seq_diag._element.findall(f".//{{{W_NS}}}drawing")
        if drawings:
            d_el = copy.deepcopy(drawings[0])
            for old_d in drawings:
                parent_r = old_d.getparent()
                if parent_r is not None:
                    parent_r.remove(old_d)
            p_img = insert_paragraph_after(p_seq_diag, style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2)
            r_img = p_img.add_run()
            r_img._r.append(d_el)
            p_img.paragraph_format.keep_with_next = True
            insert_paragraph_after(p_img, "Figure 4.5: End-to-End Sequence Diagram for Contactless Sensing, 100 m GPS Geofencing, and SHA-256 Audit Verification.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
            log.append("Separated Sequence Diagram image & added Figure 4.5 caption.")

    # Renumber Ch 5 captions cleanly
    if p_fig56_cap is not None:
        replace_in_paragraph_keep_format(p_fig56_cap, "MSN-11563", "MSN-36376")
        log.append("Fixed Figure 5.6 ID: MSN-11563 -> MSN-36376.")
    if p_ronda_img is not None:
        p_ronda_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_ronda_img.paragraph_format.keep_with_next = True
        insert_paragraph_after(p_ronda_img, "Figure 5.7: HQ-Admin Daily RONDA Schedule & Missed Patrol Escalation Panel.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
        log.append("Added Figure 5.7 caption (Ronda).")
    if p_fig57_cap is not None:
        replace_in_paragraph_keep_format(p_fig57_cap, "Figure 5.7:", "Figure 5.8:")
        log.append("Renumbered Inventory caption -> Figure 5.8.")
    if p_audit_img is not None and os.path.exists(AUDIT_IMG):
        p_audit_img.clear()
        p_audit_img.style = doc.styles["Normal"]
        p_audit_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_audit_img.paragraph_format.space_before = Pt(4)
        p_audit_img.paragraph_format.space_after = Pt(2)
        p_audit_img.paragraph_format.keep_with_next = True
        p_audit_img.add_run().add_picture(AUDIT_IMG, width=Inches(6.0))
        insert_paragraph_after(p_audit_img, "Figure 5.9: HQ-Admin Tracking & Immutable SHA-256 Audit Verification Console.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
        log.append("Replaced legacy PART-MQ135 audit screenshot with clean 05_audit_log.png & added Figure 5.9 caption.")
    if p_fig58_cap is not None:
        replace_in_paragraph_keep_format(p_fig58_cap, "Figure 5.8:", "Figure 5.10:")
        log.append("Renumbered Map caption -> Figure 5.10.")
    if p_settings_img is not None:
        p_settings_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_settings_img.paragraph_format.keep_with_next = True
        insert_paragraph_after(p_settings_img, "Figure 5.11: HQ-Admin Security Policy, River Sensor Stations, and Operator Management Console.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
        log.append("Added Figure 5.11 caption (Settings).")
    if p_fig511_cap is not None:
        replace_in_paragraph_keep_format(p_fig511_cap, "Figure 5.11:", "Figure 5.12:")
        log.append("Renumbered Worker PWA caption -> Figure 5.12.")
    if p_fig511b_cap is not None:
        replace_in_paragraph_keep_format(p_fig511b_cap, "Figure 5.11b:", "Figure 5.13a:")
        log.append("Renumbered Figure 5.11b -> Figure 5.13a.")
    if p_fig511c_cap is not None:
        replace_in_paragraph_keep_format(p_fig511c_cap, "Figure 5.11c:", "Figure 5.13b:")
        log.append("Renumbered Figure 5.11c -> Figure 5.13b.")
    if p_fig512_cap is not None:
        replace_in_paragraph_keep_format(p_fig512_cap, "Figure 5.12:", "Figure 5.14:")
        log.append("Renumbered Figure 5.12 -> Figure 5.14.")
    if p_fig513_cap is not None:
        replace_in_paragraph_keep_format(p_fig513_cap, "Figure 5.13:", "Figure 5.15:")
        log.append("Renumbered Figure 5.13 -> Figure 5.15.")
    if p_fig513b_cap is not None:
        replace_in_paragraph_keep_format(p_fig513b_cap, "Figure 5.13b:", "Figure 5.16:")
        log.append("Renumbered Figure 5.13b -> Figure 5.16.")
    if p_sec535_intro is not None:
        replace_in_paragraph_keep_format(p_sec535_intro, "Figures 5.12 and 5.13", "Figures 5.14, 5.15, and 5.16")
        replace_in_paragraph_keep_format(p_sec535_intro, "Table 5.3b", "Table 5.3c")
        log.append("Updated inline references in Section 5.3.5.")

    # Duplicate Table 5.3 numbering fix
    if p_tbl53_ai is not None:
        replace_in_paragraph_keep_format(p_tbl53_ai, "Table 5.3 summarizes", "Table 5.3b summarizes")
        log.append("Renamed AI metrics table text -> Table 5.3b.")
    if p_tbl53b_cap is not None:
        replace_in_paragraph_keep_format(p_tbl53b_cap, "Table 5.3b:", "Table 5.3c:")
        log.append("Renamed Field Data Capture table caption -> Table 5.3c.")

    # Fix Table 5.3 (Black Box Testing, T[23]) widths & margins so headers don't split mid-word
    for tbl in doc.tables:
        if len(tbl.rows) == 15 and len(tbl.columns) == 6:
            set_table_col_widths(tbl, [0.62, 1.08, 1.38, 1.44, 1.40, 0.58])
            hdr_trPr = tbl.rows[0]._tr.get_or_add_trPr()
            if hdr_trPr.find(qn("w:tblHeader")) is None:
                hdr_trPr.append(OxmlElement("w:tblHeader"))
            for ri, row in enumerate(tbl.rows):
                for ci, cell in enumerate(row.cells):
                    set_cell_margins(cell, top=60, bottom=60, left=65, right=65)
                    for p in cell.paragraphs:
                        p.paragraph_format.space_before = Pt(0)
                        p.paragraph_format.space_after = Pt(0)
                        p.paragraph_format.line_spacing = 1.08
                        for r in p.runs:
                            r.font.size = Pt(8.5 if ri > 0 else 8.8)
            log.append("Fixed Black Box Testing Table 5.3 column widths, margins, header repeat & font size.")
            break

    # Fix Appendix A code tree box (smaller font + tighter padding so it stays together)
    for tbl in doc.tables:
        if len(tbl.rows) == 2 and len(tbl.columns) == 1 and "Verified Project Source Directory Tree" in tbl.rows[0].cells[0].text:
            c1 = tbl.rows[1].cells[0]
            set_cell_margins(c1, top=60, bottom=60, left=95, right=95)
            for p in c1.paragraphs:
                p.paragraph_format.line_spacing = 1.02
                for r in p.runs:
                    r.font.size = Pt(7.4)
            log.append("Tightened Appendix A source directory tree box font to 7.4 pt.")
            break

    # Fix Appendix E literal markdown backticks
    for tbl in doc.tables:
        if len(tbl.rows) == 5 and len(tbl.columns) == 4 and "AI Tool / Framework" in tbl.rows[0].cells[0].text:
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if "`" in p.text:
                            replace_in_paragraph_keep_format(p, "`", "")
            log.append("Stripped literal markdown backticks from Appendix E table.")
            break

    # Fix Appendix F Figure F.1 caption
    if p_figF1_cap is not None:
        p_figF1_cap.clear()
        rc = p_figF1_cap.add_run(
            "Figure F.1: SmartRiver Command Live Demonstration Video Frame — Outdoor Solar Prototype in Motion "
            "(Sungai Johor Bridge Unit, 4G Dome CCTV + 18V Solar, and Live 12.6V Controller + ESP32)."
        )
        rc.font.name = "Calibri"
        rc.font.size = Pt(9.5)
        rc.font.italic = True
        rc.font.color.rgb = SLATE
        log.append("Updated Figure F.1 caption to match Outdoor Solar Prototype frame.")

    # Fix Appendix G underscore wrapping (72 underscores max)
    for p in doc.paragraphs:
        if "_____" in p.text and "Participant Code:" not in p.text and "Date:" not in p.text:
            new_t = re.sub(r"_{20,}", "_" * 68, p.text)
            if new_t != p.text:
                f_name = p.runs[0].font.name if p.runs else "Calibri"
                f_size = p.runs[0].font.size if p.runs else Pt(10.5)
                p.clear()
                nr = p.add_run(new_t)
                nr.font.name = f_name
                nr.font.size = f_size
                nr.font.color.rgb = BODY_DARK
    log.append("Shortened Appendix G Section B blank response lines to prevent wrapping.")

    # -----------------------------------------------------------------
    # 6. Remove blank page before References
    # -----------------------------------------------------------------
    removed_blank = 0
    all_p = list(doc.paragraphs)
    for i, p in enumerate(all_p):
        if p.text.strip() == "References":
            # Look at up to 4 paragraphs right before References
            j = i - 1
            seen_sect = False
            while j >= 0 and all_p[j].text.strip() == "":
                has_sect = all_p[j]._element.find(f".//{{{W_NS}}}sectPr") is not None
                if has_sect:
                    if not seen_sect:
                        seen_sect = True
                        # Keep this one section break (or clear its extra spacing)
                        all_p[j].paragraph_format.space_before = Pt(0)
                        all_p[j].paragraph_format.space_after = Pt(0)
                    else:
                        # Remove duplicate empty section-break paragraph causing blank page!
                        all_p[j]._element.getparent().remove(all_p[j]._element)
                        removed_blank += 1
                else:
                    all_p[j]._element.getparent().remove(all_p[j]._element)
                    removed_blank += 1
                j -= 1
            break
    log.append(f"Cleaned {removed_blank} empty/duplicate break paragraphs before References.")

    # -----------------------------------------------------------------
    # 7. Sort & Complete APA 7th References (and demote from Heading 1!)
    # -----------------------------------------------------------------
    ref_heading = None
    ref_idx = None
    appA_idx = None
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t == "References" and ref_heading is None:
            ref_heading = p
            ref_idx = i
        elif t.startswith("Appendix A:") and appA_idx is None:
            appA_idx = i

    if ref_idx is not None and appA_idx is not None:
        # Remove all existing reference paragraphs between ref_heading and Appendix A
        old_refs = list(doc.paragraphs[ref_idx + 1 : appA_idx])
        for rp in old_refs:
            rp._element.getparent().remove(rp._element)

        apa_refs = [
            "Abu Bakar, A., et al. (2021). The impacts of illegal toxic waste dumping on children's health: A review and case study from Pasir Gudang, Malaysia. International Journal of Environmental Research and Public Health. https://www.researchgate.net/publication/349593781",
            "Ahmed, S., et al. (2024). HydroVision: Predicting optically active parameters in surface water using computer vision. arXiv preprint. https://arxiv.org/html/2509.01882v1",
            "Arkbauer. (n.d.). Software development life-cycle (SDLC). https://arkbauer.com/blog/software-development-life-cycle-sdlc/",
            "Delauney, L., Compère, C., & Lehaitre, M. (2010). Biofouling protection for marine underwater observatories sensors. Archimer, Institut Français de Recherche pour l'Exploitation de la Mer. https://archimer.ifremer.fr/doc/00107/21801/20176.pdf",
            "Earth Force (Ed.). (2020). Low cost water monitoring kit / Penentuan kualiti air sungai. Kementerian Alam Sekitar dan Air Malaysia.",
            "Espressif Systems. (2024). ESP32-WROOM-32 series datasheet (Version 3.5). https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32_datasheet_en.pdf",
            "Innovation World. (2023). The BOD5 test: Methodology and incubation. https://innovation.world/invention/bod5-test/",
            "Leaflet. (2024). Leaflet — An open-source JavaScript library for mobile-friendly interactive maps (Version 1.9.4). https://leafletjs.com/",
            "Safri, A. (2019). Hazmat workers at Sungai Kim Kim [Photograph]. Berita Harian. https://assets.bharian.com.my/images/articles/Sungai_Gatom_1575379074.jpg",
            "Salik, M., et al. (2023). Antibiofouling coatings for marine sensors: Progress and perspectives on materials, methods, impacts, and field trial studies. National Library of Medicine. https://pmc.ncbi.nlm.nih.gov/articles/PMC11959602/",
            "Supabase. (2025). Supabase documentation: PostgreSQL, Row Level Security, and Realtime. https://supabase.com/docs",
            "Ultralytics. (2024). How can computer vision help monitor water quality: Exploring vision AI for environmental use. https://www.ultralytics.com/blog/exploring-computer-vision-in-water-quality-monitoring",
            "Ultralytics. (2025). Ultralytics YOLO11 documentation. https://docs.ultralytics.com/models/yolo11/",
            "United Nations. (2015). Transforming our world: The 2030 Agenda for Sustainable Development. Department of Economic and Social Affairs.",
            "Wikipedia Contributors. (2019). 2019 Kim Kim River toxic pollution. Wikipedia, The Free Encyclopedia. https://en.wikipedia.org/wiki/2019_Kim_Kim_River_toxic_pollution",
        ]

        anchor = ref_heading
        for ref_text in apa_refs:
            p = insert_paragraph_after(anchor, "", style="Normal", align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6)
            p.paragraph_format.left_indent = Inches(0.5)
            p.paragraph_format.first_line_indent = Inches(-0.5)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(ref_text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)
            r.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
            anchor = p
        log.append(f"Replaced References with {len(apa_refs)} sorted APA 7th entries (Body style, 0.5\" hanging indent).")

    # -----------------------------------------------------------------
    # 8. Normalize Heading Styles so TOC contains ONLY clean real headings
    # -----------------------------------------------------------------
    demoted = 0
    promoted = 0
    valid_h1_prefixes = (
        "Abstract",
        "Acknowledgements",
        "Chapter 1:",
        "Chapter 2:",
        "Chapter 3:",
        "Chapter 4:",
        "Chapter 5:",
        "Chapter 6:",
        "References",
        "Appendix A:",
        "Appendix B:",
        "Appendix C:",
        "Appendix D:",
        "Appendix E:",
        "Appendix F:",
        "Appendix G:",
        "Appendix H:",
    )

    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue

        # Demote wrongly-styled Heading 1 (e.g., leftovers)
        if p.style.name == "Heading 1" and not any(t.startswith(pr) for pr in valid_h1_prefixes):
            p.style = doc.styles["Normal"]
            demoted += 1

        # Demote wrongly-styled Heading 2 (captions, URLs, body paragraphs, sub-subheadings 2.4.x)
        if p.style.name == "Heading 2":
            keep_h2 = False
            # Keep real short section titles
            if len(t) <= 60 and not t.startswith(("Figure ", "Retrieved from", "Note.", "This ", "While ", "In contrast", "TensorFlow", "System on chip", "Leaflet is", "Supabase is", "During initial", "2.4.")):
                keep_h2 = True
            if t == "Descriptive Comparison" or t == "Real time IOT Telemetry and Hardware Automation":
                keep_h2 = False
            if not keep_h2:
                # Preserve visual bold/italic cue based on content
                is_fig = t.startswith(("Figure ", "Retrieved from", "Note."))
                is_sub = t.startswith(("2.4.1", "2.4.2", "2.4.3", "2.4.4", "2.4.5"))
                p.style = doc.styles["Normal"]
                if is_sub:
                    for r in p.runs:
                        r.font.name = "Calibri"
                        r.font.size = Pt(11.5)
                        r.font.bold = True
                        r.font.color.rgb = NAVY
                    p.paragraph_format.space_before = Pt(8)
                    p.paragraph_format.space_after = Pt(4)
                    p.paragraph_format.keep_with_next = True
                elif is_fig:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.name = "Times New Roman"
                        r.font.size = Pt(10)
                        r.font.italic = True
                        r.font.bold = False
                        r.font.color.rgb = BODY_DARK
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(4)
                else:
                    for r in p.runs:
                        r.font.name = "Times New Roman"
                        r.font.size = Pt(11.5)
                        r.font.bold = False
                        r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
                demoted += 1

        # Promote key List Paragraph section titles to Heading 2 so Chapter 1-6 TOC is complete!
        if p.style.name == "List Paragraph":
            has_num = p._element.find(f".//{{{W_NS}}}numPr") is not None
            if has_num and t in (
                "Problem Statements", "Objectives", "Scope", "Summary",
                "System Requirements Analysis:", "Gantt Chart", "Financial Justification",
                "Use Case Diagram (Mandatory)", "Class Diagram", "Entity Relationship Diagram (ERD)",
                "Data Flow Diagram (DFD)", "Activity Diagram", "System Architecture",
                "Sequence Diagram", "Implementation", "Limitation", "Future work / Recommendation",
            ):
                p.style = doc.styles["Heading 2"]
                for r in p.runs:
                    r.font.name = "Calibri"
                    r.font.size = Pt(12)
                    r.font.color.rgb = RGBColor(0x2F, 0x54, 0x96)
                promoted += 1

        # Ensure Heading 5 (e.g., 5.2.1..5.4.2) stay crisp Heading 3 (so they don't bloat TOC level 2)
        if p.style.name == "Heading 5" and re.match(r"^5\.\d+\.\d+", t):
            p.style = doc.styles["Heading 3"]
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(11)
                r.font.bold = True
                r.font.color.rgb = NAVY

    log.append(f"Normalized styles: demoted {demoted} non-heading paras, promoted {promoted} real section titles to Heading 2.")

    # -----------------------------------------------------------------
    # 9. Restart page numbering at 1 on Chapter 1: Introduction
    # -----------------------------------------------------------------
    # Find the sectPr immediately preceding "Chapter 1: Introduction" and set start=1 on the Chapter 1 section
    # In Word OOXML, sectPr inside paragraph P ends that section and defines THAT section's properties;
    # so Chapter 1's own section properties live in the FIRST sectPr AFTER "Chapter 1: Introduction" (i.e. after Ch2 end P[394])
    ch1_passed = False
    first_after_ch1_done = False
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t.startswith("Chapter 1: Introduction"):
            ch1_passed = True
        sp = p._element.find(f".//{{{W_NS}}}sectPr")
        if sp is not None:
            pg = sp.find(qn("w:pgNumType"))
            if not ch1_passed:
                # Front matter: keep lowercase roman for Abstract/Acknowledgements/TOC if present, clear weird start=1 on Abstract
                if pg is not None and pg.get(qn("w:start")) == "1":
                    pg.set(qn("w:fmt"), "lowerRoman")
                    pg.set(qn("w:start"), "1")
                    log.append(f"Set front-matter section (ending P[{i}]) to lowerRoman starting at i.")
            elif not first_after_ch1_done:
                # This is the Chapter 1+2 section -> restart decimal numbering at 1!
                if pg is None:
                    pg = OxmlElement("w:pgNumType")
                    sp.append(pg)
                pg.set(qn("w:fmt"), "decimal")
                pg.set(qn("w:start"), "1")
                first_after_ch1_done = True
                log.append(f"Set Chapter 1 section (ending P[{i}]) page numbering to decimal start=1.")
            else:
                # Subsequent chapters: continuous decimal numbering (remove any start override)
                if pg is not None and qn("w:start") in pg.attrib:
                    del pg.attrib[qn("w:start")]

    # -----------------------------------------------------------------
    # 10. Replace stale <w:sdt> TOC with live Word TOC field (+ remove duplicate empty SDT if any)
    # -----------------------------------------------------------------
    body = doc.element.body
    replaced_toc = False
    for el in list(body):
        if el.tag.endswith("}sdt"):
            txt = "".join(el.itertext())
            if "Abstract" in txt and "Chapter 1" in txt:
                add_toc_field_paragraph(
                    body,
                    el,
                    instr='TOC \\o "1-2" \\h \\z \\u',
                    placeholder_text="Updating Table of Contents...",
                )
                body.remove(el)
                replaced_toc = True
                log.append("Replaced stale static <w:sdt> TOC with live Word TOC field (levels 1-2).")
                break

    if not replaced_toc:
        log.append("WARNING: <w:sdt> TOC element not found.")

    # Save polished .docx
    doc.save(DOC_PATH)
    print(f"POLISH SAVED -> {DOC_PATH}")
    for line in log:
        print("  -", line)


if __name__ == "__main__":
    main()
