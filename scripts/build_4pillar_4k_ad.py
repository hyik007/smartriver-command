"""
SmartRiver Command — 60-Second 4K 24fps 4-Pillar Interactive Product Launch Film
Showcases all 4 core pillars seamlessly:
  1. System Functions (8-18s)
  2. Hardware         (18-28s)
  3. Security         (28-38s)
  4. Inventory        (38-46s)
Uses the 8 bespoke generated 16:9 keyframes blended with verified field & live UI footage.
Renders 1920x1080 @ 24fps (1,440 exact frames) and upscales via Lanczos to true 4K (3840x2160).

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_4Pillar_4K_24fps_Master.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_4Pillar_4K_24fps_Master.srt
  - ...\\scratch\\interactive_4pillar_timing_map.json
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
KEYFRAMES_DIR = SRC_DIR / "PowerUp_Keyframes_4Pillar"
SHOTS_DIR = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_screenshots"
)
VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\apple_4pillar_vo_cache"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\interactive_4pillar_timing_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_4Pillar_4K_24fps_Master.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_4Pillar_4K_24fps_Master.srt"

W, H = 1920, 1080  # Composited crisp FHD -> Lanczos 3840x2160 4K UHD
FPS = 24
SR = 44100
VOICE_NAME = "en-GB-RyanNeural"
VOICE_RATE = "+6%"
VOICE_PITCH = "-1Hz"

# Strict mobile-safe 16:9 margins: >= 10% Horizontal [192..1728], >= 12% Vertical [130..950]
SAFE_X0 = 192
SAFE_X1 = 1728
SAFE_Y0 = 132
SAFE_Y1 = 948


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


def cover_resize(img: np.ndarray, tw: int, th: int, zoom: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0) -> np.ndarray:
    """Resize preserving aspect ratio with optional slow dolly zoom and micro-pan."""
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


def make_obsidian_bg(w: int, h: int, glow_cx: float = 0.5, glow_cy: float = 0.45, glow_r: float = 0.45, glow_rgb=(13, 148, 136)) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * glow_cx) / (w * glow_r)
    dy = (yy - h * glow_cy) / (h * glow_r)
    aura = np.exp(-(dx * dx + dy * dy) * 1.6)[:, :, None]
    base = np.array([7.0, 4.0, 2.0], dtype=np.float32)
    glow = np.array([glow_rgb[2], glow_rgb[1], glow_rgb[0]], dtype=np.float32) * 0.20
    return np.clip(base + glow * aura, 0, 255).astype(np.uint8)


_SCRIM_CACHE: dict[tuple[int, int, str, float], np.ndarray] = {}


def apply_directional_scrim(bgr: np.ndarray, mode: str = "left", strength: float = 0.72) -> np.ndarray:
    """Apply subtle gradient darkening scrim so minimalist typography pops with Apple-grade contrast."""
    h, w = bgr.shape[:2]
    key = (h, w, mode, strength)
    weight = _SCRIM_CACHE.get(key)
    if weight is None:
        if mode == "left":
            x = np.linspace(1.0, 0.0, w, dtype=np.float32)
            mask = np.clip((x - 0.30) / 0.70, 0.0, 1.0) ** 1.35
            weight = (1.0 - strength * mask)[None, :, None]
        elif mode == "right":
            x = np.linspace(0.0, 1.0, w, dtype=np.float32)
            mask = np.clip((x - 0.30) / 0.70, 0.0, 1.0) ** 1.35
            weight = (1.0 - strength * mask)[None, :, None]
        else:  # top_bottom
            y = np.linspace(0.0, 1.0, h, dtype=np.float32)
            top_m = np.clip((0.36 - y) / 0.36, 0.0, 1.0) ** 1.4
            bot_m = np.clip((y - 0.70) / 0.30, 0.0, 1.0) ** 1.3
            mask = np.clip(top_m + bot_m, 0.0, 1.0)
            weight = (1.0 - strength * mask)[:, None, None]
        _SCRIM_CACHE[key] = weight
    return np.clip(bgr.astype(np.float32) * weight, 0, 255).astype(np.uint8)


_DIAG_MAP: np.ndarray | None = None


def add_diagonal_sheen(bgr: np.ndarray, progress: float, intensity: float = 16.0) -> np.ndarray:
    """Subtle luxury glass/metal specular rim sweep across frame."""
    global _DIAG_MAP
    h, w = bgr.shape[:2]
    if _DIAG_MAP is None or _DIAG_MAP.shape != (h, w):
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        _DIAG_MAP = (xx / w) * 0.72 + (yy / h) * 0.28
    center = -0.15 + 1.30 * progress
    band = np.exp(-((_DIAG_MAP - center) / 0.09) ** 2)[:, :, None] * intensity
    return np.clip(bgr.astype(np.float32) + band, 0, 255).astype(np.uint8)


def add_amber_alert_bloom(bgr: np.ndarray, cx_norm: float, cy_norm: float, pulse: float) -> np.ndarray:
    if pulse <= 0.01:
        return bgr
    h, w = bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * cx_norm) / (w * 0.22)
    dy = (yy - h * cy_norm) / (h * 0.22)
    glow = np.exp(-(dx * dx + dy * dy) * 2.4)[:, :, None] * pulse
    amber_bgr = np.array([28.0, 145.0, 255.0], dtype=np.float32) * 0.32
    return np.clip(bgr.astype(np.float32) + amber_bgr * glow, 0, 255).astype(np.uint8)


def add_teal_scan_beam(bgr: np.ndarray, y_norm: float, x0: int, x1: int, y0: int, y1: int) -> np.ndarray:
    """Clean optical laser scan beam sweeping horizontally across an inventory bezel."""
    out = bgr.copy()
    scan_y = int(round(y0 + y_norm * (y1 - y0)))
    band_h = 18
    ya = max(y0, scan_y - band_h)
    yb = min(y1, scan_y + band_h)
    if yb <= ya:
        return out
    yy = np.arange(ya, yb, dtype=np.float32)[:, None]
    dist = np.abs(yy - scan_y) / band_h
    glow = np.exp(-(dist ** 2) * 3.5)[:, :, None]
    teal = np.array([191.0, 212.0, 45.0], dtype=np.float32) * 0.65
    patch = out[ya:yb, x0:x1].astype(np.float32)
    out[ya:yb, x0:x1] = np.clip(patch + teal * glow, 0, 255).astype(np.uint8)
    cv2.line(out, (x0 + 8, scan_y), (x1 - 8, scan_y), (225, 248, 120), 2, cv2.LINE_AA)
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


def draw_wave_emblem(size: int = 112) -> Image.Image:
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
) -> np.ndarray:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(12, 16, 22, 250), outline=border_col, width=2)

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
    return pil_to_rgba_np(out)


def make_bezel_shell(target_w: int, target_h: int, radius: int = 20, bezel_pad: int = 10, border_col=(110, 128, 148, 225)) -> tuple[np.ndarray, np.ndarray]:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(12, 16, 22, 250), outline=border_col, width=2)
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    inner_bool = np.array(mask) > 127
    return pil_to_rgba_np(out), inner_bool


def stamp_video_roi(dst_bgr: np.ndarray, vfr: np.ndarray, ix: int, iy: int, tw: int, th: int, inner_bool: np.ndarray) -> None:
    fitted = cover_resize(vfr, tw, th, zoom=1.0)
    roi = dst_bgr[iy : iy + th, ix : ix + tw]
    roi[inner_bool] = fitted[inner_bool]


def cinema_grade(bgr: np.ndarray, matte_bars: int = 0) -> np.ndarray:
    f = bgr.astype(np.float32) / 255.0
    f = np.clip((f - 0.48) * 1.12 + 0.49, 0.0, 1.0)
    f[:, :, 0] = np.clip(f[:, :, 0] * 1.02 + 0.008, 0.0, 1.0)
    f[:, :, 2] = np.clip(f[:, :, 2] * 0.99, 0.0, 1.0)
    out = (f * 255.0).astype(np.uint8)
    if matte_bars > 0:
        out[:matte_bars, :] = 0
        out[-matte_bars:, :] = 0
    return out


def make_subtitle_pill(text: str) -> tuple[np.ndarray, int, int]:
    """Always-on minimalist subtitle pill anchored safely inside mobile margins (bottom edge <= 944px = 87.4%)."""
    lines = textwrap.wrap(text, width=78)
    f_sub = font(24, False)
    pad_x, pad_y = 24, 10
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    max_w = max(td.textbbox((0, 0), ln, font=f_sub)[2] for ln in lines)
    line_h = 30
    bw = min(SAFE_X1 - SAFE_X0, max_w + pad_x * 2)
    bh = len(lines) * line_h + pad_y * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(6, 10, 16, 204), outline=(255, 255, 255, 34), width=1)
    y = pad_y + 14
    for ln in lines:
        d.text((bw // 2, y), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="mm")
        y += line_h
    rgba = pil_to_rgba_np(im)
    sy = 944 - bh
    return rgba, (W - bw) // 2, sy


# =====================================================================
# AUDIO ENGINE: TIMED 60s 8-BEAT VOICEOVER + SOUND DESIGN + -14 LUFS
# =====================================================================
@dataclass
class BeatSpec:
    id: str
    t0: float
    t1: float
    title: str
    super_txt: str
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
        "$s.Rate = 1; "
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
        tempo = min(1.42, max(1.02, cur_dur / max_dur_s))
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
        tag = f"vo4p_{idx:02d}_{b.id}"
        max_dur = (b.t1 - b.t0) - (0.20 if idx == 0 else 0.35)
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
            tag = f"vo4p_{idx:02d}_{b.id}"
            max_dur = (b.t1 - b.t0) - (0.20 if idx == 0 else 0.35)
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(b.vo_text, wav_p)
            audio = _decode_fitted_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/8] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_4pillar_soundscape(total_sec: float) -> np.ndarray:
    """
    Expensive Apple-inspired 8-beat sound architecture:
      - 0-3s: Low 55Hz ambient hum + soft warm amber alert pulses (0.4s, 1.6s)
      - 3.0s Reveal: Soft airy whoosh + deep sub-bass pulse (3.25s)
      - 3-52s: Warm minimalist Dm9-Bbmaj9-Fmaj9-Csus4 ambient bed + subtle pulse
      - 8-18s System Functions: Subtle UI ticks (9.0s, 12.2s, 15.4s)
      - 18-28s Hardware: Crisp tactile mechanical clicks (18.6s, 22.2s, 25.5s)
      - 28-38s Security: Lock click (28.3s) + low secure pulse (28.5s, 33.2s)
      - 38-46s Inventory: Clean optical scan beep (38.4s) + quick UI ticks (40.2s, 42.0s, 43.8s)
      - 46-52s Proof: Warm subtle harmonic swell
      - 52-60s CTA: Resonant glass chime (52.4s) + clean tail fade
    """
    n_samples = int(round(total_sec * SR))
    t = np.linspace(0.0, total_sec, n_samples, endpoint=False)

    bpm = 116.0
    beat_s = 60.0 / bpm
    eighth_s = beat_s * 0.5
    bar_s = beat_s * 4.0
    chords = [
        [146.83, 220.00, 261.63, 329.63, 440.00],  # Dm9
        [116.54, 174.61, 220.00, 293.66, 392.00],  # Bbmaj9
        [174.61, 220.00, 261.63, 329.63, 392.00],  # Fmaj9
        [130.81, 174.61, 196.00, 293.66, 392.00],  # Csus4
    ]
    arp = [0, 2, 4, 3, 2, 1, 2, 4]

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    # 0-3s Low tension 55Hz hum
    n_hum = min(n_samples, int(3.6 * SR))
    hum_t = np.linspace(0.0, n_hum / SR, n_hum, endpoint=False)
    hum_env = np.clip(hum_t / 0.3, 0.0, 1.0) * np.clip((3.6 - hum_t) / 0.8, 0.0, 1.0)
    hum_sig = (0.18 * np.sin(2.0 * np.pi * 55.0 * hum_t) + 0.08 * np.sin(2.0 * np.pi * 110.0 * hum_t)) * hum_env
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
        in_groove = (abs_t >= 3.0).astype(np.float64)
        proof_boost = 1.0 + 0.25 * ((abs_t >= 46.0) & (abs_t <= 52.0)).astype(np.float64)

        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.35
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.14 / (1.0 + fi * 0.25)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.16) * seg_t + fi * 0.6)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.16) * seg_t + fi * 1.1)

        sub_f = c_freqs[0] * 0.5
        sub = 0.22 * np.sin(2.0 * np.pi * sub_f * seg_t) * np.exp(-seg_t * 1.35) * (0.25 + 0.75 * in_groove)
        left[i0:i1] += (sig_l * env_pad * proof_boost + sub) * (0.35 + 0.65 * in_groove)
        right[i0:i1] += (sig_r * env_pad * proof_boost + sub) * (0.35 + 0.65 * in_groove)

        for ei in range(8):
            et = ci * bar_s + ei * eighth_s
            if et < 3.5 or et > 57.0:
                continue
            p0 = int(round(et * SR))
            p1 = min(n_samples, p0 + int(0.35 * SR))
            if p1 <= p0:
                continue
            dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
            nf = c_freqs[arp[ei] % len(c_freqs)]
            pe = np.exp(-dt * 12.0) * (1.0 - np.exp(-dt * 300.0))
            tone = (0.16 * np.sin(2.0 * np.pi * nf * dt) + 0.04 * np.sin(2.0 * np.pi * (nf * 2.0) * dt)) * pe
            left[p0:p1] += tone * (0.85 if ei % 2 == 0 else 1.15)
            right[p0:p1] += tone * (1.15 if ei % 2 == 0 else 0.85)

    rng = np.random.default_rng(42)
    total_beats = int(math.ceil(total_sec / beat_s))
    for bi in range(total_beats):
        bt_s = bi * beat_s
        if bt_s < 3.5 or bt_s > 53.0:
            continue
        b0 = int(round(bt_s * SR))
        k_len = min(max(0, n_samples - b0), int(0.16 * SR))
        if k_len > 10:
            dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
            f_sw = 44.0 + 62.0 * np.exp(-dt * 35.0)
            ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
            kick = 0.26 * np.sin(ph) * np.exp(-dt * 20.0) * (1.0 - np.exp(-dt * 400.0))
            left[b0 : b0 + k_len] += kick
            right[b0 : b0 + k_len] += kick

    # 1. Soft amber alert pulse (Hook: 0.4s, 1.6s)
    for ap in [0.40, 1.60]:
        i0 = int(round(ap * SR))
        ln = min(max(0, n_samples - i0), int(0.45 * SR))
        if ln > 10:
            dt = np.linspace(0.0, ln / SR, ln, endpoint=False)
            al = 0.22 * np.sin(2.0 * np.pi * 660.0 * dt) * np.exp(-dt * 7.5) * (1.0 - np.exp(-dt * 120.0))
            left[i0 : i0 + ln] += al
            right[i0 : i0 + ln] += al

    # 2. Airy whooshes at pillar/section transitions
    for ws in [3.0, 8.0, 18.0, 28.0, 38.0, 46.0, 52.0]:
        w_len = int(0.38 * SR)
        i0 = max(0, int(round((ws - 0.34) * SR)))
        i1 = min(n_samples, i0 + w_len)
        if i1 > i0 + 20:
            dt = np.linspace(0.0, 1.0, i1 - i0, endpoint=False)
            env = np.sin(np.pi * dt) ** 1.6
            ns = rng.standard_normal(i1 - i0)
            hp = np.diff(ns, prepend=ns[0])
            whoosh = 0.042 * hp * env
            left[i0:i1] += whoosh
            right[i0:i1] += whoosh

    # 3. Low sub-bass pulses (Reveal 3.25s, Security 28.5s & 33.2s)
    for bs in [3.25, 28.50, 33.20]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.65 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 48.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.44 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 180.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    # 4. Subtle UI ticks (System Functions + Inventory)
    for cs in [9.0, 12.2, 15.4, 40.2, 42.0, 43.8]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.022 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.16 * np.sin(2.0 * np.pi * 1720.0 * dt) * np.exp(-dt * 260.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

    # 5. Crisp tactile mechanical & lock clicks (Hardware + Security)
    for ms in [18.6, 22.2, 25.5, 28.3]:
        c0 = int(round(ms * SR))
        c_len = min(max(0, n_samples - c0), int(0.045 * SR))
        if c_len > 10:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            mclk = (
                0.22 * np.sin(2.0 * np.pi * 1120.0 * dt) * np.exp(-dt * 140.0)
                + 0.18 * np.sin(2.0 * np.pi * 2450.0 * dt) * np.exp(-dt * 220.0)
            )
            left[c0 : c0 + c_len] += mclk
            right[c0 : c0 + c_len] += mclk

    # 6. Inventory laser scan beep (38.4s)
    sc0 = int(round(38.4 * SR))
    sc_len = min(max(0, n_samples - sc0), int(0.14 * SR))
    if sc_len > 10:
        dt = np.linspace(0.0, sc_len / SR, sc_len, endpoint=False)
        env = np.sin(np.pi * np.linspace(0.0, 1.0, sc_len)) ** 0.6
        beep = 0.20 * (np.sin(2.0 * np.pi * 1568.0 * dt) + 0.5 * np.sin(2.0 * np.pi * 2349.0 * dt)) * env * np.exp(-dt * 12.0)
        left[sc0 : sc0 + sc_len] += beep
        right[sc0 : sc0 + sc_len] += beep

    # 7. Final resonant glass CTA chime (52.4s)
    ch0 = int(round(52.4 * SR))
    ch_len = min(max(0, n_samples - ch0), int(2.6 * SR))
    if ch_len > 20:
        dt = np.linspace(0.0, ch_len / SR, ch_len, endpoint=False)
        chime = (
            0.22 * np.sin(2.0 * np.pi * 587.33 * dt) * np.exp(-dt * 1.9)
            + 0.15 * np.sin(2.0 * np.pi * 880.00 * dt) * np.exp(-dt * 2.2)
            + 0.12 * np.sin(2.0 * np.pi * 1174.66 * dt) * np.exp(-dt * 2.5)
        ) * (1.0 - np.exp(-dt * 160.0))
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
        lead = 0.08 if idx == 0 else 0.18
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

    # Fast O(N) cumsum RMS voice ducking
    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.24 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.052, 0.0, 1.0)

    bgm_gain = 0.34 - (0.34 - 0.12) * speech_active
    bgm_scaled = bgm[:n_samples] * bgm_gain[:, None]
    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.35, 0.78 / vo_peak)

    mixed = bgm_scaled + voice_scaled
    fi = min(n_samples, int(0.35 * SR))
    fo = min(n_samples, int(1.6 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    raw_wav = tmp_dir / "master_4p_raw.wav"
    master_wav = tmp_dir / "master_4p_14lufs.wav"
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


def _draw_pill_badge(d: ImageDraw.ImageDraw, x: int, y: int, label: str, accent=(45, 212, 191, 255)) -> int:
    """Draws a crisp minimal pill badge and returns its width."""
    f = font(21, True)
    bw = d.textbbox((0, 0), label, font=f)[2] + 38
    bh = 40
    d.rounded_rectangle((x, y, x + bw, y + bh), radius=20, fill=(10, 18, 28, 215), outline=accent, width=1)
    d.ellipse((x + 14, y + 15, x + 22, y + 23), fill=accent)
    d.text((x + 30, y + 20), label, font=f, fill=(241, 245, 249, 255), anchor="lm")
    return bw


def main() -> None:
    print("Building 60s 4K 24fps 4-Pillar Interactive Launch Film for SmartRiver Command...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    beats = [
        BeatSpec(
            id="hook",
            t0=0.0,
            t1=3.0,
            title="Hook & Tension",
            super_txt="When everything stops. Take control.",
            vo_text="What if the moment everything stops... became the moment you take control?",
        ),
        BeatSpec(
            id="reveal",
            t0=3.0,
            t1=8.0,
            title="The Reveal",
            super_txt="Meet SmartRiver Command.",
            vo_text="Meet SmartRiver Command. Built to protect every river automatically.",
        ),
        BeatSpec(
            id="system_functions",
            t0=8.0,
            t1=18.0,
            title="Pillar 1 · System Functions",
            super_txt="Detect. Stream. Dispatch.",
            vo_text="It detects floating waste with YOLO eleven vision, streams live gas and dust telemetry, and unites HQ with field teams — in one clear system.",
        ),
        BeatSpec(
            id="hardware",
            t0=18.0,
            t1=28.0,
            title="Pillar 2 · Hardware",
            super_txt="Built for the riverbank.",
            vo_text="Engineered with off-grid solar power, precision ESP32 sensing, and weatherproof steel-locked hardware — built to perform.",
        ),
        BeatSpec(
            id="security",
            t0=28.0,
            t1=38.0,
            title="Pillar 3 · Security",
            super_txt="Zero blind spots. Total trust.",
            vo_text="Protected by 100-meter GPS geofencing, padlock PIN vaults, and SHA-256 audit chains. No blind patrols. No tampering. Just total operational trust.",
        ),
        BeatSpec(
            id="inventory",
            t0=38.0,
            t1=46.0,
            title="Pillar 4 · Inventory",
            super_txt="Every asset. Real time.",
            vo_text="See every asset, every count, every movement — in real time with synced warehouse and field toolbox tracking.",
        ),
        BeatSpec(
            id="proof",
            t0=46.0,
            t1=52.0,
            title="Field Proof",
            super_txt="Sungai Johor & Sungai Skudai.",
            vo_text="Trusted across Sungai Johor and Sungai Skudai. Designed for environmental councils and response teams.",
        ),
        BeatSpec(
            id="cta",
            t0=52.0,
            t1=60.0,
            title="Conversion CTA",
            super_txt="Smarter rivers start today.",
            vo_text="SmartRiver Command. Smarter rivers start today. Launch the live platform or book a field demo at smartriver-command dot vercel dot app.",
        ),
    ]

    total_sec = 60.0

    # Write 5-hotspot interactive overlay timing map JSON
    timing_map = {
        "product": "SmartRiver Command",
        "durationSec": 60.0,
        "fps": 24,
        "resolution": "3840x2160",
        "beats": [
            {"id": b.id, "t0": b.t0, "t1": b.t1, "title": b.title, "super": b.super_txt, "vo": b.vo_text}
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
                "cardTitle": "YOLO11n Vision + Live Multi-Sensor Command",
                "cardBody": "Streams MQ-2 gas, Sharp optical dust, DHT11 climate, and 4G RTSP river imagery every 2s into automated HQ and worker dispatch workflows.",
                "image": "./PowerUp_Keyframes_4Pillar/kf_03_system_functions.jpg",
                "stats": ["YOLO11n Debris AI", "2s Live Telemetry", "HQ + Field Sync"],
            },
            {
                "id": "explore_hardware",
                "pillar": "Hardware",
                "triggerSec": 18.0,
                "inSec": 18.0,
                "outSec": 28.0,
                "pauseDurationMs": 4500,
                "label": "Explore hardware",
                "badge": "02 · HARDWARE MACRO",
                "cardTitle": "Off-Grid Solar & Weatherproof Edge Engineering",
                "cardBody": "18V monocrystalline solar panel + 12V SLA battery power an ESP32S-CP2102 node, MQ-2/Sharp array, and IP65 steel-locked enclosure.",
                "image": "./PowerUp_Keyframes_4Pillar/kf_04_hardware.jpg",
                "zoomable": True,
                "stats": ["18V Solar · 12V SLA", "ESP32S-CP2102", "IP65 Steel Lock"],
            },
            {
                "id": "why_trust_it",
                "pillar": "Security",
                "triggerSec": 28.0,
                "inSec": 28.0,
                "outSec": 38.0,
                "pauseDurationMs": 4500,
                "label": "Why trust it",
                "badge": "03 · SECURITY & PROOF",
                "cardTitle": "100m GPS Padlock Vault & Tamper-Evident Ledger",
                "cardBody": "Field unlocks are gated within 100m of NODE-01 with a 60s auto-masking PIN, Supabase RLS, PBKDF2/Bearer RBAC, and SHA-256 hash-chained audits.",
                "image": "./PowerUp_Keyframes_4Pillar/kf_05_security.jpg",
                "stats": ["100m GPS Geofence", "60s Auto-Mask PIN", "SHA-256 Audit Chain"],
            },
            {
                "id": "view_inventory",
                "pillar": "Inventory",
                "triggerSec": 38.0,
                "inSec": 38.0,
                "outSec": 46.0,
                "pauseDurationMs": 4500,
                "label": "View inventory",
                "badge": "04 · LIVE INVENTORY",
                "cardTitle": "Synced HQ Warehouse & Worker Toolbox Tracking",
                "cardBody": "Track HQ stock (43 units) and field toolboxes (24 units) across PART-MQ2, PART-LOCK, PPE-HAZMAT, and PPE-MASK with zero-negative stock guards.",
                "image": "./PowerUp_Keyframes_4Pillar/kf_06_inventory.jpg",
                "stats": ["HQ Warehouse: 43", "Field Toolbox: 24", "Zero-Negative Guard"],
            },
            {
                "id": "get_product",
                "pillar": "CTA",
                "triggerSec": 52.0,
                "inSec": 52.0,
                "outSec": 60.0,
                "pauseDurationMs": 5000,
                "label": "Get SmartRiver Command",
                "badge": "LAUNCH · DEMO",
                "cardTitle": "Deploy SmartRiver Command on Your Riverbank",
                "cardBody": "Experience the multi-role HQ Command & Field PWA platform live across Sungai Johor & Sungai Skudai telemetry profiles.",
                "image": "./PowerUp_Keyframes_4Pillar/kf_08_cta.jpg",
                "ctaUrl": "https://smartriver-command.vercel.app",
                "ctaText": "Launch Live App",
                "stats": ["Sungai Johor & Skudai", "Council Ready", "smartriver-command.vercel.app"],
            },
        ],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    # Load all 8 bespoke keyframes cleanly
    kfs = {
        i: cv2.imread(str(KEYFRAMES_DIR / fn))
        for i, fn in [
            (1, "kf_01_hook.jpg"),
            (2, "kf_02_reveal.jpg"),
            (3, "kf_03_system_functions.jpg"),
            (4, "kf_04_hardware.jpg"),
            (5, "kf_05_security.jpg"),
            (6, "kf_06_inventory.jpg"),
            (7, "kf_07_proof.jpg"),
            (8, "kf_08_cta.jpg"),
        ]
    }
    for k, img in kfs.items():
        if img is None:
            raise RuntimeError(f"Missing keyframe {k}")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Generating British keynote voiceover (8 synced beats)...")
        vo_clips = generate_timed_voiceovers(beats, ffmpeg_exe, tmp)

        print("  [Audio 2/3] Synthesizing Apple-grade soundscape & SFX + mastering to -14 LUFS...")
        bgm = synthesize_4pillar_soundscape(total_sec)
        master_wav, srt_cues = mix_and_master_14lufs(ffmpeg_exe, bgm, vo_clips, beats, total_sec, tmp)

        sub_overlays = []
        for s0, s1, txt in srt_cues:
            rgba, sx, sy = make_subtitle_pill(txt)
            sub_overlays.append((s0, s1, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(110))

        print("  [Video 3/3] Compositing 1,440 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_4p_4k.log"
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
            for s0, s1, rgba, sx, sy in sub_overlays:
                if s0 <= t_sec <= s1:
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
                    # BEAT 1 (0-3s, 72f): HOOK — kf_01_hook + Amber Alert Pulse
                    # ----------------------------------------------------------
                    if bidx == 0:
                        txt_a = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 290), "WHEN EVERYTHING", font=font(24, True), fill=(251, 191, 36, 255)),
                            d.text((SAFE_X0, 328), "STOPS.", font=font(84, True), fill=(248, 250, 252, 255)),
                        ))
                        txt_b = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 315), "Take control.", font=font(76, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 405), "BEFORE DISASTER STRIKES", font=font(22, True), fill=(45, 212, 191, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[1], W, H, zoom=1.0 + 0.065 * p, pan_x=-0.12 + 0.24 * p),
                                mode="left", strength=0.62,
                            )
                            t_local = i / FPS
                            pulse = max(math.exp(-((t_local - 0.40) / 0.22) ** 2), math.exp(-((t_local - 1.60) / 0.22) ** 2))
                            fr = add_amber_alert_bloom(fr, 0.54, 0.70, pulse)
                            if i < 34:
                                op = ease_out_cubic(min(1.0, i / 10.0)) * (1.0 if i < 28 else (34 - i) / 6.0)
                                blend_rgba_onto_bgr(fr, txt_a, opacity=op)
                            if i >= 30:
                                op2 = ease_out_cubic(min(1.0, (i - 30) / 10.0))
                                blend_rgba_onto_bgr(fr, txt_b, y=int(round(12 * (1 - op2))), opacity=op2)
                            frames.append(fr)

                    # ----------------------------------------------------------
                    # BEAT 2 (3-8s, 120f): REVEAL — kf_02_reveal -> IMG_8878
                    # ----------------------------------------------------------
                    elif bidx == 1:
                        n_a = 76
                        n_b = nf - n_a + 10
                        sup_rev = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "INTRODUCING", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 42), "SmartRiver Command", font=font(60, True), fill=(255, 255, 255, 255)),
                        ))
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[2], W, H, zoom=1.0 + 0.075 * p),
                                mode="top_bottom", strength=0.45,
                            )
                            fr = add_diagonal_sheen(fr, progress=p, intensity=18.0)
                            op = ease_out_cubic(min(1.0, i / 16.0))
                            blend_rgba_onto_bgr(fr, sup_rev, y=int(round(14 * (1 - op))), opacity=op)
                            part_a.append(fr)

                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 3.0, n_b)
                        sup_sol = make_text_layer(W, H, lambda d, im: (
                            _draw_pill_badge(d, SAFE_X0, SAFE_Y0 + 10, "AUTONOMOUS · DAY & NIGHT"),
                        ))
                        part_b = []
                        for k, vfr in enumerate(v_sol):
                            p = k / max(1, len(v_sol) - 1)
                            fr = apply_directional_scrim(
                                cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.04 * p)),
                                mode="top_bottom", strength=0.48,
                            )
                            blend_rgba_onto_bgr(fr, sup_sol)
                            part_b.append(fr)
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 3 (8-18s, 240f): PILLAR 1 · SYSTEM FUNCTIONS
                    # ----------------------------------------------------------
                    elif bidx == 2:
                        n_a = 124
                        n_b = nf - n_a + 10
                        pills_txt = [
                            (0, "YOLO11n Debris Vision"),
                            (28, "MQ-2 Gas & Sharp Dust"),
                            (56, "HQ + Field Synced"),
                        ]
                        hdr_sys = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "01 · SYSTEM FUNCTIONS", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 44), "Detect. Stream.\nDispatch.", font=font(60, True), fill=(255, 255, 255, 255)),
                        ))
                        pill_layers = [
                            make_text_layer(W, H, lambda d, im, idx=idx, lb=lb: _draw_pill_badge(d, SAFE_X0, 340 + idx * 56, lb))
                            for idx, (_, lb) in enumerate(pills_txt)
                        ]
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[3], W, H, zoom=1.0 + 0.065 * p, pan_x=0.15 - 0.30 * p),
                                mode="left", strength=0.72,
                            )
                            fr = add_diagonal_sheen(fr, p, intensity=14.0)
                            blend_rgba_onto_bgr(fr, hdr_sys, opacity=ease_out_cubic(min(1.0, i / 14.0)))
                            for idx, (st_f, _) in enumerate(pills_txt):
                                if i >= st_f:
                                    blend_rgba_onto_bgr(fr, pill_layers[idx], opacity=ease_out_cubic(min(1.0, (i - st_f) / 12.0)))
                            part_a.append(fr)

                        # Real live HQ UI inside sleek titanium bezel kept cleanly inside mobile-safe margins & above subtitle
                        bez_ov = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_overview.png")), 1080, 675, radius=18, bezel_pad=10, cover=False)
                        bez_tk = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_tasks.png")), 1080, 675, radius=18, bezel_pad=10, cover=False)
                        ui_base = obs_bg.copy()
                        blend_rgba_onto_bgr(ui_base, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 260), "01 · LIVE COMMAND", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 298), "One Clear\nSystem.", font=font(54, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 445), "Alerts · Vision · Dispatch", font=font(24, False), fill=(148, 163, 184, 255)),
                        )))
                        s_ov = ui_base.copy()
                        blend_rgba_onto_bgr(s_ov, bez_ov, x=628, y=132)
                        s_tk = ui_base.copy()
                        blend_rgba_onto_bgr(s_tk, bez_tk, x=628, y=132)

                        mid = n_b // 2
                        part_b = []
                        for k in range(n_b):
                            if k < mid - 5:
                                part_b.append(s_ov)
                            elif k < mid + 5:
                                a = (k - (mid - 5) + 1) / 11.0
                                part_b.append(cv2.addWeighted(s_ov, 1.0 - a, s_tk, a, 0.0))
                            else:
                                part_b.append(s_tk)
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 4 (18-28s, 240f): PILLAR 2 · HARDWARE
                    # ----------------------------------------------------------
                    elif bidx == 3:
                        n_a = 120
                        n_b1 = 62  # ESP32/solar wiring IMG_8840
                        n_b2 = nf - n_a - n_b1 + 16  # Padlock IMG_8881
                        hdr_hw = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "02 · HARDWARE", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 44), "Built for the\nriverbank.", font=font(60, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 344, "18V Solar · ESP32 · IP65"),
                        ))
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[4], W, H, zoom=1.0 + 0.085 * p, pan_y=-0.10 + 0.20 * p),
                                mode="left", strength=0.68,
                            )
                            blend_rgba_onto_bgr(fr, hdr_hw, opacity=ease_out_cubic(min(1.0, i / 14.0)))
                            part_a.append(fr)

                        # Real hardware video clips framed neatly inside mobile-safe obsidian layout
                        shell_hw, bool_hw = make_bezel_shell(860, 640, radius=24, bezel_pad=10, border_col=(115, 132, 152, 235))
                        hw_right = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 270), "FIELD ENGINEERING", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 306), "Solar-Powered.\nSteel-Locked.", font=font(52, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 452), "MQ-2 · Sharp Dust · DHT11 · 4G RTSP", font=font(23, False), fill=(148, 163, 184, 255)),
                        ))
                        base_hw = obs_bg.copy()
                        blend_rgba_onto_bgr(base_hw, hw_right)
                        blend_rgba_onto_bgr(base_hw, shell_hw, x=848, y=148)

                        v_wire = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.5, 2.5, n_b1)
                        v_lock = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 2.8, n_b2)
                        part_b1 = []
                        for vfr in v_wire:
                            fr = base_hw.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 848 + 10, 148 + 10, 860, 640, bool_hw)
                            part_b1.append(fr)
                        part_b2 = []
                        for vfr in v_lock:
                            fr = base_hw.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 848 + 10, 148 + 10, 860, 640, bool_hw)
                            part_b2.append(fr)

                        part_b = part_b1[:-6] + [cv2.addWeighted(part_b1[-6 + k], 1 - (k + 1) / 7, part_b2[k], (k + 1) / 7, 0) for k in range(6)] + part_b2[6:]
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 5 (28-38s, 240f): PILLAR 3 · SECURITY
                    # ----------------------------------------------------------
                    elif bidx == 4:
                        n_a = 124
                        n_b = nf - n_a + 10
                        hdr_sec = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "03 · SECURITY", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 44), "Zero blind spots.\nTotal trust.", font=font(58, True), fill=(255, 255, 255, 255)),
                        ))
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[5], W, H, zoom=1.0 + 0.065 * p),
                                mode="left", strength=0.60,
                            )
                            fr = add_diagonal_sheen(fr, p, intensity=14.0)
                            blend_rgba_onto_bgr(fr, hdr_sec, opacity=ease_out_cubic(min(1.0, i / 14.0)))
                            part_a.append(fr)

                        # Real GPS Padlock PIN Vault screen in sleek phone bezel on right + crisp 3 security points on left
                        ph_vault = make_bezel_frame(
                            cv2.imread(str(SHOTS_DIR / "worker_vault.png")),
                            340, 680, radius=34, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235)
                        )
                        txt_sec_b = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 235), "VERIFIED FIELD ACCESS", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 272), "No tampering.\nTotal trust.", font=font(56, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 430, "100m GPS Geofence Padlock"),
                            _draw_pill_badge(d, SAFE_X0, 484, "60s Auto-Masking Vault PIN"),
                            _draw_pill_badge(d, SAFE_X0, 538, "SHA-256 Hash-Chained Audit"),
                        ))
                        bg_sec_b = apply_directional_scrim(cover_resize(kfs[5], W, H, zoom=1.06), mode="left", strength=0.82)
                        blend_rgba_onto_bgr(bg_sec_b, txt_sec_b)
                        blend_rgba_onto_bgr(bg_sec_b, ph_vault, x=1320, y=132)
                        part_b = [bg_sec_b] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 6 (38-46s, 192f): PILLAR 4 · INVENTORY
                    # ----------------------------------------------------------
                    elif bidx == 5:
                        n_a = 96
                        n_b = nf - n_a + 10
                        hdr_inv = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "04 · INVENTORY", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 44), "Every asset.\nReal time.", font=font(60, True), fill=(255, 255, 255, 255)),
                        ))
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[6], W, H, zoom=1.0 + 0.065 * p),
                                mode="left", strength=0.68,
                            )
                            blend_rgba_onto_bgr(fr, hdr_inv, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            part_a.append(fr)

                        bez_inv = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_inventory.png")), 1060, 665, radius=18, bezel_pad=10, cover=False)
                        inv_base = obs_bg.copy()
                        blend_rgba_onto_bgr(inv_base, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 240), "SYNCED ASSETS", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 276), "Live Counts.\nZero Drift.", font=font(52, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 425, "HQ Warehouse: 43"),
                            _draw_pill_badge(d, SAFE_X0, 480, "Field Toolbox: 24"),
                        )))
                        blend_rgba_onto_bgr(inv_base, bez_inv, x=648, y=136)

                        part_b = []
                        for k in range(n_b):
                            yn = 0.5 + 0.45 * math.sin(2.0 * math.pi * (k / max(1, n_b - 1)))
                            part_b.append(add_teal_scan_beam(inv_base, yn, 658, 1718, 146, 811))
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 7 (46-52s, 144f): PROOF — Sungai Johor & Sungai Skudai
                    # ----------------------------------------------------------
                    elif bidx == 6:
                        n_a = 80
                        n_b = nf - n_a + 10
                        hdr_pr = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 10), "FIELD PROVEN · JOHOR", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 44), "Sungai Johor &\nSungai Skudai.", font=font(54, True), fill=(255, 255, 255, 255)),
                        ))
                        part_a = []
                        for i in range(n_a):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[7], W, H, zoom=1.0 + 0.055 * p),
                                mode="top_bottom", strength=0.58,
                            )
                            blend_rgba_onto_bgr(fr, hdr_pr, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            part_a.append(fr)

                        p_jhr = cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg"))
                        hdr_real = make_text_layer(W, H, lambda d, im: (
                            _draw_pill_badge(d, SAFE_X0, SAFE_Y0 + 12, "COUNCILS & RESPONSE TEAMS · LIVE"),
                        ))
                        part_b = []
                        for k in range(n_b):
                            p = k / max(1, n_b - 1)
                            fr = apply_directional_scrim(
                                cinema_grade(cover_resize(p_jhr, W, H, zoom=1.0 + 0.045 * p)),
                                mode="top_bottom", strength=0.55,
                            )
                            blend_rgba_onto_bgr(fr, hdr_real)
                            part_b.append(fr)
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 8 (52-60s, 192f): CTA END SLATE — kf_08_cta + Lockup
                    # ----------------------------------------------------------
                    else:
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 310), "SmartRiver Command", font=font(72, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 404), "Smarter rivers start today.", font=font(32, False), fill=(203, 213, 225, 255)),
                            d.rounded_rectangle((SAFE_X0, 476, SAFE_X0 + 575, 540), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((SAFE_X0 + 288, 508), "Launch Demo  ·  smartriver-command.vercel.app", font=font(23, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((SAFE_X0, 566), "Book a field deployment trial for your river basin", font=font(20, False), fill=(148, 163, 184, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(
                                cover_resize(kfs[8], W, H, zoom=1.0 + 0.04 * p),
                                mode="left", strength=0.65,
                            )
                            op = ease_out_cubic(min(1.0, i / 16.0))
                            blend_rgba_onto_bgr(fr, emblem_rgba, x=SAFE_X0, y=184, opacity=op)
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
    print(f"DONE! Created 4K Master: {OUT_MP4} ({sz_mb:.2f} MB, 60.0s @ 24fps, 3840x2160)")
    print(f"Subtitles: {OUT_SRT}")
    print(f"Timing Map: {TIMING_JSON}")


if __name__ == "__main__":
    main()
