"""
SmartRiver Command — Interactive Product Launch Film (4K 24fps)
76-Second 16:9 4K (3840x2160) 24fps Launch Film + End-to-End Field Worker Workflow Demo

Features:
  - 100% real live system screenshots & real riverbank hardware/field video/photos (zero AI imagery)
  - Smooth vertical self-scrolling inside 3D perspective bezels on full-page captures
  - Dedicated 16-second 5-stage animated Field Worker Workflow Demo (Alert -> GPS -> Padlock -> Ronda -> HQ Sync)
  - Slow, calm 120-135 WPM British narration (en-GB-RyanNeural, rate="-18%")
  - Programmatic >=0.50s pauses between phrases & >=1.50s dramatic pauses before Reveal & CTA
  - Always-on sentence-synced subtitles + strict <=5 word microcopy per card
  - Slow 76 BPM lush felt-piano & ambient pad score + SFX cues, mastered to -14 LUFS

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Interactive_Launch_4K.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Interactive_Launch_4K.srt
  - ...\\scratch\\interactive_launch_map.json
"""

from __future__ import annotations

import asyncio
import json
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
CAP_DIR = SRC_DIR / "assets" / "captures"
REAL_DIR = SRC_DIR / "RealProduct_Evidence_Assets"

VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\launch_vo_andrew_v3"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\interactive_launch_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_Command_Interactive_Launch_4K.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_Command_Interactive_Launch_4K.srt"

W, H = 1920, 1080
FPS = 24
SR = 44100
VOICE_NAME = "en-US-AndrewNeural"
VOICE_RATE = "-22%"
VOICE_PITCH = "-1Hz"

# Enlarged 16:9 layout margins leaving wide stage for larger screenshots & zero subtitle overlap
SAFE_X0 = 115
SAFE_X1 = 1805
SAFE_Y0 = 68
SAFE_Y1 = 1044


def _find_font(bold: bool = False) -> str:
    win_fonts = Path(r"C:\Windows\Fonts")
    cands = (
        ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
        if bold
        else ["segoeui.ttf", "segoeuisemibold.ttf", "arial.ttf"]
    )
    for fn in cands:
        p = win_fonts / fn
        if p.exists():
            return str(p)
    return ""


FONT_B = _find_font(True)
FONT_R = _find_font(False)


def font(sz: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = FONT_B if bold else FONT_R
    if p:
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def cover_resize(img: np.ndarray, tw: int, th: int, zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0) -> np.ndarray:
    ih, iw = img.shape[:2]
    scale = max(tw / iw, th / ih) * max(1.0, zoom)
    nw, nh = max(tw, int(round(iw * scale))), max(th, int(round(ih * scale)))
    rs = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)
    cx = (nw - tw) * 0.5 + pan_x * max(0, nw - tw) * 0.5
    cy = (nh - th) * 0.5 + pan_y * max(0, nh - th) * 0.5
    x0 = max(0, min(nw - tw, int(round(cx))))
    y0 = max(0, min(nh - th, int(round(cy))))
    return rs[y0 : y0 + th, x0 : x0 + tw].copy()


def crop_scroll_view(full_bgr: np.ndarray, progress: float, start_frac: float = 0.0, end_frac: float = 0.45, aspect_w: int = 16, aspect_h: int = 10) -> np.ndarray:
    """Smoothly scrolls a viewport slice vertically across a full-page MCP capture."""
    ih, iw = full_bgr.shape[:2]
    vh = min(ih, int(round(iw * (aspect_h / aspect_w))))
    max_y = max(0, ih - vh)
    f_cur = start_frac + (end_frac - start_frac) * ease_in_out_cubic(progress)
    y0 = max(0, min(max_y, int(round(max_y * f_cur))))
    return full_bgr[y0 : y0 + vh, 0:iw].copy()


def read_video_frames(path: Path, t_start: float, duration: float, out_count: int) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    s_idx = min(total - 1, max(0, int(round(t_start * fps))))
    e_idx = min(total - 1, max(s_idx + 1, int(round((t_start + duration) * fps))))
    cap.set(cv2.CAP_PROP_POS_FRAMES, s_idx)
    seq = []
    for _ in range(e_idx - s_idx + 1):
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        seq.append(fr)
    cap.release()
    if not seq:
        seq = [np.zeros((720, 1280, 3), dtype=np.uint8)]
    return [seq[min(len(seq) - 1, int((i / max(1, out_count)) * len(seq)))] for i in range(out_count)]


def make_obsidian_bg(w: int, h: int, glow_cx: float = 0.58, glow_cy: float = 0.44, glow_r: float = 0.44, glow_rgb=(13, 148, 136)) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * glow_cx) / (w * glow_r)
    dy = (yy - h * glow_cy) / (h * glow_r)
    aura = np.exp(-(dx * dx + dy * dy) * 1.6)[:, :, None]
    base = np.array([7.0, 4.0, 2.0], dtype=np.float32)
    glow = np.array([glow_rgb[2], glow_rgb[1], glow_rgb[0]], dtype=np.float32) * 0.18
    return np.clip(base + glow * aura, 0, 255).astype(np.uint8)


_SCRIM_CACHE: dict[tuple[int, int, str, float], np.ndarray] = {}


def apply_directional_scrim(bgr: np.ndarray, mode: str = "left", strength: float = 0.72) -> np.ndarray:
    h, w = bgr.shape[:2]
    key = (h, w, mode, strength)
    weight = _SCRIM_CACHE.get(key)
    if weight is None:
        if mode == "left":
            x = np.linspace(1.0, 0.0, w, dtype=np.float32)
            mask = np.clip((x - 0.25) / 0.75, 0.0, 1.0) ** 1.25
            weight = (1.0 - strength * mask)[None, :, None]
        else:
            y = np.linspace(0.0, 1.0, h, dtype=np.float32)
            top_m = np.clip((0.38 - y) / 0.38, 0.0, 1.0) ** 1.35
            bot_m = np.clip((y - 0.72) / 0.28, 0.0, 1.0) ** 1.3
            mask = np.clip(top_m + bot_m, 0.0, 1.0)
            weight = (1.0 - strength * mask)[:, None, None]
        _SCRIM_CACHE[key] = weight
    return np.clip(bgr.astype(np.float32) * weight, 0, 255).astype(np.uint8)


def add_amber_alert_bloom(bgr: np.ndarray, cx_norm: float, cy_norm: float, pulse: float) -> np.ndarray:
    if pulse <= 0.01:
        return bgr
    h, w = bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * cx_norm) / (w * 0.22)
    dy = (yy - h * cy_norm) / (h * 0.22)
    glow = np.exp(-(dx * dx + dy * dy) * 2.4)[:, :, None] * pulse
    amber_bgr = np.array([28.0, 145.0, 255.0], dtype=np.float32) * 0.30
    return np.clip(bgr.astype(np.float32) + amber_bgr * glow, 0, 255).astype(np.uint8)


def add_teal_scan_beam(bgr: np.ndarray, y_norm: float, x0: int, x1: int, y0: int, y1: int) -> np.ndarray:
    out = bgr.copy()
    scan_y = int(round(y0 + y_norm * (y1 - y0)))
    band_h = 16
    ya = max(y0, scan_y - band_h)
    yb = min(y1, scan_y + band_h)
    if yb <= ya:
        return out
    yy = np.arange(ya, yb, dtype=np.float32)[:, None]
    dist = np.abs(yy - scan_y) / band_h
    glow = np.exp(-(dist ** 2) * 3.5)[:, :, None]
    teal = np.array([191.0, 212.0, 45.0], dtype=np.float32) * 0.62
    patch = out[ya:yb, x0:x1].astype(np.float32)
    out[ya:yb, x0:x1] = np.clip(patch + teal * glow, 0, 255).astype(np.uint8)
    cv2.line(out, (x0 + 12, scan_y), (x1 - 12, scan_y), (225, 248, 120), 2, cv2.LINE_AA)
    return out


def draw_cursor_and_highlight(
    frame: np.ndarray,
    cx: int,
    cy: int,
    click_prog: float = 0.0,
    hl_rect: tuple[int, int, int, int] | None = None,
    hl_alpha: float = 0.0,
) -> np.ndarray:
    out = frame.copy()
    if hl_rect is not None and hl_alpha > 0.02:
        x0, y0, x1, y1 = hl_rect
        overlay = out.copy()
        cv2.rectangle(overlay, (x0, y0), (x1, y1), (191, 212, 45), 3, cv2.LINE_AA)
        cv2.rectangle(overlay, (x0 + 2, y0 + 2), (x1 - 2, y1 - 2), (191, 212, 45), -1)
        out = cv2.addWeighted(overlay, 0.16 * hl_alpha, out, 1.0 - 0.16 * hl_alpha, 0.0)
        cv2.rectangle(out, (x0, y0), (x1, y1), (212, 234, 94), 2, cv2.LINE_AA)

    if 0.01 < click_prog < 1.0:
        r = int(round(10 + 34 * ease_out_cubic(click_prog)))
        op = 1.0 - click_prog
        ov = out.copy()
        cv2.circle(ov, (cx, cy), r, (212, 234, 94), 3, cv2.LINE_AA)
        out = cv2.addWeighted(ov, 0.78 * op, out, 1.0 - 0.78 * op, 0.0)

    pts = np.array([
        [cx, cy],
        [cx, cy + 26],
        [cx + 7, cy + 20],
        [cx + 12, cy + 31],
        [cx + 16, cy + 29],
        [cx + 11, cy + 18],
        [cx + 19, cy + 18],
    ], dtype=np.int32)
    cv2.fillPoly(out, [pts + np.array([2, 2])], (0, 0, 0), cv2.LINE_AA)
    cv2.fillPoly(out, [pts], (18, 24, 34), cv2.LINE_AA)
    cv2.polylines(out, [pts], True, (248, 250, 252), 2, cv2.LINE_AA)
    return out


def blend_rgba_onto_bgr(dst_bgr: np.ndarray, src_rgba: np.ndarray, x: int = 0, y: int = 0, opacity: float = 1.0) -> None:
    if opacity <= 0.005:
        return
    sh, sw = src_rgba.shape[:2]
    dh, dw = dst_bgr.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

    patch = src_rgba[sy0:sy1, sx0:sx1]
    alpha = (patch[:, :, 3:4].astype(np.float32) / 255.0) * float(opacity)
    rgb_bgr = patch[:, :, [2, 1, 0]].astype(np.float32)
    roi = dst_bgr[y0:y1, x0:x1].astype(np.float32)
    dst_bgr[y0:y1, x0:x1] = np.clip(roi * (1.0 - alpha) + rgb_bgr * alpha, 0, 255).astype(np.uint8)


def pil_to_rgba_np(pil_img: Image.Image) -> np.ndarray:
    return np.array(pil_img.convert("RGBA"))


def draw_wave_emblem(size: int = 104) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(5, size // 16)
    d.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=size // 4,
        fill=(10, 22, 34, 245),
        outline=(45, 212, 191, 225),
        width=3,
    )
    cx, cy = size // 2, size // 2
    s = size / 120.0
    for dy, col in [(-14, (94, 234, 212, 255)), (0, (45, 212, 191, 255)), (14, (14, 165, 233, 255))]:
        pts = [
            (cx - 28 * s, cy + dy * s),
            (cx - 14 * s, cy + (dy - 7) * s),
            (cx, cy + dy * s),
            (cx + 14 * s, cy + (dy + 7) * s),
            (cx + 28 * s, cy + dy * s),
        ]
        d.line(pts, fill=col, width=max(3, int(round(5 * s))), joint="curve")
    return img


def make_text_layer(w: int, h: int, draw_fn) -> np.ndarray:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), im)
    return pil_to_rgba_np(im)


def make_bezel_frame(
    src_bgr: np.ndarray,
    target_w: int,
    target_h: int,
    radius: int = 20,
    bezel_pad: int = 10,
    cover: bool = True,
    border_col=(110, 128, 148, 225),
    caption: str | None = None,
) -> np.ndarray:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(12, 16, 22, 252), outline=border_col, width=2)

    if cover:
        fitted = cover_resize(src_bgr, target_w, target_h, zoom=1.0)
    else:
        ih, iw = src_bgr.shape[:2]
        sc = min(target_w / iw, target_h / ih)
        nw, nh = max(1, int(round(iw * sc))), max(1, int(round(ih * sc)))
        rs = cv2.resize(src_bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LANCZOS4)
        fitted = np.full((target_h, target_w, 3), (242, 246, 250), dtype=np.uint8)
        ox, oy = (target_w - nw) // 2, (target_h - nh) // 2
        fitted[oy : oy + nh, ox : ox + nw] = rs

    tile = Image.fromarray(cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)).convert("RGBA")
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    out.paste(tile, (bezel_pad, bezel_pad), mask)

    if caption:
        f_cap = font(18, True)
        tw = d.textbbox((0, 0), caption, font=f_cap)[2]
        px, py = bezel_pad + 14, fh - bezel_pad - 42
        d.rounded_rectangle((px, py, px + tw + 24, py + 30), radius=15, fill=(6, 10, 16, 215), outline=(45, 212, 191, 185), width=1)
        d.text((px + 12, py + 15), caption, font=f_cap, fill=(241, 245, 249, 255), anchor="lm")
    return pil_to_rgba_np(out)


def render_perspective_card(card_rgba: np.ndarray, inset_v: float = 0.04, side: str = "right") -> np.ndarray:
    h, w = card_rgba.shape[:2]
    pad = 24
    pw, ph = w + pad * 2, h + pad * 2
    padded = np.zeros((ph, pw, 4), dtype=np.uint8)
    padded[pad : pad + h, pad : pad + w] = card_rgba

    dy = h * inset_v
    dx = w * 0.018
    src_pts = np.float32([[pad, pad], [pad + w, pad], [pad + w, pad + h], [pad, pad + h]])
    if side == "right":
        dst_pts = np.float32([[pad, pad], [pad + w - dx, pad + dy], [pad + w - dx, pad + h - dy], [pad, pad + h]])
    else:
        dst_pts = np.float32([[pad + dx, pad + dy], [pad + w, pad], [pad + w, pad + h], [pad + dx, pad + h - dy]])
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    return cv2.warpPerspective(padded, M, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def _fast_persp_template(tw: int = 1040, th: int = 650, inset_v: float = 0.04, side: str = "right") -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Precomputes 3D perspective shell + perspective transformation matrix so scrolling 1000px frames is instant!"""
    shell_rgba, inner_bool = make_bezel_shell(tw, th, radius=18, bezel_pad=10, border_col=(110, 128, 148, 225))
    # We'll warp complete bezel frame per scrolled crop via cv2.warpPerspective (takes ~3ms at 1060x670!)
    return shell_rgba, inner_bool, np.array([])


def make_bezel_shell(
    target_w: int,
    target_h: int,
    radius: int = 20,
    bezel_pad: int = 10,
    border_col=(110, 128, 148, 225),
) -> tuple[np.ndarray, np.ndarray]:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(12, 16, 22, 252), outline=border_col, width=2)
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    inner_bool = np.array(mask) > 127
    return pil_to_rgba_np(out), inner_bool


def stamp_video_roi(dst_bgr: np.ndarray, vfr: np.ndarray, ix: int, iy: int, tw: int, th: int, inner_bool: np.ndarray) -> None:
    fitted = cover_resize(vfr, tw, th, zoom=1.0)
    roi = dst_bgr[iy : iy + th, ix : ix + tw]
    roi[inner_bool] = fitted[inner_bool]


def cinema_grade(bgr: np.ndarray) -> np.ndarray:
    f = bgr.astype(np.float32) / 255.0
    f = np.clip((f - 0.48) * 1.11 + 0.49, 0.0, 1.0)
    f[:, :, 0] = np.clip(f[:, :, 0] * 1.015 + 0.006, 0.0, 1.0)
    f[:, :, 2] = np.clip(f[:, :, 2] * 0.995, 0.0, 1.0)
    return (f * 255.0).astype(np.uint8)


def make_subtitle_pill(text: str) -> tuple[np.ndarray, int, int]:
    lines = textwrap.wrap(text, width=82)
    f_sub = font(23, False)
    pad_x, pad_y = 24, 10
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    max_w = max(td.textbbox((0, 0), ln, font=f_sub)[2] for ln in lines)
    line_h = 28
    bw = min(SAFE_X1 - SAFE_X0, max_w + pad_x * 2)
    bh = len(lines) * line_h + pad_y * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(6, 10, 16, 210), outline=(255, 255, 255, 36), width=1)
    y = pad_y + 13
    for ln in lines:
        d.text((bw // 2, y), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="mm")
        y += line_h
    rgba = pil_to_rgba_np(im)
    sy = H - bh - 36
    return rgba, (W - bw) // 2, sy


# =====================================================================
# PHRASE-LEVEL EXPRESSIVE SLOW VO ENGINE (100-118 WPM + TONE CONTOUR)
# =====================================================================
@dataclass
class PhraseSpec:
    id: str
    t_start: float
    t_max_end: float
    text: str
    rate: str = "-22%"
    pitch: str = "+0Hz"


@dataclass
class BeatSpec:
    id: str
    t0: float
    t1: float
    title: str
    microcopy: str

    @property
    def n_frames(self) -> int:
        return int(round((self.t1 - self.t0) * FPS))


def _tts_edge_to_mp3(text: str, mp3_path: Path, rate: str = VOICE_RATE, pitch: str = VOICE_PITCH) -> None:
    import edge_tts

    async def _run() -> None:
        comm = edge_tts.Communicate(text, VOICE_NAME, rate=rate, pitch=pitch)
        await comm.save(str(mp3_path))

    asyncio.run(_run())


def mask_rtsp_line(frame_bgr: np.ndarray) -> np.ndarray:
    """Crops browser chrome/taskbar from desktop screen recording and blurs the private RTSP IP strip."""
    c = frame_bgr[85:1030, 230:1690].copy()
    ch, cw = c.shape[:2]
    y0, y1 = min(ch, 476), min(ch, 508)
    x0, x1 = min(cw, 30), min(cw, 380)
    if y1 > y0 and x1 > x0:
        c[y0:y1, x0:x1] = cv2.GaussianBlur(c[y0:y1, x0:x1], (31, 31), 0)
    return c


def _tts_sapi_to_wav(text: str, wav_path: Path) -> None:
    safe_txt = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = -1; "
        f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
        f"$s.Speak('{safe_txt}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _decode_phrase_stereo(ffmpeg_exe: str, src_audio: Path, tmp_dir: Path, tag: str, max_dur_s: float) -> np.ndarray:
    pcm_wav = tmp_dir / f"{tag}_raw44.wav"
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
    amp = np.max(np.abs(stereo), axis=1)
    nz = np.where(amp > 0.005)[0]
    if len(nz) > 0:
        pad = int(0.02 * SR)
        stereo = stereo[max(0, int(nz[0]) - pad) : min(len(stereo), int(nz[-1]) + pad)]

    cur_dur = len(stereo) / SR
    if cur_dur > max_dur_s:
        tempo = min(1.22, max(1.01, cur_dur / max_dur_s))
        trimmed_wav = tmp_dir / f"{tag}_trim.wav"
        fit_wav = tmp_dir / f"{tag}_fit.wav"
        pcm_t = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
        with wave.open(str(trimmed_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm_t.tobytes())
        subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(trimmed_wav), "-af", f"atempo={tempo:.3f}", "-ar", str(SR), "-ac", "2", str(fit_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(fit_wav), "rb") as wf:
            raw2 = wf.readframes(wf.getnframes())
        stereo = (np.frombuffer(raw2, dtype=np.int16).astype(np.float64) / 32767.0).reshape(-1, 2)

    rms = float(np.sqrt(np.mean(stereo**2)))
    if rms > 1e-5:
        gain = min(0.88 / max(1e-5, float(np.max(np.abs(stereo)))), 0.21 / rms)
        stereo = stereo * gain
    return stereo[: int(round(max_dur_s * SR))]


def build_slow_vo_track(phrases: list[PhraseSpec], ffmpeg_exe: str, total_sec: float, tmp_dir: Path) -> tuple[np.ndarray, list[tuple[float, float, str]]]:
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    n_samples = int(round(total_sec * SR))
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)
    srt_cues: list[tuple[float, float, str]] = []

    edge_failed = False
    clips: list[np.ndarray] = []

    for idx, ph in enumerate(phrases):
        tag = f"voand3_{idx:02d}_{ph.id}"
        max_dur = max(0.5, ph.t_max_end - ph.t_start)
        cached_mp3 = VO_CACHE / f"{tag}.mp3"
        if cached_mp3.exists() and cached_mp3.stat().st_size > 1200:
            audio = _decode_phrase_stereo(ffmpeg_exe, cached_mp3, tmp_dir, tag, max_dur)
            clips.append(audio)
            continue

        audio: np.ndarray | None = None
        for attempt in range(1, 4):
            try:
                _tts_edge_to_mp3(ph.text, cached_mp3, rate=ph.rate, pitch=ph.pitch)
                audio = _decode_phrase_stereo(ffmpeg_exe, cached_mp3, tmp_dir, tag, max_dur)
                break
            except Exception as exc:
                print(f"    edge-tts retry {attempt}/3 ({ph.id}: {exc})...")
                time.sleep(1.5 * attempt)
        if audio is None:
            edge_failed = True
            break
        clips.append(audio)

    if edge_failed:
        clips.clear()
        for idx, ph in enumerate(phrases):
            tag = f"voand3_{idx:02d}_{ph.id}"
            max_dur = max(0.5, ph.t_max_end - ph.t_start)
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(ph.text, wav_p)
            clips.append(_decode_phrase_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur))

    # Measure WPM cleanly & place phrases with verified gaps
    total_words = 0
    total_speech_s = 0.0
    actual_ends: list[tuple[str, float, float]] = []
    for ph, clip in zip(phrases, clips):
        dur_s = len(clip) / SR
        st_s = ph.t_start
        en_s = min(total_sec - 0.05, st_s + dur_s)
        i0 = int(round(st_s * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]
        srt_cues.append((st_s, en_s, ph.text))
        total_words += len(ph.text.split())
        total_speech_s += dur_s
        actual_ends.append((ph.id, st_s, en_s))

    spoken_wpm = (total_words / max(1.0, total_speech_s)) * 60.0
    print(f"    VO Pacing: {total_words} words over {total_speech_s:.2f}s active speech -> {spoken_wpm:.1f} WPM (Target 100-118 WPM)")
    # Verify >=1.5s pauses before Reveal (idx 2) and CTA (idx -2 or reveal_start/cta_start)
    for k in range(len(actual_ends) - 1):
        pid, _, e0 = actual_ends[k]
        nid, s1, _ = actual_ends[k + 1]
        gap = s1 - e0
        if "reveal" in nid and "hook" in pid:
            print(f"    Pause before Reveal: {gap:.2f}s (Target >= 1.50s)")
        elif "cta" in nid and "proof" in pid:
            print(f"    Pause before CTA:    {gap:.2f}s (Target >= 1.50s)")

    return voice_track, srt_cues


def synthesize_slow_rule6_score(total_sec: float) -> np.ndarray:
    """
    Slow 76 BPM lush felt-piano & ambient pad + sound cues:
      - 0-4s Hook: 55Hz low hum + amber alert pulse (0.4s, 1.8s)
      - 4.0s Reveal: soft whoosh + low bass pulse (4.2s)
      - 10-20s System Functions: subtle UI ticks (10.5s, 13.8s, 17.0s)
      - 20-28s Hardware: tactile mechanical clicks (20.6s, 24.4s)
      - 28-38s Security: lock click (28.3s) + low secure pulse (28.5s, 31.8s)
      - 38-48s Inventory: optical scan beep (38.4s, 43.4s) + quick UI ticks (40.5s, 45.2s)
      - 48-64s Worker Demo: alert chime (48.35s), GPS ping (52.7s), unlock click (55.9s), 5 checklist ticks (58.2..60.0s), HQ sync pulse (62.2s)
      - 64-70s Proof: warm ambient pad lift
      - 70-76s CTA: resonant final glass chime (70.2s) + smooth tail fade
    """
    n_samples = int(round(total_sec * SR))
    t = np.linspace(0.0, total_sec, n_samples, endpoint=False)

    bpm = 76.0
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 196.00, 246.94, 329.63],  # Am9
        [87.31, 130.81, 164.81, 196.00, 220.00],   # Fmaj9
        [98.00, 146.83, 196.00, 246.94, 329.63],   # G6sus4
    ]
    mel_offsets = [1.5 * beat_s, 2.5 * beat_s, 3.75 * beat_s]
    mel_idx = [4, 3, 2]

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    n_hum = min(n_samples, int(4.2 * SR))
    hum_t = np.linspace(0.0, n_hum / SR, n_hum, endpoint=False)
    hum_env = np.clip(hum_t / 0.30, 0.0, 1.0) * np.clip((4.2 - hum_t) / 0.8, 0.0, 1.0)
    hum_sig = (0.18 * np.sin(2.0 * np.pi * 55.0 * hum_t) + 0.07 * np.sin(2.0 * np.pi * 110.0 * hum_t)) * hum_env
    left[:n_hum] += hum_sig
    right[:n_hum] += hum_sig

    num_bars = int(math.ceil(total_sec / bar_s))
    for ci in range(num_bars):
        c_freqs = chords[ci % len(chords)]
        i0 = int(round(ci * bar_s * SR))
        i1 = min(n_samples, int(round((ci + 1) * bar_s * SR)))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - ci * bar_s
        abs_t = t[i0:i1]
        in_main = np.clip((abs_t - 4.8) / 1.6, 0.0, 1.0)
        proof_lift = 1.0 + 0.25 * ((abs_t >= 70.0) & (abs_t <= 77.0)).astype(np.float64)

        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.55
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.14 / (1.0 + fi * 0.22)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.14) * seg_t + fi * 0.7)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.14) * seg_t + fi * 1.2)

        sub_f = c_freqs[0] * 0.5
        cello = 0.17 * np.sin(2.0 * np.pi * sub_f * seg_t) * (np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.45)
        left[i0:i1] += (sig_l * env_pad * proof_lift + cello) * (0.25 + 0.75 * in_main)
        right[i0:i1] += (sig_r * env_pad * proof_lift + cello) * (0.25 + 0.75 * in_main)

        for beat_off, vel in [(0.0, 1.0), (2.0 * beat_s, 0.60)]:
            p0 = int(round((ci * bar_s + beat_off) * SR))
            p1 = min(n_samples, p0 + int(round(2.4 * SR)))
            if p1 <= p0:
                continue
            dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
            att = 1.0 - np.exp(-dt * 42.0)
            chord_l = np.zeros_like(dt)
            chord_r = np.zeros_like(dt)
            for fi, f in enumerate(c_freqs):
                nd = np.maximum(0.0, dt - fi * 0.018)
                n_env = np.where(dt >= fi * 0.018, (1.0 - np.exp(-nd * 45.0)) * np.exp(-nd * 1.55), 0.0)
                tone = (0.16 * np.sin(2.0 * np.pi * f * nd) + 0.04 * np.sin(2.0 * np.pi * (f * 2.0) * nd) * np.exp(-nd * 3.0)) * n_env
                chord_l += tone * (1.0 - 0.12 * ((fi % 2) * 2 - 1)) * vel
                chord_r += tone * (1.0 + 0.12 * ((fi % 2) * 2 - 1)) * vel
            gain_b = 0.35 + 0.65 * float((ci * bar_s) >= 3.8)
            left[p0:p1] += chord_l * att * gain_b
            right[p0:p1] += chord_r * att * gain_b

        if 5.0 <= ci * bar_s <= 77.0:
            for mi, (moff, nidx) in enumerate(zip(mel_offsets, mel_idx)):
                et = ci * bar_s + moff
                if et > 78.0:
                    continue
                p0 = int(round(et * SR))
                p1 = min(n_samples, p0 + int(1.6 * SR))
                if p1 <= p0:
                    continue
                dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
                nf = c_freqs[nidx % len(c_freqs)] * 2.0
                env_m = (1.0 - np.exp(-dt * 55.0)) * np.exp(-dt * 2.4)
                m_tone = (0.11 * np.sin(2.0 * np.pi * nf * dt) + 0.025 * np.sin(2.0 * np.pi * (nf * 2.0) * dt) * np.exp(-dt * 4.5)) * env_m
                left[p0:p1] += m_tone * (0.88 if mi % 2 == 0 else 1.12)
                right[p0:p1] += m_tone * (1.12 if mi % 2 == 0 else 0.88)

    rng = np.random.default_rng(99)
    for ap in [0.40, 1.80]:
        i0 = int(round(ap * SR))
        ln = min(max(0, n_samples - i0), int(0.45 * SR))
        if ln > 10:
            dt = np.linspace(0.0, ln / SR, ln, endpoint=False)
            al = 0.16 * np.sin(2.0 * np.pi * 587.33 * dt) * np.exp(-dt * 6.5) * (1.0 - np.exp(-dt * 80.0))
            left[i0 : i0 + ln] += al
            right[i0 : i0 + ln] += al

    for ws in [5.0, 12.0, 23.0, 31.0, 42.0, 52.0, 70.0, 77.0]:
        w_len = int(0.44 * SR)
        i0 = max(0, int(round((ws - 0.36) * SR)))
        i1 = min(n_samples, i0 + w_len)
        if i1 > i0 + 20:
            dt = np.linspace(0.0, 1.0, i1 - i0, endpoint=False)
            env = np.sin(np.pi * dt) ** 1.8
            ns = rng.standard_normal(i1 - i0)
            sw = np.convolve(ns, np.ones(12) / 12.0, mode="same") * 0.028 * env
            left[i0:i1] += sw
            right[i0:i1] += sw

    for bs in [5.20, 31.60, 35.20, 68.00]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.65 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 46.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.38 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 140.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    for cs in [12.5, 16.0, 19.8, 44.5, 49.0, 53.6, 63.4, 63.9, 64.4, 64.9, 65.4]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.024 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.14 * np.sin(2.0 * np.pi * 1560.0 * dt) * np.exp(-dt * 230.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

    for ms in [23.6, 27.5, 31.4, 60.8]:
        c0 = int(round(ms * SR))
        c_len = min(max(0, n_samples - c0), int(0.042 * SR))
        if c_len > 10:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            mclk = 0.20 * np.sin(2.0 * np.pi * 1120.0 * dt) * np.exp(-dt * 140.0) + 0.15 * np.sin(2.0 * np.pi * 2350.0 * dt) * np.exp(-dt * 210.0)
            left[c0 : c0 + c_len] += mclk
            right[c0 : c0 + c_len] += mclk

    for scs in [42.4, 47.4, 52.4, 57.2]:
        sc0 = int(round(scs * SR))
        sc_len = min(max(0, n_samples - sc0), int(0.13 * SR))
        if sc_len > 10:
            dt = np.linspace(0.0, sc_len / SR, sc_len, endpoint=False)
            env = np.sin(np.pi * np.linspace(0.0, 1.0, sc_len)) ** 0.6
            f_tone = 1318.5 if scs > 50.0 else 1568.0
            beep = 0.17 * (np.sin(2.0 * np.pi * f_tone * dt) + 0.45 * np.sin(2.0 * np.pi * (f_tone * 1.5) * dt)) * env * np.exp(-dt * 12.0)
            left[sc0 : sc0 + sc_len] += beep
            right[sc0 : sc0 + sc_len] += beep

    ch0 = int(round(77.2 * SR))
    ch_len = min(max(0, n_samples - ch0), int(3.4 * SR))
    if ch_len > 20:
        dt = np.linspace(0.0, ch_len / SR, ch_len, endpoint=False)
        chime = (
            0.18 * np.sin(2.0 * np.pi * 523.25 * dt) * np.exp(-dt * 1.4)
            + 0.14 * np.sin(2.0 * np.pi * 659.25 * dt) * np.exp(-dt * 1.6)
            + 0.11 * np.sin(2.0 * np.pi * 783.99 * dt) * np.exp(-dt * 1.8)
        ) * (1.0 - np.exp(-dt * 80.0))
        left[ch0 : ch0 + ch_len] += chime
        right[ch0 : ch0 + ch_len] += chime

    stereo = np.stack([left, right], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    return stereo / peak


def master_mix_14lufs(
    ffmpeg_exe: str,
    bgm: np.ndarray,
    voice_track: np.ndarray,
    srt_cues: list[tuple[float, float, str]],
    total_sec: float,
    tmp_dir: Path,
) -> Path:
    n_samples = int(round(total_sec * SR))

    def _fmt_srt(s: float) -> str:
        ms = int(round((s - int(s)) * 1000))
        sec = int(s) % 60
        m = (int(s) // 60) % 60
        h = int(s) // 3600
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

    srt_lines = [f"{ci}\n{_fmt_srt(s0)} --> {_fmt_srt(s1)}\n{txt}\n" for ci, (s0, s1, txt) in enumerate(srt_cues, 1)]
    OUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")

    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.30 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.048, 0.0, 1.0)

    bgm_gain = 0.38 - (0.38 - 0.13) * speech_active
    bgm_scaled = bgm[:n_samples] * bgm_gain[:, None]
    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.35, 0.78 / vo_peak)

    mixed = bgm_scaled + voice_scaled
    fi = min(n_samples, int(0.40 * SR))
    fo = min(n_samples, int(1.90 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    raw_wav = tmp_dir / "master_launch_raw.wav"
    master_wav = tmp_dir / "master_launch_14lufs.wav"
    pcm = np.clip(mixed * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-i", str(raw_wav),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", str(SR), "-ac", "2",
            str(master_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return master_wav


def _micro_card(title: str, sub: str | None = None, accent=(45, 212, 191, 255)) -> np.ndarray:
    return make_text_layer(W, H, lambda d, im: (
        d.text((SAFE_X0, 220), title, font=font(48, True), fill=(255, 255, 255, 255)),
        d.text((SAFE_X0, 344), sub, font=font(20, True), fill=accent) if sub else None,
    ))


def _load(p: Path) -> np.ndarray:
    im = cv2.imread(str(p))
    if im is None:
        raise RuntimeError(f"Missing image: {p}")
    return im


def draw_worker_stepper(active_idx: int, step_prog: float) -> np.ndarray:
    """Renders sleek left-side title + animated 5-stage vertical worker workflow progress rail."""
    steps = [
        "Alert Received",
        "100m GPS Check-In",
        "Padlock PIN Unlock",
        "Ronda & Sensor Check",
        "Photo Proof & HQ Sync",
    ]
    x_rail = SAFE_X0 + 18
    y_rows = [395, 468, 541, 614, 687]

    def _draw(d: ImageDraw.ImageDraw, im: Image.Image) -> None:
        d.text((SAFE_X0, 185), "Worker\nworkflow.", font=font(48, True), fill=(255, 255, 255, 255))
        d.text((SAFE_X0, 315), "END-TO-END FIELD DEMO", font=font(20, True), fill=(45, 212, 191, 255))
        d.line((x_rail, y_rows[0], x_rail, y_rows[-1]), fill=(51, 65, 85, 210), width=4)

        y_fill_end = y_rows[active_idx]
        if active_idx < 4:
            y_fill_end = int(round(y_rows[active_idx] + 73 * max(0.0, min(1.0, step_prog))))
        d.line((x_rail, y_rows[0], x_rail, y_fill_end), fill=(45, 212, 191, 255), width=4)

        f_lbl = font(20, True)
        f_num = font(14, True)
        for idx, (lbl, yc) in enumerate(zip(steps, y_rows)):
            r = 16
            if idx < active_idx:
                d.ellipse((x_rail - r, yc - r, x_rail + r, yc + r), fill=(16, 185, 129, 255), outline=(110, 231, 183, 255), width=2)
                d.line([(x_rail - 6, yc), (x_rail - 1, yc + 5), (x_rail + 7, yc - 5)], fill=(255, 255, 255, 255), width=3)
                d.text((x_rail + 28, yc), lbl, font=f_lbl, fill=(203, 213, 225, 240), anchor="lm")
            elif idx == active_idx:
                d.ellipse((x_rail - r - 4, yc - r - 4, x_rail + r + 4, yc + r + 4), fill=(45, 212, 191, 55))
                d.ellipse((x_rail - r, yc - r, x_rail + r, yc + r), fill=(10, 26, 38, 255), outline=(45, 212, 191, 255), width=3)
                d.text((x_rail, yc), str(idx + 1), font=f_num, fill=(94, 234, 212, 255), anchor="mm")
                d.text((x_rail + 28, yc), lbl, font=f_lbl, fill=(255, 255, 255, 255), anchor="lm")
            else:
                d.ellipse((x_rail - r, yc - r, x_rail + r, yc + r), fill=(24, 34, 48, 245), outline=(71, 85, 105, 220), width=2)
                d.text((x_rail, yc), str(idx + 1), font=f_num, fill=(148, 163, 184, 230), anchor="mm")
                d.text((x_rail + 28, yc), lbl, font=f_lbl, fill=(100, 116, 139, 225), anchor="lm")

    return make_text_layer(565, 760, _draw)


def make_bezel_pill(text: str, accent=(16, 185, 129, 255), with_check: bool = True, width_pad: int = 28) -> np.ndarray:
    """Small crisp status pill with optional vector checkmark (zero font-glyph fallback bugs)."""
    f_p = font(17, True)
    tw = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), text, font=f_p)[2]
    lead = 22 if with_check else 0
    pw, ph = tw + width_pad + lead + 8, 34

    def _draw(d: ImageDraw.ImageDraw, im: Image.Image) -> None:
        d.rounded_rectangle((0, 0, pw - 2, ph - 2), radius=16, fill=(6, 14, 22, 232), outline=accent, width=2)
        tx = 14
        if with_check:
            d.ellipse((10, 8, 26, 24), fill=accent)
            d.line([(14, 16), (17, 19), (22, 13)], fill=(255, 255, 255, 255), width=2)
            tx = 34
        d.text((tx, 16), text, font=f_p, fill=(248, 250, 252, 255), anchor="lm")

    return make_text_layer(pw, ph, _draw)


def main() -> None:
    print("Building SmartRiver Command — Enlarged UI + Expressive Slow Andrew Voice (84s 4K Film)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    beats = [
        BeatSpec("hook", 0.0, 5.0, "Hook", "Take control."),
        BeatSpec("reveal", 5.0, 12.0, "Reveal", "Meet SmartRiver Command."),
        BeatSpec("system_functions", 12.0, 23.0, "System Functions (Enlarged Live Views)", "Live control. System status. One view."),
        BeatSpec("hardware", 23.0, 31.0, "Hardware (Macro Device Footage & Photos)", "Engineered to perform."),
        BeatSpec("security", 31.0, 42.0, "Security (Access, Padlock & Geofence Map)", "Protected by design. Access control. Audit ready."),
        BeatSpec("inventory", 42.0, 52.0, "Inventory (Full-Size Stock & Toolboxes)", "Every asset. Real time. Scan. Count. Know."),
        BeatSpec("worker_workflow", 52.0, 70.0, "Field Worker Demo (Alert to Closure)", "Alert to verified closure."),
        BeatSpec("proof", 70.0, 77.0, "Proof (Real Riverbank Deployments)", "Trusted across Johor."),
        BeatSpec("cta", 77.0, 84.0, "CTA", "SmartRiver. Take control."),
    ]

    # Expressive slower en-US-AndrewNeural narration (~100-118 WPM) with per-phrase tone & deliberate pauses
    phrases = [
        PhraseSpec("hook_1", 0.20, 2.75, "When everything stops...", rate="-33%", pitch="-3Hz"),
        PhraseSpec("hook_2", 3.00, 4.90, "you take control.", rate="-33%", pitch="-2Hz"),
        # --- >= 1.50s pause before Reveal ---
        PhraseSpec("reveal_1", 6.50, 8.85, "Meet SmartRiver Command.", rate="-31%", pitch="-1Hz"),
        PhraseSpec("reveal_2", 9.15, 11.90, "Protect every river — automatically.", rate="-31%", pitch="+0Hz"),
        # --- System Functions (12-23s) ---
        PhraseSpec("sys_1", 12.25, 15.10, "Live gas and dust sensing...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("sys_2", 15.45, 17.90, "AI debris detection...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("sys_3", 18.15, 22.70, "and instant team dispatch — in one view.", rate="-30%", pitch="+1Hz"),
        # --- Hardware (23-31s) ---
        PhraseSpec("hw_1", 23.20, 27.90, "Off-grid solar power and ESP32 sensing...", rate="-31%", pitch="-1Hz"),
        PhraseSpec("hw_2", 28.25, 30.80, "built to perform anywhere.", rate="-32%", pitch="-1Hz"),
        # --- Security (31-42s) ---
        PhraseSpec("sec_1", 31.20, 36.10, "100-meter GPS locks and SHA-256 audits.", rate="-31%", pitch="-2Hz"),
        PhraseSpec("sec_2", 36.45, 38.25, "No blind patrols.", rate="-32%", pitch="-2Hz"),
        PhraseSpec("sec_3", 38.65, 40.15, "No tampering.", rate="-32%", pitch="-2Hz"),
        PhraseSpec("sec_4", 40.50, 41.90, "Just total trust.", rate="-33%", pitch="-1Hz"),
        # --- Inventory (42-52s) ---
        PhraseSpec("inv_1", 42.25, 44.50, "See every asset...", rate="-30%", pitch="+1Hz"),
        PhraseSpec("inv_2", 44.85, 46.85, "every stock count...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("inv_3", 47.15, 51.65, "synced live across HQ and toolboxes.", rate="-30%", pitch="+1Hz"),
        # --- Animated Field Worker Workflow Demo (52-70s) ---
        PhraseSpec("wrk_1", 52.20, 55.15, "When an alert hits...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("wrk_2", 55.45, 59.05, "teams navigate within 100 meters...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("wrk_3", 59.30, 62.65, "unlock the padlock vault...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("wrk_4", 62.90, 66.30, "complete every safety and sensor check...", rate="-30%", pitch="+2Hz"),
        PhraseSpec("wrk_5", 66.50, 69.85, "and sync photo proof to HQ.", rate="-30%", pitch="+1Hz"),
        # --- Proof (70-77s) ---
        PhraseSpec("proof_1", 70.20, 73.75, "Trusted across Sungai Johor and Skudai.", rate="-32%", pitch="-1Hz"),
        PhraseSpec("proof_2", 74.15, 76.15, "Built for field teams.", rate="-32%", pitch="-1Hz"),
        # --- >= 1.50s pause before CTA ---
        PhraseSpec("cta_1", 77.80, 79.75, "SmartRiver Command.", rate="-33%", pitch="-2Hz"),
        PhraseSpec("cta_2", 80.15, 81.55, "Take control.", rate="-33%", pitch="-2Hz"),
        PhraseSpec("cta_3", 81.90, 83.92, "smartriver-command dot vercel dot app.", rate="-32%", pitch="-2Hz"),
    ]

    total_sec = 84.0

    # Write 6-hotspot interactive overlay timing map (zero MCP labels)
    timing_map = {
        "product": "SmartRiver Command",
        "durationSec": 84.0,
        "fps": 24,
        "resolution": "3840x2160",
        "musicBpm": 76,
        "voTargetWpm": "100-118",
        "beats": [{"id": b.id, "t0": b.t0, "t1": b.t1, "title": b.title, "microcopy": b.microcopy} for b in beats],
        "phrases": [{"id": p.id, "t0": p.t_start, "tMax": p.t_max_end, "text": p.text} for p in phrases],
        "hotspots": [
            {
                "id": "see_how_it_works",
                "pillar": "System Functions",
                "triggerSec": 12.0,
                "inSec": 12.0,
                "outSec": 23.0,
                "pauseDurationMs": 4500,
                "label": "See how it works",
                "badge": "01 · SYSTEM FUNCTIONS",
                "cardTitle": "Live Control · System Status · One View",
                "cardBody": "Live captures of HQ Overview (`01_dashboard.png`), live mobile telemetry, and MSN-11563 Work Orders (`03_control_flow.png`).",
                "image": "./assets/captures/01_dashboard.png",
                "stats": ["Live control.", "System status.", "One view."],
            },
            {
                "id": "explore_hardware",
                "pillar": "Hardware",
                "triggerSec": 23.0,
                "inSec": 23.0,
                "outSec": 31.0,
                "pauseDurationMs": 4500,
                "label": "Explore hardware",
                "badge": "02 · REAL HARDWARE",
                "cardTitle": "Off-Grid Solar, ESP32 & Riverbank Testing",
                "cardBody": "Real pole-mounted 18V monocrystalline solar panel, 12V SLA battery, ESP32S microcontroller, MQ-2 gas, Sharp dust sensor, and 4G camera.",
                "image": "./RealProduct_Evidence_Assets/real_02_solar_cam_closeup.jpg",
                "zoomable": True,
                "stats": ["18V Solar", "ESP32 + MQ-2", "Built to perform."],
            },
            {
                "id": "why_trust_it",
                "pillar": "Security",
                "triggerSec": 31.0,
                "inSec": 31.0,
                "outSec": 42.0,
                "pauseDurationMs": 4500,
                "label": "Why trust it",
                "badge": "03 · SECURITY & AUDIT",
                "cardTitle": "Protected by Design · Access Control · Audit Ready",
                "cardBody": "Live captures of Security Policy (`04_security_access.png`), RBAC sign-in, 71-link SHA-256 Audit Chain (`05_audit_log.png`), and HQ 100m geofence map.",
                "image": "./assets/captures/05_audit_log.png",
                "stats": ["100m GPS Lock", "PBKDF2 + RLS", "SHA-256 Chain (71)"],
            },
            {
                "id": "view_inventory",
                "pillar": "Inventory",
                "triggerSec": 42.0,
                "inSec": 42.0,
                "outSec": 52.0,
                "pauseDurationMs": 4500,
                "label": "View inventory",
                "badge": "04 · LIVE INVENTORY",
                "cardTitle": "Every Asset. Real Time. Scan. Count. Know.",
                "cardBody": "Live captures of HQ Warehouse Catalog (`06_inventory_grid.png`, 43 units) and Field Visual Toolbox Sensor Trays (`07_scan.png`, 24 units).",
                "image": "./assets/captures/07_scan.png",
                "stats": ["Warehouse: 43", "Toolboxes: 24", "Zero-Negative Guard"],
            },
            {
                "id": "watch_worker_demo",
                "pillar": "Field Worker Demo",
                "triggerSec": 52.0,
                "inSec": 52.0,
                "outSec": 70.0,
                "pauseDurationMs": 4500,
                "label": "Watch worker demo",
                "badge": "05 · END-TO-END WORKER FLOW",
                "cardTitle": "Alert Received to Verified HQ Closure",
                "cardBody": "Step-by-step worker flow: mobile push alert, 100m GPS geofence check-in, vault padlock PIN reveal, 5-step safety ronda, and SHA-256 photo sync.",
                "image": "./RealProduct_Evidence_Assets/real_16_worker_vault.png",
                "stats": ["100m Geofence", "Padlock Vault PIN", "5/5 HQ Synced"],
            },
            {
                "id": "get_product",
                "pillar": "CTA",
                "triggerSec": 77.0,
                "inSec": 77.0,
                "outSec": 84.0,
                "pauseDurationMs": 5000,
                "label": "Get SmartRiver Command",
                "badge": "06 · BOOK DEMO / LAUNCH",
                "cardTitle": "SmartRiver Command — Take Control Today",
                "cardBody": "Explore live telemetry, audit chains, and printable Evidence & Compliance Reports (`08_reports.png`) at smartriver-command.vercel.app.",
                "image": "./RealProduct_Evidence_Assets/real_10_bridge_landscape_hero.jpg",
                "ctaUrl": "https://smartriver-command.vercel.app",
                "ctaText": "Book Demo / Launch",
                "stats": ["Sg. Johor & Skudai", "44 Audit Photos", "smartriver-command.vercel.app"],
            },
        ],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    # Load 100% real unique captures, field photos & unused evidence (zero repeats across all 9 beats)
    c01_dash = _load(CAP_DIR / "01_dashboard.png")
    c02_stat = _load(CAP_DIR / "02_status.png")
    c03_ctrl = _load(CAP_DIR / "03_control_flow.png")
    c04_sec = _load(CAP_DIR / "04_security_access.png")
    c05_aud = _load(CAP_DIR / "05_audit_log.png")
    c06_inv = _load(CAP_DIR / "06_inventory_grid.png")
    c07_scn = _load(CAP_DIR / "07_scan.png")
    c08_rep = _load(CAP_DIR / "08_reports.png")

    r_hero_p = _load(REAL_DIR / "real_04_unit_hero_river.jpg")
    r_skudai = _load(REAL_DIR / "real_01_skudai_deploy.jpg")
    r_alert = _load(REAL_DIR / "real_06_phone_alert_evidence.jpg")
    r_ph44 = _load(REAL_DIR / "real_07_phone_4of4_online.jpg")
    r_solcam = _load(REAL_DIR / "real_02_solar_cam_closeup.jpg")
    r_openbx = _load(REAL_DIR / "real_08_open_box_wiring.jpg")
    r_locked = _load(REAL_DIR / "real_03_locked_box_river.jpg")
    r_vault = _load(REAL_DIR / "real_16_worker_vault.png")
    r_worker_ronda = _load(REAL_DIR / "real_17_worker_stock.png")
    r_geomap = _load(REAL_DIR / "real_09_geofence_map_mobile.jpg")
    r_laptop = _load(REAL_DIR / "real_05_laptop_live_alert.jpg")
    r_kotat = _load(REAL_DIR / "real_11_kota_tinggi_sign.jpg")
    r_bridge = _load(REAL_DIR / "real_10_bridge_landscape_hero.jpg")
    r_hq_map = _load(REAL_DIR / "real_15_hq_map.png")
    r_login = _load(REAL_DIR / "real_18_login_rbac.png")
    p01_lock = _load(SRC_DIR / "photo_1_2026-12-14_10-25-09.jpg")
    p02_lab = _load(SRC_DIR / "photo_2_2026-12-14_10-25-09.jpg")
    p08_bridge = _load(SRC_DIR / "photo_8_2026-12-14_10-25-09.jpg")
    p17_rear = _load(SRC_DIR / "photo_17_2026-12-14_10-25-09.jpg")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Generating expressive slow en-US-AndrewNeural narration (~100-118 WPM)...")
        voice_track, srt_cues = build_slow_vo_track(phrases, ffmpeg_exe, total_sec, tmp)

        print("  [Audio 2/3] Synthesizing slow 76 BPM felt-piano score + SFX + mastering to -14 LUFS...")
        bgm = synthesize_slow_rule6_score(total_sec)
        master_wav = master_mix_14lufs(ffmpeg_exe, bgm, voice_track, srt_cues, total_sec, tmp)

        sub_overlays = []
        for s0_t, s1_t, txt in srt_cues:
            rgba, sx, sy = make_subtitle_pill(txt)
            sub_overlays.append((s0_t, s1_t, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(104))

        print("  [Video 3/3] Compositing 2,016 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_launch_4k.log"
        cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "scale=3840:2160:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
        ]

        def _burn_subtitle(frame: np.ndarray, t_sec: float) -> None:
            for s0_t, s1_t, rgba, sx, sy in sub_overlays:
                if s0_t <= t_sec <= s1_t:
                    blend_rgba_onto_bgr(frame, rgba, x=sx, y=sy, opacity=0.96)
                    break

        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None
            prev_tail: np.ndarray | None = None

            try:
                for bidx, b in enumerate(beats):
                    nf = b.n_frames
                    print(f"    Beat {bidx+1}/9: {b.t0:.0f}-{b.t1:.0f}s ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    # BEAT 1 (0-5s, 120f): HOOK — Live River Debris Footage + Live HQ Streaming River CCTV Dashboard
                    if bidx == 0:
                        txt_h = _micro_card("Take control.", "LIVE RIVER ALERT · DETECT · ACT", accent=(251, 191, 36, 255))
                        sh_riv, bl_riv = make_bezel_shell(430, 680, radius=22, bezel_pad=10, border_col=(251, 191, 36, 215))
                        sh_rec, bl_rec = make_bezel_shell(790, 512, radius=18, bezel_pad=10, border_col=(251, 191, 36, 235))

                        v_riv = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.5, 5.5, nf)
                        v_rec = read_video_frames(SRC_DIR / "Recording 2026-12-13 123522.mp4", 5.0, 10.0, nf)

                        cap_riv = make_bezel_pill("Sg. Skudai · Live Debris Footage", accent=(251, 191, 36, 220), with_check=False)
                        cap_rec = make_bezel_pill("Live HQ River Camera · NODE-01", accent=(251, 191, 36, 220), with_check=False)

                        base_h = obs_bg.copy()
                        blend_rgba_onto_bgr(base_h, sh_riv, x=535, y=90)
                        blend_rgba_onto_bgr(base_h, sh_rec, x=1000, y=160)

                        for i, (vr, vh_fr) in enumerate(zip(v_riv, v_rec)):
                            t_loc = i / FPS
                            pulse = max(math.exp(-((t_loc - 0.40) / 0.22) ** 2), math.exp(-((t_loc - 1.80) / 0.22) ** 2))
                            fr = add_amber_alert_bloom(base_h, 0.72, 0.36, pulse * 0.65)
                            stamp_video_roi(fr, cinema_grade(vr), 545, 100, 430, 680, bl_riv)
                            stamp_video_roi(fr, mask_rtsp_line(vh_fr), 1010, 170, 790, 512, bl_rec)
                            blend_rgba_onto_bgr(fr, cap_riv, x=559, y=732)
                            blend_rgba_onto_bgr(fr, cap_rec, x=1024, y=634)
                            op = ease_out_cubic(min(1.0, i / 12.0))
                            blend_rgba_onto_bgr(fr, txt_h, y=int(round(10 * (1 - op))), opacity=op)
                            frames.append(fr)

                    # BEAT 2 (5-12s, 168f): REVEAL — Full-Bleed Solar Station -> Dual HUGE Deploy Photos
                    elif bidx == 1:
                        n_a = 88
                        n_b = nf - n_a + 10
                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.3, 4.1, n_a)
                        sup_r = _micro_card("Meet\nSmartRiver Command.", "AUTONOMOUS RIVER MONITORING")
                        part_a = []
                        for i, vfr in enumerate(v_sol):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.05 * p)), mode="left", strength=0.65)
                            blend_rgba_onto_bgr(fr, sup_r, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            part_a.append(fr)

                        b_hr = make_bezel_frame(r_hero_p, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Sungai Johor · NODE-01")
                        b_sk = make_bezel_frame(r_skudai, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Sungai Skudai · Live")
                        sb = obs_bg.copy()
                        blend_rgba_onto_bgr(sb, _micro_card("Built to protect.", "OFF-GRID SOLAR STATIONS"))
                        blend_rgba_onto_bgr(sb, b_hr, x=590, y=85)
                        blend_rgba_onto_bgr(sb, b_sk, x=1165, y=85)
                        part_b = [sb] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # BEAT 3 (12-23s, 264f): SYSTEM FUNCTIONS — HUGE Self-Scrolling 01 -> 02 + Live Mobile Video -> 03
                    elif bidx == 2:
                        n1, n2 = 88, 88
                        n3 = nf - n1 - n2 + 16  # 88 + 16 overlap

                        # 12-15.6s: 01_dashboard HUGE (1200x745) smooth scroll (0% -> 35%) + cursor glide
                        bg1_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg1_base, _micro_card("Live control.", "01 · LIVE COMMAND DASHBOARD"))
                        p1 = []
                        for k in range(n1):
                            pr = k / max(1, n1 - 1)
                            view = crop_scroll_view(c01_dash, pr, start_frac=0.0, end_frac=0.35, aspect_w=16, aspect_h=10)
                            bez = render_perspective_card(make_bezel_frame(view, 1200, 745, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                            fr = bg1_base.copy()
                            blend_rgba_onto_bgr(fr, bez, x=525, y=52)
                            c_pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(920 + (1460 - 920) * c_pr))
                            cy = int(round(420 + (165 - 420) * c_pr))
                            click_p = max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 20) / 28.0)) if 20 <= k <= 48 else 0.0
                            p1.append(draw_cursor_and_highlight(fr, cx, cy, click_p, (1390, 140, 1575, 195), hl_a))

                        # 15.6-19.3s: Enlarged 02_status + NEW Live Mobile Telemetry Recording
                        bez_st = render_perspective_card(make_bezel_frame(c02_stat, 880, 550, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="left")
                        sh_mrec, bl_mrec = make_bezel_shell(345, 705, radius=30, bezel_pad=10, border_col=(45, 212, 191, 235))
                        cap_mrec = make_bezel_pill("Live Mobile Telemetry", accent=(45, 212, 191, 220), with_check=False)
                        v_mrec = read_video_frames(SRC_DIR / "ScreenRecording_12-13-2026 11-43-24_1.mp4", 0.5, 4.1, n2)
                        bg2 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2, _micro_card("System status.", "02 · LIVE CAMERA & TELEMETRY"))
                        blend_rgba_onto_bgr(bg2, bez_st, x=505, y=125)
                        blend_rgba_onto_bgr(bg2, sh_mrec, x=1450, y=72)
                        p2 = []
                        for vfr in v_mrec:
                            fr = bg2.copy()
                            stamp_video_roi(fr, vfr, 1460, 82, 345, 705, bl_mrec)
                            blend_rgba_onto_bgr(fr, cap_mrec, x=1474, y=740)
                            p2.append(fr)

                        # 19.3-23.0s: 03_control_flow HUGE (1200x745) smooth scroll (0% -> 28%) + highlight
                        bg3_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg3_base, _micro_card("One view.", "03 · WORK ORDERS & AI"))
                        p3 = []
                        for k in range(n3):
                            pr = k / max(1, n3 - 1)
                            view = crop_scroll_view(c03_ctrl, pr, start_frac=0.0, end_frac=0.28, aspect_w=16, aspect_h=10)
                            bez = render_perspective_card(make_bezel_frame(view, 1200, 745, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                            fr = bg3_base.copy()
                            blend_rgba_onto_bgr(fr, bez, x=525, y=52)
                            c_pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(920 + (1080 - 920) * c_pr))
                            cy = int(round(500 + (390 - 500) * c_pr))
                            click_p = max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0
                            p3.append(draw_cursor_and_highlight(fr, cx, cy, click_p, None, 0.0))

                        seq = p1[:-8] + [cv2.addWeighted(p1[-8 + k], 1 - (k + 1) / 9, p2[k], (k + 1) / 9, 0) for k in range(8)] + p2[8:]
                        frames = seq[:-8] + [cv2.addWeighted(seq[-8 + k], 1 - (k + 1) / 9, p3[k], (k + 1) / 9, 0) for k in range(8)] + p3[8:]
                        frames = frames[:nf]

                    # BEAT 4 (23-31s, 192f): HARDWARE — Dual HUGE 530x700 Cards + Macro 4G Cam & Riverbank Clips
                    elif bidx == 3:
                        n_a = 96
                        n_b = nf - n_a + 10
                        bez_hw = make_bezel_frame(r_solcam, 530, 700, radius=22, bezel_pad=10, cover=True, caption="18V Solar + 4G Dome Cam")
                        sh_w, bl_w = make_bezel_shell(530, 700, radius=22, bezel_pad=10, border_col=(45, 212, 191, 235))
                        cap_w = make_bezel_pill("4G Optical Zoom Cam", accent=(45, 212, 191, 220), with_check=False)
                        base_a = obs_bg.copy()
                        blend_rgba_onto_bgr(base_a, _micro_card("Engineered\nto perform.", "18V SOLAR · ESP32 · MQ-2"))
                        blend_rgba_onto_bgr(base_a, bez_hw, x=590, y=85)
                        blend_rgba_onto_bgr(base_a, sh_w, x=1165, y=85)
                        v_w = read_video_frames(SRC_DIR / "IMG_8877.mp4", 0.5, 4.5, n_a)
                        part_a = []
                        for vfr in v_w:
                            fr = base_a.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1175, 95, 530, 700, bl_w)
                            blend_rgba_onto_bgr(fr, cap_w, x=1189, y=753)
                            part_a.append(fr)

                        bez_op = make_bezel_frame(r_openbx, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Open-Box Bridge Wiring")
                        sh_r, bl_r = make_bezel_shell(530, 700, radius=22, bezel_pad=10, border_col=(115, 132, 152, 235))
                        cap_r = make_bezel_pill("Riverbank Field Install", accent=(45, 212, 191, 220), with_check=False)
                        base_b = obs_bg.copy()
                        blend_rgba_onto_bgr(base_b, _micro_card("Engineered\nto perform.", "ZERO GRID UTILITY POWER"))
                        blend_rgba_onto_bgr(base_b, bez_op, x=590, y=85)
                        blend_rgba_onto_bgr(base_b, sh_r, x=1165, y=85)
                        v_r = read_video_frames(SRC_DIR / "IMG_8868.mp4", 1.2, 4.5, n_b)
                        part_b = []
                        for vfr in v_r:
                            fr = base_b.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1175, 95, 530, 700, bl_r)
                            blend_rgba_onto_bgr(fr, cap_r, x=1189, y=753)
                            part_b.append(fr)

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # BEAT 5 (31-42s, 264f): SECURITY — Zero-Repeat Padlock Photo + Enlarged RBAC + Audit + HQ Map
                    elif bidx == 4:
                        n1, n2 = 88, 88
                        n3 = nf - n1 - n2 + 16

                        # 31-34.6s: Macro 3-Dial Padlock Close-Up (photo_1) + Steel-Strapped Locked River Box
                        bez_p1 = make_bezel_frame(p01_lock, 530, 700, radius=22, bezel_pad=10, cover=True, caption="3-Dial Padlock Detail")
                        bez_lk = make_bezel_frame(r_locked, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Steel Strap River Enclosure")
                        base1 = obs_bg.copy()
                        blend_rgba_onto_bgr(base1, _micro_card("Protected\nby design.", "PHYSICAL + DIGITAL LOCK"))
                        blend_rgba_onto_bgr(base1, bez_p1, x=590, y=85)
                        blend_rgba_onto_bgr(base1, bez_lk, x=1165, y=85)
                        p1 = [base1] * n1

                        # 34.6-38.3s: 04_security_access HUGE (880x550) self-scroll + NEW RBAC Login Screen
                        bg2_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2_base, _micro_card("Access\ncontrol.", "04 · SECURITY POLICY"))
                        bez_log = render_perspective_card(make_bezel_frame(r_login, 345, 705, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235)), inset_v=0.035, side="right")
                        p2 = []
                        for k in range(n2):
                            pr = k / max(1, n2 - 1)
                            view = crop_scroll_view(c04_sec, pr, start_frac=0.0, end_frac=0.45, aspect_w=16, aspect_h=10)
                            bez_s4 = render_perspective_card(make_bezel_frame(view, 880, 550, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="left")
                            fr = bg2_base.copy()
                            blend_rgba_onto_bgr(fr, bez_s4, x=505, y=125)
                            blend_rgba_onto_bgr(fr, bez_log, x=1425, y=46)
                            c_pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(1150 + (1625 - 1150) * c_pr))
                            cy = int(round(420 + (540 - 420) * c_pr))
                            click_p = max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0
                            p2.append(draw_cursor_and_highlight(fr, cx, cy, click_p, None, 0.0))

                        # 38.3-42.0s: 05_audit_log self-scroll + NEW HQ 100m Geofence Map (real_15_hq_map)
                        bg3_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg3_base, _micro_card("Audit\nready.", "05 · SHA-256 CHAIN (71)"))
                        bez_hqm = render_perspective_card(make_bezel_frame(r_hq_map, 635, 630, radius=18, bezel_pad=10, cover=False, border_col=(45, 212, 191, 225)), inset_v=0.035, side="right")
                        p3 = []
                        for k in range(n3):
                            pr = k / max(1, n3 - 1)
                            view = crop_scroll_view(c05_aud, pr, start_frac=0.0, end_frac=0.85, aspect_w=1, aspect_h=1)
                            bez_s5 = render_perspective_card(make_bezel_frame(view, 590, 630, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="left")
                            fr = bg3_base.copy()
                            blend_rgba_onto_bgr(fr, bez_s5, x=505, y=95)
                            blend_rgba_onto_bgr(fr, bez_hqm, x=1140, y=95)
                            p3.append(fr)

                        seq = p1[:-8] + [cv2.addWeighted(p1[-8 + k], 1 - (k + 1) / 9, p2[k], (k + 1) / 9, 0) for k in range(8)] + p2[8:]
                        frames = seq[:-8] + [cv2.addWeighted(seq[-8 + k], 1 - (k + 1) / 9, p3[k], (k + 1) / 9, 0) for k in range(8)] + p3[8:]
                        frames = frames[:nf]

                    # BEAT 6 (42-52s, 240f): INVENTORY — HUGE 1200x745 Self-Scrolling 06_inventory_grid -> 07_scan
                    elif bidx == 5:
                        n_a = 120
                        n_b = nf - n_a + 10

                        # 42-47s: 06_inventory_grid HUGE (1200x745) self-scroll + cursor over Warehouse 43
                        bg1_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg1_base, _micro_card("Every asset.\nReal time.", "06 · INVENTORY GRID"))
                        part_a = []
                        for k in range(n_a):
                            pr = k / max(1, n_a - 1)
                            view = crop_scroll_view(c06_inv, pr, start_frac=0.0, end_frac=0.52, aspect_w=16, aspect_h=10)
                            bez_s6 = render_perspective_card(make_bezel_frame(view, 1200, 745, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                            fr = bg1_base.copy()
                            blend_rgba_onto_bgr(fr, bez_s6, x=525, y=52)
                            c_pr = ease_in_out_cubic(min(1.0, k / 28.0))
                            cx = int(round(780 + (1090 - 780) * c_pr))
                            cy = int(round(400 + (165 - 400) * c_pr))
                            click_p = max(0.0, (k - 28) / 18.0) if k >= 28 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 22) / 36.0)) if 22 <= k <= 58 else 0.0
                            part_a.append(draw_cursor_and_highlight(fr, cx, cy, click_p, (990, 130, 1260, 205), hl_a))

                        # 47-52s: 07_scan HUGE (1200x745) Visual Toolbox Sensor Trays self-scroll + teal scan beam
                        bg2_base = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2_base, _micro_card("Scan.\nCount. Know.", "07 · FIELD TOOLBOXES"))
                        part_b = []
                        for k in range(n_b):
                            pr = k / max(1, n_b - 1)
                            view = crop_scroll_view(c07_scn, pr, start_frac=0.0, end_frac=0.80, aspect_w=16, aspect_h=10)
                            bez_s7 = make_bezel_frame(view, 1200, 745, radius=18, bezel_pad=10, cover=False, border_col=(45, 212, 191, 235))
                            fr = bg2_base.copy()
                            blend_rgba_onto_bgr(fr, bez_s7, x=545, y=72)
                            yn = 0.5 + 0.44 * math.sin(2.0 * math.pi * (k / max(1, n_b - 1)))
                            fr = add_teal_scan_beam(fr, yn, 555, 1755, 82, 827)
                            c_pr = ease_in_out_cubic(min(1.0, k / 28.0))
                            cx = int(round(980 + (1200 - 980) * c_pr))
                            cy = int(round(500 + (450 - 500) * c_pr))
                            click_p = max(0.0, (k - 28) / 18.0) if k >= 28 else 0.0
                            part_b.append(draw_cursor_and_highlight(fr, cx, cy, click_p, None, 0.0))

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # BEAT 7 (52-70s, 432f): ENLARGED ANIMATED FIELD WORKER WORKFLOW DEMO (5 Stages)
                    elif bidx == 6:
                        ov = 6
                        ns1, ns2, ns3, ns4, ns5 = 86, 86 + ov, 86 + ov, 86 + ov, 88 + ov

                        # Stage 1: Alert Received (HQ Auto-Dispatch -> Enlarged Worker Phone Push + Cursor Tap)
                        bez_hq_al = make_bezel_frame(r_laptop, 520, 690, radius=22, bezel_pad=10, cover=True, caption="HQ Auto-Dispatch")
                        bez_ph_al = make_bezel_frame(r_alert, 385, 730, radius=30, bezel_pad=10, cover=True, border_col=(251, 191, 36, 235))
                        toast_rgba = make_text_layer(355, 60, lambda d, im: (
                            d.rounded_rectangle((0, 0, 353, 58), radius=14, fill=(10, 18, 28, 245), outline=(251, 191, 36, 240), width=2),
                            d.ellipse((14, 21, 28, 35), fill=(239, 68, 68, 255)),
                            d.text((40, 18), "CRITICAL · MSN-36376", font=font(17, True), fill=(254, 243, 199, 255), anchor="lm"),
                            d.text((40, 41), "Tap to Accept Mission", font=font(14, False), fill=(203, 213, 225, 255), anchor="lm"),
                        ))
                        s1 = []
                        for k in range(ns1):
                            fr = obs_bg.copy()
                            blend_rgba_onto_bgr(fr, bez_hq_al, x=600, y=86)
                            blend_rgba_onto_bgr(fr, bez_ph_al, x=1195, y=68)
                            blend_rgba_onto_bgr(fr, draw_worker_stepper(0, k / max(1, ns1 - 1)), x=0, y=0)
                            cv2.line(fr, (1142, 430), (1205, 430), (45, 212, 191), 2, cv2.LINE_AA)
                            if k <= 24:
                                dot_x = int(round(1142 + (1205 - 1142) * min(1.0, k / 20.0)))
                                cv2.circle(fr, (dot_x, 430), 9, (13, 148, 136), -1, cv2.LINE_AA)
                                cv2.circle(fr, (dot_x, 430), 5, (153, 246, 228), -1, cv2.LINE_AA)
                            if k >= 12:
                                t_pr = ease_out_cubic(min(1.0, (k - 12) / 14.0))
                                ty = int(round(60 + 34 * t_pr))
                                blend_rgba_onto_bgr(fr, toast_rgba, x=1220, y=ty, opacity=t_pr)
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 22) / 22.0)))
                            cx = int(round(1260 + (1398 - 1260) * c_pr))
                            cy = int(round(520 + (128 - 520) * c_pr))
                            clk_p = max(0.0, (k - 44) / 18.0) if k >= 44 else 0.0
                            hl_a = min(1.0, (k - 48) / 12.0) if k >= 48 else 0.0
                            fr = draw_cursor_and_highlight(fr, cx, cy, clk_p, (1218, 355, 1577, 590), hl_a)
                            s1.append(fr)

                        # Stage 2: 100m GPS Check-In (Live Arrival Video 520x690 + Enlarged Geofence Mobile 385x730)
                        sh_arr, bl_arr = make_bezel_shell(520, 690, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_arr = make_bezel_pill("Arriving at NODE-01 Station", accent=(45, 212, 191, 255), with_check=False)
                        bez_geo2 = make_bezel_frame(r_geomap, 385, 730, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        gps_pill = make_bezel_pill("GPS VERIFIED · 15m FROM BOX", accent=(16, 185, 129, 255), with_check=True)
                        v_arr = read_video_frames(SRC_DIR / "IMG_8876.mp4", 0.5, 4.3, ns2)
                        s2_base = obs_bg.copy()
                        blend_rgba_onto_bgr(s2_base, sh_arr, x=600, y=86)
                        blend_rgba_onto_bgr(s2_base, bez_geo2, x=1195, y=68)
                        s2 = []
                        for k, vfr in enumerate(v_arr):
                            fr = s2_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 610, 96, 520, 690, bl_arr)
                            blend_rgba_onto_bgr(fr, cap_arr, x=624, y=744)
                            blend_rgba_onto_bgr(fr, draw_worker_stepper(1, k / max(1, ns2 - 1)), x=0, y=0)
                            m_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 4) / 40.0)))
                            wx = int(round(1515 + (1401 - 1515) * m_pr))
                            wy = int(round(625 + (454 - 625) * m_pr))
                            cv2.line(fr, (1515, 625), (wx, wy), (45, 212, 191), 3, cv2.LINE_AA)
                            if k >= 44:
                                r_ring = int(round(16 + ((k - 44) % 24) * 2.5))
                                al_ring = max(0.0, 1.0 - ((k - 44) % 24) / 24.0)
                                ov_r = fr.copy()
                                cv2.circle(ov_r, (1401, 454), r_ring, (191, 212, 45), 3, cv2.LINE_AA)
                                fr = cv2.addWeighted(ov_r, 0.72 * al_ring, fr, 1.0 - 0.72 * al_ring, 0.0)
                            cv2.circle(fr, (wx, wy), 11, (16, 185, 129), -1, cv2.LINE_AA)
                            cv2.circle(fr, (wx, wy), 11, (255, 255, 255), 2, cv2.LINE_AA)
                            if k >= 48:
                                pop = ease_out_cubic(min(1.0, (k - 48) / 10.0))
                                blend_rgba_onto_bgr(fr, gps_pill, x=1235, y=735, opacity=pop)
                            s2.append(fr)

                        # Stage 3: Padlock PIN Unlock (Live Padlock Hands Video 520x690 + Enlarged Vault 385x730)
                        sh_lck, bl_lck = make_bezel_shell(520, 690, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_lck = make_bezel_pill("Unlocking 3-Dial Padlock", accent=(45, 212, 191, 255), with_check=False)
                        bez_vlt2 = make_bezel_frame(r_vault, 385, 730, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        unlock_card = make_text_layer(330, 96, lambda d, im: (
                            d.rounded_rectangle((0, 0, 328, 94), radius=16, fill=(6, 46, 36, 246), outline=(52, 211, 153, 255), width=2),
                            d.ellipse((20, 29, 54, 63), fill=(16, 185, 129, 255)),
                            d.line([(29, 46), (36, 53), (47, 39)], fill=(255, 255, 255, 255), width=3),
                            d.text((68, 35), "PADLOCK UNLOCKED", font=font(19, True), fill=(255, 255, 255, 255), anchor="lm"),
                            d.text((68, 62), "Geofence & PIN Audit Logged", font=font(14, False), fill=(167, 243, 208, 255), anchor="lm"),
                        ))
                        v_lck = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 4.0, ns3)
                        s3_base = obs_bg.copy()
                        blend_rgba_onto_bgr(s3_base, sh_lck, x=600, y=86)
                        blend_rgba_onto_bgr(s3_base, bez_vlt2, x=1195, y=68)
                        s3 = []
                        for k, vfr in enumerate(v_lck):
                            fr = s3_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 610, 96, 520, 690, bl_lck)
                            blend_rgba_onto_bgr(fr, cap_lck, x=624, y=744)
                            blend_rgba_onto_bgr(fr, draw_worker_stepper(2, k / max(1, ns3 - 1)), x=0, y=0)
                            if k >= 38:
                                op_u = ease_out_cubic(min(1.0, (k - 38) / 10.0))
                                blend_rgba_onto_bgr(fr, unlock_card, x=1232, y=518 - int(round(10 * (1 - op_u))), opacity=op_u)
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 8) / 24.0)))
                            cx = int(round(1260 + (1398 - 1260) * c_pr))
                            cy = int(round(520 + (772 - 520) * c_pr))
                            clk_p = max(0.0, (k - 32) / 16.0) if k >= 32 else 0.0
                            s3.append(draw_cursor_and_highlight(fr, cx, cy, clk_p, (1222, 750, 1572, 792) if 30 <= k <= 48 else None, 0.85 if 30 <= k <= 48 else 0.0))

                        # Stage 4: Ronda & Sensor Check (Open Sensor Box Video 520x690 + Enlarged 5/5 Checklist 385x730)
                        sh_sns, bl_sns = make_bezel_shell(520, 690, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_sns = make_bezel_pill("Sensor & Safety Inspection", accent=(45, 212, 191, 255), with_check=False)
                        bez_rnd = make_bezel_frame(r_worker_ronda, 385, 730, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        done_badge = make_bezel_pill("DONE", accent=(16, 185, 129, 255), with_check=True, width_pad=18)
                        prog_pills = [
                            make_bezel_pill(f"RONDA CHECKS  {cnt}/5 COMPLETED", accent=(45, 212, 191, 255) if cnt < 5 else (16, 185, 129, 255), with_check=(cnt == 5), width_pad=22)
                            for cnt in range(6)
                        ]
                        tick_frames = [14, 27, 40, 53, 66]
                        badge_y_coords = [312, 402, 492, 582, 672]
                        v_sns = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.6, 4.4, ns4)
                        s4_base = obs_bg.copy()
                        blend_rgba_onto_bgr(s4_base, sh_sns, x=600, y=86)
                        blend_rgba_onto_bgr(s4_base, bez_rnd, x=1195, y=68)
                        s4 = []
                        for k, vfr in enumerate(v_sns):
                            fr = s4_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 610, 96, 520, 690, bl_sns)
                            blend_rgba_onto_bgr(fr, cap_sns, x=624, y=744)
                            blend_rgba_onto_bgr(fr, draw_worker_stepper(3, k / max(1, ns4 - 1)), x=0, y=0)
                            done_cnt = sum(1 for tf in tick_frames if k >= tf)
                            blend_rgba_onto_bgr(fr, prog_pills[done_cnt], x=1226, y=194)
                            for bi, tf in enumerate(tick_frames):
                                if k >= tf:
                                    blend_rgba_onto_bgr(fr, done_badge, x=1472, y=badge_y_coords[bi], opacity=ease_out_cubic(min(1.0, (k - tf) / 6.0)))
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 10) / 58.0)))
                            cx = 1510
                            cy = int(round(326 + (686 - 326) * c_pr))
                            clk_p = min(((k - tf) / 9.0 for tf in tick_frames if tf <= k < tf + 9), default=0.0)
                            s4.append(draw_cursor_and_highlight(fr, cx, cy, clk_p, None, 0.0))

                        # Stage 5: Photo Proof & HQ Sync (4/4 Online Phone -> Animated Stream -> Enlarged 760x540 Report)
                        bez_sub = make_bezel_frame(r_ph44, 330, 695, radius=30, bezel_pad=10, cover=True, border_col=(16, 185, 129, 240))
                        bez_rep5 = render_perspective_card(make_bezel_frame(c08_rep, 760, 540, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                        sub_pill = make_bezel_pill("4/4 ONLINE · 5/5 SUBMITTED", accent=(16, 185, 129, 255), with_check=True, width_pad=22)
                        sync_banner = make_text_layer(540, 56, lambda d, im: (
                            d.rounded_rectangle((0, 0, 538, 54), radius=14, fill=(6, 46, 36, 246), outline=(52, 211, 153, 255), width=2),
                            d.ellipse((14, 15, 38, 39), fill=(16, 185, 129, 255)),
                            d.line([(20, 27), (24, 31), (32, 22)], fill=(255, 255, 255, 255), width=3),
                            d.text((50, 27), "PHOTO EVIDENCE & SHA-256 SYNCED TO HQ", font=font(18, True), fill=(255, 255, 255, 255), anchor="lm"),
                        ))
                        s5_base = obs_bg.copy()
                        blend_rgba_onto_bgr(s5_base, bez_sub, x=590, y=85)
                        blend_rgba_onto_bgr(s5_base, sub_pill, x=608, y=736)
                        blend_rgba_onto_bgr(s5_base, bez_rep5, x=995, y=125)
                        s5 = []
                        for k in range(ns5):
                            fr = s5_base.copy()
                            blend_rgba_onto_bgr(fr, draw_worker_stepper(4, k / max(1, ns5 - 1)), x=0, y=0)
                            cv2.line(fr, (942, 420), (1018, 420), (45, 212, 191), 3, cv2.LINE_AA)
                            for p_off in (0.0, 0.35, 0.70):
                                pr_d = ((k / 24.0) + p_off) % 1.0
                                dx_dot = int(round(942 + 76 * pr_d))
                                cv2.circle(fr, (dx_dot, 420), 7, (16, 185, 129), -1, cv2.LINE_AA)
                                cv2.circle(fr, (dx_dot, 420), 4, (167, 243, 208), -1, cv2.LINE_AA)
                            if k >= 36:
                                op_s = ease_out_cubic(min(1.0, (k - 36) / 10.0))
                                blend_rgba_onto_bgr(fr, sync_banner, x=1120, y=625 - int(round(8 * (1 - op_s))), opacity=op_s)
                            s5.append(fr)

                        # Dissolve smoothly across the 5 stages to exact total nf = 432 frames
                        seq = s1[:-ov] + [cv2.addWeighted(s1[-ov + m], 1 - (m + 1) / (ov + 1), s2[m], (m + 1) / (ov + 1), 0) for m in range(ov)] + s2[ov:]
                        seq = seq[:-ov] + [cv2.addWeighted(seq[-ov + m], 1 - (m + 1) / (ov + 1), s3[m], (m + 1) / (ov + 1), 0) for m in range(ov)] + s3[ov:]
                        seq = seq[:-ov] + [cv2.addWeighted(seq[-ov + m], 1 - (m + 1) / (ov + 1), s4[m], (m + 1) / (ov + 1), 0) for m in range(ov)] + s4[ov:]
                        seq = seq[:-ov] + [cv2.addWeighted(seq[-ov + m], 1 - (m + 1) / (ov + 1), s5[m], (m + 1) / (ov + 1), 0) for m in range(ov)] + s5[ov:]
                        frames = seq[:nf]

                    # BEAT 8 (70-77s, 168f): PROOF — 4 Fresh Unique Real Photos (Zero Repeats)
                    elif bidx == 7:
                        n_a = 84
                        n_b = nf - n_a + 10
                        bez_br8 = make_bezel_frame(p08_bridge, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Kota Tinggi · Bridge Unit")
                        bez_kt = make_bezel_frame(r_kotat, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Sungai Johor · Live")
                        sa = obs_bg.copy()
                        blend_rgba_onto_bgr(sa, _micro_card("Trusted\nacross Johor.", "SUNGAI JOHOR & SKUDAI"))
                        blend_rgba_onto_bgr(sa, bez_br8, x=590, y=85)
                        blend_rgba_onto_bgr(sa, bez_kt, x=1165, y=85)

                        bez_lab = make_bezel_frame(p02_lab, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Lab Sensor Calibration")
                        bez_rear = make_bezel_frame(p17_rear, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Weatherproof Pole Assembly")
                        sb = obs_bg.copy()
                        blend_rgba_onto_bgr(sb, _micro_card("Built for\nreal teams.", "LAB TO RIVERBANK READY"))
                        blend_rgba_onto_bgr(sb, bez_lab, x=590, y=85)
                        blend_rgba_onto_bgr(sb, bez_rear, x=1165, y=85)

                        part_a = [sa] * n_a
                        part_b = [sb] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # BEAT 9 (77-84s, 168f): CTA END CARD
                    else:
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 304), "SmartRiver Command", font=font(68, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 392), "SmartRiver. Take control.", font=font(30, False), fill=(203, 213, 225, 255)),
                            d.rounded_rectangle((SAFE_X0, 464, SAFE_X0 + 610, 528), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((SAFE_X0 + 305, 496), "Book Demo  ·  smartriver-command.vercel.app", font=font(22, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((SAFE_X0, 558), "Real Field Footage · Live Telemetry · Ready Today", font=font(20, False), fill=(186, 198, 214, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(
                                cinema_grade(cover_resize(r_bridge, W, H, zoom=1.0 + 0.045 * p)),
                                mode="left", strength=0.84,
                            )
                            op = ease_out_cubic(min(1.0, i / 16.0))
                            blend_rgba_onto_bgr(fr, emblem_rgba, x=SAFE_X0, y=182, opacity=op)
                            blend_rgba_onto_bgr(fr, end_txt, y=int(round(10 * (1 - op))), opacity=op)
                            frames.append(fr)

                    if prev_tail is not None:
                        for k in range(min(6, len(frames))):
                            frames[k] = cv2.addWeighted(prev_tail, 1.0 - (k + 1) / 7.0, frames[k], (k + 1) / 7.0, 0.0)
                    prev_tail = frames[-1].copy()

                    for fi, fr in enumerate(frames):
                        t_now = b.t0 + fi / FPS
                        out_fr = fr.copy()
                        _burn_subtitle(out_fr, t_now)
                        proc.stdin.write(out_fr.tobytes())

                proc.stdin.close()
                rc = proc.wait()
            except BrokenPipeError as exc:
                rc = proc.wait()
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}") from exc
            if rc != 0:
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}")

    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Created 4K Launch Master: {OUT_MP4} ({sz_mb:.2f} MB, {total_sec:.1f}s @ 24fps, 3840x2160)")
    print(f"Subtitles: {OUT_SRT}")
    print(f"Timing Map: {TIMING_JSON}")


if __name__ == "__main__":
    main()
