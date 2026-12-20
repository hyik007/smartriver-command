"""
SmartRiver Command — 60-Second 4K 24fps 100% REAL-PRODUCT Interactive Film
Zero CGI / fake hardware renders. Every frame uses real photos, real field videos,
and real live HQ / Field Worker system screenshots from Sungai Johor (Kota Tinggi) & Sungai Skudai.

Renders 1920x1080 @ 24fps (1,440 exact frames) and upscales via Lanczos to true 4K (3840x2160).
Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_RealProduct_4K_24fps_Master.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_RealProduct_4K_24fps_Master.srt
  - ...\\scratch\\interactive_real_product_timing_map.json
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
ASSETS_DIR = SRC_DIR / "RealProduct_Evidence_Assets"
VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\real_product_vo_cache"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\interactive_real_product_timing_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_RealProduct_4K_24fps_Master.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_RealProduct_4K_24fps_Master.srt"

W, H = 1920, 1080
FPS = 24
SR = 44100
VOICE_NAME = "en-GB-RyanNeural"
VOICE_RATE = "+5%"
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


def make_obsidian_bg(w: int, h: int, glow_cx: float = 0.55, glow_cy: float = 0.45, glow_r: float = 0.45, glow_rgb=(13, 148, 136)) -> np.ndarray:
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
        else:  # top_bottom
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
    dx = (xx - w * cx_norm) / (w * 0.25)
    dy = (yy - h * cy_norm) / (h * 0.25)
    glow = np.exp(-(dx * dx + dy * dy) * 2.2)[:, :, None] * pulse
    amber_bgr = np.array([28.0, 145.0, 255.0], dtype=np.float32) * 0.26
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
    """Complete unclipped subtitle pill safely anchored inside mobile margins (bottom <= 944px)."""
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
# AUDIO ENGINE: TIMED 60s VOICEOVER + SOUND DESIGN + -14 LUFS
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
        tag = f"voreal_{idx:02d}_{b.id}"
        max_dur = (b.t1 - b.t0) - 0.30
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
            tag = f"voreal_{idx:02d}_{b.id}"
            max_dur = (b.t1 - b.t0) - 0.30
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(b.vo_text, wav_p)
            audio = _decode_fitted_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/8] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_real_soundscape(total_sec: float) -> np.ndarray:
    n_samples = int(round(total_sec * SR))
    t = np.linspace(0.0, total_sec, n_samples, endpoint=False)

    bpm = 116.0
    beat_s = 60.0 / bpm
    eighth_s = beat_s * 0.5
    bar_s = beat_s * 4.0
    chords = [
        [146.83, 220.00, 261.63, 329.63, 440.00],
        [116.54, 174.61, 220.00, 293.66, 392.00],
        [174.61, 220.00, 261.63, 329.63, 392.00],
        [130.81, 174.61, 196.00, 293.66, 392.00],
    ]
    arp = [0, 2, 4, 3, 2, 1, 2, 4]

    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    n_hum = min(n_samples, int(4.4 * SR))
    hum_t = np.linspace(0.0, n_hum / SR, n_hum, endpoint=False)
    hum_env = np.clip(hum_t / 0.3, 0.0, 1.0) * np.clip((4.4 - hum_t) / 0.8, 0.0, 1.0)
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
        in_groove = (abs_t >= 4.0).astype(np.float64)
        proof_boost = 1.0 + 0.22 * ((abs_t >= 46.0) & (abs_t <= 53.0)).astype(np.float64)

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
            if et < 4.2 or et > 57.0:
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

    rng = np.random.default_rng(77)
    total_beats = int(math.ceil(total_sec / beat_s))
    for bi in range(total_beats):
        bt_s = bi * beat_s
        if bt_s < 4.2 or bt_s > 53.5:
            continue
        b0 = int(round(bt_s * SR))
        k_len = min(max(0, n_samples - b0), int(0.16 * SR))
        if k_len > 10:
            dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
            f_sw = 44.0 + 62.0 * np.exp(-dt * 35.0)
            ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
            kick = 0.25 * np.sin(ph) * np.exp(-dt * 20.0) * (1.0 - np.exp(-dt * 400.0))
            left[b0 : b0 + k_len] += kick
            right[b0 : b0 + k_len] += kick

    # Alert pulses (0.4s, 1.8s)
    for ap in [0.40, 1.80]:
        i0 = int(round(ap * SR))
        ln = min(max(0, n_samples - i0), int(0.45 * SR))
        if ln > 10:
            dt = np.linspace(0.0, ln / SR, ln, endpoint=False)
            al = 0.22 * np.sin(2.0 * np.pi * 660.0 * dt) * np.exp(-dt * 7.5) * (1.0 - np.exp(-dt * 120.0))
            left[i0 : i0 + ln] += al
            right[i0 : i0 + ln] += al

    # Transition whooshes
    for ws in [4.0, 10.0, 20.0, 30.0, 39.0, 46.0, 53.0]:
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

    # Reveal & security sub-bass drops
    for bs in [4.20, 30.60, 34.80]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.65 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 48.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.44 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 180.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    # UI ticks (Telemetry + Inventory)
    for cs in [11.0, 14.5, 17.5, 41.2, 43.0, 44.6]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.022 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.16 * np.sin(2.0 * np.pi * 1720.0 * dt) * np.exp(-dt * 260.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

    # Mechanical & padlock clicks (Hardware + Security)
    for ms in [20.6, 24.8, 27.6, 30.4]:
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

    # Inventory scan chirp (39.4s)
    sc0 = int(round(39.4 * SR))
    sc_len = min(max(0, n_samples - sc0), int(0.14 * SR))
    if sc_len > 10:
        dt = np.linspace(0.0, sc_len / SR, sc_len, endpoint=False)
        env = np.sin(np.pi * np.linspace(0.0, 1.0, sc_len)) ** 0.6
        beep = 0.20 * (np.sin(2.0 * np.pi * 1568.0 * dt) + 0.5 * np.sin(2.0 * np.pi * 2349.0 * dt)) * env * np.exp(-dt * 12.0)
        left[sc0 : sc0 + sc_len] += beep
        right[sc0 : sc0 + sc_len] += beep

    # Final glass chime (53.3s)
    ch0 = int(round(53.3 * SR))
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
        lead = 0.12 if idx == 0 else 0.16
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

    raw_wav = tmp_dir / "master_real_raw.wav"
    master_wav = tmp_dir / "master_real_14lufs.wav"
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
    f = font(20, True)
    bw = d.textbbox((0, 0), label, font=f)[2] + 36
    bh = 38
    d.rounded_rectangle((x, y, x + bw, y + bh), radius=19, fill=(10, 18, 28, 222), outline=accent, width=1)
    d.ellipse((x + 13, y + 15, x + 21, y + 23), fill=accent)
    d.text((x + 29, y + 19), label, font=f, fill=(241, 245, 249, 255), anchor="lm")
    return bw


def _load_real(name: str) -> np.ndarray:
    im = cv2.imread(str(ASSETS_DIR / name))
    if im is None:
        raise RuntimeError(f"Failed loading real asset: {ASSETS_DIR / name}")
    return im


def main() -> None:
    print("Building 60s 4K 24fps 100% REAL-PRODUCT Launch Film for SmartRiver Command...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    beats = [
        BeatSpec(
            id="hook",
            t0=0.0,
            t1=4.0,
            title="Real Pollution Hook",
            super_txt="Floating waste. Toxic spikes.",
            vo_text="When pollution hits a river, every missed minute matters. What if your riverbank could watch itself?",
        ),
        BeatSpec(
            id="reveal",
            t0=4.0,
            t1=10.0,
            title="Real Hardware Reveal",
            super_txt="Meet SmartRiver Command.",
            vo_text="Meet SmartRiver Command — a real off-grid solar monitoring station and cloud platform built to protect rivers automatically.",
        ),
        BeatSpec(
            id="system_functions",
            t0=10.0,
            t1=20.0,
            title="Real Telemetry & CCTV Alert",
            super_txt="4/4 Sensors + AI Evidence.",
            vo_text="All four sensors stream live every two seconds — gas, dust, climate, and 4G river video. When murky water or debris appears, AI opens a field task automatically with live CCTV photo proof.",
        ),
        BeatSpec(
            id="hardware",
            t0=20.0,
            t1=30.0,
            title="Real Solar & ESP32 Hardware",
            super_txt="Solar. ESP32. Riverbank Tested.",
            vo_text="Inside the weatherproof enclosure: an 18-volt solar array, 12-volt battery, ESP32 controller, MQ-2 gas, and optical dust sensors — field-tested directly on live Malaysian riverbanks.",
        ),
        BeatSpec(
            id="security",
            t0=30.0,
            t1=39.0,
            title="Real Padlock & 100m GPS Lock",
            super_txt="Steel-Locked. GPS-Gated.",
            vo_text="Physical tampering is blocked by a steel-strapped padlock tied to a 100-meter GPS geofence. Only authorized crew on site can reveal the 60-second vault PIN, logged in a SHA-256 audit trail.",
        ),
        BeatSpec(
            id="inventory",
            t0=39.0,
            t1=46.0,
            title="Real HQ & Toolbox Inventory",
            super_txt="Every Asset. Synced Live.",
            vo_text="Every sensor, padlock, and hazmat kit is tracked live between the HQ warehouse and every worker's field toolbox — with zero-negative stock control.",
        ),
        BeatSpec(
            id="proof",
            t0=46.0,
            t1=53.0,
            title="Real Field Evidence (Johor)",
            super_txt="Sungai Johor & Sungai Skudai.",
            vo_text="Proven live on Sungai Johor in Kota Tinggi and Sungai Skudai — with one-tap HQ box relocation and verified field reports ready for environmental councils.",
        ),
        BeatSpec(
            id="cta",
            t0=53.0,
            t1=60.0,
            title="Real Station Conversion CTA",
            super_txt="smartriver-command.vercel.app",
            vo_text="SmartRiver Command. Real hardware, real evidence, smarter rivers today. Explore the live platform at smartriver-command dot vercel dot app.",
        ),
    ]

    total_sec = 60.0

    # Write 5-hotspot interactive map using 100% REAL photos & screenshots
    timing_map = {
        "product": "SmartRiver Command",
        "durationSec": 60.0,
        "fps": 24,
        "resolution": "3840x2160",
        "realAssetsOnly": True,
        "beats": [
            {"id": b.id, "t0": b.t0, "t1": b.t1, "title": b.title, "super": b.super_txt, "vo": b.vo_text}
            for b in beats
        ],
        "hotspots": [
            {
                "id": "see_how_it_works",
                "pillar": "System Functions",
                "triggerSec": 10.0,
                "inSec": 10.0,
                "outSec": 20.0,
                "pauseDurationMs": 4500,
                "label": "See Live System & Evidence",
                "badge": "01 · LIVE SYSTEM & EVIDENCE",
                "cardTitle": "4/4 Live Sensors + MSN-36376 Auto CCTV Evidence",
                "cardBody": "Streams DHT11, MQ-2 gas, Sharp optical dust, and 4G RTSP every 2s. When MURKY water or floating debris triggers, HQ & Field apps capture live CCTV proof and open an OSHA task automatically.",
                "image": "./RealProduct_Evidence_Assets/real_06_phone_alert_evidence.jpg",
                "stats": ["4/4 Sensors Online", "MSN-36376 CCTV Proof", "Auto Field Dispatch"],
            },
            {
                "id": "explore_hardware",
                "pillar": "Hardware",
                "triggerSec": 20.0,
                "inSec": 20.0,
                "outSec": 30.0,
                "pauseDurationMs": 4500,
                "label": "Inspect Real Hardware",
                "badge": "02 · REAL RIVERBANK HARDWARE",
                "cardTitle": "18V Solar, 4G Dome Cam, ESP32 & Open-Box Build",
                "cardBody": "Real pole-mounted 18V monocrystalline solar panel powering an IP65 weatherproof box containing a 12V SLA battery, solar controller, ESP32S-CP2102, MQ-2, Sharp GP2Y1014, and DHT11.",
                "image": "./RealProduct_Evidence_Assets/real_02_solar_cam_closeup.jpg",
                "zoomable": True,
                "stats": ["18V Solar + 12V SLA", "ESP32S + MQ-2 + Dust", "4G RTSP Camera"],
            },
            {
                "id": "why_trust_it",
                "pillar": "Security",
                "triggerSec": 30.0,
                "inSec": 30.0,
                "outSec": 39.0,
                "pauseDurationMs": 4500,
                "label": "Verify GPS Lock Security",
                "badge": "03 · PHYSICAL + DIGITAL TRUST",
                "cardTitle": "Steel-Strapped Padlock + 100m Kota Tinggi GPS Lock",
                "cardBody": "Field enclosure stays physically locked until a verified crew member stands inside the 100m Leaflet GPS geofence of NODE-01, unlocking a 60s auto-masking vault PIN logged to SHA-256.",
                "image": "./RealProduct_Evidence_Assets/real_03_locked_box_river.jpg",
                "stats": ["3-Dial Steel Lock", "100m GPS Geofence", "60s PIN + SHA-256"],
            },
            {
                "id": "view_inventory",
                "pillar": "Inventory",
                "triggerSec": 39.0,
                "inSec": 39.0,
                "outSec": 46.0,
                "pauseDurationMs": 4500,
                "label": "View Live Inventory",
                "badge": "04 · SYNCED STOCK LEDGER",
                "cardTitle": "HQ Warehouse (43) & Field Toolbox (24) Live Sync",
                "cardBody": "Tracks replacement sensors, padlocks, hazmat suits, and organic vapor respirators across HQ Warehouse and worker toolboxes with atomic zero-negative protection.",
                "image": "./RealProduct_Evidence_Assets/real_14_hq_inventory.png",
                "stats": ["HQ Warehouse: 43", "Field Toolbox: 24", "PART-MQ2 · LOCK · PPE"],
            },
            {
                "id": "get_product",
                "pillar": "CTA",
                "triggerSec": 53.0,
                "inSec": 53.0,
                "outSec": 60.0,
                "pauseDurationMs": 5000,
                "label": "Launch SmartRiver Command",
                "badge": "05 · REAL FIELD DEPLOYMENT",
                "cardTitle": "Field-Proven on Sungai Johor & Sungai Skudai",
                "cardBody": "Launch the live multi-role web platform to inspect real telemetry, Leaflet relocation maps, worker vault locks, and automated inspection reports.",
                "image": "./RealProduct_Evidence_Assets/real_10_bridge_landscape_hero.jpg",
                "ctaUrl": "https://smartriver-command.vercel.app",
                "ctaText": "Launch Live App",
                "stats": ["Kota Tinggi & Skudai", "Real Hardware", "smartriver-command.vercel.app"],
            },
        ],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    # Preload all staged real assets
    r_skudai = _load_real("real_01_skudai_deploy.jpg")
    r_solcam = _load_real("real_02_solar_cam_closeup.jpg")
    r_locked = _load_real("real_03_locked_box_river.jpg")
    r_hero_p = _load_real("real_04_unit_hero_river.jpg")
    r_laptop = _load_real("real_05_laptop_live_alert.jpg")
    r_ph_alt = _load_real("real_06_phone_alert_evidence.jpg")
    r_ph_4of4 = _load_real("real_07_phone_4of4_online.jpg")
    r_openbx = _load_real("real_08_open_box_wiring.jpg")
    r_geomap = _load_real("real_09_geofence_map_mobile.jpg")
    r_bridge_l = _load_real("real_10_bridge_landscape_hero.jpg")
    r_kota_t = _load_real("real_11_kota_tinggi_sign.jpg")
    r_hq_ov = _load_real("real_12_hq_overview.png")
    r_hq_tk = _load_real("real_13_hq_tasks.png")
    r_hq_inv = _load_real("real_14_hq_inventory.png")
    r_hq_map = _load_real("real_15_hq_map.png")
    r_vault = _load_real("real_16_worker_vault.png")
    r_wstock = _load_real("real_17_worker_stock.png")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Generating British keynote voiceover (8 real-product beats)...")
        vo_clips = generate_timed_voiceovers(beats, ffmpeg_exe, tmp)

        print("  [Audio 2/3] Synthesizing soundscape & SFX + mastering to -14 LUFS...")
        bgm = synthesize_real_soundscape(total_sec)
        master_wav, srt_cues = mix_and_master_14lufs(ffmpeg_exe, bgm, vo_clips, beats, total_sec, tmp)

        sub_overlays = []
        for s0, s1, txt in srt_cues:
            rgba, sx, sy = make_subtitle_pill(txt)
            sub_overlays.append((s0, s1, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(104))

        print("  [Video 3/3] Compositing 1,440 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_real_4k.log"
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
                    # BEAT 1 (0-4s, 96f): REAL RIVER POLLUTION HOOK (IMG_8892 + IMG_8893)
                    # ----------------------------------------------------------
                    if bidx == 0:
                        v_a = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.5, 2.4, 54)
                        v_b = read_video_frames(SRC_DIR / "IMG_8893.mp4", 0.5, 2.2, nf - 54 + 8)
                        txt_a = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 260), "RIVER POLLUTION CHALLENGE", font=font(22, True), fill=(251, 191, 36, 255)),
                            d.text((SAFE_X0, 298), "Floating waste.\nToxic spikes.", font=font(68, True), fill=(248, 250, 252, 255)),
                        ))
                        txt_b = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 265), "What if your riverbank", font=font(38, False), fill=(203, 213, 225, 255)),
                            d.text((SAFE_X0, 316), "watched itself\n24/7?", font=font(68, True), fill=(255, 255, 255, 255)),
                        ))
                        part_a = []
                        for i, vfr in enumerate(v_a):
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.04 * (i / 53.0))), mode="left", strength=0.72)
                            pulse = math.exp(-((i / FPS - 0.40) / 0.22) ** 2)
                            fr = add_amber_alert_bloom(fr, 0.72, 0.50, pulse)
                            blend_rgba_onto_bgr(fr, txt_a, opacity=ease_out_cubic(min(1.0, i / 10.0)))
                            part_a.append(fr)
                        part_b = []
                        for k, vfr in enumerate(v_b):
                            t_loc = (46 + k) / FPS
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.04 + 0.04 * (k / max(1, len(v_b) - 1)))), mode="left", strength=0.74)
                            pulse = math.exp(-((t_loc - 1.80) / 0.22) ** 2)
                            fr = add_amber_alert_bloom(fr, 0.72, 0.50, pulse)
                            blend_rgba_onto_bgr(fr, txt_b, opacity=ease_out_cubic(min(1.0, k / 10.0)))
                            part_b.append(fr)
                        frames = part_a[:-8] + [cv2.addWeighted(part_a[-8 + k], 1 - (k + 1) / 9, part_b[k], (k + 1) / 9, 0) for k in range(8)] + part_b[8:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 2 (4-10s, 144f): REAL HARDWARE REVEAL (IMG_8878 + Dual Real Units)
                    # ----------------------------------------------------------
                    elif bidx == 1:
                        n_a = 76
                        n_b = nf - n_a + 10
                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.3, 3.2, n_a)
                        sup_a = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, SAFE_Y0 + 8), "INTRODUCING REAL FIELD HARDWARE", font=font(21, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, SAFE_Y0 + 40), "SmartRiver Command", font=font(60, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, SAFE_Y0 + 116, "Sungai Johor · Live Station"),
                        ))
                        part_a = []
                        for i, vfr in enumerate(v_sol):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.05 * p)), mode="left", strength=0.62)
                            blend_rgba_onto_bgr(fr, sup_a, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            part_a.append(fr)

                        # Dual real units at Sungai Johor & Sungai Skudai
                        b_hero = make_bezel_frame(r_hero_p, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Sungai Johor · NODE-01")
                        b_skud = make_bezel_frame(r_skudai, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Sungai Skudai · Riverbank")
                        settled_b = obs_bg.copy()
                        blend_rgba_onto_bgr(settled_b, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 220), "BUILT FOR REAL RIVERS", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 256), "100% Off-Grid.\nSolar-Powered.", font=font(50, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 396, "Deployed Across Johor"),
                        )))
                        blend_rgba_onto_bgr(settled_b, b_hero, x=770, y=144)
                        blend_rgba_onto_bgr(settled_b, b_skud, x=1255, y=144)
                        part_b = [settled_b] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 3 (10-20s, 240f): SYSTEM FUNCTIONS + REAL CCTV EVIDENCE
                    # ----------------------------------------------------------
                    elif bidx == 2:
                        n_a = 120
                        n_b = nf - n_a + 10
                        # Part A: HQ Overview + Real Phone 4/4 Online + Sungai Johor RTSP
                        bez_ov = make_bezel_frame(r_hq_ov, 740, 465, radius=18, bezel_pad=10, cover=False, caption="HQ Live Overview")
                        bez_44 = make_bezel_frame(r_ph_4of4, 290, 625, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        s_a = obs_bg.copy()
                        blend_rgba_onto_bgr(s_a, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "01 · SYSTEM FUNCTIONS", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "4/4 Sensors\nOnline Live.", font=font(48, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "MQ-2 + Dust + DHT11"),
                            _draw_pill_badge(d, SAFE_X0, 444, "Live 4G RTSP Stream"),
                        )))
                        blend_rgba_onto_bgr(s_a, bez_ov, x=575, y=156)
                        blend_rgba_onto_bgr(s_a, bez_44, x=1395, y=144)

                        # Part B: Real MSN-36376 Auto Problem Alert + CCTV Photo Evidence
                        bez_alt = make_bezel_frame(r_ph_alt, 290, 625, radius=32, bezel_pad=10, cover=True, border_col=(251, 191, 36, 235))
                        bez_tsk = make_bezel_frame(r_hq_tk, 740, 465, radius=18, bezel_pad=10, cover=False, caption="Auto-Dispatched Task + Evidence")
                        s_b = obs_bg.copy()
                        blend_rgba_onto_bgr(s_b, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "AUTO PROBLEM ALERT", font=font(20, True), fill=(251, 191, 36, 255)),
                            d.text((SAFE_X0, 252), "AI Opens Task\nWith Proof.", font=font(48, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "MSN-36376 · MURKY WATER", accent=(251, 191, 36, 255)),
                            _draw_pill_badge(d, SAFE_X0, 444, "CCTV Photo Attached"),
                        )))
                        blend_rgba_onto_bgr(s_b, bez_alt, x=575, y=144)
                        blend_rgba_onto_bgr(s_b, bez_tsk, x=945, y=156)

                        part_a = [s_a] * n_a
                        part_b = [s_b] * n_b
                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 4 (20-30s, 240f): REAL HARDWARE + WIRING + FIELD TESTING
                    # ----------------------------------------------------------
                    elif bidx == 3:
                        n_a = 120
                        n_b = nf - n_a + 10
                        # Part A: Real Solar + Dome Cam + Live IMG_8840 Internal ESP32 Wiring
                        bez_solcam = make_bezel_frame(r_solcam, 430, 590, radius=22, bezel_pad=10, cover=True, caption="18V Solar + 4G Dome Cam")
                        shell_wire, bool_wire = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(45, 212, 191, 235))
                        cap_wire = make_text_layer(W, H, lambda d, im: _draw_pill_badge(d, 1278, 690, "Inside Box · ESP32 + Solar"))
                        base_a = obs_bg.copy()
                        blend_rgba_onto_bgr(base_a, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "02 · REAL HARDWARE", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "Solar. ESP32.\n4G Vision.", font=font(50, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "18V Solar + 12V Battery"),
                            _draw_pill_badge(d, SAFE_X0, 444, "MQ-2 · Sharp Dust · DHT11"),
                        )))
                        blend_rgba_onto_bgr(base_a, bez_solcam, x=770, y=144)
                        blend_rgba_onto_bgr(base_a, shell_wire, x=1255, y=144)

                        v_wire = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.5, 4.8, n_a)
                        part_a = []
                        for vfr in v_wire:
                            fr = base_a.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1255 + 10, 144 + 10, 430, 590, bool_wire)
                            blend_rgba_onto_bgr(fr, cap_wire)
                            part_a.append(fr)

                        # Part B: Real Open-Box Wiring on Bridge + IMG_8868 Live Riverbank Test
                        bez_open = make_bezel_frame(r_openbx, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Open-Box Riverbank Check")
                        shell_rb, bool_rb = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(115, 132, 152, 235))
                        cap_rb = make_text_layer(W, H, lambda d, im: _draw_pill_badge(d, 1278, 690, "Live Riverbank Field Test"))
                        base_b = obs_bg.copy()
                        blend_rgba_onto_bgr(base_b, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "FIELD-TESTED BUILD", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "Open-Box Live\nDiagnostics.", font=font(50, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "IP65 Weatherproof Housing"),
                            _draw_pill_badge(d, SAFE_X0, 444, "Zero Grid Power Needed"),
                        )))
                        blend_rgba_onto_bgr(base_b, bez_open, x=770, y=144)
                        blend_rgba_onto_bgr(base_b, shell_rb, x=1255, y=144)

                        v_rb = read_video_frames(SRC_DIR / "IMG_8868.mp4", 1.2, 5.0, n_b)
                        part_b = []
                        for vfr in v_rb:
                            fr = base_b.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1255 + 10, 144 + 10, 430, 590, bool_rb)
                            blend_rgba_onto_bgr(fr, cap_rb)
                            part_b.append(fr)

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 5 (30-39s, 216f): REAL PADLOCK + 100m GPS GEOFENCE + VAULT
                    # ----------------------------------------------------------
                    elif bidx == 4:
                        n_a = 108
                        n_b = nf - n_a + 10
                        # Part A: Real Locked Box on River + Real Mobile Kota Tinggi 100m Geofence Map
                        bez_lk = make_bezel_frame(r_locked, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Steel Strap + 3-Dial Padlock")
                        bez_geo = make_bezel_frame(r_geomap, 290, 625, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        s_a = obs_bg.copy()
                        blend_rgba_onto_bgr(s_a, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "03 · SECURITY", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "Steel-Locked.\nGPS-Gated.", font=font(50, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "100m GPS Geofence Ring"),
                            _draw_pill_badge(d, SAFE_X0, 444, "Outside 100m = Locked"),
                        )))
                        blend_rgba_onto_bgr(s_a, bez_lk, x=810, y=144)
                        blend_rgba_onto_bgr(s_a, bez_geo, x=1330, y=144)
                        part_a = [s_a] * n_a

                        # Part B: Live IMG_8881 3-Dial Lock + Real Worker Padlock Vault Screen
                        shell_lk, bool_lk = make_bezel_shell(430, 590, radius=22, bezel_pad=10, border_col=(115, 132, 152, 235))
                        bez_vlt = make_bezel_frame(r_vault, 290, 625, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        base_b = obs_bg.copy()
                        blend_rgba_onto_bgr(base_b, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "ZERO TAMPERING", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "60s Auto-Mask\nVault PIN.", font=font(50, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "Supabase RLS + RBAC"),
                            _draw_pill_badge(d, SAFE_X0, 444, "SHA-256 Audit Chain"),
                        )))
                        blend_rgba_onto_bgr(base_b, shell_lk, x=810, y=144)
                        blend_rgba_onto_bgr(base_b, bez_vlt, x=1330, y=144)
                        v_lk = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 4.0, n_b)
                        part_b = []
                        for vfr in v_lk:
                            fr = base_b.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 810 + 10, 144 + 10, 430, 590, bool_lk)
                            part_b.append(fr)

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 6 (39-46s, 168f): REAL LIVE INVENTORY SYNC (HQ + WORKER)
                    # ----------------------------------------------------------
                    elif bidx == 5:
                        bez_inv = make_bezel_frame(r_hq_inv, 740, 465, radius=18, bezel_pad=10, cover=False, caption="HQ Warehouse Inventory")
                        bez_wst = make_bezel_frame(r_wstock, 290, 625, radius=32, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        inv_base = obs_bg.copy()
                        blend_rgba_onto_bgr(inv_base, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 200), "04 · LIVE INVENTORY", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 236), "Every Asset.\nSynced Live.", font=font(48, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 376, "HQ Warehouse: 43"),
                            _draw_pill_badge(d, SAFE_X0, 428, "Field Toolbox: 24"),
                            _draw_pill_badge(d, SAFE_X0, 480, "PART-MQ2 · LOCK · PPE"),
                        )))
                        blend_rgba_onto_bgr(inv_base, bez_inv, x=575, y=156)
                        blend_rgba_onto_bgr(inv_base, bez_wst, x=1395, y=144)

                        for k in range(nf):
                            yn = 0.5 + 0.45 * math.sin(2.0 * math.pi * (k / max(1, nf - 1)))
                            frames.append(add_teal_scan_beam(inv_base, yn, 585, 1325, 166, 631))

                    # ----------------------------------------------------------
                    # BEAT 7 (46-53s, 168f): REAL FIELD EVIDENCE (KOTA TINGGI + RIVERBANK LAPTOP)
                    # ----------------------------------------------------------
                    elif bidx == 6:
                        n_a = 84
                        n_b = nf - n_a + 10
                        bez_kt = make_bezel_frame(r_kota_t, 385, 515, radius=20, bezel_pad=10, cover=True, caption="Kota Tinggi · Sg. Johor")
                        bez_mp = make_bezel_frame(r_hq_map, 675, 425, radius=18, bezel_pad=10, cover=False, caption="HQ Multi-Node Relocation Map")
                        s_a = obs_bg.copy()
                        blend_rgba_onto_bgr(s_a, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "FIELD EVIDENCE · JOHOR", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "Kota Tinggi &\nSg. Skudai.", font=font(48, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "One-Tap HQ Relocation"),
                        )))
                        blend_rgba_onto_bgr(s_a, bez_kt, x=585, y=150)
                        blend_rgba_onto_bgr(s_a, bez_mp, x=1015, y=175)
                        part_a = [s_a] * n_a

                        bez_lap = make_bezel_frame(r_laptop, 430, 590, radius=22, bezel_pad=10, cover=True, caption="Riverbank Live Alert View")
                        bez_brg = make_bezel_frame(r_bridge_l, 455, 345, radius=20, bezel_pad=10, cover=True, caption="Active Station · Sg. Johor")
                        s_b = obs_bg.copy()
                        blend_rgba_onto_bgr(s_b, make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 215), "VERIFIED RIVER EVIDENCE", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((SAFE_X0, 252), "Real Data.\nCouncil Ready.", font=font(48, True), fill=(255, 255, 255, 255)),
                            _draw_pill_badge(d, SAFE_X0, 392, "Print & Export Audit Reports"),
                        )))
                        blend_rgba_onto_bgr(s_b, bez_lap, x=770, y=144)
                        blend_rgba_onto_bgr(s_b, bez_brg, x=1245, y=240)
                        part_b = [s_b] * n_b

                        frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                        frames = frames[:nf]

                    # ----------------------------------------------------------
                    # BEAT 8 (53-60s, 168f): REAL-STATION END CARD CTA
                    # ----------------------------------------------------------
                    else:
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 304), "SmartRiver Command", font=font(70, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 394), "Real hardware. Real evidence. Smarter rivers.", font=font(30, False), fill=(203, 213, 225, 255)),
                            d.rounded_rectangle((SAFE_X0, 466, SAFE_X0 + 625, 530), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((SAFE_X0 + 312, 498), "Launch Live App  ·  smartriver-command.vercel.app", font=font(22, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((SAFE_X0, 558), "Field-verified in Sungai Johor & Sungai Skudai, Malaysia", font=font(20, False), fill=(186, 198, 214, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(
                                cinema_grade(cover_resize(r_bridge_l, W, H, zoom=1.0 + 0.045 * p)),
                                mode="left", strength=0.84,
                            )
                            op = ease_out_cubic(min(1.0, i / 14.0))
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
    print(f"DONE! Created Real-Product 4K Master: {OUT_MP4} ({sz_mb:.2f} MB, 60.0s @ 24fps, 3840x2160)")
    print(f"Subtitles: {OUT_SRT}")
    print(f"Timing Map: {TIMING_JSON}")


if __name__ == "__main__":
    main()
