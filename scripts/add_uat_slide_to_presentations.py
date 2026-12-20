import io
import os
import re
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

CHART_SLIDE_PNG = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\uat_role_slide_chart.png"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
TEAL = RGBColor(0x0D, 0x73, 0x77)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
AMBER = RGBColor(0xD9, 0x77, 0x06)
SLATE = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x64, 0x74, 0x8B)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
CARD_BORDER = RGBColor(0xE2, 0xE8, 0xF0)
TEAL_TINT = RGBColor(0xEC, 0xFD, 0xF5)


def move_slide_to_index(prs, old_idx, new_idx):
    sldIdLst = prs.slides._sldIdLst
    el = sldIdLst[old_idx]
    sldIdLst.remove(el)
    sldIdLst.insert(new_idx, el)


def add_rect(slide, l, t, w, h, fill_rgb=CARD_BG, border_rgb=CARD_BORDER, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    if rounded and len(sh.adjustments) > 0:
        sh.adjustments[0] = 0.06
    return sh


def add_text(slide, l, t, w, h, text, font_name="Segoe UI", size=12, bold=False, color=NAVY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def inject_uat_slide(pptx_path, template_slide_idx_0, insert_after_1based):
    # Safety backup
    bk_path = pptx_path.replace(".pptx", "_PRE_UAT_20261220.pptx")
    if not os.path.exists(bk_path):
        shutil.copy2(pptx_path, bk_path)

    prs = Presentation(pptx_path)
    tmpl = prs.slides[template_slide_idx_0]

    # Extract watercolor background & SUC logo image blobs directly from template slide
    bg_blob = tmpl.shapes[0].image.blob
    logo_blob = tmpl.shapes[1].image.blob

    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
    slide = prs.slides.add_slide(blank_layout)

    # 1. Background + SUC logo
    slide.shapes.add_picture(io.BytesIO(bg_blob), Inches(0.0), Inches(0.0), Inches(13.33), Inches(7.50))
    slide.shapes.add_picture(io.BytesIO(logo_blob), Inches(11.38), Inches(0.42), Inches(1.15), Inches(0.41))

    # 2. Kicker, Title, Teal accent bar (exact match to Slide 10)
    add_text(slide, 0.80, 0.48, 9.50, 0.30, "09   USER ACCEPTANCE TESTING   ·   用户验收测试 (N = 10)", font_name="Microsoft YaHei", size=12.0, bold=True, color=TEAL)
    add_text(slide, 0.80, 0.82, 10.30, 0.65, "Real user evaluation across HQ & field", font_name="Segoe UI", size=31.0, bold=True, color=NAVY)
    add_rect(slide, 0.80, 1.56, 0.90, 0.06, fill_rgb=TEAL, border_rgb=None, rounded=False)

    # 3. 2x2 KPI Grid on Left
    kpis = [
        (0.80, 1.94, "3.85 / 5", "Composite Mean (Q1–Q8)", TEAL),
        (3.62, 1.94, "70.0%", "Agree / Strongly Agree", BLUE),
        (0.80, 3.42, "100%", "Q2 Real-Time Monitoring", TEAL),
        (3.62, 3.42, "4.40 / 5", "Q1 UI Clarity (Highest)", AMBER),
    ]
    for x, y, val, lbl, col in kpis:
        add_rect(slide, x, y, 2.62, 1.32, fill_rgb=CARD_BG, border_rgb=CARD_BORDER, border_pt=1.0)
        add_text(slide, x, y + 0.16, 2.62, 0.62, val, size=29.0, bold=True, color=col, align=PP_ALIGN.CENTER)
        add_text(slide, x, y + 0.82, 2.62, 0.32, lbl, size=12.5, bold=False, color=SLATE, align=PP_ALIGN.CENTER)

    # 4. Bottom Highlight Card (Role Breakdown + Real Feedback + Next Action)
    add_rect(slide, 0.80, 4.92, 5.44, 1.88, fill_rgb=TEAL_TINT, border_rgb=RGBColor(0x99, 0xF6, 0xE4), border_pt=1.0)
    add_text(slide, 1.06, 5.06, 4.95, 0.34, "N = 10  (4 HQ Admins · 6 Field Operators)  ·  0 Strongly Disagree", size=11.8, bold=True, color=TEAL)
    add_text(slide, 1.06, 5.46, 4.95, 0.32, "Field Operator: 3.90 / 5   |   HQ Admin: 3.78 / 5", size=12.0, bold=True, color=NAVY)
    add_text(
        slide, 1.06, 5.82, 4.95, 0.86,
        "• Most useful: Overview dashboard & RONDA tasks.\n"
        "• Key finding: Q5 Inventory (3.50; FW 3.17 vs HQ 4.00) is top UX polish priority.\n"
        "• Note: Minor mobile navigation feedback logged for v2.1.",
        size=10.6, bold=False, color=SLATE, valign=MSO_ANCHOR.TOP,
    )

    # 5. Right Framed Chart Card
    add_rect(slide, 6.50, 1.94, 6.11, 4.86, fill_rgb=CARD_BG, border_rgb=CARD_BORDER, border_pt=1.0)
    add_rect(slide, 6.50, 1.94, 6.11, 0.06, fill_rgb=NAVY, border_rgb=None, rounded=False)
    add_text(slide, 6.72, 2.08, 5.65, 0.32, "UAT Mean Scores by Role — HQ Admin vs Field Operator", size=12.0, bold=True, color=NAVY)
    slide.shapes.add_picture(CHART_SLIDE_PNG, Inches(6.62), Inches(2.48), width=Inches(5.86))
    add_text(slide, 6.72, 6.18, 5.65, 0.50, "80 total 5-point Likert ratings collected 20 Dec 2026 via Appendix G survey (SD mean = 0.71).", size=10.0, bold=False, color=MUTED, align=PP_ALIGN.CENTER)

    # 6. Footer evidence & page number (updated below for all slides)
    total_slides = len(prs.slides)
    add_text(slide, 0.80, 7.02, 10.40, 0.25, "Evidence: SmartRiver_UAT_Response_Sheet.xlsx (N = 10, 20 Dec 2026) · Report Table 5.5, Table 5.6 & Figures 5.17–5.18", size=9.0, color=MUTED)
    add_text(slide, 11.50, 7.02, 1.03, 0.25, f"{insert_after_1based + 1} / {total_slides}", size=9.0, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)

    # Move newly added slide right after target slide
    move_slide_to_index(prs, total_slides - 1, insert_after_1based)

    # Refresh 'X / Y' page indicators across the whole deck
    old_total = total_slides - 1
    for si, s in enumerate(prs.slides, start=1):
        for sh in s.shapes:
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if re.fullmatch(rf"\s*\d+\s*/\s*{old_total}\s*", r.text):
                            r.text = f"{si} / {total_slides}"

    # Also handle grouped/single-textbox exact match
    for si, s in enumerate(prs.slides, start=1):
        for sh in s.shapes:
            if sh.has_text_frame and re.fullmatch(rf"\s*\d+\s*/\s*{total_slides}\s*", sh.text.strip()):
                for r in sh.text_frame.paragraphs[0].runs:
                    r.text = f"{si} / {total_slides}"
                    break

    prs.save(pptx_path)
    print(f"UPDATED PPTX ({old_total} -> {total_slides} slides) -> {pptx_path}")


def main():
    inject_uat_slide(
        r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_15Min_Presentation.pptx",
        template_slide_idx_0=9,  # Slide 10
        insert_after_1based=10,
    )
    inject_uat_slide(
        r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_Pitch_Final.pptx",
        template_slide_idx_0=11,  # Slide 12
        insert_after_1based=12,
    )


if __name__ == "__main__":
    main()
