"""
SmartRiver Command - CLEAN Professional Watercolor FYP Deck (16:9, 11 slides)
Light watercolor paper, one idea per slide, SUC logo, official long title.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).parent))
from build_watercolor_pitch_deck import _paint_wash_blobs  # noqa: E402

FYP2_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
CAP_DIR = FYP2_DIR / "assets" / "captures"
REAL_DIR = FYP2_DIR / "RealProduct_Evidence_Assets"
DOCX_MEDIA = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\fyp_docx_media")
TEX = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\wc_clean")
LOGO = DOCX_MEDIA / "image1.png"

OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_Pitch_Clean.pptx")
OUT_FYP2 = FYP2_DIR / "SmartRiver_Command_FYP_Pitch_Clean.pptx"

TITLE = "A Smart River Surveillance Dashboard Utilizing AI Image Processing and IoT Gas Sensors for Predictive Action"

FONT = "Segoe UI"
FONT_CJK = "Microsoft YaHei"

NAVY = RGBColor(24, 50, 104)      # matches SUC logo navy
INK = RGBColor(30, 41, 59)
MUTED = RGBColor(100, 116, 139)
TEAL = RGBColor(13, 148, 136)
TEAL_LIGHT = RGBColor(224, 244, 241)
SKY = RGBColor(37, 132, 199)
SKY_LIGHT = RGBColor(225, 239, 250)
AMBER = RGBColor(214, 128, 30)
AMBER_LIGHT = RGBColor(253, 240, 220)
RED = RGBColor(190, 40, 45)       # matches SUC logo red
WHITE = RGBColor(255, 255, 255)
LINE = RGBColor(220, 228, 232)

TOTAL = 11


# ---------------------------------------------------------------- assets
def backgrounds() -> dict[str, Path]:
    TEX.mkdir(parents=True, exist_ok=True)
    return {
        # content slides: clean centre, soft watercolor only in the corners
        "paper": _paint_wash_blobs(
            (251, 251, 248),
            [
                (1.02, -0.05, 0.30, 0.42, (176, 226, 220), 0.50),
                (-0.04, 1.06, 0.30, 0.40, (190, 216, 242), 0.46),
                (1.00, 1.05, 0.20, 0.26, (246, 226, 196), 0.34),
            ],
            seed=71,
            out_path=TEX / "paper.jpg",
        ),
        # cover / closing: slightly richer washes
        "cover": _paint_wash_blobs(
            (251, 251, 248),
            [
                (0.86, 0.45, 0.30, 0.62, (168, 222, 216), 0.58),
                (1.00, 0.00, 0.26, 0.34, (186, 214, 242), 0.52),
                (-0.04, 1.06, 0.30, 0.40, (190, 216, 242), 0.40),
                (0.70, 1.02, 0.24, 0.24, (246, 224, 190), 0.36),
            ],
            seed=83,
            out_path=TEX / "cover.jpg",
        ),
    }


def rounded_photo(src: Path, out: Path, w_in: float, h_in: float, radius_frac: float = 0.06) -> Path:
    px_w, px_h = int(w_in * 200), int(h_in * 200)
    im = ImageOps.fit(Image.open(src).convert("RGB"), (px_w, px_h), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (px_w, px_h), 0)
    r = int(min(px_w, px_h) * radius_frac)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, px_w - 1, px_h - 1), radius=r, fill=255)
    out_im = Image.new("RGBA", (px_w, px_h), (0, 0, 0, 0))
    out_im.paste(im, (0, 0), mask)
    out_im.save(out)
    return out


# ---------------------------------------------------------------- helpers
def text(slide, x, y, w, h, s, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT,
         font=FONT, spacing=1.15, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ln in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = ln
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def box(slide, x, y, w, h, fill=WHITE, line=LINE, radius=0.08, line_pt=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    sh.shadow.inherit = False
    return sh


def bar(slide, x, y, w, h, color):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def circle_num(slide, x, y, d, label, fill, color=WHITE, size=16):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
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


def picture_fit(slide, path, x, y, max_w, max_h, frame=True):
    with Image.open(path) as im:
        iw, ih = im.size
    sc = min(max_w / iw, max_h / ih)
    dw, dh = iw * sc, ih * sc
    dx, dy = x + (max_w - dw) / 2, y + (max_h - dh) / 2
    if frame:
        box(slide, dx - 0.08, dy - 0.08, dw + 0.16, dh + 0.16, radius=0.03)
    slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))
    return dx, dy, dw, dh


def logo(slide, x, y, w):
    with Image.open(LOGO) as im:
        iw, ih = im.size
    slide.shapes.add_picture(str(LOGO), Inches(x), Inches(y), Inches(w), Inches(w * ih / iw))


def header(slide, num, en, zh, title):
    logo(slide, 11.38, 0.42, 1.15)
    text(slide, 0.8, 0.48, 9.5, 0.3, f"{num:02d}   {en.upper()}   ·   {zh}", size=12, bold=True, color=TEAL, font=FONT_CJK)
    text(slide, 0.8, 0.82, 10.3, 0.65, title, size=30, bold=True, color=NAVY)
    bar(slide, 0.8, 1.58, 0.9, 0.06, TEAL)


def footer(slide, page):
    text(slide, 0.8, 7.0, 8.0, 0.25, "SmartRiver Command  ·  CSIS3003 Final Year Project  ·  Southern University College", size=9, color=MUTED)
    text(slide, 11.5, 7.0, 1.03, 0.25, f"{page} / {TOTAL}", size=9, bold=True, color=MUTED, align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------- build
def build() -> None:
    bg = backgrounds()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide(kind="paper"):
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(bg[kind]), 0, 0, prs.slide_width, prs.slide_height)
        return s

    # ---- 1. COVER -------------------------------------------------------
    s = new_slide("cover")
    logo(s, 0.8, 0.6, 2.9)
    text(s, 0.8, 2.05, 7.0, 0.3, "FINAL YEAR PROJECT  ·  CSIS3003", size=12, bold=True, color=TEAL)
    text(s, 0.8, 2.45, 7.2, 2.1, TITLE, size=30, bold=True, color=NAVY, spacing=1.08)
    bar(s, 0.8, 4.62, 0.9, 0.06, RED)
    text(s, 0.8, 4.8, 7.0, 0.4, "SmartRiver Command", size=20, bold=True, color=TEAL)
    text(s, 0.8, 5.55, 7.0, 0.25, "PRESENTED BY", size=10, bold=True, color=MUTED)
    text(s, 0.8, 5.82, 7.0, 0.35, "Law Hong Yik   ·   Tan Chun Kiat", size=16, bold=True, color=INK)
    text(s, 0.8, 6.25, 7.0, 0.3, "Supervisor:  Ts. So Yong Quay", size=13, color=MUTED)
    hero = rounded_photo(REAL_DIR / "real_04_unit_hero_river.jpg", TEX / "hero.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(hero), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))
    text(s, 8.7, 6.72, 3.9, 0.25, "SmartRiver sensor box · field deployment", size=10, color=MUTED, align=PP_ALIGN.CENTER)

    # ---- 2. AGENDA ------------------------------------------------------
    s = new_slide()
    header(s, 0, "Agenda", "目录", "What we will cover today")
    items = [
        ("01", "Problem", "解决什么问题"),
        ("02", "Objectives", "3个目标"),
        ("03", "Technology", "用什么来做"),
        ("04", "Circuit & ERD", "电路图与ERD"),
        ("05", "100 m Geofence", "在一百米，误差"),
        ("06", "Results", "达成数据"),
        ("07", "Live Demo", "现场演示"),
    ]
    for i, (n, en, zh) in enumerate(items):
        col, row = divmod(i, 4)
        x = 0.8 + col * 6.0
        y = 2.1 + row * 1.15
        text(s, x, y, 1.0, 0.7, n, size=34, bold=True, color=TEAL)
        text(s, x + 1.15, y + 0.08, 4.4, 0.4, en, size=20, bold=True, color=NAVY)
        text(s, x + 1.15, y + 0.5, 4.4, 0.3, zh, size=13, color=MUTED, font=FONT_CJK)
        bar(s, x + 1.15, y + 0.95, 4.3, 0.015, LINE)
    footer(s, 2)

    # ---- 3. PROBLEM -----------------------------------------------------
    s = new_slide()
    header(s, 1, "Problem", "解决什么问题", "Rivers get polluted faster than we can react")
    probs = [
        ("1", "Longer Response Times", "Lab water tests take up to 5 days. Pollution spreads before anyone is alerted.", RED, RGBColor(252, 232, 232)),
        ("2", "Hardware Efficiency Drops", "Sensors placed in the water corrode in acidic, muddy conditions and need costly replacement.", AMBER, AMBER_LIGHT),
        ("3", "Unorganized Data", "Separate, limited dashboards — and no proof that patrol workers really visited the site.", SKY, SKY_LIGHT),
    ]
    for i, (n, t, d, c, cl) in enumerate(probs):
        x = 0.8 + i * 3.95
        box(s, x, 2.15, 3.75, 4.4)
        bar(s, x + 0.35, 2.15, 3.05, 0.07, c)
        circle_num(s, x + 0.35, 2.6, 0.75, n, cl, color=c, size=22)
        text(s, x + 0.35, 3.6, 3.05, 0.9, t, size=20, bold=True, color=NAVY, spacing=1.05)
        text(s, x + 0.35, 4.55, 3.05, 1.8, d, size=14, color=MUTED, spacing=1.3)
    footer(s, 3)

    # ---- 4. OBJECTIVES --------------------------------------------------
    s = new_slide()
    header(s, 2, "Objectives", "3个目标", "Three objectives of this project")
    objs = [
        ("Build a contactless IoT sensor box", "Solar-powered ESP32 measures gas, dust, temperature and humidity — never touching the water.", TEAL, TEAL_LIGHT),
        ("Train an AI vision model", "YOLO11n + CIE-Lab colour model spots debris, murky water and people from the live CCTV.", SKY, SKY_LIGHT),
        ("Deliver one unified dashboard", "HQ web + worker mobile app with live alerts, 100 m check-in and a tamper-proof audit log.", AMBER, AMBER_LIGHT),
    ]
    for i, (t, d, c, cl) in enumerate(objs):
        x = 0.8 + i * 3.95
        box(s, x, 2.15, 3.75, 4.4, fill=WHITE)
        text(s, x + 0.35, 2.45, 2.0, 0.9, f"0{i + 1}", size=44, bold=True, color=c)
        bar(s, x + 0.35, 3.45, 0.6, 0.05, c)
        text(s, x + 0.35, 3.7, 3.05, 0.9, t, size=20, bold=True, color=NAVY, spacing=1.05)
        text(s, x + 0.35, 4.65, 3.05, 1.7, d, size=14, color=MUTED, spacing=1.3)
    footer(s, 4)

    # ---- 5. TECHNOLOGY --------------------------------------------------
    s = new_slide()
    header(s, 3, "Technology", "用什么来做", "What we used to build it")
    cols = [
        ("Hardware", TEAL, TEAL_LIGHT, ["ESP32S-CP2102", "MQ-2 Gas Sensor", "Sharp GP2Y1014AU0F Dust", "DHT11 Temp & Humidity", "4G RTSP CCTV Camera", "18V Solar + 12V Battery"]),
        ("AI Vision", SKY, SKY_LIGHT, ["YOLO11n (Ultralytics)", "CIE-Lab Water Colour Model", "Python on AWS EC2", "Auto Alert + CCTV Snapshot"]),
        ("Software", AMBER, AMBER_LIGHT, ["React + TypeScript PWA", "Supabase PostgreSQL", "Leaflet + OpenStreetMap", "PBKDF2 + Role Access", "SHA-256 Audit Log"]),
    ]
    for i, (h, c, cl, rows) in enumerate(cols):
        x = 0.8 + i * 3.95
        box(s, x, 2.15, 3.75, 4.55)
        box(s, x, 2.15, 3.75, 0.7, fill=cl, line=None, radius=0.15)
        text(s, x + 0.35, 2.15, 3.0, 0.7, h, size=19, bold=True, color=c, anchor=MSO_ANCHOR.MIDDLE)
        for j, r in enumerate(rows):
            y = 3.1 + j * 0.58
            dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.38), Inches(y + 0.1), Inches(0.12), Inches(0.12))
            dot.fill.solid(); dot.fill.fore_color.rgb = c; dot.line.fill.background(); dot.shadow.inherit = False
            text(s, x + 0.65, y, 3.0, 0.35, r, size=14, color=INK)
    footer(s, 5)

    # ---- 6. CIRCUIT -----------------------------------------------------
    s = new_slide()
    header(s, 4, "Circuit Diagram", "电路图", "Hardware wiring of the sensor box")
    picture_fit(s, DOCX_MEDIA / "image28.png", 0.8, 1.95, 8.4, 4.85)
    pins = [
        ("DHT11", "GPIO 4"),
        ("MQ-2 Gas", "AO GPIO 34 · DO GPIO 27"),
        ("Dust Sensor", "LED GPIO 13 · Vo GPIO 35"),
        ("Status LED", "GPIO 26"),
        ("Dust Filter", "150 Ω + 220 µF"),
    ]
    text(s, 9.6, 2.0, 3.0, 0.3, "PIN MAP", size=11, bold=True, color=TEAL)
    for j, (k, v) in enumerate(pins):
        y = 2.45 + j * 0.86
        text(s, 9.6, y, 3.0, 0.3, k, size=15, bold=True, color=NAVY)
        text(s, 9.6, y + 0.34, 3.0, 0.3, v, size=12, color=MUTED)
        bar(s, 9.6, y + 0.74, 2.9, 0.015, LINE)
    footer(s, 6)

    # ---- 7. ERD ---------------------------------------------------------
    s = new_slide()
    header(s, 4, "ERD", "快速图 ERD", "8 database tables in Supabase")
    picture_fit(s, DOCX_MEDIA / "image20.png", 0.8, 1.95, 8.4, 4.85)
    groups = [
        ("Sensors", "sensor_nodes\nstation_telemetry", TEAL),
        ("Tasks", "work_orders\ndaily_rondas", SKY),
        ("Inventory", "inventory_items\nworker_toolbox_items", AMBER),
        ("Security", "operators\naudit_ledger", RED),
    ]
    text(s, 9.6, 2.0, 3.0, 0.3, "TABLE GROUPS", size=11, bold=True, color=TEAL)
    for j, (g, t, c) in enumerate(groups):
        y = 2.45 + j * 1.08
        bar(s, 9.6, y + 0.04, 0.07, 0.85, c)
        text(s, 9.85, y, 2.8, 0.3, g, size=15, bold=True, color=NAVY)
        text(s, 9.85, y + 0.34, 2.8, 0.6, t, size=11.5, color=MUTED, spacing=1.15)
    footer(s, 7)

    # ---- 8. 100 m GEOFENCE ---------------------------------------------
    s = new_slide()
    header(s, 5, "100 m Geofence", "在一百米，误差", "Why the check-in radius is 100 m")
    picture_fit(s, REAL_DIR / "real_15_hq_map.png", 0.8, 1.95, 6.6, 4.85)
    box(s, 7.85, 1.95, 4.7, 1.45, fill=NAVY, line=None)
    text(s, 8.15, 2.05, 2.4, 1.2, "≤ 100 m", size=40, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10.5, 2.05, 1.9, 1.2, "Worker must be within this distance of the box", size=12, color=RGBColor(205, 220, 240), anchor=MSO_ANCHOR.MIDDLE, spacing=1.2)
    reasons = [
        ("GPS error 误差 ±5–50 m", "Bridges and trees disturb GPS. 100 m still lets real workers check in.", AMBER),
        ("Stops fake check-ins", "A worker 19 km away is blocked — the padlock PIN stays hidden.", TEAL),
        ("PIN shows for 60 s only", "Inside 100 m the PIN is revealed, then hidden again automatically.", SKY),
    ]
    for j, (t, d, c) in enumerate(reasons):
        y = 3.62 + j * 1.07
        circle_num(s, 7.85, y + 0.05, 0.42, str(j + 1), c, size=13)
        text(s, 8.45, y, 4.1, 0.32, t, size=15, bold=True, color=NAVY, font=FONT_CJK)
        text(s, 8.45, y + 0.38, 4.1, 0.6, d, size=12, color=MUTED, spacing=1.2)
    footer(s, 8)

    # ---- 9. RESULTS -----------------------------------------------------
    s = new_slide()
    header(s, 6, "Results", "达成数据", "What the system achieved")
    kpis = [
        ("97.43%", "Detection accuracy", "YOLO11n mAP@50", TEAL),
        ("96.92%", "Recall", "Objects found", SKY),
        ("94.5%", "Precision", "Correct detections", NAVY),
        ("28.28 ms", "Per frame", "Faster than 35.96 ms", AMBER),
    ]
    for i, (n, l, sub, c) in enumerate(kpis):
        x = 0.8 + i * 2.97
        box(s, x, 2.05, 2.77, 2.05)
        text(s, x + 0.3, 2.3, 2.3, 0.75, n, size=34, bold=True, color=c)
        text(s, x + 0.3, 3.1, 2.3, 0.35, l, size=15, bold=True, color=NAVY)
        text(s, x + 0.3, 3.48, 2.3, 0.35, sub, size=12, color=MUTED)
    # model training card
    box(s, 0.8, 4.35, 5.85, 2.35)
    text(s, 1.1, 4.55, 5.3, 0.3, "AI MODEL TRAINING", size=11, bold=True, color=TEAL)
    train = [("456", "training images"), ("48", "validation images"), ("175", "hard negatives")]
    for j, (n, l) in enumerate(train):
        x = 1.1 + j * 1.8
        text(s, x, 4.95, 1.7, 0.6, n, size=28, bold=True, color=NAVY)
        text(s, x, 5.55, 1.7, 0.3, l, size=11.5, color=MUTED)
    text(s, 1.1, 6.05, 5.3, 0.4, "False “murky water” alarms:  0.58%  →  0.0%", size=13, bold=True, color=TEAL)
    # rivers card
    box(s, 6.9, 4.35, 5.63, 2.35)
    text(s, 7.2, 4.55, 5.0, 0.3, "FIELD TESTED AT 2 RIVERS", size=11, bold=True, color=TEAL)
    rivers = [("Sungai Johor", "Solar box, live sensors & padlock vault"), ("Sungai Skudai", "100 m relocation & floating debris alerts")]
    for j, (r, d) in enumerate(rivers):
        y = 4.98 + j * 0.8
        circle_num(s, 7.2, y + 0.04, 0.42, str(j + 1), TEAL_LIGHT, color=TEAL, size=13)
        text(s, 7.8, y, 4.5, 0.32, r, size=15, bold=True, color=NAVY)
        text(s, 7.8, y + 0.36, 4.5, 0.3, d, size=12, color=MUTED)
    footer(s, 9)

    # ---- 10. DEMO -------------------------------------------------------
    s = new_slide()
    header(s, 7, "Live Demo", "现场演示", "From alert to verified report")
    steps = [
        ("Detect", "Sensor box + AI spot a problem and create a task with CCTV proof."),
        ("Dispatch", "The worker receives the task on the mobile app."),
        ("Unlock", "Within 100 m, the padlock PIN is revealed to open the box."),
        ("Verify", "Checklist + photos are saved into the evidence report."),
    ]
    for j, (t, d) in enumerate(steps):
        y = 2.0 + j * 1.12
        circle_num(s, 0.8, y, 0.55, str(j + 1), TEAL, size=16)
        text(s, 1.55, y - 0.02, 3.6, 0.35, t, size=18, bold=True, color=NAVY)
        text(s, 1.55, y + 0.38, 3.6, 0.6, d, size=12, color=MUTED, spacing=1.2)
    picture_fit(s, CAP_DIR / "01_dashboard.png", 5.45, 1.95, 4.75, 4.85)
    picture_fit(s, REAL_DIR / "real_16_worker_vault.png", 10.45, 1.95, 2.1, 4.85)
    footer(s, 10)

    # ---- 11. THANK YOU --------------------------------------------------
    s = new_slide("cover")
    logo(s, 0.8, 0.6, 2.4)
    text(s, 0.8, 2.0, 7.2, 1.1, "Thank You", size=60, bold=True, color=NAVY)
    text(s, 0.8, 3.15, 7.2, 0.5, "Questions & Answers", size=22, color=TEAL, bold=True)
    bar(s, 0.8, 3.85, 0.9, 0.06, RED)
    text(s, 0.8, 4.15, 7.0, 0.25, "SPECIAL THANKS", size=10, bold=True, color=MUTED)
    thanks = [
        ("Ts. So Yong Quay", "Project Supervisor"),
        ("My Mother", "Project Advisor"),
        ("My Father", "Financial Sponsor"),
        ("My Cousin", "Electrical Advisor"),
    ]
    for j, (n, r) in enumerate(thanks):
        col, row = divmod(j, 2)
        x = 0.8 + col * 3.6
        y = 4.5 + row * 0.8
        text(s, x, y, 3.4, 0.32, n, size=15, bold=True, color=INK)
        text(s, x, y + 0.34, 3.4, 0.3, r, size=12, color=MUTED)
    end = rounded_photo(REAL_DIR / "real_10_bridge_landscape_hero.jpg", TEX / "end.png", 3.9, 5.6)
    box(s, 8.62, 0.86, 4.06, 5.76, radius=0.06, line=None)
    s.shapes.add_picture(str(end), Inches(8.7), Inches(0.94), Inches(3.9), Inches(5.6))
    text(s, 8.7, 6.72, 3.9, 0.25, "Law Hong Yik  ·  Tan Chun Kiat", size=10, color=MUTED, align=PP_ALIGN.CENTER)

    prs.save(str(OUT_DESKTOP))
    shutil.copy2(OUT_DESKTOP, OUT_FYP2)
    print("Saved:", OUT_DESKTOP, "&", OUT_FYP2)


if __name__ == "__main__":
    build()
