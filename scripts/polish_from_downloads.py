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

SRC_DOCX = r"C:\Users\Hong Yik\Downloads\FYP_Report_CSIS3003_2026B_PRE_POLISH_20261220.docx"
OUT_DOCX = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
AUDIT_IMG = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\assets\captures\05_audit_log.png"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY_DARK = RGBColor(0x1E, 0x29, 0x3B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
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
    changed = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            changed = True
    if not changed and old in p.text:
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


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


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


def add_styled_table_after(paragraph, headers, rows, widths_in):
    tbl = paragraph._parent.add_table(rows=1 + len(rows), cols=len(headers), width=Inches(sum(widths_in)))
    paragraph._p.addnext(tbl._tbl)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    set_table_col_widths(tbl, widths_in)

    hdr_row = tbl.rows[0]
    hdr_row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for ci, h_text in enumerate(headers):
        cell = hdr_row.cells[ci]
        set_cell_shading(cell, "0F2B46")
        set_cell_margins(cell, top=65, bottom=65, left=75, right=75)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 2, 3, 4, 5) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.font.name = "Calibri"
        r.font.size = Pt(8.8)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for ri, row_data in enumerate(rows):
        row = tbl.rows[ri + 1]
        is_overall = ri == len(rows) - 1
        bg = "E2E8F0" if is_overall else ("F8FAFC" if ri % 2 == 1 else "FFFFFF")
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 2, 3, 4, 5) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.06
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(8.8)
            if ci == 0 or is_overall:
                r.font.bold = True
                r.font.color.rgb = NAVY
            else:
                r.font.color.rgb = BODY_DARK
    return tbl


def add_toc_field_paragraph(insert_before_el, instr='TOC \\o "1-2" \\h \\z \\u', placeholder_text="Updating Table of Contents..."):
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
    doc = docx.Document(SRC_DOCX)
    log = []

    # 1. Declaration of Responsible AI: untick Level 0 (NO AI Use)
    t2 = doc.tables[2]
    lvl0_cell = t2.rows[1].cells[0]
    for p in lvl0_cell.paragraphs:
        for r in p.runs:
            r.text = ""
        p.text = ""
    log.append("Unticked Level 0 (NO AI Use) in Declaration of Responsible AI (T[2]).")

    # 2. Front-matter & body typos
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
            log.append("Fixed Ch 1.1 wording.")
        if "either a dedicated microcontroller camera module or each smartphone" in p.text:
            replace_in_paragraph_keep_format(
                p,
                "either a dedicated microcontroller camera module or each smartphone",
                "a dedicated 4G RTSP dome camera module or field smartphone",
            )
            log.append("Fixed Ch 1.4 camera wording.")
        if "this prototype having the physical limitation is being heavily base on camera" in p.text:
            replace_in_paragraph_keep_format(
                p,
                "this prototype having the physical limitation is being heavily base on camera, the AI accuracy also base on the light conditions",
                "Because this prototype relies heavily on optical camera input, AI accuracy depends on ambient lighting conditions",
            )
            log.append("Fixed Ch 1.4 grammar & capitalization.")
        if "Settins (" in p.text or "administator" in p.text:
            replace_in_paragraph_keep_format(p, "Settins (", "Settings (")
            replace_in_paragraph_keep_format(p, "administator", "administrator")
            log.append("Fixed Ch 5.2.4 item 7 typos.")

    # 3. Update outdated Section 2.4.3 TensorFlow -> Ultralytics YOLO11n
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
            log.append("Updated Section 2.4.3 body text.")

    # 4. Fix Figure 3.0 SDLC floating anchor wrap -> clean inline centered
    for i, p in enumerate(doc.paragraphs):
        if "wp:anchor" in p._element.xml and 395 <= i <= 410:
            blips = p._element.findall(f".//{{{A_NS}}}blip")
            if blips:
                rid = blips[0].get(f"{{{R_NS}}}embed")
                img_blob = doc.part.related_parts[rid].blob
                tmp_sdlc = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\sdlc_inline_dl.png"
                with open(tmp_sdlc, "wb") as f:
                    f.write(img_blob)
                p.clear()
                p.style = doc.styles["Normal"]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                p.add_run().add_picture(tmp_sdlc, width=Inches(3.2))
                log.append(f"Converted SDLC Figure 3.0 anchor at P[{i}] to centered inline.")
                break

    # 5. Locate caption & screenshot anchors
    p_sys_arch = p_seq_diag = p_ronda_img = p_audit_img = p_settings_img = None
    p_fig56_cap = p_fig57_cap = p_fig58_cap = p_fig511_cap = None
    p_fig511b_cap = p_fig511c_cap = p_fig512_cap = p_fig513_cap = p_fig513b_cap = None
    p_sec535_intro = p_tbl53_ai = p_tbl53b_cap = p_figF1_cap = p_uat_results_para = None

    all_p = doc.paragraphs
    for i, p in enumerate(all_p):
        t = p.text.strip()
        if t.startswith("Architecture of SmartRiver is depicted in Figure 4.4"):
            p_sys_arch = p
        elif t == "Sequence Diagram" and 580 < i < 605:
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
        elif t.startswith("User Acceptance Testing (UAT) was structured around the 10 Southern"):
            p_uat_results_para = p

        if 655 <= i <= 676 and len(p._element.findall(f".//{{{A_NS}}}blip")) == 1:
            prev_txt = " ".join(all_p[j].text.strip() for j in range(max(0, i - 3), i))
            if "Rondas Routine" in prev_txt and p_ronda_img is None:
                p_ronda_img = p
            elif "Tracking & Audit" in prev_txt and p_audit_img is None:
                p_audit_img = p
            elif ("Settins" in prev_txt or "Settings" in prev_txt or "Add Operator" in prev_txt) and p_settings_img is None:
                p_settings_img = p

    if p_sys_arch is not None:
        drawings = p_sys_arch._element.findall(f".//{{{W_NS}}}drawing")
        if drawings and p_sys_arch.text.strip():
            d_el = copy.deepcopy(drawings[0])
            for old_d in drawings:
                pr = old_d.getparent()
                if pr is not None:
                    pr.remove(old_d)
            p_img = insert_paragraph_before(p_sys_arch, style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2)
            p_img.add_run()._r.append(d_el)
            p_img.paragraph_format.keep_with_next = True
            insert_paragraph_after(p_img, "Figure 4.4: Four-Layer System Architecture of SmartRiver Command.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
            log.append("Separated System Architecture image & added Figure 4.4 caption.")

    if p_seq_diag is not None:
        drawings = p_seq_diag._element.findall(f".//{{{W_NS}}}drawing")
        if drawings:
            d_el = copy.deepcopy(drawings[0])
            for old_d in drawings:
                pr = old_d.getparent()
                if pr is not None:
                    pr.remove(old_d)
            p_img = insert_paragraph_after(p_seq_diag, style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2)
            p_img.add_run()._r.append(d_el)
            p_img.paragraph_format.keep_with_next = True
            insert_paragraph_after(p_img, "Figure 4.5: End-to-End Sequence Diagram for Contactless Sensing, 100 m GPS Geofencing, and SHA-256 Audit Verification.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
            log.append("Separated Sequence Diagram image & added Figure 4.5 caption.")

    if p_fig56_cap is not None:
        replace_in_paragraph_keep_format(p_fig56_cap, "MSN-11563", "MSN-36376")
    if p_ronda_img is not None:
        p_ronda_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_ronda_img.paragraph_format.keep_with_next = True
        insert_paragraph_after(p_ronda_img, "Figure 5.7: HQ-Admin Daily RONDA Schedule & Missed Patrol Escalation Panel.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
    if p_fig57_cap is not None:
        replace_in_paragraph_keep_format(p_fig57_cap, "Figure 5.7:", "Figure 5.8:")
    if p_audit_img is not None and os.path.exists(AUDIT_IMG):
        p_audit_img.clear()
        p_audit_img.style = doc.styles["Normal"]
        p_audit_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_audit_img.paragraph_format.space_before = Pt(4)
        p_audit_img.paragraph_format.space_after = Pt(2)
        p_audit_img.paragraph_format.keep_with_next = True
        p_audit_img.add_run().add_picture(AUDIT_IMG, width=Inches(6.0))
        insert_paragraph_after(p_audit_img, "Figure 5.9: HQ-Admin Tracking & Immutable SHA-256 Audit Verification Console.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
        log.append("Replaced legacy PART-MQ135 audit image with clean 05_audit_log.png.")
    if p_fig58_cap is not None:
        replace_in_paragraph_keep_format(p_fig58_cap, "Figure 5.8:", "Figure 5.10:")
    if p_settings_img is not None:
        p_settings_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_settings_img.paragraph_format.keep_with_next = True
        insert_paragraph_after(p_settings_img, "Figure 5.11: HQ-Admin Security Policy, River Sensor Stations, and Operator Management Console.", style="Normal", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6, italic=True, font_size=9.5, color=SLATE)
    if p_fig511_cap is not None:
        replace_in_paragraph_keep_format(p_fig511_cap, "Figure 5.11:", "Figure 5.12:")
    if p_fig511b_cap is not None:
        replace_in_paragraph_keep_format(p_fig511b_cap, "Figure 5.11b:", "Figure 5.13a:")
    if p_fig511c_cap is not None:
        replace_in_paragraph_keep_format(p_fig511c_cap, "Figure 5.11c:", "Figure 5.13b:")
    if p_fig512_cap is not None:
        replace_in_paragraph_keep_format(p_fig512_cap, "Figure 5.12:", "Figure 5.14:")
    if p_fig513_cap is not None:
        replace_in_paragraph_keep_format(p_fig513_cap, "Figure 5.13:", "Figure 5.15:")
    if p_fig513b_cap is not None:
        replace_in_paragraph_keep_format(p_fig513b_cap, "Figure 5.13b:", "Figure 5.16:")
    if p_sec535_intro is not None:
        replace_in_paragraph_keep_format(p_sec535_intro, "Figures 5.12 and 5.13", "Figures 5.14, 5.15, and 5.16")
        replace_in_paragraph_keep_format(p_sec535_intro, "Table 5.3b", "Table 5.3c")
    if p_tbl53_ai is not None:
        replace_in_paragraph_keep_format(p_tbl53_ai, "Table 5.3 summarizes", "Table 5.3b summarizes")
    if p_tbl53b_cap is not None:
        replace_in_paragraph_keep_format(p_tbl53b_cap, "Table 5.3b:", "Table 5.3c:")
    log.append("Renumbered Figures 5.6–5.16 and Tables 5.3/5.3a/5.3b/5.3c cleanly.")

    # Insert clean, ready-to-fill Table 5.5 UAT Summary Structure (NO FABRICATED DATA!)
    if p_uat_results_para is not None:
        p_cap = insert_paragraph_after(
            p_uat_results_para,
            "Table 5.5: User Acceptance Testing (UAT) Summary Matrix (N = 10; 5-Point Likert Scale — Pending Verified Responses)",
            style="Normal",
            align=WD_ALIGN_PARAGRAPH.LEFT,
            space_before=6,
            space_after=4,
            bold=True,
            font_size=9.5,
            color=NAVY,
        )
        p_cap.paragraph_format.keep_with_next = True
        uat_rows = [
            ["Q1", "UI Clarity & Navigation", "10", "—", "—", "—"],
            ["Q2", "Real-Time Monitoring Clarity", "10", "—", "—", "—"],
            ["Q3", "Alert & Evidence Effectiveness", "10", "—", "—", "—"],
            ["Q4", "Task & Multi-Photo Workflow", "10", "—", "—", "—"],
            ["Q5", "Inventory & Toolbox Utility", "10", "—", "—", "—"],
            ["Q6", "GPS Geofence & Accountability", "10", "—", "—", "—"],
            ["Q7", "System Responsiveness", "10", "—", "—", "—"],
            ["Q8", "Overall Satisfaction", "10", "—", "—", "—"],
            ["Overall", "Composite Mean (Q1–Q8)", "10", "—", "—", "—"],
        ]
        add_styled_table_after(
            p_cap,
            ["Code", "Evaluation Dimension", "n", "Mean (1–5)", "Std Dev (SD)", "% Agree (4–5)"],
            uat_rows,
            [0.65, 2.35, 0.45, 0.95, 1.00, 1.10],
        )
        # Note right after table
        note_target = p_cap
        # Walk past the newly added table element
        tbl_el = p_cap._p.getnext()
        note_p = OxmlElement("w:p")
        tbl_el.addnext(note_p)
        np_obj = docx.text.paragraph.Paragraph(note_p, p_cap._parent)
        np_obj.paragraph_format.space_before = Pt(3)
        np_obj.paragraph_format.space_after = Pt(6)
        nr = np_obj.add_run(
            "Note: Quantitative mean, standard deviation, and agreement percentages are intentionally left blank until "
            "verified raw responses from the 10 participants are entered via the accompanying workbook "
            "(SmartRiver_UAT_Response_Sheet.xlsx) using the Appendix G questionnaire, then auto-populated with fill_uat_into_report.py."
        )
        nr.font.name = "Calibri"
        nr.font.size = Pt(8.8)
        nr.font.italic = True
        nr.font.color.rgb = SLATE
        log.append("Added structured Table 5.5 UAT template in Section 5.4.2 (zero fabricated scores).")

    # Fix Black Box Testing Table 5.3 widths & margins
    for tbl in doc.tables:
        if len(tbl.rows) == 15 and len(tbl.columns) == 6:
            set_table_col_widths(tbl, [0.62, 1.08, 1.38, 1.44, 1.40, 0.58])
            hdr_trPr = tbl.rows[0]._tr.get_or_add_trPr()
            if hdr_trPr.find(qn("w:tblHeader")) is None:
                hdr_trPr.append(OxmlElement("w:tblHeader"))
            for ri, row in enumerate(tbl.rows):
                for cell in row.cells:
                    set_cell_margins(cell, top=60, bottom=60, left=65, right=65)
                    for p in cell.paragraphs:
                        p.paragraph_format.space_before = Pt(0)
                        p.paragraph_format.space_after = Pt(0)
                        p.paragraph_format.line_spacing = 1.08
                        for r in p.runs:
                            r.font.size = Pt(8.5 if ri > 0 else 8.8)
            log.append("Fixed Black Box Table 5.3 column widths & margins.")
            break

    # Fix Appendix A compact styling so it fits cleanly on one page
    for tbl in doc.tables:
        if len(tbl.rows) == 8 and len(tbl.columns) == 3 and "Component / Deliverable" in tbl.rows[0].cells[0].text:
            for row in tbl.rows:
                for cell in row.cells:
                    set_cell_margins(cell, top=42, bottom=42, left=80, right=80)
                    for p in cell.paragraphs:
                        p.paragraph_format.line_spacing = 1.04
                        for r in p.runs:
                            r.font.size = Pt(8.5)
        if len(tbl.rows) == 2 and len(tbl.columns) == 1 and "Verified Project Source Directory Tree" in tbl.rows[0].cells[0].text:
            c1 = tbl.rows[1].cells[0]
            set_cell_margins(c1, top=55, bottom=55, left=90, right=90)
            for p in c1.paragraphs:
                p.paragraph_format.line_spacing = 0.98
                for r in p.runs:
                    r.font.size = Pt(6.8)
        if len(tbl.rows) == 5 and len(tbl.columns) == 4 and "AI Tool / Framework" in tbl.rows[0].cells[0].text:
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if "`" in p.text:
                            replace_in_paragraph_keep_format(p, "`", "")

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

    # Shorten Appendix G blank response lines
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

    # 6. Remove duplicate empty break before References
    all_p = list(doc.paragraphs)
    for i, p in enumerate(all_p):
        if p.text.strip() == "References":
            j = i - 1
            seen_sect = False
            while j >= 0 and all_p[j].text.strip() == "":
                has_sect = all_p[j]._element.find(f".//{{{W_NS}}}sectPr") is not None
                if has_sect:
                    if not seen_sect:
                        seen_sect = True
                        all_p[j].paragraph_format.space_before = Pt(0)
                        all_p[j].paragraph_format.space_after = Pt(0)
                        all_p[j].paragraph_format.line_spacing = Pt(1)
                        rr = all_p[j].add_run("")
                        rr.font.size = Pt(1)
                    else:
                        all_p[j]._element.getparent().remove(all_p[j]._element)
                else:
                    all_p[j]._element.getparent().remove(all_p[j]._element)
                j -= 1
            p.paragraph_format.page_break_before = False
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            break

    # 7. Sort & complete 15 APA 7th References (Body style, 0.5" hanging indent)
    ref_heading = ref_idx = appA_idx = None
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t == "References" and ref_heading is None:
            ref_heading = p
            ref_idx = i
        elif t.startswith("Appendix A:") and appA_idx is None:
            appA_idx = i

    if ref_idx is not None and appA_idx is not None:
        for rp in list(doc.paragraphs[ref_idx + 1 : appA_idx]):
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
        log.append("Replaced References with 15 sorted APA 7th entries.")

    # 8. Normalize ALL heading styles (incl. table cells & empty headings!)
    valid_h1_prefixes = (
        "Abstract", "Acknowledgements",
        "Chapter 1:", "Chapter 2:", "Chapter 3:", "Chapter 4:", "Chapter 5:", "Chapter 6:",
        "References",
        "Appendix A:", "Appendix B:", "Appendix C:", "Appendix D:",
        "Appendix E:", "Appendix F:", "Appendix G:", "Appendix H:",
    )

    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            if p.style.name.startswith("Heading"):
                p.style = doc.styles["Normal"]
            continue
        if p.style.name == "Heading 1" and not any(t.startswith(pr) for pr in valid_h1_prefixes):
            p.style = doc.styles["Normal"]
        if p.style.name == "Heading 2":
            keep_h2 = (
                len(t) <= 60
                and not t.startswith(("Figure ", "Retrieved from", "Note.", "This ", "While ", "In contrast", "TensorFlow", "System on chip", "Leaflet is", "Supabase is", "During initial", "2.4."))
                and t not in ("Descriptive Comparison", "Real time IOT Telemetry and Hardware Automation")
            )
            if not keep_h2:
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
                else:
                    for r in p.runs:
                        r.font.name = "Times New Roman"
                        r.font.size = Pt(11.5)
                        r.font.bold = False
                        r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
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
        if "Literature Review on Technology" in t and "Used" not in t:
            p.style = doc.styles["Heading 2"]
        if p.style.name == "Heading 5" and re.match(r"^5\.\d+\.\d+", t):
            p.style = doc.styles["Heading 3"]
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(11)
                r.font.bold = True
                r.font.color.rgb = NAVY

    # Demote ALL table cells wrongly styled as Heading -> Normal (prevents Table 2.1 leaking into TOC!)
    dem_cells = 0
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if p.style.name.startswith("Heading"):
                        p.style = doc.styles["Normal"]
                        dem_cells += 1
    log.append(f"Normalized headings; demoted {dem_cells} Heading-styled table cells.")

    # Remove stray page-break para & trailing empty paras before Gantt Chart
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() == "Gantt Chart" and p.style.name == "Heading 2":
            j = i - 1
            while j >= 0 and not doc.paragraphs[j].text.strip() and doc.paragraphs[j]._element.find(f".//{{{W_NS}}}sectPr") is None:
                doc.paragraphs[j]._element.getparent().remove(doc.paragraphs[j]._element)
                j -= 1
            p.paragraph_format.page_break_before = False
            log.append("Removed stray empty/page-break paras before Gantt Chart.")
            break

    # Set clean page_break_before=True on Appendix A/B (prevents extra blank page!)
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith(("Appendix A:", "Appendix B:")):
            j = i - 1
            while j >= 0 and not doc.paragraphs[j].text.strip() and doc.paragraphs[j]._element.find(f".//{{{W_NS}}}sectPr") is None:
                doc.paragraphs[j]._element.getparent().remove(doc.paragraphs[j]._element)
                j -= 1
            p.paragraph_format.page_break_before = True

    # 9. Set lowerRoman front matter (i, ii) & restart decimal at 1 on Chapter 1
    ch1_passed = False
    first_after_ch1_done = False
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t.startswith("Chapter 1: Introduction"):
            ch1_passed = True
        sp = p._element.find(f".//{{{W_NS}}}sectPr")
        if sp is not None:
            tp = sp.find(qn("w:type"))
            if tp is not None and tp.get(qn("w:val")) in ("oddPage", "evenPage"):
                tp.set(qn("w:val"), "nextPage")
            pg = sp.find(qn("w:pgNumType"))
            if not ch1_passed:
                if pg is not None and pg.get(qn("w:start")) == "1":
                    pg.set(qn("w:fmt"), "lowerRoman")
                    pg.set(qn("w:start"), "1")
                elif i >= 92:
                    if pg is None:
                        pg = OxmlElement("w:pgNumType")
                        sp.append(pg)
                    pg.set(qn("w:fmt"), "lowerRoman")
                    if qn("w:start") in pg.attrib:
                        del pg.attrib[qn("w:start")]
            elif not first_after_ch1_done:
                if pg is None:
                    pg = OxmlElement("w:pgNumType")
                    sp.append(pg)
                pg.set(qn("w:fmt"), "decimal")
                pg.set(qn("w:start"), "1")
                first_after_ch1_done = True
                log.append(f"Restarted decimal page numbering at 1 for Chapter 1 section (ending P[{i}]).")
            else:
                if pg is not None and qn("w:start") in pg.attrib:
                    del pg.attrib[qn("w:start")]

    # 10. Replace stale static <w:sdt> TOC with live Word TOC field
    body = doc.element.body
    for el in list(body):
        if el.tag.endswith("}sdt"):
            txt = "".join(el.itertext())
            if "Abstract" in txt and "Chapter 1" in txt:
                add_toc_field_paragraph(el, instr='TOC \\o "1-2" \\h \\z \\u')
                body.remove(el)
                log.append("Replaced stale <w:sdt> TOC with live Word TOC field.")
                break

    doc.save(OUT_DOCX)
    print(f"SAVED POLISHED REPORT -> {OUT_DOCX}")
    for line in log:
        print("  -", line)


if __name__ == "__main__":
    main()
