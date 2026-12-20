import io
import os
import shutil
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

DOC_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
BK_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_PRE_FIX3_20261220.docx"
TMP_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\inline_fix"

WP_NS = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NAVY = RGBColor(0x0F, 0x2B, 0x46)


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    shutil.copy2(DOC_PATH, BK_PATH)
    doc = docx.Document(DOC_PATH)
    log = []

    # ------------------------------------------------------------------
    # 1. Convert ALL floating <wp:anchor> body images (after P[90]) to
    #    clean centered inline images so captions NEVER wrap around sides!
    # ------------------------------------------------------------------
    converted = 0
    for i, p in enumerate(doc.paragraphs):
        if i <= 90:
            continue
        anchors = p._element.findall(f".//{WP_NS}anchor")
        if not anchors:
            continue
        blips = p._element.findall(f".//{A_NS}blip")
        if not blips:
            continue
        rid = blips[0].get(f"{R_NS}embed")
        if not rid or rid not in doc.part.related_parts:
            continue
        blob = doc.part.related_parts[rid].blob
        ext = os.path.splitext(doc.part.related_parts[rid].partname)[1] or ".png"
        exts = p._element.findall(f".//{WP_NS}extent")
        w_in = int(exts[0].get("cx")) / 914400.0 if exts else 4.0
        w_in = max(1.4, min(6.15, w_in))
        fp = os.path.join(TMP_DIR, f"inline_{i}{ext}")
        with open(fp, "wb") as f:
            f.write(blob)

        # Preserve any text that happened to share the paragraph (rare)
        leftover_text = p.text.strip()
        p.clear()
        p.style = doc.styles["Normal"]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.left_indent = Inches(0)
        p.paragraph_format.right_indent = Inches(0)
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(fp, width=Inches(w_in))
        if leftover_text:
            np = OxmlElement("w:p")
            p._p.addnext(np)
            obj = docx.text.paragraph.Paragraph(np, p._parent)
            obj.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = obj.add_run(leftover_text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10)
            r.font.italic = True
        converted += 1
        log.append(f"Converted floating anchor P[{i}] ({w_in:.2f}\" wide) -> centered inline image.")

        # Also center any immediately following Figure/Diagram/Retrieved caption
        for j in range(i + 1, min(i + 4, len(doc.paragraphs))):
            nt = doc.paragraphs[j].text.strip()
            if not nt:
                continue
            if nt.startswith(("Figure ", "Diagram ", "Retrieved from")):
                doc.paragraphs[j].alignment = WD_ALIGN_PARAGRAPH.CENTER
                doc.paragraphs[j].paragraph_format.left_indent = Inches(0)
                doc.paragraphs[j].paragraph_format.right_indent = Inches(0)
                doc.paragraphs[j].paragraph_format.first_line_indent = Inches(0)
                if nt.startswith(("Figure ", "Diagram ")):
                    doc.paragraphs[j].paragraph_format.keep_with_next = True
            else:
                break

    log.append(f"TOTAL floating body images converted: {converted}")

    # ------------------------------------------------------------------
    # 2. Prevent half-split paragraphs across the entire report body
    #    (Abstract onwards: keep_together=True for every paragraph <= 160 words)
    # ------------------------------------------------------------------
    started = False
    kt_count = 0
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t == "Abstract":
            started = True
        if not started or not t:
            continue
        p.paragraph_format.widow_control = True
        wc = len(t.split())
        if 1 <= wc <= 160:
            p.paragraph_format.keep_together = True
            kt_count += 1
        # Always keep Summary / 3.4.1 / 3.4.2 headings glued to their paragraph!
        if t in ("Summary", "5.5 Summary", "Hardware", "Software", "3.4.1 Hardware", "3.4.2 Software") or p.style.name.startswith("Heading"):
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
    log.append(f"Applied keep_together=True to {kt_count} body paragraphs (<=160 words).")

    # ------------------------------------------------------------------
    # 3. Fix Table 3.6.1 narrow-column wrapping via clean merged banner rows
    # ------------------------------------------------------------------
    t361 = None
    for tbl in doc.tables:
        if tbl.rows and "WBS Details" in " ".join(c.text for c in tbl.rows[0].cells):
            t361 = tbl
            break
    if t361 is None:
        raise RuntimeError("Table 3.6.1 not found!")

    def style_merged_row(row, end_col, text, align=WD_ALIGN_PARAGRAPH.LEFT, bold=True, size=8.3, color=NAVY):
        first = row.cells[0]
        target = row.cells[end_col]
        merged = first.merge(target)
        # Keep only one clean paragraph
        p = merged.paragraphs[0]
        for extra_p in list(merged.paragraphs[1:]):
            extra_p._element.getparent().remove(extra_p._element)
        p.clear()
        p.alignment = align
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        # Ensure cantSplit + tight padding
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        tcPr = merged._tc.get_or_add_tcPr()
        for tcMar in tcPr.findall(qn("w:tcMar")):
            for side in tcMar:
                if side.tag in (qn("w:top"), qn("w:bottom")):
                    side.set(qn("w:w"), "38")
                elif side.tag in (qn("w:left"), qn("w:right")):
                    side.set(qn("w:w"), "80")

    category_prefixes = (
        "Project Management",
        "Computing & Testing Devices",
        "Edge Hardware, Enclosure & Tools",
        "Software & Cloud Infrastructure",
        "Training & Field Support",
    )
    merged_rows = 0
    for row in t361.rows[1:]:
        c0 = row.cells[0].text.strip().replace("\n", " ")
        c1 = row.cells[1].text.strip().replace("\n", " ")
        if any(c0.startswith(pref) for pref in category_prefixes):
            style_merged_row(row, 5, c0, align=WD_ALIGN_PARAGRAPH.LEFT, bold=True, size=8.4)
            merged_rows += 1
        elif c0.startswith("Subtotal"):
            style_merged_row(row, 3, "Subtotal (Before Contingency Reserve)", align=WD_ALIGN_PARAGRAPH.LEFT, bold=True, size=8.2)
            merged_rows += 1
        elif c0 == "Total":
            style_merged_row(row, 4, "Total Project Cost Estimate (incl. RM 687.10 Verified Receipts)", align=WD_ALIGN_PARAGRAPH.LEFT, bold=True, size=8.3)
            merged_rows += 1
    log.append(f"Merged {merged_rows} full-width banner/total rows in Table 3.6.1 (zero narrow-column wrapping!).")

    doc.save(DOC_PATH)
    print(f"VISUAL LAYOUT FIXES SAVED -> {DOC_PATH}")
    for line in log:
        print("  -", line)


if __name__ == "__main__":
    main()
