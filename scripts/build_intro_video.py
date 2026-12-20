"""
SmartRiver Command — Product Introduction Video Generator ("From App to Product")
Remake featuring human voiceover narration (edge-tts + Windows SAPI fallback),
upbeat 108 BPM rhythmic tech-corporate BGM with automatic voice ducking,
first-person field operator usage footage, and synced lower-third captions.
Renders 1280x720 @ 30fps H.264 + AAC MP4 from real media in Downloads\\fyp2.
"""

from __future__ import annotations

import asyncio
import math
import subprocess
import tempfile
import textwrap
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
OUT_PATH = SRC_DIR / "SmartRiver_Product_Intro_Narrated_BGM.mp4"

W, H = 1280, 720
FPS = 30
SR = 44100
XFADE_FRAMES = 14  # ~0.47s smooth crossfade
VOICE_NAME = "en-US-AndrewNeural"
VOICE_RATE = "+3%"


def _find_font(bold: bool = False) -> str:
    win_fonts = Path(r"C:\Windows\Fonts")
    cands = (
        ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    )
    for fn in cands:
        p = win_fonts / fn
        if p.exists():
            return str(p)
    return ""


FONT_BOLD_PATH = _find_font(bold=True)
FONT_REG_PATH = _find_font(bold=False)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = FONT_BOLD_PATH if bold else FONT_REG_PATH
    if p:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def cover_resize(img: np.ndarray, tw: int, th: int, zoom: float = 1.0) -> np.ndarray:
    """Resize/crop to cover (tw, th) cleanly with optional center zoom."""
    ih, iw = img.shape[:2]
    scale = max(tw / iw, th / ih) * zoom
    nw, nh = max(tw, int(round(iw * scale))), max(th, int(round(ih * scale)))
    rs = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
    return rs[y0 : y0 + th, x0 : x0 + tw].copy()


def make_glass_backdrop(img_bgr: np.ndarray, darken: float = 0.36) -> Image.Image:
    """Create a dark-teal moody blurred 1280x720 PIL RGBA backdrop from any source frame."""
    bg = cover_resize(img_bgr, W, H, zoom=1.08)
    bg = cv2.GaussianBlur(bg, (51, 51), 0)
    tint = np.full_like(bg, (32, 21, 11))  # BGR for deep #0B1520
    bg = cv2.addWeighted(bg, darken, tint, 1.0 - darken, 0)
    rgb = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb).convert("RGBA")


def paste_rounded_card(
    canvas: Image.Image,
    src_bgr: np.ndarray,
    box: tuple[int, int, int, int],
    radius: int = 20,
    border_rgba: tuple[int, int, int, int] = (45, 212, 191, 120),
    border_w: int = 2,
    cover: bool = True,
) -> None:
    """Resize src_bgr cleanly into box (x0, y0, x1, y1) with rounded corners & shadow."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if cover:
        fitted = cover_resize(src_bgr, bw, bh, zoom=1.0)
    else:
        ih, iw = src_bgr.shape[:2]
        sc = min(bw / iw, bh / ih)
        nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
        rs = cv2.resize(src_bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LINEAR)
        fitted = np.full((bh, bw, 3), (245, 248, 250), dtype=np.uint8)
        ox, oy = (bw - nw) // 2, (bh - nh) // 2
        fitted[oy : oy + nh, ox : ox + nw] = rs

    rgb = cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)
    tile = Image.fromarray(rgb).convert("RGBA")

    mask = Image.new("L", (bw, bh), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)

    shadow = Image.new("RGBA", (bw + 24, bh + 24), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle((12, 14, bw + 11, bh + 13), radius=radius + 2, fill=(0, 0, 0, 120))
    canvas.alpha_composite(shadow, (x0 - 12, y0 - 8))

    canvas.paste(tile, (x0, y0), mask)
    if border_w > 0:
        bdraw = ImageDraw.Draw(canvas)
        bdraw.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=border_rgba, width=border_w)


def draw_lower_third(
    canvas: Image.Image,
    badge: str,
    title: str,
    caption: str,
    step_pill: str = "",
) -> None:
    """Draw a crisp translucent lower-third bar with step pill and synced narration caption."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bar_box = (36, H - 116, W - 36, H - 18)
    draw.rounded_rectangle(bar_box, radius=16, fill=(10, 18, 28, 224), outline=(45, 212, 191, 105), width=2)
    draw.rounded_rectangle((48, H - 103, 54, H - 31), radius=3, fill=(20, 184, 166, 255))

    f_badge = font(13, bold=True)
    f_title = font(21, bold=True)
    f_cap = font(15, bold=False)
    f_pill = font(13, bold=True)

    draw.text((68, H - 106), badge.upper(), font=f_badge, fill=(45, 212, 191, 255))
    draw.text((68, H - 88), title, font=f_title, fill=(248, 250, 252, 255))

    if step_pill:
        pill_box = (W - 186, H - 107, W - 52, H - 81)
        draw.rounded_rectangle(pill_box, radius=12, fill=(13, 148, 136, 95), outline=(45, 212, 191, 195), width=1)
        draw.text((W - 119, H - 94), step_pill.upper(), font=f_pill, fill=(153, 246, 228, 255), anchor="mm")

    lines = textwrap.wrap(caption, width=106)[:2]
    cy = H - 60
    for ln in lines:
        draw.text((68, cy), ln, font=f_cap, fill=(226, 232, 240, 245))
        cy += 18

    canvas.alpha_composite(overlay)


def draw_info_panel(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    kicker: str,
    heading: str,
    bullets: list[tuple[str, str]],
    side_photo: np.ndarray | None = None,
    side_photo_label: str = "FIELD OPERATION",
) -> None:
    """Draw dark-teal glass feature panel, optionally pairing bullets with a secondary field photo."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=22, fill=(12, 22, 34, 224), outline=(45, 212, 191, 105), width=2)

    f_kicker = font(15, bold=True)
    f_head = font(30, bold=True)
    f_b_title = font(19, bold=True)
    f_b_desc = font(15, bold=False)

    draw.rounded_rectangle((x0 + 28, y0 + 22, x0 + 300, y0 + 50), radius=14, fill=(13, 148, 136, 70), outline=(45, 212, 191, 165), width=1)
    draw.text((x0 + 42, y0 + 27), kicker.upper(), font=f_kicker, fill=(94, 234, 212, 255))
    draw.text((x0 + 28, y0 + 62), heading, font=f_head, fill=(255, 255, 255, 255))

    if side_photo is not None:
        # Left column bullets, right column field setup photo
        bx1 = x0 + 448
        cy = y0 + 122
        for b_title, b_desc in bullets[:3]:
            draw.rounded_rectangle((x0 + 28, cy, bx1, cy + 94), radius=14, fill=(20, 33, 48, 215), outline=(51, 65, 85, 165), width=1)
            draw.ellipse((x0 + 42, cy + 17, x0 + 54, cy + 29), fill=(45, 212, 191, 255))
            draw.text((x0 + 64, cy + 11), b_title, font=f_b_title, fill=(241, 245, 249, 255))
            wrapped = textwrap.wrap(b_desc, width=40)[:2]
            dy = cy + 40
            for wln in wrapped:
                draw.text((x0 + 64, dy), wln, font=f_b_desc, fill=(148, 163, 184, 255))
                dy += 20
            cy += 108
        canvas.alpha_composite(overlay)

        photo_box = (bx1 + 18, y0 + 122, x1 - 24, y1 - 26)
        paste_rounded_card(canvas, side_photo, photo_box, radius=16, border_rgba=(45, 212, 191, 150), border_w=2, cover=True)
        lbl_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lbl_ov)
        ld.rounded_rectangle((photo_box[0] + 10, photo_box[3] - 34, photo_box[2] - 10, photo_box[3] - 10), radius=8, fill=(10, 18, 28, 215))
        ld.text(((photo_box[0] + photo_box[2]) // 2, photo_box[3] - 22), side_photo_label, font=font(13, bold=True), fill=(94, 234, 212, 255), anchor="mm")
        canvas.alpha_composite(lbl_ov)
    else:
        cy = y0 + 120
        for b_title, b_desc in bullets:
            draw.rounded_rectangle((x0 + 28, cy, x1 - 28, cy + 84), radius=14, fill=(20, 33, 48, 215), outline=(51, 65, 85, 165), width=1)
            draw.ellipse((x0 + 44, cy + 19, x0 + 56, cy + 31), fill=(45, 212, 191, 255))
            draw.text((x0 + 68, cy + 12), b_title, font=f_b_title, fill=(241, 245, 249, 255))
            draw.text((x0 + 68, cy + 44), b_desc, font=f_b_desc, fill=(148, 163, 184, 255))
            cy += 98
        canvas.alpha_composite(overlay)


def read_video_frames(path: Path, t_start: float, duration: float, out_count: int, crop_fn=None) -> list[np.ndarray]:
    """Seek once to t_start and read sequentially for fast frame extraction."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    start_idx = min(total - 1, max(0, int(round(t_start * fps))))
    end_idx = min(total - 1, max(start_idx + 1, int(round((t_start + duration) * fps))))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_idx)

    seq: list[np.ndarray] = []
    for _ in range(end_idx - start_idx + 1):
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        if crop_fn is not None:
            fr = crop_fn(fr)
        seq.append(fr)
    cap.release()
    if not seq:
        seq = [np.zeros((720, 1280, 3), dtype=np.uint8)]

    frames: list[np.ndarray] = []
    for i in range(out_count):
        idx = min(len(seq) - 1, int((i / max(1, out_count)) * len(seq)))
        frames.append(seq[idx])
    return frames


def crop_desktop_browser(fr: np.ndarray) -> np.ndarray:
    """Strip Chrome tabs/address bar (top 82px) & Windows taskbar (bottom 48px) from 1918x1078."""
    return fr[82:-48, 0:-1].copy()


def to_bgr(pil_rgba: Image.Image) -> np.ndarray:
    rgb = np.array(pil_rgba.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def build_intro_outro_scene(
    img_path: Path,
    n_frames: int,
    is_outro: bool,
    caption: str,
) -> list[np.ndarray]:
    raw = cv2.imread(str(img_path))
    frames: list[np.ndarray] = []
    f_badge = font(17, bold=True)
    f_h1 = font(60 if not is_outro else 54, bold=True)
    f_sub = font(24, bold=False)
    f_url = font(20, bold=True)
    f_cap = font(16, bold=False)

    for i in range(n_frames):
        t = i / max(1, n_frames - 1)
        zoom = 1.0 + (0.08 * t if not is_outro else 0.06 * (1.0 - t))
        bg = cover_resize(raw, W, H, zoom=zoom)
        dark = np.full_like(bg, (28, 18, 10))
        bg = cv2.addWeighted(bg, 0.42, dark, 0.58, 0)
        canvas = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert("RGBA")
        draw = ImageDraw.Draw(canvas)

        card_box = (120, 118, W - 120, H - 156)
        draw.rounded_rectangle(card_box, radius=28, fill=(10, 18, 28, 200), outline=(45, 212, 191, 135), width=2)

        badge_txt = "IOT + AI RIVER SURVEILLANCE SYSTEM" if not is_outro else "READY FOR RIVERBANK DEPLOYMENT"
        draw.rounded_rectangle((W // 2 - 220, 152, W // 2 + 220, 188), radius=18, fill=(13, 148, 136, 95), outline=(45, 212, 191, 190), width=1)
        draw.text((W // 2, 170), badge_txt, font=f_badge, fill=(94, 234, 212, 255), anchor="mm")

        draw.text((W // 2, 260), "SmartRiver Command", font=f_h1, fill=(255, 255, 255, 255), anchor="mm")
        sub_txt = (
            "How to Monitor Any Riverbank: Live App to Off-Grid Solar Hardware"
            if not is_outro
            else "Live Sensors  ·  YOLO11n Debris AI  ·  Solar Edge Box  ·  Padlock Vault"
        )
        draw.text((W // 2, 338), sub_txt, font=f_sub, fill=(226, 232, 240, 245), anchor="mm")

        if is_outro:
            draw.rounded_rectangle((W // 2 - 210, 404, W // 2 + 210, 452), radius=14, fill=(13, 148, 136, 235))
            draw.text((W // 2, 428), "smartriver-command.vercel.app", font=f_url, fill=(255, 255, 255, 255), anchor="mm")
        else:
            draw.text((W // 2, 424), "User Guide Walkthrough  ·  Step-by-Step App & Field Operation", font=f_url, fill=(45, 212, 191, 255), anchor="mm")

        # Bottom narrator caption pill
        draw.rounded_rectangle((96, H - 110, W - 96, H - 30), radius=16, fill=(10, 18, 28, 215), outline=(45, 212, 191, 90), width=1)
        lines = textwrap.wrap(caption, width=96)[:2]
        cy = H - 84 if len(lines) == 2 else H - 70
        for ln in lines:
            draw.text((W // 2, cy), ln, font=f_cap, fill=(226, 232, 240, 245), anchor="mm")
            cy += 22

        frames.append(to_bgr(canvas))
    return frames


def build_desktop_app_scene(
    vid_path: Path,
    t_start: float,
    n_frames: int,
    badge: str,
    title: str,
    caption: str,
    step_pill: str,
) -> list[np.ndarray]:
    dur_s = min(12.0, max(4.0, n_frames / FPS))
    raw_frames = read_video_frames(vid_path, t_start, dur_s, n_frames, crop_fn=crop_desktop_browser)
    out: list[np.ndarray] = []
    base_bg = make_glass_backdrop(raw_frames[0], darken=0.22)
    draw_lower_third(base_bg, badge, title, caption, step_pill=step_pill)
    for fr in raw_frames:
        canvas = base_bg.copy()
        paste_rounded_card(canvas, fr, (60, 20, W - 60, H - 134), radius=18, border_rgba=(56, 189, 248, 110), border_w=2, cover=False)
        out.append(to_bgr(canvas))
    return out


def build_mobile_showcase_scene(n_frames: int, caption: str) -> list[np.ndarray]:
    # Clean smartriver window ONLY: t=2.0..5.6s (strictly excludes iOS Control Center)
    mob_vid = read_video_frames(SRC_DIR / "ScreenRecording_12-13-2026 11-43-24_1.mp4", 2.0, 3.6, 54)
    mob_loop = mob_vid + mob_vid[-2:0:-1]

    p_map = cv2.imread(str(SRC_DIR / "photo_14_2026-12-14_10-25-09.jpg"))
    p_task = cv2.imread(str(SRC_DIR / "photo_10_2026-12-14_10-25-09.jpg"))
    base_bg = make_glass_backdrop(cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg")), darken=0.24)
    draw_lower_third(
        base_bg,
        "02 · MOBILE PWA & FIELD OPERATIONS",
        "Works on iOS & Android — Track Maps, Relocate Pins & Inspect Alerts",
        caption,
        step_pill="STEP 2 OF 7",
    )
    f_lbl = font(14, bold=True)

    out: list[np.ndarray] = []
    for i in range(n_frames):
        canvas = base_bg.copy()
        bob_c = int(round(math.sin(i * 0.06) * 5))
        bob_s = int(round(math.cos(i * 0.06) * 4))
        c_fr = mob_loop[i % len(mob_loop)]

        paste_rounded_card(canvas, p_map, (115, 52 + bob_s, 365, 548 + bob_s), radius=24, border_rgba=(148, 163, 184, 140), cover=False)
        paste_rounded_card(canvas, p_task, (W - 365, 52 + bob_s, W - 115, 548 + bob_s), radius=24, border_rgba=(148, 163, 184, 140), cover=False)
        paste_rounded_card(canvas, c_fr, (W // 2 - 140, 32 + bob_c, W // 2 + 140, 568 + bob_c), radius=26, border_rgba=(45, 212, 191, 210), border_w=3, cover=False)

        draw = ImageDraw.Draw(canvas)
        for cx, cy, txt in [
            (240, 30 + bob_s, "LIVE GIS MAP & RELOCATE"),
            (W // 2, 14 + bob_c, "REAL-TIME TELEMETRY PWA"),
            (W - 240, 30 + bob_s, "AUTO TASK & CCTV PROOF"),
        ]:
            draw.rounded_rectangle((cx - 112, cy - 11, cx + 112, cy + 11), radius=10, fill=(10, 18, 28, 220), outline=(45, 212, 191, 130))
            draw.text((cx, cy), txt, font=f_lbl, fill=(94, 234, 212, 255), anchor="mm")

        out.append(to_bgr(canvas))
    return out


def build_portrait_hardware_scene(
    clips: list[tuple[Path, float, float, str]],
    target_frames: int,
    kicker: str,
    heading: str,
    bullets: list[tuple[str, str]],
    badge: str,
    title: str,
    caption: str,
    step_pill: str,
    side_photo_path: Path | None = None,
    side_photo_label: str = "FIELD OPERATION",
) -> list[np.ndarray]:
    """Compose portrait video/photo (left card) + right spec panel scaled proportionally to target_frames."""
    # Distribute target_frames proportionally to each clip's base duration
    base_durs = [max(0.5, d) for _, _, d, _ in clips]
    sum_d = sum(base_durs)
    counts = [max(1, int(round(target_frames * (d / sum_d)))) for d in base_durs]
    counts[-1] += target_frames - sum(counts)

    side_img = cv2.imread(str(side_photo_path)) if side_photo_path else None

    out: list[np.ndarray] = []
    for (kind_path, t_start, dur_s, media_type), cnt in zip(clips, counts):
        if cnt <= 0:
            continue
        if media_type == "video":
            src_frames = read_video_frames(kind_path, t_start, dur_s, cnt)
        else:
            raw_img = cv2.imread(str(kind_path))
            src_frames = [
                cover_resize(raw_img, raw_img.shape[1], raw_img.shape[0], zoom=1.0 + 0.05 * (k / max(1, cnt - 1)))
                for k in range(cnt)
            ]

        base_canvas = make_glass_backdrop(src_frames[0], darken=0.30)
        draw_info_panel(
            base_canvas,
            (452, 26, W - 52, H - 130),
            kicker,
            heading,
            bullets,
            side_photo=side_img,
            side_photo_label=side_photo_label,
        )
        draw_lower_third(base_canvas, badge, title, caption, step_pill=step_pill)

        for fr in src_frames:
            canvas = base_canvas.copy()
            paste_rounded_card(canvas, fr, (62, 26, 418, H - 130), radius=24, border_rgba=(45, 212, 191, 185), border_w=3, cover=True)
            out.append(to_bgr(canvas))
    return out[:target_frames]


def build_solar_station_scene(n_frames: int, caption: str) -> list[np.ndarray]:
    """Combine portrait pole installation (IMG_8876.mp4) + full-bleed Sungai Tiram pan (IMG_8878.mp4)."""
    n_left = int(round(n_frames * 0.45))
    n_right = n_frames - n_left
    part1 = build_portrait_hardware_scene(
        clips=[(SRC_DIR / "IMG_8876.mp4", 0.3, 4.5, "video")],
        target_frames=n_left,
        kicker="AUTONOMOUS DEPLOYMENT",
        heading="100% Off-Grid Solar",
        bullets=[
            ("High-Angle Solar Panel", "Charges 12V 7.2Ah battery cleanly without AC grid"),
            ("Zero-Drift Pipe Clamp", "Mounts onto riverside railings in under 10 minutes"),
            ("Elevated 4G Camera Mount", "Clear downward line-of-sight across the river surface"),
        ],
        badge="07 · OFF-GRID SOLAR STATION",
        title="Mount Anywhere on Riverbank Railings — Zero External Wiring",
        caption=caption,
        step_pill="STEP 7 OF 7",
    )
    raw_pan = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 6.8, n_right)
    part2: list[np.ndarray] = []
    for fr in raw_pan:
        fitted = cover_resize(fr, W, H, zoom=1.0)
        canvas = Image.fromarray(cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)).convert("RGBA")
        draw_lower_third(
            canvas,
            "07 · LIVE ON SUNGAI TIRAM",
            "Continuous 24/7 Solar Edge Telemetry & Optical AI",
            caption,
            step_pill="STEP 7 OF 7",
        )
        part2.append(to_bgr(canvas))
    return part1 + part2


def build_validation_and_outro_scene(n_frames: int, caption: str) -> list[np.ndarray]:
    """First ~55% shows real Sungai Tiram & Johor debris riverbank validation; closing ~45% shows Outro CTA."""
    n_outro = min(n_frames - 45, max(125, int(round(n_frames * 0.44))))
    n_field = n_frames - n_outro

    field_part = build_portrait_hardware_scene(
        clips=[
            (SRC_DIR / "IMG_8877.mp4", 0.8, 3.6, "video"),
            (SRC_DIR / "IMG_8892.mp4", 0.6, 3.6, "video"),
        ],
        target_frames=n_field,
        kicker="FIELD TESTED IN JOHOR",
        heading="Real Riverbank Results",
        bullets=[
            ("Sg. Tiram Bridge Sector", "Baseline monitoring, bridge glare & railing calibration"),
            ("Johor River Debris Sites", "Tested directly over live floating plastic & trash mats"),
            ("Instant Compliance Action", "Turns live sensor & AI alerts into rapid field cleanup"),
        ],
        badge="REAL FIELD VALIDATION",
        title="Proven Across Sungai Tiram & Johor Bahru Riverbanks",
        caption=caption,
        step_pill="SUMMARY",
    )
    outro_part = build_intro_outro_scene(
        SRC_DIR / "photo_3_2026-12-14_10-25-09.jpg",
        n_frames=n_outro,
        is_outro=True,
        caption=caption,
    )
    return field_part + outro_part


@dataclass
class SceneSpec:
    id: str
    narration: str
    caption: str
    min_dur_s: float


def _tts_edge_to_mp3(text: str, mp3_path: Path) -> None:
    import edge_tts

    async def _run() -> None:
        comm = edge_tts.Communicate(text, VOICE_NAME, rate=VOICE_RATE)
        await comm.save(str(mp3_path))

    asyncio.run(_run())


def _tts_sapi_to_wav(text: str, wav_path: Path) -> None:
    safe_txt = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 1; "
        f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
        f"$s.Speak('{safe_txt}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _decode_to_stereo_f64(ffmpeg_exe: str, src_audio: Path, tmp_dir: Path, tag: str) -> np.ndarray:
    pcm_wav = tmp_dir / f"{tag}_44k.wav"
    subprocess.run(
        [ffmpeg_exe, "-y", "-i", str(src_audio), "-ar", str(SR), "-ac", "2", "-acodec", "pcm_s16le", str(pcm_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with wave.open(str(pcm_wav), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32767.0
    stereo = arr.reshape(-1, 2)
    # Trim leading/trailing silence (< -46 dB) while leaving 40ms tail cushion
    amp = np.max(np.abs(stereo), axis=1)
    nz = np.where(amp > 0.005)[0]
    if len(nz) > 0:
        pad = int(0.04 * SR)
        i0 = max(0, int(nz[0]) - pad)
        i1 = min(len(stereo), int(nz[-1]) + pad)
        stereo = stereo[i0:i1]
    # Consistent speech loudness per clip (~0.19 RMS, clipped safely < 0.88)
    rms = float(np.sqrt(np.mean(stereo**2)))
    if rms > 1e-5:
        gain = min(0.88 / max(1e-5, float(np.max(np.abs(stereo)))), 0.19 / rms)
        stereo = stereo * gain
    return stereo


def generate_voiceovers(specs: list[SceneSpec], ffmpeg_exe: str, tmp_dir: Path) -> list[np.ndarray]:
    clips: list[np.ndarray] = []
    edge_failed = False
    for idx, sp in enumerate(specs):
        tag = f"vo_{idx:02d}_{sp.id}"
        mp3_p = tmp_dir / f"{tag}.mp3"
        last_exc: Exception | None = None
        audio: np.ndarray | None = None
        for attempt in range(1, 4):
            try:
                _tts_edge_to_mp3(sp.narration, mp3_p)
                audio = _decode_to_stereo_f64(ffmpeg_exe, mp3_p, tmp_dir, tag)
                break
            except Exception as exc:
                last_exc = exc
                print(f"    edge-tts attempt {attempt}/3 failed for {sp.id} ({exc}); retrying...")
                time.sleep(1.5 * attempt)
        if audio is None:
            print(f"    edge-tts exhausted retries ({last_exc}); regenerating all clips consistently with Windows SAPI...")
            edge_failed = True
            break
        clips.append(audio)
        print(f"    VO [{idx+1}/{len(specs)}] {sp.id}: {len(audio)/SR:.2f}s (edge-tts)")

    if edge_failed:
        clips.clear()
        for idx, sp in enumerate(specs):
            tag = f"vo_{idx:02d}_{sp.id}"
            raw_wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(sp.narration, raw_wav_p)
            audio = _decode_to_stereo_f64(ffmpeg_exe, raw_wav_p, tmp_dir, tag)
            clips.append(audio)
            print(f"    VO [{idx+1}/{len(specs)}] {sp.id}: {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_upbeat_bgm(total_sec: float) -> np.ndarray:
    """Synthesize a crisp 108 BPM upbeat tech-corporate soundtrack (44.1kHz stereo float64)."""
    n_samples = int(round((total_sec + 0.5) * SR))
    t = np.linspace(0.0, n_samples / SR, n_samples, endpoint=False)

    bpm = 108.0
    beat_s = 60.0 / bpm          # 0.5556s per quarter beat
    eighth_s = beat_s * 0.5      # 0.2778s per eighth note
    chord_len = beat_s * 4.0     # 1 bar (4 beats) per chord

    chords = [
        [261.63, 329.63, 392.00, 493.88, 587.33],  # Cmaj9
        [220.00, 261.63, 329.63, 392.00, 493.88],  # Am9
        [174.61, 220.00, 261.63, 329.63, 392.00],  # Fmaj9
        [196.00, 246.94, 293.66, 329.63, 440.00],  # G6
    ]
    arp_pattern = [0, 2, 1, 3, 4, 2, 1, 2]  # 8 eighth-notes per bar

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    num_bars = int(math.ceil((total_sec + 0.5) / chord_len))
    for ci in range(num_bars):
        c_freqs = chords[ci % len(chords)]
        i0 = int(round(ci * chord_len * SR))
        i1 = min(n_samples, int(round((ci + 1) * chord_len * SR)))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - ci * chord_len

        # 1. Warm stereo pad bed
        pad_env = np.sin(np.pi * np.clip(seg_t / chord_len, 0.0, 1.0)) ** 0.45
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.16 / (1.0 + fi * 0.28)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.22) * seg_t + fi * 0.6)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.22) * seg_t + fi * 1.1)

        # 2. Rhythmic warm bass on beats 1, 2.5, 3
        bass_f = c_freqs[0] * 0.5
        bass = np.zeros_like(seg_t)
        for b_start in [0.0, 1.5 * beat_s, 2.0 * beat_s, 3.5 * beat_s]:
            mask = seg_t >= b_start
            dt = seg_t[mask] - b_start
            env_b = np.exp(-dt * 4.5) * (1.0 - np.exp(-dt * 120.0))
            bass[mask] += 0.28 * (np.sin(2.0 * np.pi * bass_f * dt) + 0.35 * np.sin(2.0 * np.pi * bass_f * 2.0 * dt)) * env_b

        left[i0:i1] += sig_l * pad_env + bass
        right[i0:i1] += sig_r * pad_env + bass

        # 3. Clean electric-piano/marimba arpeggiated pluck on every eighth note
        for ei in range(8):
            e_t0 = ei * eighth_s
            p_i0 = i0 + int(round(e_t0 * SR))
            p_i1 = min(n_samples, p_i0 + int(round(0.45 * SR)))
            if p_i1 <= p_i0:
                continue
            dt = np.linspace(0.0, (p_i1 - p_i0) / SR, p_i1 - p_i0, endpoint=False)
            note_f = c_freqs[arp_pattern[ei] % len(c_freqs)]
            pluck_env = np.exp(-dt * 10.5) * (1.0 - np.exp(-dt * 260.0))
            tone = (
                0.22 * np.sin(2.0 * np.pi * note_f * dt)
                + 0.08 * np.sin(2.0 * np.pi * (note_f * 2.0) * dt)
            ) * pluck_env
            pan_l = 0.85 if ei % 2 == 0 else 1.15
            pan_r = 1.15 if ei % 2 == 0 else 0.85
            left[p_i0:p_i1] += tone * pan_l
            right[p_i0:p_i1] += tone * pan_r

    # 4. Soft electronic kick (beats 1 & 3) + light airy shaker (off-beat 8ths)
    rng = np.random.default_rng(42)
    total_beats = int(math.ceil((total_sec + 0.5) / beat_s))
    for bi in range(total_beats):
        bt0 = int(round(bi * beat_s * SR))
        if bi % 2 == 0:  # Kick on beats 1 & 3
            k_len = min(n_samples - bt0, int(0.16 * SR))
            if k_len > 10:
                dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
                f_sweep = 48.0 + 75.0 * np.exp(-dt * 38.0)
                phase = 2.0 * np.pi * np.cumsum(f_sweep) / SR
                kick = 0.34 * np.sin(phase) * np.exp(-dt * 22.0) * (1.0 - np.exp(-dt * 400.0))
                left[bt0 : bt0 + k_len] += kick
                right[bt0 : bt0 + k_len] += kick

        # Soft off-beat shaker pulse (+ half beat)
        sh_t0 = bt0 + int(round(eighth_s * SR))
        s_len = min(max(0, n_samples - sh_t0), int(0.055 * SR))
        if s_len > 10:
            dt = np.linspace(0.0, s_len / SR, s_len, endpoint=False)
            noise = rng.standard_normal(s_len)
            # Quick 1-pole high-pass difference for silky crispness
            hp = np.diff(noise, prepend=noise[0])
            shaker = 0.048 * hp * np.exp(-dt * 65.0)
            left[sh_t0 : sh_t0 + s_len] += shaker
            right[sh_t0 : sh_t0 + s_len] += shaker

    stereo = np.stack([left, right], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    return stereo / peak


def mix_voiceover_and_bgm(
    bgm: np.ndarray,
    vo_clips: list[np.ndarray],
    scene_start_frames: list[int],
    out_wav: Path,
) -> None:
    """Place voiceovers on exact timeline beats and mix with smoothed RMS ducking on BGM."""
    n_samples = len(bgm)
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)

    for idx, (clip, sf) in enumerate(zip(vo_clips, scene_start_frames)):
        offset_s = 0.45 if idx == 0 else 0.40
        i0 = int(round((sf / FPS + offset_s) * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]

    # Compute smooth voiceover activity envelope (260ms centered moving average in O(N))
    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.26 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.055, 0.0, 1.0)

    # BGM sits at 0.34 (-9.4dB) during music breaks, smoothly ducks to 0.13 (-17.7dB) during speech
    bgm_gain = 0.34 - (0.34 - 0.13) * speech_active
    bgm_scaled = bgm * bgm_gain[:, None]

    # Voice normalized cleanly at ~0.82 peak ceiling
    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.35, 0.80 / vo_peak)

    mixed = bgm_scaled + voice_scaled

    # Master fade-in (0.8s) and fade-out (2.5s)
    fi = min(n_samples, int(0.8 * SR))
    fo = min(n_samples, int(2.5 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    # Soft ceiling protection (< 0.90 to guarantee zero clipping)
    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    pcm = np.clip(mixed * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def render_scene(
    idx: int,
    sp: SceneSpec,
    n_frames: int,
) -> list[np.ndarray]:
    if idx == 0:
        return build_intro_outro_scene(
            SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg",
            n_frames=n_frames,
            is_outro=False,
            caption=sp.caption,
        )
    if idx == 1:
        return build_desktop_app_scene(
            SRC_DIR / "Screen Recording 2026-12-13 123518.mp4",
            t_start=130.0,
            n_frames=n_frames,
            badge="01 · HQ CENTRAL COMMAND",
            title="Open the HQ Dashboard — Real-Time Telemetry & 4G River Cam",
            caption=sp.caption,
            step_pill="STEP 1 OF 7",
        )
    if idx == 2:
        return build_mobile_showcase_scene(n_frames=n_frames, caption=sp.caption)
    if idx == 3:
        return build_desktop_app_scene(
            SRC_DIR / "Screen Recording 2026-12-13 154816.mp4",
            t_start=82.0,
            n_frames=n_frames,
            badge="03 · SMARTRIVER-AI v2.0 + 1-TAP RELOCATE",
            title="AI Detects Floating Debris & Dispatches Nearest Field Worker",
            caption=sp.caption,
            step_pill="STEP 3 OF 7",
        )
    if idx == 4:
        return build_portrait_hardware_scene(
            clips=[(SRC_DIR / "IMG_8868.mp4", 0.5, 13.5, "video")],
            target_frames=n_frames,
            kicker="HOW AN OPERATOR USES IT ON SITE",
            heading="Live Field Check Workflow",
            bullets=[
                ("1. Verify App on Riverbank", "Check live readings beside pole with laptop or PWA"),
                ("2. Inspect Open Solar Box", "Confirm ESP32, 12V battery & solar charge controller"),
                ("3. Check 4G Camera Angle", "Verify unobstructed view over water debris zone"),
            ],
            badge="04 · PERSON USING APP + HARDWARE",
            title="Real Field Operator Workflow — From App Screen to Riverbank Box",
            caption=sp.caption,
            step_pill="STEP 4 OF 7",
            side_photo_path=SRC_DIR / "photo_12_2026-12-14_10-25-09.jpg",
            side_photo_label="RIVERBANK LAPTOP + POLE STATION",
        )
    if idx == 5:
        return build_portrait_hardware_scene(
            clips=[
                (SRC_DIR / "IMG_8840.mp4", 0.2, 8.2, "video"),
                (SRC_DIR / "photo_5_2026-12-14_10-25-09.jpg", 0.0, 2.5, "image"),
            ],
            target_frames=n_frames,
            kicker="HARDWARE ARCHITECTURE",
            heading="Inside the Sensor Box",
            bullets=[
                ("ESP32-S Cloud Controller", "Streams sensor packets over 4G Wi-Fi every 2s"),
                ("3 Environmental Sensors", "DHT11 temp/humidity, MQ-2 gas & Sharp dust intake"),
                ("12V Solar Power & 4G Cam", "Solar charge controller + continuous RTSP river view"),
                ("IP65 Weatherproof Casing", "Sealed tropical enclosure with shielded airflow intake"),
            ],
            badge="05 · INSIDE THE SENSOR BOX",
            title="Modular IoT Sensing & 12V Solar Power Architecture",
            caption=sp.caption,
            step_pill="STEP 5 OF 7",
        )
    if idx == 6:
        return build_portrait_hardware_scene(
            clips=[
                (SRC_DIR / "IMG_8881.mp4", 0.2, 3.8, "video"),
                (SRC_DIR / "photo_1_2026-12-14_10-25-09.jpg", 0.0, 4.5, "image"),
            ],
            target_frames=n_frames,
            kicker="PHYSICAL + DIGITAL SECURITY",
            heading="Padlock Security Vault",
            bullets=[
                ("Geofence-Gated PIN Reveal", "Stand within 100m of box to unlock 3-digit PIN in app"),
                ("60s Auto-Mask & HQ Audit", "App hides PIN automatically & snaps CCTV proof photo"),
                ("Re-Lock & Scramble Check", "Confirm padlock closed & scrambled before closing job"),
            ],
            badge="06 · ANTI-TAMPER PADLOCK VAULT",
            title="GPS-Gated Enclosure Unlock & Physical Re-Lock Verification",
            caption=sp.caption,
            step_pill="STEP 6 OF 7",
        )
    if idx == 7:
        return build_solar_station_scene(n_frames=n_frames, caption=sp.caption)
    return build_validation_and_outro_scene(n_frames=n_frames, caption=sp.caption)


def main() -> None:
    print("Building SmartRiver Narrated + BGM Product Intro Video (App -> Field -> Hardware)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    specs = [
        SceneSpec(
            id="intro",
            narration="Welcome to SmartRiver Command. In the next minute, see how you use our live app and off-grid solar station to monitor riverbanks effortlessly.",
            caption="See how to go from the live SmartRiver app to the off-grid solar station in the field.",
            min_dur_s=5.0,
        ),
        SceneSpec(
            id="hq_app",
            narration="Step one: open the HQ Command Dashboard on your laptop or desktop. Check real-time temperature, humidity, gas, dust density, risk index, and your live 4G river camera in one view.",
            caption="Step 1: Monitor temperature, humidity, MQ-2 gas, dust, risk score & 4G RTSP video on HQ Dashboard.",
            min_dur_s=6.5,
        ),
        SceneSpec(
            id="mobile_pwa",
            narration="Step two: take SmartRiver on your phone anywhere along the river. Switch tabs to track the live GIS map, relocate a station pin in one tap, and inspect automated CCTV alert proof.",
            caption="Step 2: Open the Mobile PWA on the riverbank to track maps, relocate pins & review CCTV alerts.",
            min_dur_s=7.5,
        ),
        SceneSpec(
            id="ai_relocate",
            narration="Step three: let SmartRiver AI work for you. Our custom YOLO eleven model detects floating debris and water changes automatically, dispatching field tasks with live worker proximity.",
            caption="Step 3: YOLO11n river AI flags floating debris & dispatches tasks to the nearest field worker.",
            min_dur_s=7.0,
        ),
        SceneSpec(
            id="person_field",
            narration="Step four: out on site, an operator checks live telemetry right beside the riverbank pole, confirming ESP32 readings on their laptop while inspecting the open solar box and 4G camera angle.",
            caption="Step 4: Operator verifies live ESP32 readings on site beside the open solar box & 4G river camera.",
            min_dur_s=8.5,
        ),
        SceneSpec(
            id="hardware_inside",
            narration="Step five: inside the weatherproof enclosure, an ESP32 controller connects DHT eleven climate, MQ-2 gas, and optical dust sensors, powered continuously by a twelve-volt solar controller.",
            caption="Step 5: ESP32 links DHT11, MQ-2 gas & optical dust sensors inside the 12V solar-powered IP65 box.",
            min_dur_s=8.0,
        ),
        SceneSpec(
            id="padlock_vault",
            narration="Step six: to service the box, step within one hundred meters to verify GPS in the app, reveal the padlock PIN for sixty seconds, then confirm the lock is closed and scrambled.",
            caption="Step 6: Verify 100m GPS proximity to reveal PIN for 60s, service the box & confirm padlock re-lock.",
            min_dur_s=7.0,
        ),
        SceneSpec(
            id="solar_deploy",
            narration="Step seven: mount the solar station onto any riverbank railing in minutes. With solar power and 4G connectivity, SmartRiver runs twenty-four seven with zero external wiring.",
            caption="Step 7: Mount onto any riverbank railing in minutes — 24/7 solar power + 4G with zero external wiring.",
            min_dur_s=8.5,
        ),
        SceneSpec(
            id="outro",
            narration="Field-tested across Sungai Tiram and Johor Bahru riverbanks, SmartRiver Command turns live river data into rapid action. Visit smartriver-command dot vercel dot app to get started.",
            caption="Field-tested across Sungai Tiram & Johor Bahru. Get started at smartriver-command.vercel.app.",
            min_dur_s=9.5,
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmp_dir = Path(tmpdir_str)
        print("  [Audio 1/3] Generating voiceover clips...")
        vo_clips = generate_voiceovers(specs, ffmpeg_exe, tmp_dir)

        # Compute exact frame count & start offset per scene BEFORE streaming video
        n_frames_list: list[int] = []
        for sp, vo in zip(specs, vo_clips):
            dur = max(sp.min_dur_s, len(vo) / SR + 1.05)
            n_frames_list.append(max(XFADE_FRAMES + 15, int(round(dur * FPS))))

        scene_start_frames: list[int] = [0]
        for nf in n_frames_list[:-1]:
            scene_start_frames.append(scene_start_frames[-1] + nf - XFADE_FRAMES)
        total_frames = scene_start_frames[-1] + n_frames_list[-1]
        total_sec = total_frames / FPS
        print(f"  Planned timeline: {total_frames} frames ({total_sec:.2f}s @ {FPS}fps)")

        print("  [Audio 2/3] Synthesizing 108 BPM upbeat BGM & mixing with RMS ducking...")
        bgm = synthesize_upbeat_bgm(total_sec)
        final_wav = tmp_dir / "final_mix.wav"
        mix_voiceover_and_bgm(bgm, vo_clips, scene_start_frames, final_wav)

        print("  [Video 3/3] Streaming rendered scenes + mixed audio directly to FFmpeg...")
        cmd = [
            ffmpeg_exe,
            "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24",
            "-s", f"{W}x{H}",
            "-r", str(FPS),
            "-i", "-",
            "-i", str(final_wav),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "19",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(OUT_PATH),
        ]
        ff_log = tmp_dir / "ffmpeg.log"
        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None

            tail_buf: list[np.ndarray] = []
            written_frames = 0
            try:
                for idx, (sp, nf) in enumerate(zip(specs, n_frames_list)):
                    print(f"    Rendering scene {idx+1}/{len(specs)}: {sp.id} ({nf/FPS:.2f}s)...")
                    sc_frames = render_scene(idx, sp, nf)
                    if idx == 0:
                        to_write = sc_frames[:-XFADE_FRAMES]
                        tail_buf = sc_frames[-XFADE_FRAMES:]
                    else:
                        # Crossfade tail_buf with start of current scene
                        for k in range(XFADE_FRAMES):
                            a = (k + 1) / (XFADE_FRAMES + 1)
                            blended = cv2.addWeighted(tail_buf[k], 1.0 - a, sc_frames[k], a, 0.0)
                            proc.stdin.write(blended.tobytes())
                            written_frames += 1
                        if idx < len(specs) - 1:
                            to_write = sc_frames[XFADE_FRAMES:-XFADE_FRAMES]
                            tail_buf = sc_frames[-XFADE_FRAMES:]
                        else:
                            to_write = sc_frames[XFADE_FRAMES:]
                            tail_buf = []

                    for fr in to_write:
                        proc.stdin.write(fr.tobytes())
                        written_frames += 1

                proc.stdin.close()
                rc = proc.wait()
            except BrokenPipeError as exc:
                rc = proc.wait()
                log_txt = ff_log.read_text(errors="ignore")[-1500:]
                raise RuntimeError(f"FFmpeg pipe closed early (rc={rc}): {exc}\n{log_txt}") from exc

            if rc != 0:
                log_txt = ff_log.read_text(errors="ignore")[-1500:]
                raise RuntimeError(f"FFmpeg failed (rc={rc}):\n{log_txt}")

    sz_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    print(f"DONE! Created {OUT_PATH} ({sz_mb:.2f} MB, {written_frames / FPS:.2f}s, {written_frames} frames)")


if __name__ == "__main__":
    main()
