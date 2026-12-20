"""
SmartRiver Command - COMPLETE 19-Slide Minimal & Evidence-Backed FYP Final Presentation Deck
Upgraded with 2026-12-19 Live Field Evidence (Sungai Skudai 4/4 Online Live YOLO11n Dashboard,
New Mobile Gas/Risk Curves, MBJB Landmark, Solar Camera & Real Floating Plastic Debris).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).parent))
from build_clean_pitch_deck import (  # noqa: E402
    AMBER, AMBER_LIGHT, CAP_DIR, DOCX_MEDIA, FONT, FONT_CJK, INK, LINE, MUTED, NAVY, REAL_DIR,
    RED, SKY, SKY_LIGHT, TEAL, TEAL_LIGHT, TEX, TITLE, WHITE,
    backgrounds, bar, box, circle_num, logo, picture_fit, rounded_photo, text,
)

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
SCRATCH = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch")
EV19 = SCRATCH / "ev_20261219"
ML_RUN = Path(r"C:\Users\Hong Yik\.gemini\antigravity\scratch\smartriver-command\ml\runs\smartriver_v2")
USER_CIRCUIT = SCRATCH / "user_circuit_rev5.png"

OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_Pitch_Final.pptx")
OUT_FYP2 = SRC_DIR / "SmartRiver_Command_FYP_Pitch_Final.pptx"
TOTAL = 19
RED_LIGHT = RGBColor(252, 232, 232)


def header(slide, num, en, zh, title):
    logo(slide, 11.38, 0.42, 1.15)
    text(slide, 0.8, 0.48, 9.5, 0.3, f"{num:02d}   {en.upper()}   ·   {zh}", size=12, bold=True, color=TEAL, font=FONT_CJK)
    text(slide, 0.8, 0.82, 10.3, 0.65, title, size=32, bold=True, color=NAVY)
    bar(slide, 0.8, 1.58, 0.9, 0.06, TEAL)


def footer(slide, page, note="SmartRiver Command  ·  Southern University College"):
    text(slide, 0.8, 7.02, 10.4, 0.25, note, size=9, color=MUTED)
    text(slide, 11.5, 7.02, 1.03, 0.25, f"{page} / {TOTAL}", size=9, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)


def chip(slide, x, y, w, h, label, fill, color, size=13):
    sh = box(slide, x, y, w, h, fill=fill, line=None, radius=0.5)
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    return sh


def arrow(slide, x, y, w, h, color):
    sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def crop_phone_mid(src: Path, out_path: Path, y0_frac: float = 0.06, y1_frac: float = 0.72) -> Path:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    crop = im.crop((0, int(h * y0_frac), w, int(h * y1_frac)))
    crop.save(out_path, quality=94)
    return out_path


def build() -> None:
    bg = backgrounds()
    live_dash = EV19 / "live_20261219_dashboard_masked.png"
    live_yolo = EV19 / "live_20261219_yolo_feed.png"
    skudai_plate = EV19 / "site_b_sungai_skudai_20261219_plate.png"

    p_solcam12 = SRC_DIR / "photo_12_2026-12-19_12-36-58.jpg"
    p_mbjb29 = SRC_DIR / "photo_29_2026-12-19_12-36-59.jpg"
    p_mob6 = SRC_DIR / "photo_6_2026-12-19_12-36-58.jpg"
    p_mob7 = SRC_DIR / "photo_7_2026-12-19_12-36-58.jpg"

    mob_live_crop = crop_phone_mid(p_mob7, TEX / "mob7_risk_crop.jpg", 0.14, 0.72)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide(kind="paper"):
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(bg[kind]), 0, 0, prs.slide_width, prs.slide_height)
        return s

    # 1. COVER ------------------------------------------------------------
    s = new_slide("cover")
    logo(s, 0.8, 0.6, 2.9)
    text(s, 0.8, 2.05, 7.0, 0.3, "FINAL YEAR PROJECT  ·  CSIS3003 / CSIS3103", size=12, bold=True, color=TEAL)
    text(s, 0.8, 2.45, 7.2, 2.1, TITLE, size=30, bold=True, color=NAVY, spacing=1.08)
    bar(s, 0.8, 4.62, 0.9, 0.06, RED)
    text(s, 0.8, 4.8, 7.0, 0.4, "SmartRiver Command", size=20, bold=True, color=TEAL)
    text(s, 0.8, 5.56, 7.4, 0.35, "Law Hong Yik (D250180B)   ·   Tan Chun Kiat (D250184B)", size=15.5, bold=True, color=INK)
    text(s, 0.8, 6.00, 7.0, 0.3, "Supervisor:  Ts. So Yong Quay  ·  Southern University College", size=13, color=MUTED)
    hero = rounded_photo(REAL_DIR / "real_04_unit_hero_river.jpg", TEX / "hero.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(hero), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))

    # 2. AGENDA -----------------------------------------------------------
    s = new_slide()
    header(s, 0, "Agenda", "目录", "Presentation roadmap")
    items = [
        ("Introduction & Problem", "背景与问题"),
        ("Objectives & Scope", "目标与范围"),
        ("Technology & Workflow", "技术与流程"),
        ("Circuit & ERD", "电路图与ERD"),
        ("100 m Geofence", "在一百米，误差"),
        ("Results & Field Proof", "达成数据与实地证据"),
        ("Live Demo & Audit", "现场演示与报告"),
        ("Challenges & Solutions", "挑战与解决"),
        ("Future Improvements", "未来改进"),
        ("Conclusion & Q&A", "总结与答辩"),
    ]
    for i, (en, zh) in enumerate(items):
        col, row = divmod(i, 5)
        x, y = 0.8 + col * 6.0, 2.02 + row * 0.94
        text(s, x, y, 0.9, 0.6, f"{i + 1:02d}", size=27, bold=True, color=TEAL)
        text(s, x + 0.98, y + 0.02, 4.7, 0.36, en, size=17.5, bold=True, color=NAVY)
        text(s, x + 0.98, y + 0.40, 4.7, 0.28, zh, size=11.5, color=MUTED, font=FONT_CJK)
    footer(s, 2)

    # 3. INTRODUCTION / BACKGROUND (with 2026-12-19 MBJB Sungai Skudai Proof)
    s = new_slide()
    header(s, 1, "Introduction", "项目背景", "Why rivers need contactless monitoring")
    intro_cards = [
        ("Illegal Dumping Threat", "Toxic waste endangers Johor rivers & nearby communities", "Sungai Kim Kim (2019)", RED, RED_LIGHT),
        ("Shift to Predictive Action", "Move from slow manual sampling to live automated alerts", "24/7 Edge Surveillance", TEAL, TEAL_LIGHT),
        ("Global Sustainability", "Supports UN SDG 6 (Clean Water) & SDG 11 (Safe Cities)", "United Nations (2015)", SKY, SKY_LIGHT),
    ]
    for idx, (t, d, tag, c, cl) in enumerate(intro_cards):
        y = 1.98 + idx * 1.62
        box(s, 0.8, y, 6.75, 1.42)
        bar(s, 0.8, y + 0.18, 0.08, 1.06, c)
        text(s, 1.12, y + 0.18, 4.0, 0.36, t, size=18, bold=True, color=NAVY)
        chip(s, 5.18, y + 0.18, 2.15, 0.34, tag, cl, c, size=10.5)
        text(s, 1.12, y + 0.68, 6.1, 0.52, d, size=13.5, color=MUTED)
    # Right: Riverbank field setup + Sungai Skudai MBJB sign photo
    p_top = rounded_photo(REAL_DIR / "real_01_skudai_deploy.jpg", TEX / "intro_top.png", 4.55, 2.98, 0.05)
    p_bot = rounded_photo(p_mbjb29, TEX / "intro_mbjb.png", 4.55, 1.64, 0.06)
    box(s, 7.90, 1.92, 4.71, 3.14, radius=0.05, line=LINE)
    s.shapes.add_picture(str(p_top), Inches(7.98), Inches(2.00), Inches(4.55), Inches(2.98))
    box(s, 7.90, 5.16, 4.71, 1.78, radius=0.06, line=LINE)
    s.shapes.add_picture(str(p_bot), Inches(7.98), Inches(5.23), Inches(4.55), Inches(1.64))
    footer(s, 3, "Evidence: FYP Report Chapter 1 (Section 1.1 & 1.5) · Sungai Skudai Field Deployment & MBJB Landmark (2026-12-19)")

    # 4. PROBLEM STATEMENT (with Academic Citations) ----------------------
    s = new_slide()
    header(s, 2, "Problem Statement", "解决什么问题", "Three problems we solve")
    probs = [
        ("Slow Response", "Lab BOD5 takes 1–5 days", "Innovation World (2023)", RED, RED_LIGHT),
        ("Sensors Break", "Corrode within hours to days", "Delauney et al. (2010)", AMBER, AMBER_LIGHT),
        ("Fragmented Data", "Isolated air & water dashboards", "Abu Bakar et al. (2021)", SKY, SKY_LIGHT),
    ]
    for i, (t, d, src, c, cl) in enumerate(probs):
        x = 0.8 + i * 3.95
        box(s, x, 2.2, 3.75, 4.25)
        circle_num(s, x + 1.415, 2.6, 0.92, str(i + 1), cl, color=c, size=28)
        text(s, x + 0.2, 3.78, 3.35, 0.48, t, size=23, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        text(s, x + 0.2, 4.38, 3.35, 0.4, d, size=14.5, color=MUTED, align=PP_ALIGN.CENTER)
        chip(s, x + 0.55, 5.25, 2.65, 0.44, f"Source: {src}", cl, c, size=11)
    footer(s, 4, "Evidence: FYP Report Chapter 1 & References (Innovation World 2023 · Delauney et al. 2010 · Abu Bakar et al. 2021)")

    # 5. OBJECTIVES (Upgraded with 2026-12-19 Live Solar + Live YOLO + Live Risk Curve!)
    s = new_slide()
    header(s, 3, "Project Objectives", "3个目标", "Three objectives — built & verified")
    obj_imgs = [
        rounded_photo(p_solcam12, TEX / "obj1_solcam12.png", 3.25, 1.95, 0.05),
        rounded_photo(live_yolo, TEX / "obj2_live_yolo.png", 3.25, 1.95, 0.05),
        rounded_photo(mob_live_crop, TEX / "obj3_live_risk.png", 3.25, 1.95, 0.05),
    ]
    objs = [
        ("Contactless IoT Box", "18V solar + 4G CCTV · zero water contact", TEAL, TEAL_LIGHT, obj_imgs[0], "Sungai Skudai live unit (2026-12-19)"),
        ("AI Vision Model", "Live YOLO11n + CIE-Lab on CCTV", SKY, SKY_LIGHT, obj_imgs[1], "Live orange debris boxes (2026-12-19)"),
        ("One Dashboard", "4/4 live sensors + real-time risk alerts", AMBER, AMBER_LIGHT, obj_imgs[2], "Live mobile Risk % curve (2026-12-19)"),
    ]
    for i, (t, d, c, cl, img_p, cap_txt) in enumerate(objs):
        x = 0.8 + i * 3.95
        box(s, x, 2.02, 3.75, 4.72)
        text(s, x + 0.25, 2.18, 0.9, 0.6, f"0{i + 1}", size=30, bold=True, color=c)
        text(s, x + 1.05, 2.24, 2.5, 0.42, t, size=17.5, bold=True, color=NAVY)
        chip(s, x + 0.25, 2.86, 3.25, 0.40, d, cl, c, size=10.5)
        s.shapes.add_picture(str(img_p), Inches(x + 0.25), Inches(3.45), Inches(3.25), Inches(1.95))
        text(s, x + 0.25, 5.58, 3.25, 0.3, cap_txt, size=10.5, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
        bar(s, x + 1.45, 6.2, 0.85, 0.05, c)
    footer(s, 5, "Evidence: 2026-12-19 Live Sungai Skudai Hardware Photo · Live YOLO11n Camera Feed · Live Mobile Telemetry Curve")

    # 6. PROJECT SCOPE & LIMITATIONS --------------------------------------
    s = new_slide()
    header(s, 4, "Project Scope", "项目范围与局限", "What is covered — and key boundaries")
    box(s, 0.8, 1.98, 5.72, 4.82)
    chip(s, 1.12, 2.24, 1.85, 0.40, "IN SCOPE", TEAL_LIGHT, TEAL, size=12)
    in_scope = [
        ("Target Users", "Environmental officers & field patrol teams"),
        ("Edge Hardware", "Contactless ESP32, MQ-2, dust, DHT11 & 4G CCTV"),
        ("AI Vision", "Surface debris, murky water & intruder proximity"),
        ("Software Platform", "HQ Web Dashboard + Field PWA + 100 m geofence"),
    ]
    for idx, (k, v) in enumerate(in_scope):
        y = 2.90 + idx * 0.94
        circle_num(s, 1.12, y + 0.04, 0.36, "✓", TEAL_LIGHT, color=TEAL, size=13)
        text(s, 1.64, y, 4.6, 0.30, k, size=15.5, bold=True, color=NAVY)
        text(s, 1.64, y + 0.34, 4.6, 0.38, v, size=12, color=MUTED)

    box(s, 6.82, 1.98, 5.72, 4.82)
    chip(s, 7.14, 2.24, 2.15, 0.40, "LIMITATIONS", AMBER_LIGHT, AMBER, size=12)
    limits = [
        ("No Submerged Probes", "Excluded intentionally to avoid acid corrosion"),
        ("Daylight Dependent", "Camera accuracy drops at night without lighting"),
        ("Visible / VOC Only", "Cannot detect colourless, odourless chemicals"),
        ("Internet Required", "Live sync & GPS need stable 4G / Wi-Fi signal"),
    ]
    for idx, (k, v) in enumerate(limits):
        y = 2.90 + idx * 0.94
        circle_num(s, 7.14, y + 0.04, 0.36, "!", AMBER_LIGHT, color=AMBER, size=14)
        text(s, 7.66, y, 4.6, 0.30, k, size=15.5, bold=True, color=NAVY)
        text(s, 7.66, y + 0.34, 4.6, 0.38, v, size=12, color=MUTED)
    footer(s, 6, "Evidence: FYP Report Section 1.4 (Scope) & Section 6.3 (System Limitations)")

    # 7. TECHNOLOGY -------------------------------------------------------
    s = new_slide()
    header(s, 5, "Technology", "用什么来做", "What we built it with")
    cols = [
        ("Hardware", TEAL, TEAL_LIGHT, ["ESP32", "MQ-2 Gas", "Dust Sensor", "DHT11", "4G CCTV", "Solar + Battery"]),
        ("AI", SKY, SKY_LIGHT, ["YOLO11n", "CIE-Lab Colour", "AWS EC2"]),
        ("Software", AMBER, AMBER_LIGHT, ["React PWA", "Supabase", "Leaflet Map", "SHA-256 Log"]),
    ]
    for i, (h, c, cl, rows) in enumerate(cols):
        x = 0.8 + i * 3.95
        box(s, x, 2.12, 3.75, 4.58)
        text(s, x, 2.34, 3.75, 0.5, h, size=22, bold=True, color=c, align=PP_ALIGN.CENTER)
        bar(s, x + 1.5, 2.92, 0.75, 0.05, c)
        for j, r in enumerate(rows):
            chip(s, x + 0.45, 3.20 + j * 0.54, 2.85, 0.42, r, cl, INK, size=13)
    footer(s, 7, "Evidence: SmartRiver GitHub Repo · ESP32S-CP2102 Firmware · Supabase PostgreSQL 17.1")

    # 8. WORKFLOW ---------------------------------------------------------
    s = new_slide()
    header(s, 6, "Workflow", "系统流程", "How the system works")
    lanes = [
        ("DATA FLOW", TEAL, TEAL_LIGHT, [
            ("Sensor Box", "ESP32 + CCTV"),
            ("AI Server", "YOLO11n on AWS"),
            ("Database", "Supabase"),
            ("HQ Dashboard", "Live alerts"),
        ]),
        ("TASK FLOW", AMBER, AMBER_LIGHT, [
            ("Alert", "Auto task"),
            ("Worker", "Gets task"),
            ("Check-in", "Within 100 m"),
            ("Report", "Photo evidence"),
        ]),
    ]
    node_w, gap = 2.45, 0.55
    for li, (lane, c, cl, nodes) in enumerate(lanes):
        y = 2.18 + li * 2.28
        text(s, 0.8, y - 0.36, 4.0, 0.3, lane, size=11, bold=True, color=c)
        for ni, (t, d) in enumerate(nodes):
            x = 0.8 + ni * (node_w + gap)
            box(s, x, y, node_w, 1.54)
            circle_num(s, x + 0.2, y + 0.22, 0.46, str(ni + 1), cl, color=c, size=14)
            text(s, x + 0.2, y + 0.78, node_w - 0.4, 0.38, t, size=17, bold=True, color=NAVY)
            text(s, x + 0.2, y + 1.15, node_w - 0.4, 0.3, d, size=12, color=MUTED)
            if ni < len(nodes) - 1:
                arrow(s, x + node_w + 0.1, y + 0.6, gap - 0.2, 0.34, c)
    text(s, 0.8, 6.32, 11.7, 0.35, "Problem detected  →  auto task created  →  worker fixes within 100 m  →  HQ verifies proof",
         size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    footer(s, 8, "Evidence: Full Loop Tested Live Across AWS EC2 · Supabase · HQ Web · Field Worker PWA")

    # 9. CIRCUIT DIAGRAM (USER'S EXACT REV 5.0 SCHEMATIC) -----------------
    s = new_slide()
    header(s, 7, "Circuit Diagram", "电路图", "Sensor box wiring")
    picture_fit(s, USER_CIRCUIT, 1.2, 1.78, 10.9, 5.05)
    footer(s, 9, "Evidence: SmartRiver NODE-01 Rev 5.0 Clean Production Schematic (ESP32S-CP2102 · No INA219)")

    # 10. ERD -------------------------------------------------------------
    s = new_slide()
    header(s, 7, "ERD", "快速图 ERD", "8 database tables")
    picture_fit(s, DOCX_MEDIA / "image20.png", 0.8, 1.92, 8.6, 4.88)
    groups = [("Sensors", TEAL), ("Tasks", SKY), ("Inventory", AMBER), ("Security", RED)]
    for j, (g, c) in enumerate(groups):
        y = 2.2 + j * 1.1
        bar(s, 9.9, y, 0.08, 0.8, c)
        text(s, 10.15, y + 0.02, 2.4, 0.4, g, size=18, bold=True, color=NAVY)
        text(s, 10.15, y + 0.44, 2.4, 0.3, "2 tables", size=12, color=MUTED)
    footer(s, 10, "Evidence: Supabase PostgreSQL 17.1 Schema · Crow's Foot 1:0..N + SHA-256 audit_ledger")

    # 11. 100 m GEOFENCE & PADLOCK VAULT ----------------------------------
    s = new_slide()
    header(s, 8, "100 m Geofence", "在一百米，误差", "Why 100 m?")
    picture_fit(s, REAL_DIR / "real_15_hq_map.png", 0.8, 1.92, 5.65, 4.88)
    box(s, 6.72, 1.92, 3.25, 1.40, fill=NAVY, line=None)
    text(s, 6.72, 1.92, 3.25, 1.40, "≤ 100 m", size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    reasons = [("GPS error ±5–50 m", AMBER), ("Blocks far check-ins", TEAL), ("PIN shows 60 s only", SKY)]
    for j, (t, c) in enumerate(reasons):
        y = 3.60 + j * 0.88
        circle_num(s, 6.72, y, 0.44, str(j + 1), c, size=13)
        text(s, 7.30, y + 0.04, 2.75, 0.40, t, size=15.5, bold=True, color=NAVY)
    chip(s, 6.72, 6.26, 3.25, 0.46, "Tested: <100 · =100 · >100 m", TEAL_LIGHT, TEAL, size=11)
    picture_fit(s, REAL_DIR / "real_16_worker_vault.png", 10.22, 1.92, 2.32, 4.88)
    footer(s, 11, "Evidence: Leaflet Live Map (21 m At Box vs 16,823 m Off-Site) · Padlock Vault Modal (At Box 33 m) · boxLocation.test.mjs")

    # 12. AI RESULTS + PR CURVE PROOF -------------------------------------
    s = new_slide()
    header(s, 9, "Testing & Results", "达成数据", "AI model performance")
    kpis = [
        ("97.43%", "mAP@50", TEAL),
        ("96.92%", "Recall", SKY),
        ("94.5%", "Precision", NAVY),
        ("28.28 ms", "Per frame", AMBER),
    ]
    for i, (n, l, c) in enumerate(kpis):
        col, row = divmod(i, 2)
        x = 0.8 + col * 2.82
        y = 1.98 + row * 1.68
        box(s, x, y, 2.62, 1.48)
        text(s, x, y + 0.22, 2.62, 0.68, n, size=31, bold=True, color=c, align=PP_ALIGN.CENTER)
        text(s, x, y + 0.96, 2.62, 0.34, l, size=14, color=MUTED, align=PP_ALIGN.CENTER)
    minis = [("0.0%", "False-murky rate"), ("456 / 48", "Train / Val images")]
    for i, (n, l) in enumerate(minis):
        x = 0.8 + i * 2.82
        box(s, x, 5.38, 2.62, 1.40, fill=TEAL_LIGHT, line=None)
        text(s, x, 5.56, 2.62, 0.62, n, size=28, bold=True, color=TEAL, align=PP_ALIGN.CENTER)
        text(s, x, 6.24, 2.62, 0.34, l, size=13, color=INK, align=PP_ALIGN.CENTER)
    picture_fit(s, ML_RUN / "BoxPR_curve.png", 6.58, 1.98, 5.95, 4.80)
    footer(s, 12, "Evidence: SmartRiver-AI v2.0 training_report.json & Ultralytics BoxPR_curve.png (175 Hard Negatives · 173 CIE-Lab Samples)")

    # 13. FIELD EVIDENCE (Sungai Johor + NEW 2026-12-19 Sungai Skudai Plate!)
    s = new_slide()
    header(s, 9, "Field Evidence", "实地测试证据", "Tested at 2 Johor rivers")
    picture_fit(s, DOCX_MEDIA / "image38.png", 0.8, 1.92, 5.72, 3.85)
    picture_fit(s, skudai_plate, 6.82, 1.92, 5.72, 3.85)
    box(s, 0.8, 5.94, 5.72, 0.86)
    text(s, 1.05, 6.04, 5.2, 0.34, "Site A · Sungai Johor (Kota Tinggi)", size=15.5, bold=True, color=NAVY)
    text(s, 1.05, 6.38, 5.2, 0.30, "18V solar · 4/4 sensors · padlock vault verified", size=12, color=MUTED)
    box(s, 6.82, 5.94, 5.72, 0.86)
    text(s, 7.07, 6.04, 5.2, 0.34, "Site B · Sungai Skudai (2026-12-19 Live)", size=15.5, bold=True, color=NAVY)
    text(s, 7.07, 6.38, 5.2, 0.30, "MBJB landmark · floating plastic · live YOLO11n alerts", size=12, color=MUTED)
    footer(s, 13, "Evidence: Sungai Johor (Kota Tinggi Bridge) & 2026-12-19 Sungai Skudai Live Field Capture (1.53429°N, 103.68179°E)")

    # 14. LIVE SYSTEM DEMO (2026-12-19 Live 4/4 HQ + Mobile Gas & Risk Curves!)
    s = new_slide()
    header(s, 10, "Live Demo", "现场实时监控证据", "Live 4/4 telemetry & AI alerts (2026-12-19)")
    chips_demo = [("4/4 Sensors ON", TEAL_LIGHT, TEAL), ("Gas 815 ppm", AMBER_LIGHT, AMBER), ("YOLO11n Live", SKY_LIGHT, SKY), ("Encrypted RTSP", TEAL_LIGHT, NAVY)]
    for j, (lbl, cbg, ccol) in enumerate(chips_demo):
        chip(s, 0.8 + j * 1.88, 1.88, 1.72, 0.42, lbl, cbg, ccol, size=11.5)
    # Left: Huge crisp live 2026-12-19 HQ dashboard with orange YOLO boxes!
    picture_fit(s, live_dash, 0.8, 2.50, 7.35, 4.30)
    # Right: Brand-new 2026-12-19 live mobile Gas (ppm) + Risk (%) history curves
    picture_fit(s, p_mob6, 8.42, 2.02, 1.98, 4.78)
    picture_fit(s, p_mob7, 10.56, 2.02, 1.98, 4.78)
    footer(s, 14, "Evidence: Recording 2026-12-19 080515.mp4 (Live Sungai Skudai 4/4 Online) · Live Mobile Gas (ppm) & Risk (%) Charts")

    # 15. AUDIT TRAIL & PRINTABLE COMPLIANCE REPORT (NEW DEDICATED PROOF SLIDE)
    s = new_slide()
    header(s, 10, "Audit & Compliance", "审计与合规报告", "Tamper-evident log & printable PDF")
    picture_fit(s, CAP_DIR / "05_audit_log.png", 0.8, 1.92, 5.72, 3.88)
    picture_fit(s, CAP_DIR / "08_reports.png", 6.82, 1.92, 5.72, 3.88)
    box(s, 0.8, 5.96, 5.72, 0.82)
    text(s, 1.05, 6.06, 5.2, 0.32, "SHA-256 Hash-Chained Audit Ledger", size=15, bold=True, color=NAVY)
    text(s, 1.05, 6.38, 5.2, 0.28, "Every alert, GPS check-in & stock change tamper-checked", size=11.5, color=MUTED)
    box(s, 6.82, 5.96, 5.72, 0.82)
    text(s, 7.07, 6.06, 5.2, 0.32, "1-Click Printable Evidence Report", size=15, bold=True, color=NAVY)
    text(s, 7.07, 6.38, 5.2, 0.28, "Telemetry snapshot + verified CCTV & field proof photos", size=11.5, color=MUTED)
    footer(s, 15, "Evidence: Live HQ Tracking & Audit View (PBKDF2 + SHA-256) · Printable Evidence & Compliance PDF View")

    # 16. CHALLENGES & SOLUTIONS ------------------------------------------
    s = new_slide()
    header(s, 11, "Challenges & Solutions", "挑战与解决", "Real problems solved in the field")
    text(s, 0.8, 1.84, 5.2, 0.28, "CHALLENGE ENCOUNTERED", size=11, bold=True, color=RED)
    text(s, 6.95, 1.84, 5.5, 0.28, "IMPLEMENTED SOLUTION & PROOF", size=11, bold=True, color=TEAL)
    pairs = [
        ("River reflections caused false murky alerts", "CIE-Lab baseline + 175 hard negatives (0.0% error)"),
        ("Bridge & tree GPS drift (±5–50 m)", "100 m Haversine geofence + off-site reason log"),
        ("Outdoor 9V CCTV power & low frame rate", "18V solar + 12V→9V LM2596 buck + 4G RTSP cam"),
        ("Static padlock PIN exposure on riverbank", "Geofenced vault reveal with 60 s auto-mask"),
    ]
    for idx, (ch, sol) in enumerate(pairs):
        y = 2.22 + idx * 1.15
        box(s, 0.8, y, 5.35, 0.96, fill=WHITE, line=LINE)
        bar(s, 0.8, y + 0.14, 0.08, 0.68, RED)
        text(s, 1.08, y, 4.92, 0.96, ch, size=14, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        arrow(s, 6.32, y + 0.30, 0.45, 0.34, TEAL)
        box(s, 6.95, y, 5.58, 0.96, fill=TEAL_LIGHT, line=None)
        text(s, 7.22, y, 5.10, 0.96, sol, size=14, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    footer(s, 16, "Evidence: training_report.json · boxLocation.test.mjs · Rev 5.0 Hardware & Padlock Vault Audit")

    # 17. FUTURE IMPROVEMENTS ---------------------------------------------
    s = new_slide()
    header(s, 12, "Future Improvements", "未来改进", "Next-generation roadmap")
    futures = [
        ("Night Vision AI", "IR night-vision camera, motion floodlights & larger dataset", "24/7 visibility", TEAL, TEAL_LIGHT),
        ("Offline Resilience", "LoRaWAN + 4G LTE failover with local edge caching", "Zero dropped alerts", SKY, SKY_LIGHT),
        ("Industrial Enclosure", "ESP32 deep-sleep + IP67 heat-dissipating tamper casing", "Monsoon-ready", AMBER, AMBER_LIGHT),
    ]
    for i, (t, d, tag, c, cl) in enumerate(futures):
        x = 0.8 + i * 3.95
        box(s, x, 2.15, 3.75, 4.35)
        text(s, x, 2.45, 3.75, 0.95, f"0{i + 1}", size=48, bold=True, color=c, align=PP_ALIGN.CENTER)
        text(s, x + 0.25, 3.55, 3.25, 0.50, t, size=21, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        text(s, x + 0.28, 4.18, 3.19, 1.05, d, size=13.5, color=MUTED, align=PP_ALIGN.CENTER, spacing=1.22)
        chip(s, x + 0.72, 5.58, 2.30, 0.44, tag, cl, c, size=12)
    footer(s, 17, "Evidence: FYP Report Chapter 6 — Section 6.4 (Future Work & Recommendations)")

    # 18. CONCLUSION ------------------------------------------------------
    s = new_slide()
    header(s, 13, "Conclusion", "总结", "All three objectives achieved")
    ach = [
        ("Contactless IoT Box", "Solar ESP32 + 4/4 live sensors, zero water contact", TEAL, TEAL_LIGHT),
        ("97.43% AI Vision", "Debris & murky detection · 0.0% false-murky error", SKY, SKY_LIGHT),
        ("Unified Action Loop", "100 m geofence, vault PIN & SHA-256 PDF proof", AMBER, AMBER_LIGHT),
    ]
    for i, (t, d, c, cl) in enumerate(ach):
        x = 0.8 + i * 3.95
        box(s, x, 2.02, 3.75, 2.35)
        circle_num(s, x + 0.28, 2.30, 0.50, "✓", cl, color=c, size=18)
        text(s, x + 0.92, 2.34, 2.65, 0.42, t, size=17.5, bold=True, color=NAVY)
        text(s, x + 0.28, 3.05, 3.20, 1.05, d, size=13.5, color=MUTED, spacing=1.25)

    box(s, 0.8, 4.68, 11.73, 2.02, fill=NAVY, line=None)
    text(s, 1.2, 4.96, 10.9, 0.65, "From passive sampling to real-time predictive river protection",
         size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    badges = ["UN SDG 6 · Clean Water", "UN SDG 11 · Sustainable Cities", "Verified at Sungai Johor & Skudai"]
    for bi, btxt in enumerate(badges):
        chip(s, 1.55 + bi * 3.45, 5.84, 3.15, 0.48, btxt, RGBColor(38, 72, 138), WHITE, size=12)
    footer(s, 18, "Evidence: FYP Report Chapter 6 (Achievements & Summary) · UN SDG 6 & SDG 11")

    # 19. THANK YOU, CONTRIBUTIONS & Q&A ----------------------------------
    s = new_slide("cover")
    logo(s, 0.8, 0.48, 2.05)
    text(s, 0.8, 1.38, 7.2, 0.85, "Thank You", size=50, bold=True, color=NAVY)
    text(s, 0.8, 2.22, 7.2, 0.42, "Q & A  ·  Southern University College", size=19, color=TEAL, bold=True)
    bar(s, 0.8, 2.74, 0.85, 0.055, RED)
    text(s, 0.8, 2.94, 7.2, 0.25, "SPECIAL THANKS & CONTRIBUTIONS", size=10, bold=True, color=MUTED)

    contribs = [
        ("Ts. So Yong Quay", "Project Supervisor", "Academic guidance, architecture & hardware review", TEAL, TEAL_LIGHT),
        ("My Mother", "Project Advisor", "Personal guidance & field deployment support", SKY, SKY_LIGHT),
        ("My Father", "Financial Sponsor", "Funded sensors, solar kit, 4G CCTV & field trips", AMBER, AMBER_LIGHT),
        ("My Cousin", "Electrical Advisor", "Solar wiring, LM2596 buck & ADC circuit guidance", RED, RED_LIGHT),
    ]
    for ci, (cname, crole, cdesc, ccol, cbg) in enumerate(contribs):
        row, col = divmod(ci, 2)
        cx = 0.8 + col * 3.72
        cy = 3.30 + row * 1.54
        box(s, cx, cy, 3.54, 1.36)
        bar(s, cx, cy + 0.16, 0.07, 1.04, ccol)
        text(s, cx + 0.22, cy + 0.16, 3.16, 0.30, cname, size=14.5, bold=True, color=NAVY)
        chip(s, cx + 0.22, cy + 0.48, 1.72, 0.27, crole, cbg, ccol, size=9.5)
        text(s, cx + 0.22, cy + 0.82, 3.16, 0.44, cdesc, size=10.5, color=MUTED, spacing=1.14)

    text(s, 0.8, 6.42, 7.3, 0.28, "Presenters: Law Hong Yik (D250180B)  ·  Tan Chun Kiat (D250184B)", size=11.5, bold=True, color=INK)
    end = rounded_photo(REAL_DIR / "real_10_bridge_landscape_hero.jpg", TEX / "end.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(end), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))
    footer(s, 19, "SmartRiver Command  ·  Final Year Project Defense")

    prs.save(str(OUT_DESKTOP))
    shutil.copy2(OUT_DESKTOP, OUT_FYP2)
    print("Saved 19-slide 2026-12-19 evidence-upgraded FYP deck:", OUT_DESKTOP)


if __name__ == "__main__":
    build()
