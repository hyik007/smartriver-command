"""
SmartRiver Command — Apple-Style Product Launch Film (16:9) & Social Reel (9:16)
Incorporates workflows from the installed EVS (OVC pipeline, -14 LUFS broadcast mastering,
3-6 word non-redundant supers, multi-aspect exports) and video-editing-skill patterns.
Optimized with cached TTS, settled-frame reuse, and ROI bezel stamping (< 90s render).
Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Apple_Style_Keynote_Ad_16x9.mp4 (1280x720)
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Apple_Style_Reels_9x16.mp4 (720x1280)
  - ...\\scratch\\apple_ad_chapters.json (exact synced timestamps for Interactive HTML5 UI)
"""

from __future__ import annotations

import asyncio
import json
import math
import subprocess
import tempfile
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
AD_ASSETS = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_assets"
)
SHOTS_DIR = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_screenshots"
)
VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\apple_vo_cache"
)
CHAPTERS_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\apple_ad_chapters.json"
)

OUT_16X9 = SRC_DIR / "SmartRiver_Apple_Style_Keynote_Ad_16x9.mp4"
OUT_9X16 = SRC_DIR / "SmartRiver_Apple_Style_Reels_9x16.mp4"

FPS = 30
SR = 44100
VOICE_NAME = "en-GB-RyanNeural"
VOICE_RATE = "+1%"
VOICE_PITCH = "-1Hz"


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


def cover_resize(img: np.ndarray, tw: int, th: int, zoom: float = 1.0) -> np.ndarray:
    ih, iw = img.shape[:2]
    scale = max(tw / iw, th / ih) * zoom
    nw, nh = max(tw, int(round(iw * scale))), max(th, int(round(ih * scale)))
    rs = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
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


def make_obsidian_bg(w: int, h: int, glow_cx: float = 0.5, glow_cy: float = 0.48, glow_r: float = 0.42, glow_rgb=(13, 148, 136)) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * glow_cx) / (w * glow_r)
    dy = (yy - h * glow_cy) / (h * glow_r)
    aura = np.exp(-(dx * dx + dy * dy) * 1.65)[:, :, None]
    base = np.array([9.0, 5.0, 3.0], dtype=np.float32)  # BGR #030509
    glow = np.array([glow_rgb[2], glow_rgb[1], glow_rgb[0]], dtype=np.float32) * 0.24
    return np.clip(base + glow * aura, 0, 255).astype(np.uint8)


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


def draw_wave_emblem(size: int = 96) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(4, size // 16)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=size // 4, fill=(10, 22, 34, 245), outline=(45, 212, 191, 220), width=3)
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
    radius: int = 16,
    bezel_pad: int = 10,
    cover: bool = True,
    border_col=(90, 102, 118, 220),
) -> np.ndarray:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(14, 18, 24, 255), outline=border_col, width=2)

    if cover:
        fitted = cover_resize(src_bgr, target_w, target_h, zoom=1.0)
    else:
        ih, iw = src_bgr.shape[:2]
        sc = min(target_w / iw, target_h / ih)
        nw, nh = max(1, int(round(iw * sc))), max(1, int(round(ih * sc)))
        rs = cv2.resize(src_bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LANCZOS4)
        fitted = np.full((target_h, target_w, 3), (245, 248, 250), dtype=np.uint8)
        ox, oy = (target_w - nw) // 2, (target_h - nh) // 2
        fitted[oy : oy + nh, ox : ox + nw] = rs

    tile = Image.fromarray(cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)).convert("RGBA")
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    out.paste(tile, (bezel_pad, bezel_pad), mask)
    return pil_to_rgba_np(out)


def make_bezel_shell(target_w: int, target_h: int, radius: int = 16, bezel_pad: int = 10, border_col=(90, 102, 118, 220)) -> tuple[np.ndarray, np.ndarray]:
    """Prebuild empty metallic bezel shell RGBA + boolean inner video mask for instant stamping."""
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 6, fill=(14, 18, 24, 255), outline=border_col, width=2)
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    inner_bool = np.array(mask) > 127
    return pil_to_rgba_np(out), inner_bool


def stamp_video_roi(dst_bgr: np.ndarray, vfr: np.ndarray, ix: int, iy: int, tw: int, th: int, inner_bool: np.ndarray) -> None:
    """Fast direct ROI blit of cover-resized video frame using boolean rounded mask (< 0.3ms)."""
    fitted = cover_resize(vfr, tw, th, zoom=1.0)
    roi = dst_bgr[iy : iy + th, ix : ix + tw]
    roi[inner_bool] = fitted[inner_bool]


def cinema_grade(bgr: np.ndarray, matte_bars: int = 50) -> np.ndarray:
    f = bgr.astype(np.float32) / 255.0
    f = np.clip((f - 0.48) * 1.12 + 0.49, 0.0, 1.0)
    f[:, :, 0] = np.clip(f[:, :, 0] * 1.02 + 0.01, 0.0, 1.0)
    f[:, :, 2] = np.clip(f[:, :, 2] * 0.99, 0.0, 1.0)
    out = (f * 255.0).astype(np.uint8)
    if matte_bars > 0:
        out[:matte_bars, :] = 0
        out[-matte_bars:, :] = 0
    return out


# =====================================================================
# AUDIO ENGINE: CACHED BRITISH KEYNOTE TTS + APPLE SCORE + -14 LUFS
# =====================================================================
@dataclass
class KeynoteChapter:
    id: str
    label: str
    kicker: str
    headline: str
    spec_tag: str
    summary: str
    narration: str
    min_dur_s: float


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
    amp = np.max(np.abs(stereo), axis=1)
    nz = np.where(amp > 0.005)[0]
    if len(nz) > 0:
        pad = int(0.03 * SR)
        stereo = stereo[max(0, int(nz[0]) - pad) : min(len(stereo), int(nz[-1]) + pad)]
    rms = float(np.sqrt(np.mean(stereo**2)))
    if rms > 1e-5:
        gain = min(0.88 / max(1e-5, float(np.max(np.abs(stereo)))), 0.20 / rms)
        stereo = stereo * gain
    return stereo


def generate_voiceovers(narrations: list[tuple[str, str]], ffmpeg_exe: str, tmp_dir: Path) -> list[np.ndarray]:
    VO_CACHE.mkdir(parents=True, exist_ok=True)
    clips: list[np.ndarray] = []
    edge_failed = False
    for idx, (cid, text) in enumerate(narrations):
        tag = f"ap_vo_{idx:02d}_{cid}"
        cached_mp3 = VO_CACHE / f"{tag}.mp3"
        if cached_mp3.exists() and cached_mp3.stat().st_size > 2000:
            audio = _decode_to_stereo_f64(ffmpeg_exe, cached_mp3, tmp_dir, tag)
            clips.append(audio)
            print(f"    VO [{idx+1}/{len(narrations)}] {cid}: {len(audio)/SR:.2f}s (cached en-GB-RyanNeural)")
            continue

        last_exc: Exception | None = None
        audio: np.ndarray | None = None
        for attempt in range(1, 4):
            try:
                _tts_edge_to_mp3(text, cached_mp3)
                audio = _decode_to_stereo_f64(ffmpeg_exe, cached_mp3, tmp_dir, tag)
                break
            except Exception as exc:
                last_exc = exc
                print(f"    edge-tts retry {attempt}/3 ({cid}: {exc})...")
                time.sleep(1.5 * attempt)
        if audio is None:
            print(f"    edge-tts exhausted ({last_exc}); falling back to Windows SAPI consistently...")
            edge_failed = True
            break
        clips.append(audio)
        print(f"    VO [{idx+1}/{len(narrations)}] {cid}: {len(audio)/SR:.2f}s (en-GB-RyanNeural)")

    if edge_failed:
        clips.clear()
        for idx, (cid, text) in enumerate(narrations):
            tag = f"ap_vo_{idx:02d}_{cid}"
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(text, wav_p)
            audio = _decode_to_stereo_f64(ffmpeg_exe, wav_p, tmp_dir, tag)
            clips.append(audio)
            print(f"    VO [{idx+1}/{len(narrations)}] {cid}: {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_apple_keynote_score(
    total_sec: float,
    beat_drop_sec: float,
    transition_secs: list[float],
) -> np.ndarray:
    n_samples = int(round((total_sec + 0.5) * SR))
    t = np.linspace(0.0, n_samples / SR, n_samples, endpoint=False)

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

    num_bars = int(math.ceil((total_sec + 0.5) / bar_s))
    for ci in range(num_bars):
        c_freqs = chords[ci % len(chords)]
        i0 = int(round(ci * bar_s * SR))
        i1 = min(n_samples, int(round((ci + 1) * bar_s * SR)))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - ci * bar_s
        abs_t = t[i0:i1]
        in_groove = (abs_t >= beat_drop_sec).astype(np.float64)

        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.35
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.14 / (1.0 + fi * 0.25)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.18) * seg_t + fi * 0.6)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.18) * seg_t + fi * 1.1)

        sub_f = c_freqs[0] * 0.5
        sub_env = np.exp(-seg_t * 1.4) * (1.0 - np.exp(-seg_t * 60.0))
        sub = 0.26 * np.sin(2.0 * np.pi * sub_f * seg_t) * sub_env * (0.4 + 0.6 * in_groove)

        left[i0:i1] += sig_l * env_pad + sub
        right[i0:i1] += sig_r * env_pad + sub

        for ei in range(8):
            e_t0 = ci * bar_s + ei * eighth_s
            if e_t0 < beat_drop_sec - 0.05:
                continue
            p_i0 = int(round(e_t0 * SR))
            p_i1 = min(n_samples, p_i0 + int(round(0.36 * SR)))
            if p_i1 <= p_i0:
                continue
            dt = np.linspace(0.0, (p_i1 - p_i0) / SR, p_i1 - p_i0, endpoint=False)
            nf = c_freqs[arp[ei] % len(c_freqs)]
            pe = np.exp(-dt * 11.5) * (1.0 - np.exp(-dt * 320.0))
            tone = (0.19 * np.sin(2.0 * np.pi * nf * dt) + 0.06 * np.sin(2.0 * np.pi * (nf * 2.0) * dt)) * pe
            left[p_i0:p_i1] += tone * (0.85 if ei % 2 == 0 else 1.15)
            right[p_i0:p_i1] += tone * (1.15 if ei % 2 == 0 else 0.85)

    rng = np.random.default_rng(2026)
    total_beats = int(math.ceil((total_sec + 0.5) / beat_s))
    for bi in range(total_beats):
        bt_sec = bi * beat_s
        if bt_sec < beat_drop_sec:
            continue
        bt0 = int(round(bt_sec * SR))
        k_len = min(max(0, n_samples - bt0), int(0.18 * SR))
        if k_len > 10:
            dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
            f_sw = 44.0 + 68.0 * np.exp(-dt * 34.0)
            ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
            kick = 0.34 * np.sin(ph) * np.exp(-dt * 20.0) * (1.0 - np.exp(-dt * 400.0))
            left[bt0 : bt0 + k_len] += kick
            right[bt0 : bt0 + k_len] += kick

        t_tick = bt0 + int(round(eighth_s * SR))
        s_len = min(max(0, n_samples - t_tick), int(0.032 * SR))
        if s_len > 8:
            dt = np.linspace(0.0, s_len / SR, s_len, endpoint=False)
            noise = rng.standard_normal(s_len)
            hp = np.diff(noise, prepend=noise[0])
            sh = 0.042 * hp * np.exp(-dt * 95.0)
            left[t_tick : t_tick + s_len] += sh
            right[t_tick : t_tick + s_len] += sh

    for tr_s in transition_secs:
        r_len = int(0.45 * SR)
        r0 = max(0, int(round((tr_s - 0.45) * SR)))
        r1 = min(n_samples, r0 + r_len)
        if r1 > r0 + 20:
            dt = np.linspace(0.0, 1.0, r1 - r0, endpoint=False)
            n_r = rng.standard_normal(r1 - r0)
            hp_r = np.diff(n_r, prepend=n_r[0])
            riser = 0.055 * hp_r * (dt ** 2.2)
            left[r0:r1] += riser
            right[r0:r1] += riser

        b0 = int(round(tr_s * SR))
        b_len = min(max(0, n_samples - b0), int(0.48 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 48.0 * np.exp(-dt * 14.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            boom = 0.42 * np.sin(ph) * np.exp(-dt * 7.0) * (1.0 - np.exp(-dt * 180.0))
            left[b0 : b0 + b_len] += boom
            right[b0 : b0 + b_len] += boom

    stereo = np.stack([left, right], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    return stereo / peak


def mix_and_master_loudnorm(
    ffmpeg_exe: str,
    bgm: np.ndarray,
    vo_clips: list[np.ndarray],
    start_secs: list[float],
    total_sec: float,
    tmp_dir: Path,
    tag: str,
) -> Path:
    n_samples = int(round(total_sec * SR))
    bgm_use = bgm[:n_samples]
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)

    for idx, (clip, st_s) in enumerate(zip(vo_clips, start_secs)):
        offset = 0.45 if idx == 0 else 0.40
        i0 = int(round((st_s + offset) * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]

    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.25 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.052, 0.0, 1.0)

    bgm_gain = 0.35 - (0.35 - 0.12) * speech_active
    bgm_scaled = bgm_use * bgm_gain[:, None]

    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.35, 0.78 / vo_peak)

    mixed = bgm_scaled + voice_scaled
    fi = min(n_samples, int(0.5 * SR))
    fo = min(n_samples, int(2.2 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    raw_wav = tmp_dir / f"{tag}_raw.wav"
    master_wav = tmp_dir / f"{tag}_master_14lufs.wav"
    pcm = np.clip(mixed * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i", str(raw_wav),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", str(SR),
            "-ac", "2",
            str(master_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return master_wav


# =====================================================================
# 16:9 APPLE KEYNOTE VISUAL SCENES (1280x720 - FAST VECTORIZED)
# =====================================================================
def render_apple_16x9(ffmpeg_exe: str, tmp_dir: Path) -> None:
    W, H = 1280, 720
    XFADE = 12

    chapters = [
        KeynoteChapter(
            id="01_hook",
            label="01 · The Challenge",
            kicker="WATERWAY PROTECTION",
            headline="Rivers don't wait.",
            spec_tag="SECONDS MATTER",
            summary="Floating trash and hazardous spills strike within minutes, outpacing manual river patrols.",
            narration="Rivers don't wait. Pollution, toxic gas, and floating waste strike in minutes. Manual patrols simply arrive too late.",
            min_dur_s=7.2,
        ),
        KeynoteChapter(
            id="02_intro",
            label="02 · Introducing SmartRiver",
            kicker="INTRODUCING",
            headline="SmartRiver Command.",
            spec_tag="24/7 AI GUARDIAN",
            summary="An autonomous contactless river intelligence system unifying edge sensing, 4G video, and cloud command.",
            narration="Introducing SmartRiver Command. An autonomous, twenty-four seven AI river guardian — engineered from the ground up for effortless waterway protection.",
            min_dur_s=8.5,
        ),
        KeynoteChapter(
            id="03_hq",
            label="03 · HQ Command",
            kicker="CENTRAL INTELLIGENCE",
            headline="Total river visibility.",
            spec_tag="LIVE TELEMETRY + GIS",
            summary="HQ Admin monitors MQ-2 gas, dust density, climate, live 4G RTSP video, and interactive Leaflet geofencing.",
            narration="One platform. Every role. From headquarters, see live gas, dust, climate, 4G video, and interactive GIS mapping — all in stunning real time.",
            min_dur_s=8.8,
        ),
        KeynoteChapter(
            id="04_ai",
            label="04 · YOLO11n Vision",
            kicker="COMPUTER VISION",
            headline="Intelligence that acts.",
            spec_tag="YOLO11N INSTANT PROOF",
            summary="Fine-tuned YOLO11n and CIE-Lab water analytics spot floating debris and auto-dispatch crews with photo proof.",
            narration="Powered by custom YOLO eleven vision, SmartRiver spots floating waste the instant it appears — alerting your nearest team with verified camera proof.",
            min_dur_s=8.8,
        ),
        KeynoteChapter(
            id="05_worker",
            label="05 · Field Worker PWA",
            kicker="FIELD WORKER PORTAL",
            headline="Power in every pocket.",
            spec_tag="100m GPS PADLOCK VAULT",
            summary="Dedicated mobile PWA with guided RONDA patrols, spare-parts toolbox tracking, and GPS-gated padlock reveal.",
            narration="In the field, every worker carries a dedicated mobile portal — complete with guided checklists, live proximity, and GPS-locked padlock access right in their pocket.",
            min_dur_s=9.2,
        ),
        KeynoteChapter(
            id="06_solar",
            label="06 · Pure Solar Hardware",
            kicker="AUTONOMOUS EDGE",
            headline="Zero wires. Zero bills.",
            spec_tag="18V SOLAR · IP65 · LOCKED",
            summary="Weatherproof enclosure powered by 18V PV solar and 12V SLA battery, secured with an anti-tamper padlock.",
            narration="Zero wires. Zero power bills. Powered by solar and sealed inside an anti-tamper weatherproof enclosure, it mounts in minutes and runs nonstop, rain or shine.",
            min_dur_s=9.2,
        ),
        KeynoteChapter(
            id="07_cta",
            label="07 · Field Proven",
            kicker="PROVEN IN MALAYSIA",
            headline="Smarter rivers start today.",
            spec_tag="SMARTRIVER-COMMAND.VERCEL.APP",
            summary="Field-validated across Sungai Johor and Sungai Skudai for faster environmental response.",
            narration="Proven across Sungai Johor and Sungai Skudai. Smarter rivers start today. Experience SmartRiver Command at smartriver-command dot vercel dot app.",
            min_dur_s=10.2,
        ),
    ]

    print("\n=== [1/2] Rendering 16:9 Flagship Apple Keynote Ad (1280x720) ===")
    vo_clips = generate_voiceovers([(c.id, c.narration) for c in chapters], ffmpeg_exe, tmp_dir)

    n_frames_list = [max(XFADE + 18, int(round(max(c.min_dur_s, len(vo) / SR + 0.95) * FPS))) for c, vo in zip(chapters, vo_clips)]
    start_frames = [0]
    for nf in n_frames_list[:-1]:
        start_frames.append(start_frames[-1] + nf - XFADE)
    total_frames = start_frames[-1] + n_frames_list[-1]
    total_sec = total_frames / FPS
    start_secs = [sf / FPS for sf in start_frames]
    print(f"  16:9 Timeline: {total_frames} frames ({total_sec:.2f}s @ {FPS}fps)")

    chapter_meta = []
    for idx, (c, sf, nf) in enumerate(zip(chapters, start_frames, n_frames_list)):
        s0 = round(sf / FPS, 2)
        s1 = round((sf + nf - (XFADE if idx < len(chapters) - 1 else 0)) / FPS, 2)
        chapter_meta.append(
            {
                "index": idx + 1,
                "id": c.id,
                "label": c.label,
                "kicker": c.kicker,
                "headline": c.headline,
                "specTag": c.spec_tag,
                "summary": c.summary,
                "startSec": s0,
                "endSec": s1,
            }
        )
    CHAPTERS_JSON.write_text(json.dumps({"durationSec": round(total_sec, 2), "chapters": chapter_meta}, indent=2), encoding="utf-8")

    bgm = synthesize_apple_keynote_score(total_sec, beat_drop_sec=start_secs[1], transition_secs=[start_secs[1], start_secs[2], start_secs[4], start_secs[6]])
    master_wav = mix_and_master_loudnorm(ffmpeg_exe, bgm, vo_clips, start_secs, total_sec, tmp_dir, "apple_16x9")

    obs_bg = make_obsidian_bg(W, H)
    emblem_rgba = pil_to_rgba_np(draw_wave_emblem(96))

    ff_log = tmp_dir / "ffmpeg_16x9.log"
    cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(OUT_16X9),
    ]

    with open(ff_log, "wb") as log_fh:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
        assert proc.stdin is not None
        tail_buf: list[np.ndarray] = []

        try:
            for cidx, nf in enumerate(n_frames_list):
                print(f"  Rendering 16:9 Chapter {cidx+1}/7: {chapters[cidx].id} ({nf/FPS:.2f}s)...")
                frames: list[np.ndarray] = []

                if cidx == 0:
                    n_txt = int(round(nf * 0.34))
                    n_vid = nf - n_txt + 10
                    raw_deb = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.6, 4.5, n_vid)
                    txt_layer = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H // 2 - 14), "Rivers don't wait.", font=font(64, True), fill=(248, 250, 252, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 38), "POLLUTION STRIKES IN MINUTES", font=font(16, True), fill=(45, 212, 191, 255), anchor="mm"),
                    ))
                    settled_a = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_a, txt_layer)
                    part_a = []
                    for i in range(n_txt):
                        if i < 18:
                            fr = obs_bg.copy()
                            blend_rgba_onto_bgr(fr, txt_layer, opacity=ease_out_cubic(i / 18.0))
                            part_a.append(fr)
                        else:
                            part_a.append(settled_a)

                    sup = make_text_layer(W, H, lambda d, im: (
                        d.rounded_rectangle((W // 2 - 110, H - 80, W // 2 + 110, H - 48), radius=16, fill=(8, 16, 26, 215), outline=(45, 212, 191, 185), width=2),
                        d.text((W // 2, H - 64), "MINUTES TOO LATE", font=font(14, True), fill=(255, 255, 255, 255), anchor="mm"),
                    ))
                    part_b = []
                    for vfr in raw_deb:
                        fr = cinema_grade(cover_resize(vfr, W, H, 1.0), matte_bars=50)
                        blend_rgba_onto_bgr(fr, sup)
                        part_b.append(fr)

                    frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                    frames = frames[:nf]

                elif cidx == 1:
                    n_rev = int(round(nf * 0.50))
                    n_pan = nf - n_rev + 10
                    rev_text = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H // 2 + 28), "Introducing", font=font(26, False), fill=(148, 163, 184, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 78), "SmartRiver Command", font=font(58, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 124), "24/7 AI RIVER GUARDIAN", font=font(16, True), fill=(45, 212, 191, 255), anchor="mm"),
                    ))
                    settled_rev = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_rev, emblem_rgba, x=W // 2 - 48, y=H // 2 - 96 - 48)
                    blend_rgba_onto_bgr(settled_rev, rev_text)

                    part_a = []
                    for i in range(n_rev):
                        if i < 28:
                            fr = obs_bg.copy()
                            t_e = ease_out_cubic(min(1.0, i / 20.0))
                            es = max(24, int(round(96 * (0.85 + 0.15 * t_e))))
                            em_rs = cv2.resize(emblem_rgba, (es, es), interpolation=cv2.INTER_AREA)
                            blend_rgba_onto_bgr(fr, em_rs, x=W // 2 - es // 2, y=H // 2 - 96 - es // 2, opacity=t_e)
                            op_txt = ease_out_cubic(max(0.0, min(1.0, (i - 6) / 20.0)))
                            blend_rgba_onto_bgr(fr, rev_text, y=int(round(14 * (1 - op_txt))), opacity=op_txt)
                            part_a.append(fr)
                        else:
                            part_a.append(settled_rev)

                    v_pan = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 6.0, n_pan)
                    sup = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H - 64), "CONTACTLESS · AUTONOMOUS · AI", font=font(18, True), fill=(241, 245, 249, 255), anchor="mm"),
                    ))
                    part_b = []
                    for vfr in v_pan:
                        fr = cinema_grade(cover_resize(vfr, W, H, 1.0), matte_bars=50)
                        blend_rgba_onto_bgr(fr, sup)
                        part_b.append(fr)

                    frames = part_a[:-10] + [cv2.addWeighted(part_a[-10 + k], 1 - (k + 1) / 11, part_b[k], (k + 1) / 11, 0) for k in range(10)] + part_b[10:]
                    frames = frames[:nf]

                elif cidx == 2:
                    bez1 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_overview.png")), 896, 560, radius=14, bezel_pad=10, cover=False)
                    bez2 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_map.png")), 896, 560, radius=14, bezel_pad=10, cover=False)
                    head_l = make_text_layer(W, H, lambda d, im: (
                        d.text((54, 68), "HQ COMMAND", font=font(15, True), fill=(45, 212, 191, 255)),
                        d.text((54, 92), "Total river\nvisibility.", font=font(38, True), fill=(255, 255, 255, 255)),
                        d.text((54, 190), "Live telemetry.\n4G RTSP video.\nInteractive GIS.", font=font(17, False), fill=(148, 163, 184, 255)),
                    ))
                    dx, dy = 318, (H - bez1.shape[0]) // 2
                    settled_1 = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_1, head_l)
                    blend_rgba_onto_bgr(settled_1, bez1, x=dx, y=dy)
                    settled_2 = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_2, head_l)
                    blend_rgba_onto_bgr(settled_2, bez2, x=dx, y=dy)

                    n1 = nf // 2 + 6
                    for i in range(nf):
                        if i < 20:
                            fr = obs_bg.copy()
                            op_h = ease_out_cubic(i / 20.0)
                            blend_rgba_onto_bgr(fr, head_l, opacity=op_h)
                            blend_rgba_onto_bgr(fr, bez1, x=dx, y=dy + int(round(24 * (1 - op_h))), opacity=op_h)
                            frames.append(fr)
                        elif i < n1 - 12:
                            frames.append(settled_1)
                        elif i < n1:
                            a = (i - (n1 - 12) + 1) / 13.0
                            frames.append(cv2.addWeighted(settled_1, 1.0 - a, settled_2, a, 0.0))
                        else:
                            frames.append(settled_2)

                elif cidx == 3:
                    bez_t = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_tasks.png")), 824, 515, radius=14, bezel_pad=10, cover=False)
                    raw_riv = read_video_frames(SRC_DIR / "IMG_8893.mp4", 1.5, 4.5, nf)
                    head_r = make_text_layer(W, H, lambda d, im: (
                        d.text((912, 66), "YOLO11N VISION AI", font=font(15, True), fill=(45, 212, 191, 255)),
                        d.text((912, 90), "Spotted in\nseconds.", font=font(38, True), fill=(255, 255, 255, 255)),
                        d.text((912, 186), "Verified CCTV photo proof.", font=font(16, False), fill=(148, 163, 184, 255)),
                    ))
                    shell_rgba, inner_bool = make_bezel_shell(296, 350, radius=14, bezel_pad=8)
                    base_canvas = obs_bg.copy()
                    blend_rgba_onto_bgr(base_canvas, bez_t, x=48, y=(H - bez_t.shape[0]) // 2)
                    blend_rgba_onto_bgr(base_canvas, head_r)
                    blend_rgba_onto_bgr(base_canvas, shell_rgba, x=912, y=252)

                    for i in range(nf):
                        fr = base_canvas.copy()
                        stamp_video_roi(fr, raw_riv[i], 912 + 8, 252 + 8, 296, 350, inner_bool)
                        if i < 16:
                            op = ease_out_cubic(i / 16.0)
                            fr = cv2.addWeighted(obs_bg, 1.0 - op, fr, op, 0.0)
                        frames.append(fr)

                elif cidx == 4:
                    ph1 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_vault.png")), 228, 494, radius=24, bezel_pad=8, cover=True, border_col=(120, 134, 152, 230))
                    ph2 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_portal.png")), 246, 532, radius=28, bezel_pad=10, cover=True, border_col=(45, 212, 191, 240))
                    ph3 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_ronda_or_stock.png")), 228, 494, radius=24, bezel_pad=8, cover=True, border_col=(120, 134, 152, 230))
                    head_c = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, 38), "FIELD WORKER PORTAL · WORKER-01", font=font(15, True), fill=(45, 212, 191, 255), anchor="mm"),
                        d.text((W // 2, 74), "Power in every pocket.", font=font(38, True), fill=(255, 255, 255, 255), anchor="mm"),
                    ))
                    settled_w = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_w, head_c)
                    blend_rgba_onto_bgr(settled_w, ph1, x=188, y=148)
                    blend_rgba_onto_bgr(settled_w, ph3, x=W - 188 - ph3.shape[1], y=148)
                    blend_rgba_onto_bgr(settled_w, ph2, x=W // 2 - ph2.shape[1] // 2, y=120)

                    for i in range(nf):
                        if i < 30:
                            fr = obs_bg.copy()
                            blend_rgba_onto_bgr(fr, head_c, opacity=ease_out_cubic(min(1.0, i / 14.0)))
                            e_l = ease_out_cubic(max(0.0, min(1.0, (i - 5) / 18.0)))
                            e_c = ease_out_cubic(min(1.0, i / 18.0))
                            e_r = ease_out_cubic(max(0.0, min(1.0, (i - 10) / 18.0)))
                            blend_rgba_onto_bgr(fr, ph1, x=188, y=148 + int(round(32 * (1 - e_l))), opacity=e_l)
                            blend_rgba_onto_bgr(fr, ph3, x=W - 188 - ph3.shape[1], y=148 + int(round(32 * (1 - e_r))), opacity=e_r)
                            blend_rgba_onto_bgr(fr, ph2, x=W // 2 - ph2.shape[1] // 2, y=120 + int(round(32 * (1 - e_c))), opacity=e_c)
                            frames.append(fr)
                        else:
                            frames.append(settled_w)

                elif cidx == 5:
                    n_c = int(round(nf * 0.42))
                    n_hw = nf - n_c + 10
                    raw_sp = cv2.imread(str(AD_ASSETS / "ad_char_hardware_pitch.jpg"))
                    sup_sp = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H - 64), "ZERO WIRES · ZERO POWER BILLS", font=font(18, True), fill=(241, 245, 249, 255), anchor="mm"),
                    ))
                    sp_frames = []
                    for k in range(n_c):
                        sfr = cinema_grade(cover_resize(raw_sp, W, H, 1.0 + 0.04 * (k / max(1, n_c - 1))), matte_bars=50)
                        blend_rgba_onto_bgr(sfr, sup_sp)
                        sp_frames.append(sfr)

                    hw_seq = read_video_frames(SRC_DIR / "IMG_8868.mp4", 0.5, 5.0, n_hw // 2) + read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 3.8, n_hw - n_hw // 2)
                    shell_rgba, inner_bool = make_bezel_shell(360, 586, radius=20, bezel_pad=8)
                    hw_txt = make_text_layer(W, H, lambda d, im: (
                        d.text((586, 174), "PURE SOLAR AUTONOMY", font=font(16, True), fill=(45, 212, 191, 255)),
                        d.text((586, 208), "Built for the\nMalaysian riverfront.", font=font(42, True), fill=(255, 255, 255, 255)),
                        d.text((586, 330), "18V PV Solar  ·  IP65 Box  ·  3-Dial Padlock\n4G LTE Continuous Telemetry", font=font(18, False), fill=(148, 163, 184, 255)),
                    ))
                    hw_base = obs_bg.copy()
                    blend_rgba_onto_bgr(hw_base, shell_rgba, x=140, y=58)
                    blend_rgba_onto_bgr(hw_base, hw_txt)

                    hw_frames = []
                    for vfr in hw_seq:
                        fr = hw_base.copy()
                        stamp_video_roi(fr, vfr, 140 + 8, 58 + 8, 360, 586, inner_bool)
                        hw_frames.append(fr)

                    frames = sp_frames[:-10] + [cv2.addWeighted(sp_frames[-10 + k], 1 - (k + 1) / 11, hw_frames[k], (k + 1) / 11, 0) for k in range(10)] + hw_frames[10:]
                    frames = frames[:nf]

                else:
                    n_s1 = int(round(nf * 0.28))
                    n_s2 = int(round(nf * 0.28))
                    n_end = nf - n_s1 - n_s2 + 20

                    p_johor = cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg"))
                    sup_j = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H - 64), "PROVEN ON SUNGAI JOHOR & SUNGAI SKUDAI", font=font(18, True), fill=(241, 245, 249, 255), anchor="mm"),
                    ))
                    f_s1 = []
                    for k in range(n_s1):
                        sfr = cinema_grade(cover_resize(p_johor, W, H, 1.0 + 0.04 * (k / max(1, n_s1 - 1))), matte_bars=50)
                        blend_rgba_onto_bgr(sfr, sup_j)
                        f_s1.append(sfr)

                    p_cta = cv2.imread(str(AD_ASSETS / "ad_char_cta.jpg"))
                    f_s2 = [cinema_grade(cover_resize(p_cta, W, H, 1.0 + 0.04 * (k / max(1, n_s2 - 1))), matte_bars=50) for k in range(n_s2)]

                    end_txt = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H // 2 + 28), "SmartRiver Command", font=font(58, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 78), "Smarter rivers start today.", font=font(23, False), fill=(203, 213, 225, 255), anchor="mm"),
                        d.rounded_rectangle((W // 2 - 185, H // 2 + 114, W // 2 + 185, H // 2 + 156), radius=21, fill=(13, 148, 136, 255), outline=(94, 234, 212, 230), width=2),
                        d.text((W // 2, H // 2 + 135), "smartriver-command.vercel.app", font=font(18, True), fill=(255, 255, 255, 255), anchor="mm"),
                    ))
                    settled_end = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_end, emblem_rgba, x=W // 2 - 48, y=H // 2 - 106)
                    blend_rgba_onto_bgr(settled_end, end_txt)
                    f_end = []
                    for k in range(n_end):
                        if k < 18:
                            fr = obs_bg.copy()
                            op = ease_out_cubic(k / 18.0)
                            blend_rgba_onto_bgr(fr, emblem_rgba, x=W // 2 - 48, y=H // 2 - 106, opacity=op)
                            blend_rgba_onto_bgr(fr, end_txt, opacity=op)
                            f_end.append(fr)
                        else:
                            f_end.append(settled_end)

                    frames = f_s1[:-10] + [cv2.addWeighted(f_s1[-10 + k], 1 - (k + 1) / 11, f_s2[k], (k + 1) / 11, 0) for k in range(10)] + f_s2[10:-10] + [cv2.addWeighted(f_s2[-10 + k], 1 - (k + 1) / 11, f_end[k], (k + 1) / 11, 0) for k in range(10)] + f_end[10:]
                    frames = frames[:nf]

                if cidx == 0:
                    to_write = frames[:-XFADE]
                    tail_buf = frames[-XFADE:]
                else:
                    for k in range(XFADE):
                        a = (k + 1) / (XFADE + 1)
                        proc.stdin.write(cv2.addWeighted(tail_buf[k], 1.0 - a, frames[k], a, 0.0).tobytes())
                    if cidx < len(n_frames_list) - 1:
                        to_write = frames[XFADE:-XFADE]
                        tail_buf = frames[-XFADE:]
                    else:
                        to_write = frames[XFADE:]
                        tail_buf = []
                for fr in to_write:
                    proc.stdin.write(fr.tobytes())

            proc.stdin.close()
            rc = proc.wait()
        except BrokenPipeError as exc:
            rc = proc.wait()
            raise RuntimeError(f"FFmpeg 16:9 failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}") from exc
        if rc != 0:
            raise RuntimeError(f"FFmpeg 16:9 failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}")

    print(f"DONE 16:9 -> {OUT_16X9} ({OUT_16X9.stat().st_size / (1024*1024):.2f} MB)")


# =====================================================================
# 9:16 APPLE SOCIAL REEL (720x1280, ~30s, -14 LUFS)
# =====================================================================
def render_apple_9x16(ffmpeg_exe: str, tmp_dir: Path) -> None:
    W, H = 720, 1280
    XFADE = 10

    beats = [
        ("r1_hook", "Rivers don't wait. Pollution strikes in minutes."),
        ("r2_intro", "Introducing SmartRiver Command — twenty-four seven AI river protection."),
        ("r3_mobile", "Live telemetry, YOLO eleven alerts, and GPS padlock access in your pocket."),
        ("r4_solar", "Zero wires. Zero power bills. Runs nonstop on solar."),
        ("r5_cta", "Smarter rivers start today at smartriver-command dot vercel dot app."),
    ]
    print("\n=== [2/2] Rendering 9:16 Vertical Apple Social Reel (720x1280, ~30s) ===")
    vo_clips = generate_voiceovers(beats, ffmpeg_exe, tmp_dir)

    n_frames_list = [max(XFADE + 15, int(round(max(4.5, len(vo) / SR + 0.85) * FPS))) for vo in vo_clips]
    start_frames = [0]
    for nf in n_frames_list[:-1]:
        start_frames.append(start_frames[-1] + nf - XFADE)
    total_frames = start_frames[-1] + n_frames_list[-1]
    total_sec = total_frames / FPS
    start_secs = [sf / FPS for sf in start_frames]
    print(f"  9:16 Timeline: {total_frames} frames ({total_sec:.2f}s @ {FPS}fps)")

    bgm = synthesize_apple_keynote_score(total_sec, beat_drop_sec=start_secs[1], transition_secs=[start_secs[1], start_secs[3], start_secs[4]])
    master_wav = mix_and_master_loudnorm(ffmpeg_exe, bgm, vo_clips, start_secs, total_sec, tmp_dir, "apple_9x16")

    obs_bg = make_obsidian_bg(W, H, glow_cy=0.45, glow_r=0.55)
    emblem_rgba = pil_to_rgba_np(draw_wave_emblem(100))

    ff_log = tmp_dir / "ffmpeg_9x16.log"
    cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(OUT_9X16),
    ]

    with open(ff_log, "wb") as log_fh:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
        assert proc.stdin is not None
        tail_buf: list[np.ndarray] = []

        try:
            for bidx, nf in enumerate(n_frames_list):
                print(f"  Rendering 9:16 Beat {bidx+1}/5: {beats[bidx][0]} ({nf/FPS:.2f}s)...")
                frames: list[np.ndarray] = []

                if bidx == 0:
                    raw = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.6, 4.5, nf)
                    sup = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, 226), "Rivers don't wait.", font=font(52, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, 278), "MINUTES MATTER", font=font(18, True), fill=(45, 212, 191, 255), anchor="mm"),
                    ))
                    for i, vfr in enumerate(raw):
                        fr = cinema_grade(cover_resize(vfr, W, H, 1.0 + 0.04 * (i / max(1, nf - 1))), matte_bars=80)
                        blend_rgba_onto_bgr(fr, sup, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                        frames.append(fr)

                elif bidx == 1:
                    raw = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 4.5, nf)
                    sup = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, 200), "INTRODUCING", font=font(16, True), fill=(45, 212, 191, 255), anchor="mm"),
                        d.text((W // 2, 246), "SmartRiver Command", font=font(46, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, 1060), "24/7 AI RIVER GUARDIAN", font=font(19, True), fill=(226, 232, 240, 255), anchor="mm"),
                    ))
                    for i, vfr in enumerate(raw):
                        fr = cinema_grade(cover_resize(vfr, W, H, 1.0), matte_bars=80)
                        blend_rgba_onto_bgr(fr, sup, opacity=ease_out_cubic(min(1.0, i / 14.0)))
                        frames.append(fr)

                elif bidx == 2:
                    ph_p = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_portal.png")), 386, 836, radius=36, bezel_pad=10, cover=True, border_col=(45, 212, 191, 240))
                    ph_v = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_vault.png")), 386, 836, radius=36, bezel_pad=10, cover=True, border_col=(45, 212, 191, 240))
                    sup = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, 118), "MOBILE COMMAND", font=font(16, True), fill=(45, 212, 191, 255), anchor="mm"),
                        d.text((W // 2, 162), "Control in your pocket.", font=font(38, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, 1146), "100m GPS  ·  YOLO11n  ·  Padlock Vault", font=font(18, True), fill=(148, 163, 184, 255), anchor="mm"),
                    ))
                    px, py = W // 2 - ph_p.shape[1] // 2, 228
                    settled_p = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_p, sup)
                    blend_rgba_onto_bgr(settled_p, ph_p, x=px, y=py)
                    settled_v = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_v, sup)
                    blend_rgba_onto_bgr(settled_v, ph_v, x=px, y=py)

                    mid = nf // 2
                    for i in range(nf):
                        if i < 14:
                            fr = obs_bg.copy()
                            op = ease_out_cubic(i / 14.0)
                            blend_rgba_onto_bgr(fr, sup, opacity=op)
                            blend_rgba_onto_bgr(fr, ph_p, x=px, y=py, opacity=op)
                            frames.append(fr)
                        elif i < mid - 5:
                            frames.append(settled_p)
                        elif i < mid + 5:
                            a = (i - (mid - 5) + 1) / 11.0
                            frames.append(cv2.addWeighted(settled_p, 1.0 - a, settled_v, a, 0.0))
                        else:
                            frames.append(settled_v)

                elif bidx == 3:
                    v_sol = read_video_frames(SRC_DIR / "IMG_8868.mp4", 1.2, 5.0, nf)
                    sup = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, 188), "0W GRID", font=font(18, True), fill=(45, 212, 191, 255), anchor="mm"),
                        d.text((W // 2, 234), "Zero wires. Zero bills.", font=font(42, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, 1068), "18V SOLAR · IP65 · STEEL PADLOCK", font=font(18, True), fill=(226, 232, 240, 255), anchor="mm"),
                    ))
                    for i, vfr in enumerate(v_sol):
                        fr = cinema_grade(cover_resize(vfr, W, H, 1.0), matte_bars=80)
                        blend_rgba_onto_bgr(fr, sup, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                        frames.append(fr)

                else:
                    end_txt = make_text_layer(W, H, lambda d, im: (
                        d.text((W // 2, H // 2 + 26), "SmartRiver", font=font(58, True), fill=(255, 255, 255, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 82), "Command", font=font(58, True), fill=(45, 212, 191, 255), anchor="mm"),
                        d.text((W // 2, H // 2 + 144), "Smarter rivers start today.", font=font(23, False), fill=(203, 213, 225, 255), anchor="mm"),
                        d.rounded_rectangle((W // 2 - 190, H // 2 + 190, W // 2 + 190, H // 2 + 236), radius=23, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                        d.text((W // 2, H // 2 + 213), "smartriver-command.vercel.app", font=font(18, True), fill=(255, 255, 255, 255), anchor="mm"),
                    ))
                    settled_end = obs_bg.copy()
                    blend_rgba_onto_bgr(settled_end, emblem_rgba, x=W // 2 - 50, y=H // 2 - 140)
                    blend_rgba_onto_bgr(settled_end, end_txt)
                    for i in range(nf):
                        if i < 16:
                            fr = obs_bg.copy()
                            op = ease_out_cubic(i / 16.0)
                            blend_rgba_onto_bgr(fr, emblem_rgba, x=W // 2 - 50, y=H // 2 - 140, opacity=op)
                            blend_rgba_onto_bgr(fr, end_txt, opacity=op)
                            frames.append(fr)
                        else:
                            frames.append(settled_end)

                if bidx == 0:
                    to_write = frames[:-XFADE]
                    tail_buf = frames[-XFADE:]
                else:
                    for k in range(XFADE):
                        a = (k + 1) / (XFADE + 1)
                        proc.stdin.write(cv2.addWeighted(tail_buf[k], 1.0 - a, frames[k], a, 0.0).tobytes())
                    if bidx < len(n_frames_list) - 1:
                        to_write = frames[XFADE:-XFADE]
                        tail_buf = frames[-XFADE:]
                    else:
                        to_write = frames[XFADE:]
                        tail_buf = []
                for fr in to_write:
                    proc.stdin.write(fr.tobytes())

            proc.stdin.close()
            rc = proc.wait()
        except BrokenPipeError as exc:
            rc = proc.wait()
            raise RuntimeError(f"FFmpeg 9:16 failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}") from exc
        if rc != 0:
            raise RuntimeError(f"FFmpeg 9:16 failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}")

    print(f"DONE 9:16 -> {OUT_9X16} ({OUT_9X16.stat().st_size / (1024*1024):.2f} MB)")


def main() -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    CHAPTERS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        render_apple_16x9(ffmpeg_exe, tmp)
        render_apple_9x16(ffmpeg_exe, tmp)


if __name__ == "__main__":
    main()
