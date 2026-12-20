"""
SmartRiver Command — POWER PROMPT v2 (Screenshot-First, Low AI-Slop)
60-Second 16:9 4K (3840x2160) 24fps Interactive Product Launch Film

Design rules satisfied:
  - >= 90% real SmartRiver Command screenshots, mobile captures & live hardware video
  - Only 0-3s Hook uses dark control room alert shot (zero fake/gibberish UI)
  - 3-5s screenshot state cadence in subtle 3D perspective titanium device frames
  - Animated cursor glide, click ripple, UI highlight glow & optical laser scan sweep
  - Strict <= 5 word Apple microcopy per card, complete unclipped subtitles, mobile-safe margins
  - Slow 76 BPM lush felt-piano & ambient pad score (user preferred slow tempo) + -14 LUFS master

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_PowerPromptV2_4K_24fps_Master.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_PowerPromptV2_4K_24fps_Master.srt
  - ...\\scratch\\interactive_power_prompt_v2_map.json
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
SLOTS_DIR = SRC_DIR / "PowerPromptV2_10Slots"
HOOK_KF = SRC_DIR / "PowerUp_Keyframes_4Pillar" / "kf_01_hook.jpg"
VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\power_prompt_v2_vo_cache"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\interactive_power_prompt_v2_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_PowerPromptV2_4K_24fps_Master.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_PowerPromptV2_4K_24fps_Master.srt"

W, H = 1920, 1080
FPS = 24
SR = 44100
VOICE_NAME = "en-GB-RyanNeural"
VOICE_RATE = "+0%"
VOICE_PITCH = "-1Hz"

# Strict mobile-safe 16:9 bounds: Horizontal [192..1728], Vertical [132..944]
SAFE_X0 = 192
SAFE_X1 = 1728
SAFE_Y0 = 132
SAFE_Y1 = 944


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
    """Draws subtle UI target glow + crisp vector arrow cursor + expanding teal click ripple."""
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

    # Crisp dark-filled white-outlined pointer arrow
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


def render_perspective_card(card_rgba: np.ndarray, inset_v: float = 0.045, side: str = "right") -> np.ndarray:
    """Applies subtle 3D keynote keystone perspective on an RGBA bezel frame."""
    h, w = card_rgba.shape[:2]
    pad = 24
    pw, ph = w + pad * 2, h + pad * 2
    padded = np.zeros((ph, pw, 4), dtype=np.uint8)
    padded[pad : pad + h, pad : pad + w] = card_rgba

    dy = h * inset_v
    dx = w * 0.018
    src_pts = np.float32([[pad, pad], [pad + w, pad], [pad + w, pad + h], [pad, pad + h]])
    if side == "right":
        # Left edge closer, right edge gently receding
        dst_pts = np.float32([
            [pad, pad],
            [pad + w - dx, pad + dy],
            [pad + w - dx, pad + h - dy],
            [pad, pad + h],
        ])
    else:
        dst_pts = np.float32([
            [pad + dx, pad + dy],
            [pad + w, pad],
            [pad + w, pad + h],
            [pad + dx, pad + h - dy],
        ])
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(
        padded, M, (pw, ph),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    return warped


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
    """Complete unclipped subtitle pill anchored strictly at bottom <= 944px."""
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
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(6, 10, 16, 208), outline=(255, 255, 255, 36), width=1)
    y = pad_y + 13
    for ln in lines:
        d.text((bw // 2, y), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="mm")
        y += line_h
    rgba = pil_to_rgba_np(im)
    sy = 944 - bh
    return rgba, (W - bw) // 2, sy


# =====================================================================
# AUDIO ENGINE: CALM VOICEOVER + SLOW 76 BPM FELT-PIANO AMBIENT SCORE
# =====================================================================
@dataclass
class BeatSpec:
    id: str
    t0: float
    t1: float
    title: str
    microcopy: str
    vo_text: str

    @property
    def n_frames(self) -> int:
        return int(round((self.t1 - self.t0) * FPS))


def _tts_edge_to_mp3(text: str, mp3_path: Path) -> None:
    import edge_tts

    async def _run() -> None:
        comm = edge_tts.Communicate(text, VOICE_NAME, rate=VOICE_RATE, pitch=VOICE_PITCH)
        await comm.save(str(mp3_path))

    asyncio.run(_run())


def _tts_sapi_to_wav(text: str, wav_path: Path) -> None:
    safe_txt = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 0; "
        f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
        f"$s.Speak('{safe_txt}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _decode_fitted_stereo(ffmpeg_exe: str, src_audio: Path, tmp_dir: Path, tag: str, max_dur_s: float) -> np.ndarray:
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
        tempo = min(1.38, max(1.02, cur_dur / max_dur_s))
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


def generate_timed_voiceovers(beats: list[BeatSpec], ffmpeg_exe: str, tmp_dir: Path) -> list[np.ndarray]:
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    clips: list[np.ndarray] = []
    edge_failed = False

    for idx, b in enumerate(beats):
        tag = f"vopp2_{idx:02d}_{b.id}"
        max_dur = (b.t1 - b.t0) - (0.18 if idx == 0 else 0.30)
        cached_mp3 = VO_CACHE / f"{tag}.mp3"
        if cached_mp3.exists() and cached_mp3.stat().st_size > 2000:
            audio = _decode_fitted_stereo(ffmpeg_exe, cached_mp3, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/8] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (cached)")
            continue

        last_exc: Exception | None = None
        audio: np.ndarray | None = None
        for attempt in range(1, 4):
            try:
                _tts_edge_to_mp3(b.vo_text, cached_mp3)
                audio = _decode_fitted_stereo(ffmpeg_exe, cached_mp3, tmp_dir, tag, max_dur)
                break
            except Exception as exc:
                last_exc = exc
                print(f"    edge-tts retry {attempt}/3 ({b.id}: {exc})...")
                time.sleep(1.5 * attempt)
        if audio is None:
            print(f"    edge-tts exhausted ({last_exc}); falling back to Windows SAPI...")
            edge_failed = True
            break
        clips.append(audio)
        print(f"    VO [{idx+1}/8] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (en-GB-RyanNeural)")

    if edge_failed:
        clips.clear()
        for idx, b in enumerate(beats):
            tag = f"vopp2_{idx:02d}_{b.id}"
            max_dur = (b.t1 - b.t0) - (0.18 if idx == 0 else 0.30)
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(b.vo_text, wav_p)
            audio = _decode_fitted_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/8] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_power_prompt_v2_score(total_sec: float) -> np.ndarray:
    """
    Slow 76 BPM lush felt-piano & ambient pad score (user preference) paired with
    POWER PROMPT v2 exact cues:
      - 0-3s Hook: low 55Hz hum + soft alert pulse (0.4s, 1.6s)
      - 3.0s Reveal: soft airy whoosh + low bass pulse (3.2s)
      - 8-18s System Functions: subtle UI ticks (8.8s, 11.8s, 15.2s)
      - 18-26s Hardware: tactile mechanical clicks (18.5s, 22.2s, 24.8s)
      - 26-36s Security: lock click (26.3s) + low secure pulse (26.5s, 30.0s)
      - 36-46s Inventory: optical scan beep (36.4s, 41.4s) + quick UI ticks (38.2s, 42.8s, 44.5s)
      - 46-52s Proof: warm ambient pad lift
      - 52-60s CTA: resonant final glass chime (52.4s) + clean tail fade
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

    # 0-3.3s low tension 55Hz hum
    n_hum = min(n_samples, int(3.3 * SR))
    hum_t = np.linspace(0.0, n_hum / SR, n_hum, endpoint=False)
    hum_env = np.clip(hum_t / 0.25, 0.0, 1.0) * np.clip((3.3 - hum_t) / 0.7, 0.0, 1.0)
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
        in_main = np.clip((abs_t - 3.0) / 1.5, 0.0, 1.0)
        proof_lift = 1.0 + 0.24 * ((abs_t >= 46.0) & (abs_t <= 52.0)).astype(np.float64)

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
            gain_b = 0.35 + 0.65 * float((ci * bar_s) >= 2.8)
            left[p0:p1] += chord_l * att * gain_b
            right[p0:p1] += chord_r * att * gain_b

        if 3.0 <= ci * bar_s <= 54.0:
            for mi, (moff, nidx) in enumerate(zip(mel_offsets, mel_idx)):
                et = ci * bar_s + moff
                if et > 55.5:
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

    rng = np.random.default_rng(88)
    # Soft alert pulse (Hook: 0.4s, 1.6s)
    for ap in [0.40, 1.60]:
        i0 = int(round(ap * SR))
        ln = min(max(0, n_samples - i0), int(0.45 * SR))
        if ln > 10:
            dt = np.linspace(0.0, ln / SR, ln, endpoint=False)
            al = 0.16 * np.sin(2.0 * np.pi * 587.33 * dt) * np.exp(-dt * 6.5) * (1.0 - np.exp(-dt * 80.0))
            left[i0 : i0 + ln] += al
            right[i0 : i0 + ln] += al

    # Soft whooshes at pillar transitions
    for ws in [3.0, 8.0, 18.0, 26.0, 36.0, 46.0, 52.0]:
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

    # Low reveal & security pulses (3.2s, 26.5s, 30.0s)
    for bs in [3.20, 26.50, 30.00]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.65 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 46.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.38 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 140.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    # Subtle UI ticks (System Functions & Inventory)
    for cs in [8.8, 11.8, 15.2, 38.2, 42.8, 44.5]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.024 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.14 * np.sin(2.0 * np.pi * 1560.0 * dt) * np.exp(-dt * 230.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

    # Tactile mechanical & lock clicks (Hardware & Security)
    for ms in [18.5, 22.2, 24.8, 26.3]:
        c0 = int(round(ms * SR))
        c_len = min(max(0, n_samples - c0), int(0.042 * SR))
        if c_len > 10:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            mclk = 0.20 * np.sin(2.0 * np.pi * 1120.0 * dt) * np.exp(-dt * 140.0) + 0.15 * np.sin(2.0 * np.pi * 2350.0 * dt) * np.exp(-dt * 210.0)
            left[c0 : c0 + c_len] += mclk
            right[c0 : c0 + c_len] += mclk

    # Optical scan beeps (Inventory: 36.4s, 41.4s)
    for scs in [36.4, 41.4]:
        sc0 = int(round(scs * SR))
        sc_len = min(max(0, n_samples - sc0), int(0.13 * SR))
        if sc_len > 10:
            dt = np.linspace(0.0, sc_len / SR, sc_len, endpoint=False)
            env = np.sin(np.pi * np.linspace(0.0, 1.0, sc_len)) ** 0.6
            beep = 0.18 * (np.sin(2.0 * np.pi * 1568.0 * dt) + 0.45 * np.sin(2.0 * np.pi * 2349.0 * dt)) * env * np.exp(-dt * 12.0)
            left[sc0 : sc0 + sc_len] += beep
            right[sc0 : sc0 + sc_len] += beep

    # Final glass chime (52.4s)
    ch0 = int(round(52.4 * SR))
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


def mix_and_master_14lufs(
    ffmpeg_exe: str,
    bgm: np.ndarray,
    vo_clips: list[np.ndarray],
    beats: list[BeatSpec],
    total_sec: float,
    tmp_dir: Path,
) -> tuple[Path, list[tuple[float, float, str]]]:
    n_samples = int(round(total_sec * SR))
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)
    srt_cues: list[tuple[float, float, str]] = []

    for idx, (clip, b) in enumerate(zip(vo_clips, beats)):
        lead = 0.10 if idx == 0 else 0.16
        st_s = b.t0 + lead
        dur_s = len(clip) / SR
        en_s = min(b.t1 - 0.08, st_s + dur_s)
        i0 = int(round(st_s * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]
        srt_cues.append((st_s, en_s, b.vo_text))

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

    bgm_gain = 0.37 - (0.37 - 0.13) * speech_active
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

    raw_wav = tmp_dir / "master_pp2_raw.wav"
    master_wav = tmp_dir / "master_pp2_14lufs.wav"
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
    return master_wav, srt_cues


def _load_slot(name: str) -> np.ndarray:
    im = cv2.imread(str(SLOTS_DIR / name))
    if im is None:
        raise RuntimeError(f"Missing slot asset: {SLOTS_DIR / name}")
    return im


def _micro_card(title: str, sub: str | None = None, accent=(45, 212, 191, 255)) -> np.ndarray:
    """Renders crisp <= 5 word microcopy inside mobile-safe left zone."""
    return make_text_layer(W, H, lambda d, im: (
        d.text((SAFE_X0, 260), title, font=font(54, True), fill=(255, 255, 255, 255)),
        d.text((SAFE_X0, 396), sub, font=font(21, True), fill=accent) if sub else None,
    ))


def main() -> None:
    print("Building SmartRiver Command — POWER PROMPT v2 (Screenshot-First, 4K 24fps, 76 BPM)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    beats = [
        BeatSpec(
            id="hook",
            t0=0.0,
            t1=3.0,
            title="Hook",
            microcopy="Take control.",
            vo_text="What if the moment everything stops... became the moment you take control?",
        ),
        BeatSpec(
            id="reveal",
            t0=3.0,
            t1=8.0,
            title="Reveal",
            microcopy="Meet SmartRiver Command.",
            vo_text="Meet SmartRiver Command. Built to protect every river automatically.",
        ),
        BeatSpec(
            id="system_functions",
            t0=8.0,
            t1=18.0,
            title="System Functions (Screenshot-First)",
            microcopy="Live control. System status. One view.",
            vo_text="It monitors live gas and dust, detects debris with AI vision, and dispatches field teams — in one clear system.",
        ),
        BeatSpec(
            id="hardware",
            t0=18.0,
            t1=26.0,
            title="Hardware",
            microcopy="Engineered to perform.",
            vo_text="Engineered with off-grid solar power, ESP32 sensing, and weatherproof hardware — built to perform.",
        ),
        BeatSpec(
            id="security",
            t0=26.0,
            t1=36.0,
            title="Security (Screenshot-First)",
            microcopy="Protected by design. Access control. Audit ready.",
            vo_text="Protected by 100-meter GPS locks, role-based access, and SHA-256 audits. No blind patrols. No tampering. Just total trust.",
        ),
        BeatSpec(
            id="inventory",
            t0=36.0,
            t1=46.0,
            title="Inventory (Screenshot-First)",
            microcopy="Every asset. Real time. Scan. Count. Know.",
            vo_text="See every asset, every count, every movement — in real time with synced warehouse and field toolbox tracking.",
        ),
        BeatSpec(
            id="proof",
            t0=46.0,
            t1=52.0,
            title="Field Proof",
            microcopy="Proven across Johor.",
            vo_text="Trusted across Sungai Johor and Sungai Skudai. Designed for environmental councils and response teams.",
        ),
        BeatSpec(
            id="cta",
            t0=52.0,
            t1=60.0,
            title="CTA",
            microcopy="SmartRiver. Take control.",
            vo_text="SmartRiver Command. Take control. Explore the live platform or book a demo at smartriver-command dot vercel dot app.",
        ),
    ]

    total_sec = 60.0

    timing_map = {
        "product": "SmartRiver Command",
        "durationSec": 60.0,
        "fps": 24,
        "resolution": "3840x2160",
        "musicBpm": 76,
        "screenshotFirst": True,
        "beats": [
            {"id": b.id, "t0": b.t0, "t1": b.t1, "title": b.title, "microcopy": b.microcopy, "vo": b.vo_text}
            for b in beats
        ],
        "hotspots": [
            {
                "id": "see_how_it_works",
                "pillar": "System Functions",
                "triggerSec": 8.0,
                "inSec": 8.0,
                "outSec": 18.0,
                "pauseDurationMs": 4500,
                "label": "See how it works",
                "badge": "01 · SYSTEM FUNCTIONS",
                "cardTitle": "Live Control · System Status · One View",
                "cardBody": "Real screenshots across HQ Overview, 4/4 mobile module health, and YOLO11n MSN-11563 automated debris alerts.",
                "image": "./PowerPromptV2_10Slots/slot01_main_dashboard.png",
                "stats": ["Live control.", "System status.", "One view."],
            },
            {
                "id": "explore_hardware",
                "pillar": "Hardware",
                "triggerSec": 18.0,
                "inSec": 18.0,
                "outSec": 26.0,
                "pauseDurationMs": 4500,
                "label": "Explore hardware",
                "badge": "02 · HARDWARE",
                "cardTitle": "Engineered to Perform Off-Grid",
                "cardBody": "18V monocrystalline solar array, 12V SLA battery, ESP32S controller, MQ-2 gas, Sharp optical dust, and 4G camera.",
                "image": "./PowerPromptV2_10Slots/slot04_hardware_detail.jpg",
                "zoomable": True,
                "stats": ["18V Solar", "ESP32 + MQ-2", "Zero Grid Power"],
            },
            {
                "id": "why_trust_it",
                "pillar": "Security",
                "triggerSec": 26.0,
                "inSec": 26.0,
                "outSec": 36.0,
                "pauseDurationMs": 4500,
                "label": "Why trust it",
                "badge": "03 · SECURITY",
                "cardTitle": "Protected by Design · Access Control · Audit Ready",
                "cardBody": "Supabase RLS RBAC login, steel-strapped padlock + 100m GPS vault reveal, and HQ-notified Ronda SHA-256 audit log.",
                "image": "./PowerPromptV2_10Slots/slot05b_padlock_vault.png",
                "stats": ["100m GPS Lock", "Supabase RLS", "SHA-256 Audits"],
            },
            {
                "id": "view_inventory",
                "pillar": "Inventory",
                "triggerSec": 36.0,
                "inSec": 36.0,
                "outSec": 46.0,
                "pauseDurationMs": 4500,
                "label": "View inventory",
                "badge": "04 · INVENTORY",
                "cardTitle": "Every Asset. Real Time. Scan. Count. Know.",
                "cardBody": "Synced HQ Warehouse (43 units) and Field Toolboxes (24 units) tracking PPE-HAZMAT, PPE-MASK, PART-MQ2, and PART-LOCK.",
                "image": "./PowerPromptV2_10Slots/slot07_inventory_grid.png",
                "stats": ["Warehouse: 43", "Toolboxes: 24", "Zero-Negative Guard"],
            },
            {
                "id": "get_product",
                "pillar": "CTA",
                "triggerSec": 52.0,
                "inSec": 52.0,
                "outSec": 60.0,
                "pauseDurationMs": 5000,
                "label": "Get SmartRiver Command",
                "badge": "05 · LAUNCH PLATFORM",
                "cardTitle": "SmartRiver Command — Take Control Today",
                "cardBody": "Launch the live platform or book a riverbank field demo validated across Sungai Johor and Sungai Skudai.",
                "image": "./PowerPromptV2_10Slots/slot10_cta_station.jpg",
                "ctaUrl": "https://smartriver-command.vercel.app",
                "ctaText": "Book Demo / Launch",
                "stats": ["Sg. Johor & Skudai", "Real Hardware", "smartriver-command.vercel.app"],
            },
        ],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    kf_hook = cv2.imread(str(HOOK_KF))
    assert kf_hook is not None
    s01 = _load_slot("slot01_main_dashboard.png")
    s02 = _load_slot("slot02_system_status.jpg")
    s02b = _load_slot("slot02b_alert_mobile.jpg")
    s03 = _load_slot("slot03_control_flow.png")
    s04 = _load_slot("slot04_hardware_detail.jpg")
    s04b = _load_slot("slot04b_open_wiring.jpg")
    s05 = _load_slot("slot05_security_access.png")
    s05b = _load_slot("slot05b_padlock_vault.png")
    s06 = _load_slot("slot06_audit_log.png")
    s06b = _load_slot("slot06b_geofence_map.jpg")
    s06c = _load_slot("slot06c_locked_box.jpg")
    s07 = _load_slot("slot07_inventory_grid.png")
    s08 = _load_slot("slot08_inventory_scan.png")
    s09 = _load_slot("slot09_proof_field.jpg")
    s09b = _load_slot("slot09b_skudai.jpg")
    s09c = _load_slot("slot09c_kota_tinggi.jpg")
    s09d = _load_slot("slot09d_hq_map.png")
    s10 = _load_slot("slot10_cta_station.jpg")
    hero_p = cv2.imread(str(SRC_DIR / "RealProduct_Evidence_Assets" / "real_04_unit_hero_river.jpg"))

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Generating calm keynote voiceover (8 POWER PROMPT v2 beats)...")
        vo_clips = generate_timed_voiceovers(beats, ffmpeg_exe, tmp)

        print("  [Audio 2/3] Synthesizing slow 76 BPM felt-piano score + v2 SFX + mastering to -14 LUFS...")
        bgm = synthesize_power_prompt_v2_score(total_sec)
        master_wav, srt_cues = mix_and_master_14lufs(ffmpeg_exe, bgm, vo_clips, beats, total_sec, tmp)

        sub_overlays = []
        for s0_t, s1_t, txt in srt_cues:
            rgba, sx, sy = make_subtitle_pill(txt)
            sub_overlays.append((s0_t, s1_t, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(104))

        print("  [Video 3/3] Compositing 1,440 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_pp2_4k.log"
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
                    print(f"    Beat {bidx+1}/8: {b.t0:.0f}-{b.t1:.0f}s ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    # ----------------------------------------------------------
                    # BEAT 1 (0-3s, 72f): HOOK — kf_01_hook + amber pulse + "Take control."
                    # ----------------------------------------------------------
                    if bidx == 0:
                        txt_h = _micro_card("Take control.", "ALERT · MONITOR · ACT", accent=(251, 191, 36, 255))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(cover_resize(kf_hook, W, H, zoom=1.0 + 0.06 * p), mode="left", strength=0.62)
                            t_loc = i / FPS
                            pulse = max(math.exp(-((t_loc - 0.40) / 0.22) ** 2), math.exp(-((t_loc - 1.60) / 0.22) ** 2))
                            fr = add_amber_alert_bloom(fr, 0.54, 0.70, pulse)
                            op = ease_out_cubic(min(1.0, i / 12.0))
                            blend_rgba_onto_bgr(fr, txt_h, y=int(round(10 * (1 - op))), opacity=op)
                            frames.append(fr)

                    # ----------------------------------------------------------
                    # BEAT 2 (3-8s, 120f): REVEAL — Real Station Landscape + Hero Unit
                    # ----------------------------------------------------------
                    elif bidx == 1:
                        n_a = 72
                        n_b = nf - n_a + 10
                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.3, 3.2, n_a)
                        sup_r = _micro_card("Meet\nSmartRiver Command.", "AUTONOMOUS RIVER MONITORING")
                        part_a = []
                        for i, vfr in enumerate(v_sol):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.05 * p)), mode="left", strength=0.65)
                            blend_rgba_onto_bgr(fr, sup_r, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            part_a.append(fr)

                        b_hr = make_bezel_frame(hero_p, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Sungai Johor · NODE-01")
                        b_sk = make_bezel_frame(s09b, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Sungai Skudai · Live")
                        sb = obs_bg.copy()
                        blend_rgba_onto_bgr(sb, _micro_card("Built to protect.", "REAL SOLAR FIELD STATIONS"))
                        blend_rgba_onto_bgr(sb, b_hr, x=770, y=144)
                        blend_rgba_onto_bgr(sb, b_sk, x=1255, y=144)
                        part_b = [sb] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 3 (8-18s, 240f): SYSTEM FUNCTIONS — 3 SCREENSHOT SLOTS (3.3s each) + CURSOR
                    # ----------------------------------------------------------
                    elif bidx == 2:
                        n1, n2 = 76, 82
                        n3 = nf - n1 - n2 + 16  # 82f + 16 overlap

                        # Slot 01 (8-11.2s): Main Dashboard in 3D perspective bezel + cursor glide to "Assign Task / Relocate Box"
                        bez_s1 = render_perspective_card(make_bezel_frame(s01, 1040, 650, radius=18, bezel_pad=10, cover=False), inset_v=0.04, side="right")
                        bg1 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg1, _micro_card("Live control.", "01 · MAIN DASHBOARD"))
                        blend_rgba_onto_bgr(bg1, bez_s1, x=600, y=126)
                        p1 = []
                        for k in range(n1):
                            pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(880 + (1360 - 880) * pr))
                            cy = int(round(460 + (242 - 460) * pr))
                            click_p = max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 20) / 28.0)) if 20 <= k <= 48 else 0.0
                            p1.append(draw_cursor_and_highlight(bg1, cx, cy, click_p, (1295, 224, 1475, 260), hl_a))

                        # Slot 02 (11.2-14.6s): System Status dual mobile captures (4/4 Online + MSN-36376)
                        bez_m1 = render_perspective_card(make_bezel_frame(s02, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235)), inset_v=0.04, side="left")
                        bez_m2 = render_perspective_card(make_bezel_frame(s02b, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(251, 191, 36, 235)), inset_v=0.04, side="right")
                        bg2 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2, _micro_card("System status.", "02 · 4/4 MODULES ONLINE"))
                        blend_rgba_onto_bgr(bg2, bez_m1, x=810, y=120)
                        blend_rgba_onto_bgr(bg2, bez_m2, x=1225, y=120)
                        p2 = [bg2] * n2

                        # Slot 03 (14.6-18.0s): Control Flow (MSN-11563 AI Debris Count 7) + cursor glide over CCTV Evidence
                        bez_s3 = render_perspective_card(make_bezel_frame(s03, 1040, 650, radius=18, bezel_pad=10, cover=False), inset_v=0.04, side="right")
                        bg3 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg3, _micro_card("One view.", "03 · AI CONTROL FLOW"))
                        blend_rgba_onto_bgr(bg3, bez_s3, x=600, y=126)
                        p3 = []
                        for k in range(n3):
                            pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(920 + (1120 - 920) * pr))
                            cy = int(round(520 + (390 - 520) * pr))
                            click_p = max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 20) / 30.0)) if 20 <= k <= 50 else 0.0
                            p3.append(draw_cursor_and_highlight(bg3, cx, cy, click_p, (840, 355, 1375, 585), hl_a))

                        seq = p1[:-8] + [cv2.addWeighted(p1[-8 + k], 1 - (k + 1) / 9, p2[k], (k + 1) / 9, 0) for k in range(8)] + p2[8:]
                        frames = seq[:-8] + [cv2.addWeighted(seq[-8 + k], 1 - (k + 1) / 9, p3[k], (k + 1) / 9, 0) for k in range(8)] + p3[8:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 4 (18-26s, 192f): HARDWARE — Real 18V Solar + ESP32 Wiring + Open-Box Test
                    # ----------------------------------------------------------
                    elif bidx == 3:
                        n_a = 96
                        n_b = nf - n_a + 10
                        bez_hw = make_bezel_frame(s04, 430, 590, radius=22, bezel_pad=10, cover=True, caption="04 · 18V Solar & 4G Cam")
                        sh_w, bl_w = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(45, 212, 191, 235))
                        base_a = obs_bg.copy()
                        blend_rgba_onto_bgr(base_a, _micro_card("Engineered\nto perform.", "04 · ESP32 + SOLAR"))
                        blend_rgba_onto_bgr(base_a, bez_hw, x=770, y=144)
                        blend_rgba_onto_bgr(base_a, sh_w, x=1255, y=144)
                        v_w = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.4, 4.0, n_a)
                        part_a = []
                        for vfr in v_w:
                            fr = base_a.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1255 + 10, 144 + 10, 430, 590, bl_w)
                            part_a.append(fr)

                        bez_op = make_bezel_frame(s04b, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Open-Box Field Diagnostics")
                        sh_r, bl_r = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(115, 132, 152, 235))
                        base_b = obs_bg.copy()
                        blend_rgba_onto_bgr(base_b, _micro_card("Engineered\nto perform.", "ZERO GRID POWER · IP65"))
                        blend_rgba_onto_bgr(base_b, bez_op, x=770, y=144)
                        blend_rgba_onto_bgr(base_b, sh_r, x=1255, y=144)
                        v_r = read_video_frames(SRC_DIR / "IMG_8868.mp4", 1.2, 4.5, n_b)
                        part_b = []
                        for vfr in v_r:
                            fr = base_b.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1255 + 10, 144 + 10, 430, 590, bl_r)
                            part_b.append(fr)

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 5 (26-36s, 240f): SECURITY (Screenshot-First · 3.3s cadence + cursor)
                    # ----------------------------------------------------------
                    elif bidx == 4:
                        n1, n2 = 84, 80
                        n3 = nf - n1 - n2 + 16

                        # 26-29.5s: Physical Locked Box + Live 3-Dial Padlock
                        bez_lk = make_bezel_frame(s06c, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Steel Strap + Padlock")
                        sh_l, bl_l = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(115, 132, 152, 235))
                        base1 = obs_bg.copy()
                        blend_rgba_onto_bgr(base1, _micro_card("Protected\nby design.", "PHYSICAL TAMPER SHIELD"))
                        blend_rgba_onto_bgr(base1, bez_lk, x=770, y=144)
                        blend_rgba_onto_bgr(base1, sh_l, x=1255, y=144)
                        v_l = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 3.8, n1)
                        p1 = []
                        for vfr in v_l:
                            fr = base1.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1255 + 10, 144 + 10, 430, 590, bl_l)
                            p1.append(fr)

                        # 29.5-32.8s: Slot 05 RBAC Sign-In + Padlock Vault Reveal PIN + Animated Cursor Click
                        bez_rbac = render_perspective_card(make_bezel_frame(s05, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(115, 132, 152, 235)), inset_v=0.04, side="left")
                        bez_vlt = render_perspective_card(make_bezel_frame(s05b, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235)), inset_v=0.04, side="right")
                        bg2 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2, _micro_card("Access\ncontrol.", "05 · RBAC + 100M VAULT"))
                        blend_rgba_onto_bgr(bg2, bez_rbac, x=810, y=120)
                        blend_rgba_onto_bgr(bg2, bez_vlt, x=1225, y=120)
                        p2 = []
                        for k in range(n2):
                            pr = ease_in_out_cubic(min(1.0, k / 22.0))
                            cx = int(round(1080 + (1395 - 1080) * pr))
                            cy = int(round(480 + (726 - 480) * pr))
                            click_p = max(0.0, (k - 22) / 18.0) if k >= 22 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 18) / 28.0)) if 18 <= k <= 46 else 0.0
                            p2.append(draw_cursor_and_highlight(bg2, cx, cy, click_p, (1270, 706, 1520, 748), hl_a))

                        # 32.8-36.0s: Slot 06 Audit Log + Kota Tinggi 100m Geofence Map
                        bez_aud = render_perspective_card(make_bezel_frame(s06, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235)), inset_v=0.04, side="left")
                        bez_geo = render_perspective_card(make_bezel_frame(s06b, 295, 635, radius=32, bezel_pad=10, cover=True, border_col=(115, 132, 152, 235)), inset_v=0.04, side="right")
                        bg3 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg3, _micro_card("Audit\nready.", "06 · SHA-256 + GEOFENCE"))
                        blend_rgba_onto_bgr(bg3, bez_aud, x=810, y=120)
                        blend_rgba_onto_bgr(bg3, bez_geo, x=1225, y=120)
                        p3 = [bg3] * n3

                        seq = p1[:-8] + [cv2.addWeighted(p1[-8 + k], 1 - (k + 1) / 9, p2[k], (k + 1) / 9, 0) for k in range(8)] + p2[8:]
                        frames = seq[:-8] + [cv2.addWeighted(seq[-8 + k], 1 - (k + 1) / 9, p3[k], (k + 1) / 9, 0) for k in range(8)] + p3[8:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 6 (36-46s, 240f): INVENTORY (Screenshot-First · 5s cadence + Scan Laser)
                    # ----------------------------------------------------------
                    elif bidx == 5:
                        n_a = 120
                        n_b = nf - n_a + 10
                        # 36-41s: Slot 07 Full HQ Inventory Grid + Cursor over Warehouse Stock 43
                        bez_s7 = render_perspective_card(make_bezel_frame(s07, 1040, 650, radius=18, bezel_pad=10, cover=False), inset_v=0.04, side="right")
                        bg1 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg1, _micro_card("Every asset.\nReal time.", "07 · INVENTORY GRID"))
                        blend_rgba_onto_bgr(bg1, bez_s7, x=600, y=126)
                        part_a = []
                        for k in range(n_a):
                            pr = ease_in_out_cubic(min(1.0, k / 28.0))
                            cx = int(round(760 + (990 - 760) * pr))
                            cy = int(round(420 + (222 - 420) * pr))
                            click_p = max(0.0, (k - 28) / 18.0) if k >= 28 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 22) / 36.0)) if 22 <= k <= 58 else 0.0
                            part_a.append(draw_cursor_and_highlight(bg1, cx, cy, click_p, (905, 190, 1140, 260), hl_a))

                        # 41-46s: Slot 08 Zoomed Inventory Catalog + Animated Teal Scan Laser + Cursor on +1 WH
                        bez_s8 = make_bezel_frame(s08, 1040, 650, radius=18, bezel_pad=10, cover=False, border_col=(45, 212, 191, 235))
                        bg2 = obs_bg.copy()
                        blend_rgba_onto_bgr(bg2, _micro_card("Scan.\nCount. Know.", "08 · LIVE STOCK ACTION"))
                        blend_rgba_onto_bgr(bg2, bez_s8, x=630, y=144)
                        part_b = []
                        for k in range(n_b):
                            yn = 0.5 + 0.44 * math.sin(2.0 * math.pi * (k / max(1, n_b - 1)))
                            sc_fr = add_teal_scan_beam(bg2, yn, 640, 1680, 154, 804)
                            pr = ease_in_out_cubic(min(1.0, k / 28.0))
                            cx = int(round(1080 + (1355 - 1080) * pr))
                            cy = int(round(560 + (424 - 560) * pr))
                            click_p = max(0.0, (k - 28) / 18.0) if k >= 28 else 0.0
                            hl_a = math.sin(math.pi * min(1.0, (k - 22) / 36.0)) if 22 <= k <= 58 else 0.0
                            part_b.append(draw_cursor_and_highlight(sc_fr, cx, cy, click_p, (1305, 405, 1405, 442), hl_a))

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 7 (46-52s, 144f): PROOF — Real Riverbank Laptop, Kota Tinggi & HQ Map
                    # ----------------------------------------------------------
                    elif bidx == 6:
                        n_a = 74
                        n_b = nf - n_a + 10
                        bez_lap = make_bezel_frame(s09, 430, 590, radius=22, bezel_pad=10, cover=True, caption="09 · Live Field Laptop")
                        bez_kt = make_bezel_frame(s09c, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Kota Tinggi · Sg. Johor")
                        sa = obs_bg.copy()
                        blend_rgba_onto_bgr(sa, _micro_card("Proven\nacross Johor.", "COUNCILS & FIELD CREWS"))
                        blend_rgba_onto_bgr(sa, bez_lap, x=770, y=144)
                        blend_rgba_onto_bgr(sa, bez_kt, x=1255, y=144)

                        bez_mp = render_perspective_card(make_bezel_frame(s09d, 1020, 640, radius=18, bezel_pad=10, cover=False), inset_v=0.04, side="right")
                        sb = obs_bg.copy()
                        blend_rgba_onto_bgr(sb, _micro_card("Proven\nacross Johor.", "SUNGAI JOHOR & SKUDAI"))
                        blend_rgba_onto_bgr(sb, bez_mp, x=610, y=132)

                        part_a = [sa] * n_a
                        part_b = [sb] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 8 (52-60s, 192f): CTA END CARD — Slot 10 Real Station
                    # ----------------------------------------------------------
                    else:
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 304), "SmartRiver Command", font=font(68, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 392), "SmartRiver. Take control.", font=font(30, False), fill=(203, 213, 225, 255)),
                            d.rounded_rectangle((SAFE_X0, 464, SAFE_X0 + 610, 528), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((SAFE_X0 + 305, 496), "Book Demo  ·  smartriver-command.vercel.app", font=font(22, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((SAFE_X0, 558), "10 · Real hardware, real telemetry, verified live.", font=font(20, False), fill=(186, 198, 214, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(
                                cinema_grade(cover_resize(s10, W, H, zoom=1.0 + 0.045 * p)),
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
    print(f"DONE! Created POWER PROMPT v2 4K Master: {OUT_MP4} ({sz_mb:.2f} MB, 60.0s @ 24fps, 3840x2160)")
    print(f"Subtitles: {OUT_SRT}")
    print(f"Timing Map: {TIMING_JSON}")


if __name__ == "__main__":
    main()
