"""
SmartRiver Command — Aquatic Watercolor FYP Pitch Deck Builder (16:9 · 10 Slides)
Modeled on the crisp typography, card geometry, and storytelling rhythm of
EZorder – Hackathon Pitch.pptx, restyled in a translucent Aquatic Watercolor theme.

Outputs:
  - C:\\Users\\Hong Yik\\Desktop\\SmartRiver_Command_FYP_Watercolor_Pitch.pptx
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_FYP_Watercolor_Pitch.pptx
"""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Paths
FYP2_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
CAP_DIR = FYP2_DIR / "assets" / "captures"
REAL_DIR = FYP2_DIR / "RealProduct_Evidence_Assets"
DOCX_MEDIA = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\fyp_docx_media")
TEX_DIR = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\wc_textures")

OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_FYP_Watercolor_Pitch.pptx")
OUT_FYP2 = FYP2_DIR / "SmartRiver_Command_FYP_Watercolor_Pitch.pptx"

# Typography (guaranteed on Windows Office + CJK crispness)
FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"
FONT_CJK = "Microsoft YaHei"

# Aquatic Watercolor Palette (harmonious re-theme of EZorder warm/espresso/orange)
C_INK = RGBColor(15, 42, 54)         # Deep River Ink (#0F2A36, replaces #1E1916)
C_DARK_CANVAS = RGBColor(13, 39, 51)
C_MUTED = RGBColor(74, 101, 114)     # Soft Slate Teal (#4A6572)
C_TEAL = RGBColor(13, 148, 136)      # Signature River Teal (#0D9488)
C_TEAL_DARK = RGBColor(15, 118, 110) # Deep Cyan-Teal (#0F766E)
C_AQUA = RGBColor(45, 212, 191)      # Bright Seafoam (#2DD4BF)
C_SKY = RGBColor(14, 165, 233)       # Cerulean Blue (#0EA5E9)
C_CORAL = RGBColor(217, 119, 6)      # Warm Watercolor Ochre/Amber (#D97706)
C_RED_WC = RGBColor(194, 65, 45)     # Terracotta Wash (#C2412D)
C_PAPER = RGBColor(246, 250, 249)    # Cold-Press Off-White Paper
C_CARD = RGBColor(255, 254, 251)     # Crisp Ivory Card
C_CARD_BORDER = RGBColor(203, 224, 222)
C_MINT_LIGHT = RGBColor(224, 245, 242)
C_AMBER_LIGHT = RGBColor(254, 243, 199)
C_WHITE = RGBColor(255, 255, 255)
C_SOFT_CREAM = RGBColor(232, 246, 244)


# =====================================================================
# PROCEDURAL AQUATIC WATERCOLOR PAPER & PIGMENT WASH GENERATOR
# =====================================================================
def _fbm_noise(h: int, w: int, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total_amp = 0.0
    for oct_sz in (6, 12, 24, 52):
        gh = max(2, h // (oct_sz * 6))
        gw = max(2, w // (oct_sz * 6))
        grid = rng.uniform(0.0, 1.0, (gh, gw)).astype(np.float32)
        up = np.array(Image.fromarray((grid * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
        acc += up * amp
        total_amp += amp
        amp *= 0.52
    # Add fine cold-press watercolor tooth grain
    grain = rng.normal(0.0, 0.028, (h, w)).astype(np.float32)
    out = np.clip(acc / total_amp + grain, 0.0, 1.0)
    return out


def _paint_wash_blobs(base_rgb: tuple[int, int, int], blobs: list[tuple[float, float, float, float, tuple[int, int, int], float]], seed: int, out_path: Path) -> Path:
    w, h = 1600, 900
    noise = _fbm_noise(h, w, seed=seed)
    canvas = np.zeros((h, w, 3), dtype=np.float32)
    canvas[:, :, 0] = base_rgb[0]
    canvas[:, :, 1] = base_rgb[1]
    canvas[:, :, 2] = base_rgb[2]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yy_n = yy / h
    xx_n = xx / w

    for cx, cy, rx, ry, col, strength in blobs:
        dx = (xx_n - cx) / rx
        dy = (yy_n - cy) / ry
        dist = np.sqrt(dx * dx + dy * dy + 1e-6)
        # Organic wet-edge perturbation via FBM noise
        warped = dist + (noise - 0.5) * 0.42
        inside = np.clip(1.0 - warped, 0.0, 1.0)
        # Watercolor pigment settles slightly stronger near wet border ("backrun edge")
        body = inside ** 0.75
        edge = np.exp(-((warped - 0.88) / 0.10) ** 2) * 0.28
        alpha = np.clip((body * 0.85 + edge) * strength, 0.0, 0.92)[:, :, None]
        col_arr = np.array(col, dtype=np.float32)[None, None, :]
        canvas = canvas * (1.0 - alpha) + col_arr * alpha

    # Apply subtle paper fiber luminescence modulation
    paper_mod = 0.975 + 0.045 * (noise - 0.5)
    canvas = np.clip(canvas * paper_mod[:, :, None], 0, 255).astype(np.uint8)
    Image.fromarray(canvas).save(out_path, quality=93)
    return out_path


def generate_watercolor_backgrounds() -> dict[str, Path]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    paths = {}

    # 1. Cold-press cream paper w/ rich seafoam & cerulean watercolor washes (replaces #FFF4E6)
    paths["paper_teal"] = _paint_wash_blobs(
        (246, 250, 249),
        [
            (0.92, 0.10, 0.36, 0.44, (148, 224, 218), 0.62),
            (0.06, 0.92, 0.34, 0.40, (168, 216, 246), 0.56),
            (0.84, 0.88, 0.30, 0.34, (182, 234, 226), 0.46),
            (0.14, 0.12, 0.26, 0.28, (254, 232, 188), 0.30),
        ],
        seed=11,
        out_path=TEX_DIR / "wc_paper_teal.jpg",
    )

    # 2. Warm parchment watercolor w/ pale terracotta-gold & soft lagoon washes (for Problem / Proof slides)
    paths["paper_warm"] = _paint_wash_blobs(
        (249, 248, 243),
        [
            (0.88, 0.86, 0.38, 0.44, (246, 216, 174), 0.58),
            (0.10, 0.14, 0.32, 0.38, (176, 224, 234), 0.52),
            (0.55, 0.05, 0.40, 0.26, (198, 236, 228), 0.40),
        ],
        seed=23,
        out_path=TEX_DIR / "wc_paper_warm.jpg",
    )

    # 3. Deep Ink-Teal Aquatic Watercolor Canvas (replaces dark #1E1916 slides)
    paths["dark_ink"] = _paint_wash_blobs(
        (13, 39, 51),
        [
            (0.82, 0.20, 0.40, 0.48, (17, 110, 114), 0.68),
            (0.14, 0.84, 0.36, 0.42, (14, 78, 108), 0.62),
            (0.58, 0.90, 0.38, 0.34, (22, 92, 98), 0.45),
            (0.92, 0.82, 0.24, 0.30, (190, 128, 42), 0.14),
        ],
        seed=37,
        out_path=TEX_DIR / "wc_dark_ink.jpg",
    )

    # 4. Rich Vivid Ocean-Teal Watercolor Wash (replaces EZorder vivid orange #F2541B slide)
    paths["vivid_teal"] = _paint_wash_blobs(
        (14, 118, 115),
        [
            (0.15, 0.18, 0.38, 0.44, (20, 152, 144), 0.65),
            (0.88, 0.82, 0.42, 0.48, (12, 84, 104), 0.72),
            (0.52, 0.12, 0.32, 0.30, (42, 178, 166), 0.38),
            (0.12, 0.90, 0.28, 0.30, (14, 96, 126), 0.50),
        ],
        seed=53,
        out_path=TEX_DIR / "wc_vivid_teal.jpg",
    )
    return paths


def make_circle_photo(src: Path, out: Path, size: int = 800, ring_col=(45, 212, 191)) -> Path:
    im = ImageOps.fit(Image.open(src).convert("RGBA"), (size, size), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((10, 10, size - 10, size - 10), fill=255)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    d.ellipse((8, 8, size - 8, size - 8), outline=(*ring_col, 210), width=10)
    canvas.save(out)
    return out


# =====================================================================
# PPTX DRAWING HELPERS
# =====================================================================
def set_bg_image(slide, img_path: Path) -> None:
    sh = slide.shapes.add_picture(str(img_path), Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    # Picture stays at index 0 cleanly since we call this first on blank layout


def add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: int = 16,
    bold: bool = False,
    color: RGBColor = C_INK,
    align=PP_ALIGN.LEFT,
    font_name: str = FONT_BODY,
    line_spacing: float = 1.15,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = text.split("\n")
    for idx, ln in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.name = font_name
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_pill(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill_rgb: RGBColor = C_TEAL,
    text_rgb: RGBColor = C_WHITE,
    size: int = 11,
    bold: bool = True,
    border_rgb: RGBColor | None = None,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.5
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(1.2)
    else:
        sh.line.fill.background()
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT_BODY
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = text_rgb
    return sh


def add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_rgb: RGBColor = C_CARD,
    border_rgb: RGBColor = C_CARD_BORDER,
    radius: float = 0.06,
    border_pt: float = 1.1,
    accent_top: RGBColor | None = None,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_pt > 0:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if accent_top is not None:
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x + 0.18), Inches(y + 0.12), Inches(w - 0.36), Inches(0.06))
        bar.adjustments[0] = 0.5
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent_top
        bar.line.fill.background()
    return sh


def add_image_fitted(slide, img_path: Path, x: float, y: float, max_w: float, max_h: float, with_frame: bool = True, border_rgb: RGBColor = C_CARD_BORDER) -> None:
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (max_w - dw) / 2.0
    dy = y + (max_h - dh) / 2.0
    if with_frame:
        add_card(slide, dx - 0.06, dy - 0.06, dw + 0.12, dh + 0.12, fill_rgb=C_WHITE, border_rgb=border_rgb, radius=0.03)
    slide.shapes.add_picture(str(img_path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))


def add_eyebrow_title(slide, eyebrow: str, headline: str, dark: bool = False, y_top: float = 0.50, headline_size: int = 29) -> None:
    eb_col = C_AQUA if dark else C_TEAL_DARK
    hd_col = C_WHITE if dark else C_INK
    add_text(slide, 0.75, y_top, 11.83, 0.30, eyebrow.upper(), size=11, bold=True, color=eb_col, line_spacing=1.0)
    add_text(slide, 0.75, y_top + 0.30, 11.83, 0.82, headline, size=headline_size, bold=True, color=hd_col, font_name=FONT_HEAD, line_spacing=1.06)


def add_footer(slide, page_num: int, source_note: str = "SmartRiver Command · CSIS3003 FYP", dark: bool = False) -> None:
    col = RGBColor(165, 200, 205) if dark else C_MUTED
    add_text(slide, 0.75, 7.06, 10.5, 0.25, source_note, size=9, bold=False, color=col)
    add_text(slide, 11.8, 7.06, 0.8, 0.25, f"{page_num:02d} / 10", size=9, bold=True, color=col, align=PP_ALIGN.RIGHT)


# =====================================================================
# BUILD 10-SLIDE AQUATIC WATERCOLOR PITCH DECK
# =====================================================================
def build_deck() -> None:
    print("Generating SmartRiver Command Aquatic Watercolor Pitch Deck (10 Slides)...")
    bg = generate_watercolor_backgrounds()
    hero_circle = make_circle_photo(REAL_DIR / "real_04_unit_hero_river.jpg", TEX_DIR / "hero_circle.png", size=780)
    sungai_johor_circle = make_circle_photo(REAL_DIR / "real_10_bridge_landscape_hero.jpg", TEX_DIR / "end_circle.png", size=780)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -----------------------------------------------------------------
    # SLIDE 1: COVER (题目 · EZorder Slide 1 Deep Ink + Watercolor Ripple)
    # -----------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg_image(s1, bg["dark_ink"])
    # Subtle translucent watercolor ripple circles behind hero station photo (right)
    for diam, op_col in [(5.2, RGBColor(20, 74, 88)), (4.4, RGBColor(18, 96, 104))]:
        c = s1.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.1 - diam / 2), Inches(3.85 - diam / 2), Inches(diam), Inches(diam))
        c.fill.background()
        c.line.color.rgb = op_col
        c.line.width = Pt(1.8)
    s1.shapes.add_picture(str(hero_circle), Inches(8.15), Inches(1.90), Inches(3.9), Inches(3.9))

    add_pill(s1, 0.80, 0.82, 4.35, 0.36, "SOUTHERN UNIVERSITY COLLEGE · CSIS3003 FYP", fill_rgb=RGBColor(20, 68, 82), text_rgb=C_AQUA, size=10, border_rgb=C_TEAL)
    add_text(s1, 0.80, 1.45, 7.1, 1.15, "SmartRiver Command", size=48, bold=True, color=C_WHITE, font_name=FONT_HEAD)
    add_text(s1, 0.80, 2.52, 7.0, 0.65, "Predictive River Surveillance · AI Vision + Contactless IoT", size=21, bold=True, color=C_AQUA)
    add_card(s1, 0.80, 3.35, 6.85, 1.55, fill_rgb=RGBColor(19, 53, 66), border_rgb=C_TEAL, radius=0.07)
    add_text(s1, 1.05, 3.52, 6.35, 0.25, "OFFICIAL FYP TITLE · 毕业设计题目", size=10, bold=True, color=C_AQUA)
    add_text(s1, 1.05, 3.82, 6.35, 0.92, "“A Smart River Surveillance Dashboard Utilizing AI Image Processing and IoT Gas Sensors for Predictive Action”", size=16, bold=False, color=C_WHITE, line_spacing=1.22)

    add_card(s1, 0.80, 5.25, 6.85, 1.05, fill_rgb=RGBColor(16, 46, 58), border_rgb=RGBColor(45, 110, 120), radius=0.08)
    add_text(s1, 1.05, 5.42, 6.4, 0.30, "Presenters: Law Hong Yik  &  Tan Chun Kiat", size=14, bold=True, color=C_WHITE)
    add_text(s1, 1.05, 5.76, 6.4, 0.30, "Supervisor: Ts. So Yong Quay  ·  Deployed at Sungai Johor & Sungai Skudai", size=12, color=RGBColor(180, 222, 226))
    add_footer(s1, 1, "CSIS3003 Final Year Project Presentation", dark=True)

    # -----------------------------------------------------------------
    # SLIDE 2: THE PROBLEM (解决什么问题 · EZorder Slide 2 Layout)
    # -----------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    set_bg_image(s2, bg["paper_warm"])
    add_eyebrow_title(s2, "The Problem · 解决什么问题", "Pollution flows downstream while teams wait for slow manual results.")

    # Left Big Contrast KPI (EZorder Slide 2 signature style)
    add_text(s2, 0.78, 2.05, 5.0, 1.15, "5 Days", size=66, bold=True, color=C_RED_WC, font_name=FONT_HEAD)
    add_text(s2, 0.80, 3.25, 4.95, 0.95, "for traditional BOD5 lab water tests to return results — toxic chemical discharge reaches communities long before any warning.", size=16, bold=False, color=C_INK, line_spacing=1.28)
    add_card(s2, 0.78, 4.55, 4.95, 1.95, fill_rgb=C_CARD, border_rgb=RGBColor(232, 200, 178), accent_top=C_RED_WC)
    add_text(s2, 1.02, 4.82, 4.45, 0.32, "And submerged digital sensors don't survive.", size=15, bold=True, color=C_RED_WC)
    add_text(s2, 1.02, 5.20, 4.45, 1.10, "Acidic effluent, low-pH chemical sludge, and floating waste foul & corrode underwater probes within hours to days — driving recurring replacement cost.", size=13, color=C_MUTED, line_spacing=1.25)

    # Right Stacked White Cards (3 Core Problems from FYP Chapter 1)
    probs = [
        ("01", "Delayed Manual Detection", "Grab sampling & chemical kits require transport to labs — zero live alert when illegal dumping happens.", C_RED_WC),
        ("02", "Corroded Probe Failures", "Direct river immersion exposes delicate transducers to toxic acid, mud siltation, and mechanical debris strikes.", C_CORAL),
        ("03", "Fragmented & Blind Patrols", "Isolated air/water dashboards force manual interpretation, with no GPS proof that field teams checked the station.", C_TEAL_DARK),
    ]
    for idx, (num, title, desc, col) in enumerate(probs):
        cy = 1.95 + idx * 1.56
        add_card(s2, 6.10, cy, 6.48, 1.38, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.08)
        add_pill(s2, 6.32, cy + 0.25, 0.56, 0.38, num, fill_rgb=col, text_rgb=C_WHITE, size=12)
        add_text(s2, 7.05, cy + 0.22, 5.28, 0.32, title, size=17, bold=True, color=C_INK)
        add_text(s2, 7.05, cy + 0.60, 5.28, 0.66, desc, size=13, color=C_MUTED, line_spacing=1.22)

    add_footer(s2, 2, "Sources: Innovation World (2023) BOD5 · Delauney et al. (2010) · Abu Bakar et al. (2021)")

    # -----------------------------------------------------------------
    # SLIDE 3: 3 OBJECTIVES (3个目标 · EZorder Slide 5 Three-Column Card Style)
    # -----------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    set_bg_image(s3, bg["paper_teal"])
    add_eyebrow_title(s3, "Project Objectives · 3个目标", "Three contactless pillars aligned with UN SDG 6 & SDG 11.")

    objs = [
        ("OBJECTIVE 01", "Contactless Edge IoT Node", "ZERO WATER CONTACT",
         "Build an off-grid solar ESP32 hardware unit along riverbanks to continuously sense ambient temperature, humidity, volatile toxic gases (MQ-2), and particulate dust (Sharp Optical).",
         "Solves: Probe corrosion & power independence", C_TEAL),
        ("OBJECTIVE 02", "Autonomous AI Vision Pipeline", "97.43% mAP@50",
         "Train & deploy a computer vision model (YOLO11n + CIE-Lab color baseline) on live 4G RTSP streams to identify black sludge, murky discoloration, floating debris & intruder proximity.",
         "Solves: Slow lab waits & human monitoring fatigue", C_SKY),
        ("OBJECTIVE 03", "Unified HQ Web & Field PWA", "REAL-TIME ALERTS",
         "Sync AI visual alerts with IoT telemetry into a centralized HQ dashboard & installable Field Worker PWA featuring 100m GPS check-in, Padlock Vault PINs, and SHA-256 audit logs.",
         "Solves: Fragmented dashboards & blind patrols", C_CORAL),
    ]
    for i, (tag, title, metric_badge, desc, outcome, col) in enumerate(objs):
        cx = 0.75 + i * 4.02
        add_card(s3, cx, 1.92, 3.80, 4.78, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.06, accent_top=col)
        add_text(s3, cx + 0.25, 2.24, 3.30, 0.25, tag, size=11, bold=True, color=col)
        add_text(s3, cx + 0.25, 2.52, 3.30, 0.65, title, size=20, bold=True, color=C_INK, font_name=FONT_HEAD, line_spacing=1.1)
        add_pill(s3, cx + 0.25, 3.28, 2.25, 0.34, metric_badge, fill_rgb=C_MINT_LIGHT, text_rgb=C_TEAL_DARK, size=10, border_rgb=C_TEAL)
        add_text(s3, cx + 0.25, 3.80, 3.30, 1.85, desc, size=13, color=C_MUTED, line_spacing=1.26)
        add_card(s3, cx + 0.25, 5.82, 3.30, 0.62, fill_rgb=C_SOFT_CREAM, border_rgb=C_CARD_BORDER, radius=0.14)
        add_text(s3, cx + 0.40, 5.95, 3.00, 0.38, outcome, size=11, bold=True, color=C_INK, valign=MSO_ANCHOR.MIDDLE)

    add_footer(s3, 3, "CSIS3003 Objectives · Section 1.3 Verified Completion")

    # -----------------------------------------------------------------
    # SLIDE 4: TECH STACK & HARDWARE (用什么来做 · EZorder Slide 6 Vivid Teal Accent Canvas)
    # -----------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    set_bg_image(s4, bg["vivid_teal"])
    add_eyebrow_title(s4, "Technology Stack · 用什么来做", "Edge hardware, AI vision & tamper-evident cloud.", dark=True)

    # 3 Crisp White Glass Columns
    cols_tech = [
        ("01 · EDGE IOT & SOLAR", C_TEAL_DARK, [
            ("ESP32S-CP2102", "Dual-core Wi-Fi controller (38-Pin)"),
            ("MQ-2 Gas + Sharp Dust", "VOC smoke (GPIO34/27) & RC-filtered optical dust"),
            ("DHT11 + Status LED", "Ambient temp/humidity (GPIO4) + GPIO26 beacon"),
            ("4G RTSP Dome Cam", "9V continuous live river video stream"),
            ("18V Solar + 12V SLA", "PWM charge controller + LM2596 12V→9V buck"),
        ]),
        ("02 · AI VISION ENGINE", C_SKY, [
            ("Ultralytics YOLO11n", "Custom river-tuned detector (person, debris, boat)"),
            ("CIE-Lab & HSV ML", "Adaptive river color baseline (Normal vs Murky/Sludge)"),
            ("Mahalanobis Z-Score", "Eliminates reflection false positives cleanly"),
            ("EC2 Python Pipeline", "Real-time RTSP inference & Auto Problem Alerts"),
            ("CCTV Evidence Auto-Save", "Captures snapshot proof directly into mission card"),
        ]),
        ("03 · WEB, PWA & SECURITY", C_INK, [
            ("React + TypeScript PWA", "Shared HQ Desktop Dashboard & Mobile Worker App"),
            ("Supabase Postgres 17.1", "Realtime telemetry + Storage + Row Level Security"),
            ("PBKDF2 + Bearer RBAC", "Role-isolated HQ-ADMIN & FIELD-WORKER APIs"),
            ("Leaflet + OSM Maps", "Interactive 100m geofence zones & 1-tap relocate"),
            ("SHA-256 Audit Ledger", "Hash-chained custody verification across all actions"),
        ]),
    ]
    for ci, (hdr_txt, badge_col, items) in enumerate(cols_tech):
        cx = 0.75 + ci * 4.02
        add_card(s4, cx, 1.88, 3.80, 4.90, fill_rgb=C_WHITE, border_rgb=RGBColor(210, 240, 236), radius=0.06)
        add_pill(s4, cx + 0.22, 2.08, 3.36, 0.36, hdr_txt, fill_rgb=badge_col, text_rgb=C_WHITE, size=11)
        for ii, (k, v) in enumerate(items):
            iy = 2.62 + ii * 0.80
            add_text(s4, cx + 0.25, iy, 3.30, 0.26, k, size=13, bold=True, color=C_INK)
            add_text(s4, cx + 0.25, iy + 0.27, 3.30, 0.42, v, size=11, color=C_MUTED, line_spacing=1.12)

    add_footer(s4, 4, "Hardware-Validated Architecture · Full Stack Running Live", dark=True)

    # -----------------------------------------------------------------
    # SLIDE 5: ARCHITECTURE & CIRCUIT FLOW (硬件电路与流向)
    # -----------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    set_bg_image(s5, bg["paper_teal"])
    add_eyebrow_title(s5, "Edge Hardware & Flow · 硬件接线与系统架构", "Solar-powered contactless sensing to cloud alerts in 4 stages.", headline_size=27)

    # Left compact 4-step pipeline
    flow_steps = [
        ("1 · Capture", "18V Solar powers ESP32S + 4G Router + 9V CCTV with zero water contact."),
        ("2 · Filter & Pulse", "150Ω + 220µF RC circuit stabilizes Sharp GP2Y1014AU0F IR pulse readings."),
        ("3 · AI Analyze", "RTSP stream analyzed by YOLO11n + CIE-Lab baseline on AWS server."),
        ("4 · Sync & Alert", "Telemetry JSON pushes to Supabase & dispatches HQ/Worker alerts."),
    ]
    for fi, (ft, fd) in enumerate(flow_steps):
        fy = 1.66 + fi * 1.28
        add_card(s5, 0.75, fy, 3.72, 1.12, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.08)
        add_pill(s5, 0.92, fy + 0.14, 1.62, 0.30, ft, fill_rgb=C_TEAL, text_rgb=C_WHITE, size=10.5)
        add_text(s5, 0.92, fy + 0.50, 3.38, 0.54, fd, size=11, color=C_MUTED, line_spacing=1.15)

    # Right high-res FYP Circuit Schematic (image28.png 3600x2240)
    add_image_fitted(s5, DOCX_MEDIA / "image28.png", 4.72, 1.66, 7.86, 5.05, with_frame=True, border_rgb=C_TEAL)
    add_footer(s5, 5, "ESP32S-CP2102 Pin Map: DHT11 (GPIO4) · MQ-2 (GPIO34/27) · Dust (GPIO13/35) · LED (GPIO26)")

    # -----------------------------------------------------------------
    # SLIDE 6: FAST VISUAL ERD (快速一些图 ERD · Clean Watercolor Card Layout)
    # -----------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    set_bg_image(s6, bg["paper_warm"])
    add_eyebrow_title(s6, "Database Architecture · 快速图 ERD", "8 relational Supabase tables for nodes, missions, stock & audits.", headline_size=27)

    # Main high-res ERD diagram centered cleanly (image20.png 3200x2040)
    add_image_fitted(s6, DOCX_MEDIA / "image20.png", 0.75, 1.56, 11.83, 4.30, with_frame=True, border_rgb=C_CARD_BORDER)

    # Quick 4-Card Presenter Cheat Strip at bottom
    erd_groups = [
        ("sensor_nodes → station_telemetry", "1:N streaming readings + 100m geofence coords", C_TEAL),
        ("work_orders → daily_rondas", "AI auto-alerts & WF-01..05 shift checklists", C_SKY),
        ("inventory_items → worker_toolbox", "HQ stock (43) synced to field spares (24)", C_CORAL),
        ("operators → audit_ledger", "RBAC accounts + SHA-256 prev_hash/entry_hash", C_INK),
    ]
    for ei, (etbl, edesc, ecol) in enumerate(erd_groups):
        ex = 0.75 + ei * 3.00
        add_card(s6, ex, 6.02, 2.84, 0.90, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.10, accent_top=ecol)
        add_text(s6, ex + 0.14, 6.22, 2.56, 0.24, etbl, size=10.5, bold=True, color=ecol)
        add_text(s6, ex + 0.14, 6.47, 2.56, 0.36, edesc, size=9.5, color=C_MUTED, line_spacing=1.10)

    add_footer(s6, 6, "Supabase PostgreSQL 17.1 Schema · Crow's Foot 1:0..N Relationships & RLS Policies")

    # -----------------------------------------------------------------
    # SLIDE 7: 100M GEOFENCE & GPS TOLERANCE (在一百米，误差 · EZorder Market Validation Split)
    # -----------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    set_bg_image(s7, bg["paper_teal"])
    add_eyebrow_title(s7, "100m Geofence & GPS Tolerance · 在一百米，误差", "Why 100m? Absorbing riverbank GPS drift while blocking spoofing.", headline_size=26)

    # Left: Real Leaflet Geofence Map Screenshot
    add_image_fitted(s7, REAL_DIR / "real_15_hq_map.png", 0.75, 1.62, 6.10, 5.16, with_frame=True, border_rgb=C_TEAL)

    # Right: Big Formula Callout + 3 Clear Explanations (generous height, zero text overflow)
    add_card(s7, 7.15, 1.62, 5.42, 1.24, fill_rgb=C_DARK_CANVAS, border_rgb=C_TEAL, radius=0.07)
    add_text(s7, 7.40, 1.78, 2.25, 0.85, "≤ 100m", size=40, bold=True, color=C_AQUA, font_name=FONT_HEAD)
    add_text(s7, 9.70, 1.80, 2.68, 0.28, "Haversine Distance Rule", size=14, bold=True, color=C_WHITE)
    add_text(s7, 9.70, 2.12, 2.68, 0.64, "Within 100m → At Box (Unlock Vault)\nOver 100m → Off-Site (Reason Required)", size=11, color=RGBColor(200, 232, 232), line_spacing=1.20)

    geo_cards = [
        ("Real Riverbank GPS Drift (误差 ±5m–50m)", "Browser GPS under steel bridges, concrete railings & trees shows multipath error. A strict 10m radius falsely blocks on-site officers.", C_CORAL),
        ("Remote Check-In Spoof Prevention", "100m absorbs natural riverbank GPS jitter while decisively flagging off-site users (e.g. 19,303m away is blocked from PIN reveal).", C_TEAL),
        ("Physical + Software Dual Lock", "Inside 100m reveals the padlock PIN (60s auto-mask); outside 100m locks PIN unless HQ Admin approves or relaxes Strict Mode.", C_SKY),
    ]
    for gi, (gt, gd, gcol) in enumerate(geo_cards):
        gy = 3.04 + gi * 1.28
        add_card(s7, 7.15, gy, 5.42, 1.15, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.08)
        dot = s7.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.35), Inches(gy + 0.20), Inches(0.16), Inches(0.16))
        dot.fill.solid(); dot.fill.fore_color.rgb = gcol; dot.line.fill.background()
        add_text(s7, 7.62, gy + 0.13, 4.78, 0.28, gt, size=12.5, bold=True, color=C_INK)
        add_text(s7, 7.62, gy + 0.43, 4.78, 0.62, gd, size=10.5, color=C_MUTED, line_spacing=1.16)

    add_footer(s7, 7, "Verified in White-Box Boundary Tests (d < 100m, d = 100m, d > 100m) & Live Field Relocation")

    # -----------------------------------------------------------------
    # SLIDE 8: ACHIEVED DATA & METRICS (达成数据 · EZorder Slide 4 & 5 Style)
    # -----------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    set_bg_image(s8, bg["paper_warm"])
    add_eyebrow_title(s8, "Achieved Data & Field Results · 达成数据", "97.43% AI detection accuracy with zero false-murky alerts.")

    # Top 4 Big Stat Cards
    kpis = [
        ("97.43%", "YOLO11n mAP@50", "94.5% Precision · 96.9% Recall", C_TEAL),
        ("28.28 ms", "Inference Speed", "Down from 35.96 ms (21% faster)", C_SKY),
        ("0.0%", "False-Murky Error", "Down from 0.58% (173 CIE-Lab samples)", C_CORAL),
        ("71 Links", "SHA-256 Audit Chain", "82 logged events · 0 tamper breaks", C_INK),
    ]
    for ki, (num, lbl, sub, kcol) in enumerate(kpis):
        kx = 0.75 + ki * 3.00
        add_card(s8, kx, 1.85, 2.84, 1.82, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.08, accent_top=kcol)
        add_text(s8, kx + 0.18, 2.08, 2.48, 0.72, num, size=36, bold=True, color=kcol, font_name=FONT_HEAD)
        add_text(s8, kx + 0.18, 2.82, 2.48, 0.28, lbl, size=14, bold=True, color=C_INK)
        add_text(s8, kx + 0.18, 3.12, 2.48, 0.44, sub, size=11, color=C_MUTED, line_spacing=1.15)

    # Bottom Left: EZorder Slide 4-Style Clean Watercolor Horizontal Bars
    add_card(s8, 0.75, 3.88, 6.95, 2.95, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.06)
    add_text(s8, 1.00, 4.06, 6.45, 0.30, "SmartRiver-AI v2.0 Benchmark (456 Train · 48 Val · 175 Hard Negatives)", size=13, bold=True, color=C_INK)
    bars = [
        ("mAP@50 Accuracy", 0.9743, "97.43%", C_TEAL),
        ("Recall Rate", 0.9692, "96.92%", C_SKY),
        ("Precision Rate", 0.9450, "94.50%", C_TEAL_DARK),
        ("mAP@50-95 Strict IoU", 0.8004, "80.04%", C_CORAL),
    ]
    for bi, (blbl, bval, btxt, bcol) in enumerate(bars):
        by = 4.50 + bi * 0.54
        add_text(s8, 1.00, by + 0.04, 2.05, 0.30, blbl, size=11.5, bold=True, color=C_INK)
        track = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(3.10), Inches(by + 0.03), Inches(3.40), Inches(0.32))
        track.adjustments[0] = 0.4
        track.fill.solid(); track.fill.fore_color.rgb = C_MINT_LIGHT; track.line.fill.background()
        fill_b = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(3.10), Inches(by + 0.03), Inches(3.40 * bval), Inches(0.32))
        fill_b.adjustments[0] = 0.4
        fill_b.fill.solid(); fill_b.fill.fore_color.rgb = bcol; fill_b.line.fill.background()
        add_text(s8, 6.62, by + 0.04, 0.88, 0.30, btxt, size=12, bold=True, color=bcol, align=PP_ALIGN.RIGHT)

    # Bottom Right: Two-River Field Verification Card
    add_card(s8, 7.92, 3.88, 4.65, 2.95, fill_rgb=C_CARD, border_rgb=C_CARD_BORDER, radius=0.06, accent_top=C_TEAL)
    add_text(s8, 8.18, 4.14, 4.15, 0.30, "Verified Across 2 Johor Rivers", size=15, bold=True, color=C_INK)
    sites = [
        ("Site A · Sungai Johor (Kota Tinggi Bridge)", "Verified off-grid 18V solar + 12V SLA battery, continuous ESP32 telemetry & padlock vault audit."),
        ("Site B · Sungai Skudai (1.53429°N, 103.68179°E)", "Verified 1-tap Leaflet 100m GPS relocation, live floating debris alerts & auto reverse-geocoding."),
    ]
    for si, (st, sd) in enumerate(sites):
        sy = 4.58 + si * 1.06
        add_card(s8, 8.18, sy, 4.15, 0.92, fill_rgb=C_SOFT_CREAM, border_rgb=C_CARD_BORDER, radius=0.10)
        add_text(s8, 8.34, sy + 0.10, 3.85, 0.25, st, size=11.5, bold=True, color=C_TEAL_DARK)
        add_text(s8, 8.34, sy + 0.36, 3.85, 0.48, sd, size=10.5, color=C_MUTED, line_spacing=1.14)

    add_footer(s8, 8, "Clean-Negative Benchmark: Legacy FP 6 → 1 · Live Warehouse Stock: 43 HQ / 24 Toolboxes")

    # -----------------------------------------------------------------
    # SLIDE 9: LIVE SYSTEM DEMO (DEMO · EZorder Slide 8 Dark Deep Ink Canvas)
    # -----------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    set_bg_image(s9, bg["dark_ink"])
    add_eyebrow_title(s9, "Live Demo Walkthrough · 现场演示", "Detect. Dispatch. Unlock. Verify.", dark=True)

    # Left: 4-Step Interactive Demo Sequence
    demo_steps = [
        ("1", "Auto Alert & CCTV Proof", "NODE-01 catches gas, dust or floating debris and opens Critical Work Order."),
        ("2", "100m GPS Geofence Check-In", "Field worker arrives on site; Leaflet map confirms distance ≤ 100m."),
        ("3", "Vault Unlock & 5/5 Ronda", "Geofenced PIN unlocks 3-dial padlock; OSHA & sensor checks uploaded with photos."),
        ("4", "SHA-256 Chain & PDF Dossier", "HQ exports tamper-evident compliance PDF with verified CCTV & site photos."),
    ]
    for di, (dnum, dtitle, ddesc) in enumerate(demo_steps):
        dy = 1.92 + di * 1.08
        add_pill(s9, 0.78, dy + 0.06, 0.38, 0.38, dnum, fill_rgb=C_TEAL, text_rgb=C_WHITE, size=13)
        add_text(s9, 1.32, dy + 0.02, 3.65, 0.28, dtitle, size=14.5, bold=True, color=C_WHITE)
        add_text(s9, 1.32, dy + 0.32, 3.65, 0.54, ddesc, size=11.5, color=RGBColor(186, 218, 222), line_spacing=1.16)

    add_pill(s9, 0.78, 6.26, 4.10, 0.42, "LIVE APP · smartriver-command.vercel.app", fill_rgb=RGBColor(19, 58, 70), text_rgb=C_AQUA, size=12, border_rgb=C_AQUA)

    # Right: Clean Collage of Real HQ + Mobile Vault + Ronda + Evidence Report
    add_image_fitted(s9, CAP_DIR / "01_dashboard.png", 5.20, 1.80, 4.50, 2.75, with_frame=True, border_rgb=C_AQUA)
    add_image_fitted(s9, CAP_DIR / "08_reports.png", 5.20, 4.68, 4.50, 2.15, with_frame=True, border_rgb=C_TEAL)
    add_image_fitted(s9, REAL_DIR / "real_16_worker_vault.png", 9.88, 1.80, 1.36, 4.95, with_frame=True, border_rgb=C_AQUA)
    add_image_fitted(s9, REAL_DIR / "real_17_worker_stock.png", 11.34, 1.80, 1.36, 4.95, with_frame=True, border_rgb=C_TEAL)

    add_footer(s9, 9, "Includes 84s 5-Act Person-Drama Commercial: SmartRiver_Command_Drama_Commercial_4K.mp4", dark=True)

    # -----------------------------------------------------------------
    # SLIDE 10: THANK YOU & Q&A (EZorder Slide 14+15 Heartfelt Closer)
    # -----------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    set_bg_image(s10, bg["dark_ink"])
    for diam, op_col in [(5.2, RGBColor(20, 74, 88)), (4.4, RGBColor(18, 96, 104))]:
        c = s10.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.1 - diam / 2), Inches(3.85 - diam / 2), Inches(diam), Inches(diam))
        c.fill.background(); c.line.color.rgb = op_col; c.line.width = Pt(1.8)
    s10.shapes.add_picture(str(sungai_johor_circle), Inches(8.15), Inches(1.90), Inches(3.9), Inches(3.9))

    add_text(s10, 0.80, 1.10, 6.8, 0.30, "THANK YOU · Q&A", size=12, bold=True, color=C_AQUA)
    add_text(s10, 0.80, 1.58, 7.0, 1.45, "Every river monitored.\nZero blind patrols.", size=44, bold=True, color=C_WHITE, font_name=FONT_HEAD, line_spacing=1.08)
    add_text(s10, 0.80, 3.25, 6.8, 0.55, "不只是传感器与代码，\n更是守护每一条河流的实时防线。", size=21, bold=True, color=C_AQUA, font_name=FONT_CJK, line_spacing=1.25)

    add_card(s10, 0.80, 4.22, 6.95, 2.08, fill_rgb=RGBColor(18, 50, 62), border_rgb=C_TEAL, radius=0.07)
    add_text(s10, 1.05, 4.38, 6.45, 0.26, "PROJECT TEAM & ACKNOWLEDGMENTS", size=10, bold=True, color=C_AQUA)
    add_text(s10, 1.05, 4.70, 6.45, 0.28, "Presenters: Law Hong Yik  ·  Tan Chun Kiat", size=14, bold=True, color=C_WHITE)
    add_text(s10, 1.05, 5.04, 6.45, 0.28, "Supervisor: Ts. So Yong Quay  (Faculty of Engineering & IT, SUC)", size=12, color=RGBColor(200, 232, 234))
    add_text(s10, 1.05, 5.38, 6.45, 0.44, "Special Thanks: Mother (Project Advisor) · Father (Financial Sponsor) · Cousin (Electrical Engineering Advisor)", size=11, color=RGBColor(175, 214, 218), line_spacing=1.16)
    add_text(s10, 1.05, 5.88, 6.45, 0.28, "Live Deployment: smartriver-command.vercel.app  ·  Sungai Johor & Skudai", size=11.5, bold=True, color=C_AQUA)

    add_footer(s10, 10, "SmartRiver Command · Predictive River Surveillance", dark=True)

    OUT_DESKTOP.parent.mkdir(parents=True, exist_ok=True)
    OUT_FYP2.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_DESKTOP))
    shutil.copy2(OUT_DESKTOP, OUT_FYP2)
    print(f"DONE! Saved Watercolor Pitch Deck -> {OUT_DESKTOP} & {OUT_FYP2}")


if __name__ == "__main__":
    build_deck()
