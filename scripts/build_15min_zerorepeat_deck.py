"""
SmartRiver Command — 13-Slide 15-Minute FYP Final Presentation Deck (Zero Repetition with Demo Video)
Matches the 13-slide DCS FYP Final Presentation flow cleanly over soft watercolor paper:
  1. Title Slide (SUC Logo, Full Title, Names + Student IDs, Supervisor)
  2. Introduction / Background
  3. Problem Statement (with Academic Citations)
  4. Project Objectives & Scope / Limitations
  5. System Architecture & Workflow (Tech Stack + 2-Lane Data/Task Flow)
  6. Hardware Circuit Design (User's Exact Rev 5.0 Clean Schematic)
  7. Database Design (8-Table Supabase ERD)
  8. Field Security & 100 m Geofence Logic (Haversine + Padlock Vault + Audit)
  9. System Demonstration Video Cue (Play 65s Pure Live-Demo Video — Zero Slide Repeat!)
 10. Testing & Quantitative Results (AI KPIs + BoxPR_curve.png + 5 Unit Tests + 2 Rivers)
 11. Challenges & Solutions
 12. Future Improvements & Conclusion
 13. Thank You, Contributions & Q&A

Outputs:
  - C:\\Users\\Hong Yik\\Desktop\\SmartRiver_Command_FYP_15Min_Presentation.pptx
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_FYP_15Min_Presentation.pptx
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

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

OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_15Min_Presentation.pptx")
OUT_FYP2 = SRC_DIR / "SmartRiver_Command_FYP_15Min_Presentation.pptx"
TOTAL = 13
RED_LIGHT = RGBColor(252, 232, 232)


def header(slide, num, en, zh, title):
    logo(slide, 11.38, 0.42, 1.15)
    text(slide, 0.8, 0.48, 9.5, 0.3, f"{num:02d}   {en.upper()}   ·   {zh}", size=12, bold=True, color=TEAL, font=FONT_CJK)
    text(slide, 0.8, 0.82, 10.3, 0.65, title, size=31, bold=True, color=NAVY)
    bar(slide, 0.8, 1.56, 0.9, 0.06, TEAL)


def footer(slide, page, note="SmartRiver Command  ·  Southern University College"):
    text(slide, 0.8, 7.02, 10.4, 0.25, note, size=9, color=MUTED)
    text(slide, 11.5, 7.02, 1.03, 0.25, f"{page} / {TOTAL}", size=9, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)


def chip(slide, x, y, w, h, label, fill, color, size=12.5):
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


def build() -> None:
    bg = backgrounds()
    live_dash = EV19 / "live_20261219_dashboard_masked.png"
    p_mbjb29 = SRC_DIR / "photo_29_2026-12-19_12-36-59.jpg"

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide(kind="paper"):
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(bg[kind]), 0, 0, prs.slide_width, prs.slide_height)
        return s

    # 1. TITLE SLIDE (~0:30) ----------------------------------------------
    s = new_slide("cover")
    logo(s, 0.8, 0.56, 2.85)
    text(s, 0.8, 1.98, 7.2, 0.3, "FINAL YEAR PROJECT PRESENTATION  ·  CSIS3003 / CSIS3103", size=11.5, bold=True, color=TEAL)
    text(s, 0.8, 2.38, 7.3, 2.15, TITLE, size=30, bold=True, color=NAVY, spacing=1.08)
    bar(s, 0.8, 4.58, 0.9, 0.06, RED)
    text(s, 0.8, 4.76, 7.0, 0.4, "SmartRiver Command", size=20, bold=True, color=TEAL)
    text(s, 0.8, 5.48, 7.5, 0.35, "Law Hong Yik (D250180B)   ·   Tan Chun Kiat (D250184B)", size=15.5, bold=True, color=INK)
    text(s, 0.8, 5.92, 7.4, 0.3, "Supervisor:  Ts. So Yong Quay  ·  Southern University College", size=13, color=MUTED)
    hero = rounded_photo(REAL_DIR / "real_04_unit_hero_river.jpg", TEX / "hero15.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(hero), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))

    # 2. INTRODUCTION / BACKGROUND (~0:45) --------------------------------
    s = new_slide()
    header(s, 1, "Introduction", "项目背景", "Why Johor rivers need contactless monitoring")
    intro_cards = [
        ("Illegal Dumping Threat", "Toxic waste endangers Johor rivers & nearby residents", "Sungai Kim Kim (2019)", RED, RED_LIGHT),
        ("Shift to Predictive Action", "Replace slow manual sampling with live automated alerts", "24/7 Edge Surveillance", TEAL, TEAL_LIGHT),
        ("UN SDG Alignment", "Supports SDG 6 (Clean Water) & SDG 11 (Safe Cities)", "United Nations (2015)", SKY, SKY_LIGHT),
    ]
    for idx, (t, d, tag, c, cl) in enumerate(intro_cards):
        y = 1.96 + idx * 1.62
        box(s, 0.8, y, 6.75, 1.42)
        bar(s, 0.8, y + 0.18, 0.08, 1.06, c)
        text(s, 1.12, y + 0.18, 3.95, 0.36, t, size=18, bold=True, color=NAVY)
        chip(s, 5.18, y + 0.18, 2.15, 0.34, tag, cl, c, size=10.5)
        text(s, 1.12, y + 0.68, 6.1, 0.52, d, size=13.5, color=MUTED)
    p_top = rounded_photo(REAL_DIR / "real_01_skudai_deploy.jpg", TEX / "intro15_top.png", 4.55, 2.98, 0.05)
    p_bot = rounded_photo(p_mbjb29, TEX / "intro15_mbjb.png", 4.55, 1.64, 0.06)
    box(s, 7.90, 1.92, 4.71, 3.14, radius=0.05, line=LINE)
    s.shapes.add_picture(str(p_top), Inches(7.98), Inches(2.00), Inches(4.55), Inches(2.98))
    box(s, 7.90, 5.16, 4.71, 1.78, radius=0.06, line=LINE)
    s.shapes.add_picture(str(p_bot), Inches(7.98), Inches(5.23), Inches(4.55), Inches(1.64))
    footer(s, 2, "Evidence: FYP Report Chapter 1 (Section 1.1 & 1.5) · Sungai Skudai Field Deployment & MBJB Landmark")

    # 3. PROBLEM STATEMENT (~0:50) ----------------------------------------
    s = new_slide()
    header(s, 2, "Problem Statement", "解决什么问题", "Three problems we solve")
    probs = [
        ("Slow Response", "Lab BOD5 takes 1–5 days", "Innovation World (2023)", RED, RED_LIGHT),
        ("Sensors Break", "Submerged probes corrode fast", "Delauney et al. (2010)", AMBER, AMBER_LIGHT),
        ("Fragmented Data", "Isolated air & water dashboards", "Abu Bakar et al. (2021)", SKY, SKY_LIGHT),
    ]
    for i, (t, d, src, c, cl) in enumerate(probs):
        x = 0.8 + i * 3.95
        box(s, x, 2.2, 3.75, 4.25)
        circle_num(s, x + 1.415, 2.6, 0.92, str(i + 1), cl, color=c, size=28)
        text(s, x + 0.2, 3.78, 3.35, 0.48, t, size=23, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        text(s, x + 0.2, 4.38, 3.35, 0.4, d, size=14.5, color=MUTED, align=PP_ALIGN.CENTER)
        chip(s, x + 0.55, 5.25, 2.65, 0.44, f"Source: {src}", cl, c, size=11)
    footer(s, 3, "Evidence: FYP Report Chapter 1 & References (Innovation World 2023 · Delauney et al. 2010 · Abu Bakar et al. 2021)")

    # 4. PROJECT OBJECTIVES & SCOPE / LIMITATIONS (~1:00) -----------------
    s = new_slide()
    header(s, 3, "Objectives & Scope", "3个目标 · 范围与局限", "What we built — and its boundaries")
    # Left Card: 3 Objectives
    box(s, 0.8, 1.94, 5.72, 4.86)
    chip(s, 1.10, 2.20, 2.35, 0.38, "3 PROJECT OBJECTIVES", TEAL_LIGHT, TEAL, size=11)
    objs = [
        ("01", "Contactless IoT Box", "Solar ESP32 sensing gas, dust & climate — zero water contact", TEAL, TEAL_LIGHT),
        ("02", "Autonomous AI Vision", "YOLO11n + CIE-Lab detecting debris, murky water & people", SKY, SKY_LIGHT),
        ("03", "Unified HQ & Field PWA", "Live alerts, 100 m check-in, vault lock & SHA-256 audit", AMBER, AMBER_LIGHT),
    ]
    for idx, (num, ot, od, oc, ocl) in enumerate(objs):
        y = 2.86 + idx * 1.24
        circle_num(s, 1.10, y + 0.04, 0.46, num, ocl, color=oc, size=13)
        text(s, 1.72, y, 4.5, 0.34, ot, size=16.5, bold=True, color=NAVY)
        text(s, 1.72, y + 0.38, 4.5, 0.62, od, size=12, color=MUTED, spacing=1.18)

    # Right Card: Scope & Key Limitations
    box(s, 6.82, 1.94, 5.72, 4.86)
    chip(s, 7.12, 2.20, 2.55, 0.38, "SCOPE & 4 LIMITATIONS", AMBER_LIGHT, AMBER, size=11)
    bounds = [
        ("Target Users", "Environmental officers & field patrol teams (HQ + Mobile)", TEAL, TEAL_LIGHT, "✓"),
        ("No Submerged Probes", "Excluded intentionally to prevent acid corrosion", AMBER, AMBER_LIGHT, "!"),
        ("Daylight & Visible Only", "Weak at night; cannot spot colourless, odourless chemicals", AMBER, AMBER_LIGHT, "!"),
        ("Internet Dependent", "Live telemetry, AI alerts & GPS need 4G / Wi-Fi coverage", AMBER, AMBER_LIGHT, "!"),
    ]
    for idx, (bt, bd, bc, bcl, sym) in enumerate(bounds):
        y = 2.84 + idx * 0.96
        circle_num(s, 7.12, y + 0.04, 0.38, sym, bcl, color=bc, size=13)
        text(s, 7.66, y, 4.55, 0.30, bt, size=15, bold=True, color=NAVY)
        text(s, 7.66, y + 0.34, 4.55, 0.44, bd, size=11.5, color=MUTED, spacing=1.14)
    footer(s, 4, "Evidence: FYP Report Section 1.3 (Objectives), Section 1.4 (Scope) & Section 6.3 (Limitations)")

    # 5. SYSTEM ARCHITECTURE & WORKFLOW (~1:00) ---------------------------
    s = new_slide()
    header(s, 4, "Architecture & Workflow", "技术栈与系统流程", "Stack and end-to-end automated loop")
    # Top compact 3-column tech strip
    tech_strip = [
        ("EDGE HARDWARE", "ESP32S · MQ-2 · Sharp Dust · DHT11 · 4G CCTV · 18V Solar", TEAL, TEAL_LIGHT),
        ("AI VISION ENGINE", "YOLO11n + CIE-Lab Water Colour ML on AWS EC2", SKY, SKY_LIGHT),
        ("WEB / PWA & CLOUD", "React TS PWA · Supabase PG 17.1 · Leaflet · SHA-256", AMBER, AMBER_LIGHT),
    ]
    for ti, (th, tv, tc, tcl) in enumerate(tech_strip):
        tx = 0.8 + ti * 3.96
        box(s, tx, 1.88, 3.80, 1.18)
        chip(s, tx + 0.18, 2.02, 1.85, 0.30, th, tcl, tc, size=9.5)
        text(s, tx + 0.18, 2.40, 3.44, 0.56, tv, size=11.5, bold=True, color=NAVY, spacing=1.16)

    # Bottom 2-Lane Workflow (Data Flow + Task Flow)
    lanes = [
        ("DATA FLOW", TEAL, TEAL_LIGHT, [
            ("Sensor Box", "ESP32 + 4G CCTV"),
            ("AI Server", "YOLO11n on AWS"),
            ("Database", "Supabase Cloud"),
            ("HQ Dashboard", "Live alerts"),
        ]),
        ("TASK FLOW", AMBER, AMBER_LIGHT, [
            ("Alert", "Auto work order"),
            ("Worker", "Mobile dispatch"),
            ("Check-in", "≤ 100 m vault"),
            ("Report", "PDF photo proof"),
        ]),
    ]
    node_w, gap = 2.45, 0.55
    for li, (lane, c, cl, nodes) in enumerate(lanes):
        y = 3.55 + li * 1.72
        text(s, 0.8, y - 0.30, 3.0, 0.26, lane, size=10.5, bold=True, color=c)
        for ni, (t, d) in enumerate(nodes):
            x = 0.8 + ni * (node_w + gap)
            box(s, x, y, node_w, 1.24)
            circle_num(s, x + 0.18, y + 0.16, 0.38, str(ni + 1), cl, color=c, size=12)
            text(s, x + 0.66, y + 0.18, node_w - 0.80, 0.34, t, size=15.5, bold=True, color=NAVY)
            text(s, x + 0.18, y + 0.68, node_w - 0.36, 0.36, d, size=11.5, color=MUTED)
            if ni < len(nodes) - 1:
                arrow(s, x + node_w + 0.10, y + 0.46, gap - 0.20, 0.30, c)
    footer(s, 5, "Evidence: SmartRiver GitHub Repo (React 18 + TS + Supabase + AWS EC2 Python + ESP32 Firmware)")

    # 6. HARDWARE CIRCUIT DIAGRAM (EXACT USER REV 5.0 SCHEMATIC) (~1:00) --
    s = new_slide()
    header(s, 5, "Hardware Design", "硬件电路图", "Rev 5.0 contactless sensor box wiring")
    picture_fit(s, USER_CIRCUIT, 1.2, 1.76, 10.9, 5.06)
    footer(s, 6, "Evidence: SmartRiver NODE-01 Rev 5.0 Clean Production Schematic (ESP32S-CP2102 · LM2596 12V→9V · 150Ω/220µF RC Filter)")

    # 7. DATABASE DESIGN (ERD — 8 TABLES) (~0:50) -------------------------
    s = new_slide()
    header(s, 6, "Database Design", "数据库 ERD", "8 relational Supabase tables")
    picture_fit(s, DOCX_MEDIA / "image20.png", 0.8, 1.90, 8.6, 4.90)
    groups = [
        ("Sensors", "sensor_nodes · telemetry", TEAL),
        ("Tasks", "work_orders · daily_rondas", SKY),
        ("Inventory", "hq_stock · worker_toolbox", AMBER),
        ("Security", "operators · audit_ledger", RED),
    ]
    for j, (g, sub, c) in enumerate(groups):
        y = 2.18 + j * 1.12
        bar(s, 9.85, y, 0.08, 0.82, c)
        text(s, 10.10, y + 0.02, 2.5, 0.38, g, size=18, bold=True, color=NAVY)
        text(s, 10.10, y + 0.44, 2.5, 0.34, sub, size=11, color=MUTED)
    footer(s, 7, "Evidence: Supabase PostgreSQL 17.1 Schema · Crow's Foot 1:0..N + Row Level Security + SHA-256 Chain")

    # 8. SECURITY & 100 m GEOFENCE LOGIC (~1:00) --------------------------
    s = new_slide()
    header(s, 7, "Security & 100 m Rule", "安全机制 · 一百米误差", "Why 100 m? Geofence, Vault & Audit")
    picture_fit(s, REAL_DIR / "real_15_hq_map.png", 0.8, 1.90, 5.65, 4.90)
    box(s, 6.72, 1.90, 3.25, 1.32, fill=NAVY, line=None)
    text(s, 6.72, 1.90, 3.25, 1.32, "≤ 100 m", size=42, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    reasons = [
        ("GPS drift ±5–50 m", AMBER),
        ("Blocks far check-ins", TEAL),
        ("PIN shows 60 s only", SKY),
        ("SHA-256 tamper log", RED),
    ]
    for j, (t, c) in enumerate(reasons):
        y = 3.44 + j * 0.72
        circle_num(s, 6.72, y, 0.40, str(j + 1), c, size=12)
        text(s, 7.26, y + 0.03, 2.80, 0.36, t, size=14.5, bold=True, color=NAVY)
    chip(s, 6.72, 6.32, 3.25, 0.42, "Unit tested: <100 · =100 · >100 m", TEAL_LIGHT, TEAL, size=10.5)
    picture_fit(s, REAL_DIR / "real_16_worker_vault.png", 10.22, 1.90, 2.32, 4.90)
    footer(s, 8, "Evidence: Leaflet Live Map (21 m vs 16,823 m) · Padlock Vault (At Box 33 m) · boxLocation.test.mjs & gatewaySecurity.test.mjs")

    # 9. SYSTEM DEMONSTRATION VIDEO CUE SLIDE (PLAY 65s PURE DEMO VIDEO!) -
    s = new_slide()
    header(s, 8, "Live System Demo", "系统实时演示视频", "Watch SmartRiver live in the field")
    # Big visual preview frame with clean PLAY indicator
    picture_fit(s, live_dash, 0.8, 1.94, 7.35, 4.78)
    # Right: Clean 4-item Video Guide (what examiners will see — ZERO overlap with slides!)
    box(s, 8.42, 1.94, 4.12, 4.78, fill=NAVY, line=None)
    chip(s, 8.74, 2.26, 2.45, 0.42, "▶  PLAY DEMO VIDEO", TEAL, WHITE, size=12)
    text(s, 8.74, 2.86, 3.50, 0.32, "55-Second Pure Live Action Clip", size=14.5, bold=True, color=RGBColor(153, 246, 228))
    vid_pts = [
        ("01", "Outdoor Solar Box & 12.6V Wiring"),
        ("02", "Live 4/4 Dashboard + YOLO11n Boxes"),
        ("03", "Real River Debris & Mobile Curves"),
        ("04", "Padlock Box, 2 Rivers & PDF Report"),
    ]
    for vi, (vn, vt) in enumerate(vid_pts):
        vy = 3.44 + vi * 0.72
        circle_num(s, 8.74, vy, 0.40, vn, RGBColor(38, 72, 138), color=WHITE, size=11)
        text(s, 9.28, vy + 0.04, 3.05, 0.36, vt, size=13, bold=True, color=WHITE)
    text(s, 8.74, 6.26, 3.55, 0.28, "File: SmartRiver_Command_Pure_Demo_Video_1080p.mp4", size=9.5, color=RGBColor(186, 208, 232))
    footer(s, 9, "Switch to Pure Demo Video (Zero repetition with Slides 1–8 & 10–13) · Captured Live at Sungai Johor & Sungai Skudai")

    # 10. TESTING & QUANTITATIVE RESULTS (~1:10) --------------------------
    s = new_slide()
    header(s, 9, "Testing & Results", "测试与达成数据", "Verified AI accuracy & unit tests")
    kpis = [
        ("97.43%", "mAP@50", TEAL),
        ("96.92%", "Recall", SKY),
        ("94.5%", "Precision", NAVY),
        ("28.28 ms", "Per frame", AMBER),
    ]
    for i, (n, l, c) in enumerate(kpis):
        col, row = divmod(i, 2)
        x = 0.8 + col * 2.82
        y = 1.94 + row * 1.48
        box(s, x, y, 2.62, 1.32)
        text(s, x, y + 0.16, 2.62, 0.62, n, size=30, bold=True, color=c, align=PP_ALIGN.CENTER)
        text(s, x, y + 0.82, 2.62, 0.30, l, size=13.5, color=MUTED, align=PP_ALIGN.CENTER)
    # Bottom Left: False-murky + Automated Tests summary
    box(s, 0.8, 4.92, 5.44, 1.88, fill=TEAL_LIGHT, line=None)
    text(s, 1.08, 5.08, 4.9, 0.34, "0.0% False-Murky Error  ·  456 Train / 48 Val / 175 Hard Neg", size=12.5, bold=True, color=NAVY)
    text(s, 1.08, 5.52, 4.9, 0.32, "5 Automated Unit Test Suites Verified:", size=12, bold=True, color=TEAL)
    text(s, 1.08, 5.84, 4.9, 0.78, "boxLocation · boxLock · dailyReport · gatewaySecurity · navigationLayout\nField-tested across Sungai Johor (Kota Tinggi) & Sungai Skudai (JB)", size=11, color=INK, spacing=1.22)
    picture_fit(s, ML_RUN / "BoxPR_curve.png", 6.58, 1.94, 5.95, 4.86)
    footer(s, 10, "Evidence: SmartRiver-AI v2.0 training_report.json · Ultralytics BoxPR_curve.png · tests/*.test.mjs")

    # 11. CHALLENGES & SOLUTIONS (~0:55) ----------------------------------
    s = new_slide()
    header(s, 10, "Challenges & Solutions", "挑战与解决", "Real problems solved in the field")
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
    footer(s, 11, "Evidence: training_report.json · boxLocation.test.mjs · Rev 5.0 Hardware & Padlock Vault Audit")

    # 12. FUTURE IMPROVEMENTS & CONCLUSION (~0:55) ------------------------
    s = new_slide()
    header(s, 11, "Future Work & Conclusion", "未来改进与总结", "Roadmap & final achievements")
    futures = [
        ("01  Night Vision AI", "IR camera + motion floodlights & rain dataset", "24/7 visibility", TEAL, TEAL_LIGHT),
        ("02  Offline Resilience", "LoRaWAN + 4G LTE failover with edge caching", "Zero lost alerts", SKY, SKY_LIGHT),
        ("03  Industrial Casing", "ESP32 deep-sleep + IP67 heat-dissipating box", "Monsoon-ready", AMBER, AMBER_LIGHT),
    ]
    for i, (t, d, tag, c, cl) in enumerate(futures):
        x = 0.8 + i * 3.95
        box(s, x, 1.94, 3.75, 2.38)
        text(s, x + 0.24, 2.18, 3.28, 0.40, t, size=17.5, bold=True, color=c)
        text(s, x + 0.24, 2.66, 3.28, 0.82, d, size=12.5, color=MUTED, spacing=1.2)
        chip(s, x + 0.24, 3.66, 1.85, 0.38, tag, cl, c, size=11)

    # Bottom Conclusion Impact Banner
    box(s, 0.8, 4.62, 11.73, 2.15, fill=NAVY, line=None)
    text(s, 1.2, 4.86, 10.9, 0.42, "CONCLUSION  ·  ALL 3 OBJECTIVES ACHIEVED", size=12, bold=True, color=RGBColor(94, 234, 212), align=PP_ALIGN.CENTER)
    text(s, 1.2, 5.28, 10.9, 0.56, "From passive sampling to real-time predictive river protection",
         size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    badges = ["✓ Contactless 4/4 IoT Box", "✓ 97.43% AI Vision", "✓ UN SDG 6 & SDG 11"]
    for bi, btxt in enumerate(badges):
        chip(s, 1.55 + bi * 3.45, 6.02, 3.15, 0.44, btxt, RGBColor(38, 72, 138), WHITE, size=12)
    footer(s, 12, "Evidence: FYP Report Chapter 6 (Section 6.2 Achievements & Section 6.4 Future Work)")

    # 13. THANK YOU, CONTRIBUTIONS & Q&A ----------------------------------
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
    end = rounded_photo(REAL_DIR / "real_10_bridge_landscape_hero.jpg", TEX / "end15.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(end), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))
    footer(s, 13, "SmartRiver Command  ·  15-Minute Final Year Project Defense")

    prs.save(str(OUT_DESKTOP))
    shutil.copy2(OUT_DESKTOP, OUT_FYP2)
    print("Saved 13-slide 15-min zero-repeat PPTX:", OUT_DESKTOP)


if __name__ == "__main__":
    build()
