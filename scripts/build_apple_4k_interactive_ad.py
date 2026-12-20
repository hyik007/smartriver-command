"""
SmartRiver Command — 60-Second 4K 24fps Interactive Apple-Minimalist Product Film
Pipeline integrates installed EVS/OVC (-14 LUFS loudnorm, 3-6 word supers, beat timing),
video-editing-skill pacing, and multi-role live assets.
Renders 1920x1080 @ 24fps (1,440 exact frames) and upscales via Lanczos to true 4K (3840x2160).
Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Apple_4K_24fps_Master.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Apple_4K_24fps_Master.srt
  - ...\\scratch\\interactive_timing_map.json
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
AD_ASSETS = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_assets"
)
SHOTS_DIR = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_screenshots"
)
VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\apple_4k_vo_cache"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\interactive_timing_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_Apple_4K_24fps_Master.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_Apple_4K_24fps_Master.srt"

W, H = 1920, 1080  # Canvas rendered at crisp FHD, piped via Lanczos 4K (3840x2160)
FPS = 24
SR = 44100
VOICE_NAME = "en-GB-RyanNeural"
VOICE_RATE = "+4%"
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
    aura = np.exp(-(dx * dx + dy * dy) * 1.7)[:, :, None]
    base = np.array([7.0, 4.0, 2.0], dtype=np.float32)  # pure obsidian #020407
    glow = np.array([glow_rgb[2], glow_rgb[1], glow_rgb[0]], dtype=np.float32) * 0.22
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


def draw_wave_emblem(size: int = 136) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(6, size // 16)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=size // 4, fill=(10, 22, 34, 245), outline=(45, 212, 191, 225), width=3)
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
    radius: int = 22,
    bezel_pad: int = 14,
    cover: bool = True,
    border_col=(100, 116, 139, 230),
) -> np.ndarray:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 8, fill=(14, 18, 24, 255), outline=border_col, width=3)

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


def make_bezel_shell(target_w: int, target_h: int, radius: int = 22, bezel_pad: int = 12, border_col=(100, 116, 139, 230)) -> tuple[np.ndarray, np.ndarray]:
    fw, fh = target_w + bezel_pad * 2, target_h + bezel_pad * 2
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, fw - 1, fh - 1), radius=radius + 8, fill=(14, 18, 24, 255), outline=border_col, width=3)
    mask = Image.new("L", (target_w, target_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, target_w - 1, target_h - 1), radius=radius, fill=255)
    inner_bool = np.array(mask) > 127
    return pil_to_rgba_np(out), inner_bool


def stamp_video_roi(dst_bgr: np.ndarray, vfr: np.ndarray, ix: int, iy: int, tw: int, th: int, inner_bool: np.ndarray) -> None:
    fitted = cover_resize(vfr, tw, th, zoom=1.0)
    roi = dst_bgr[iy : iy + th, ix : ix + tw]
    roi[inner_bool] = fitted[inner_bool]


def cinema_grade(bgr: np.ndarray, matte_bars: int = 86) -> np.ndarray:
    f = bgr.astype(np.float32) / 255.0
    f = np.clip((f - 0.48) * 1.13 + 0.49, 0.0, 1.0)
    f[:, :, 0] = np.clip(f[:, :, 0] * 1.02 + 0.01, 0.0, 1.0)
    f[:, :, 2] = np.clip(f[:, :, 2] * 0.99, 0.0, 1.0)
    out = (f * 255.0).astype(np.uint8)
    if matte_bars > 0:
        out[:matte_bars, :] = 0
        out[-matte_bars:, :] = 0
    return out


def make_subtitle_pill(text: str) -> tuple[np.ndarray, int, int]:
    """Minimalist Apple-safe lower subtitle centered inside mobile-safe margins (>= 10% H, >= 12% V)."""
    lines = textwrap.wrap(text, width=68)[:2]
    f_sub = font(28, False)
    pad_x, pad_y = 26, 12
    # Measure width
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    max_w = max(td.textbbox((0, 0), ln, font=f_sub)[2] for ln in lines)
    line_h = 34
    bw = max_w + pad_x * 2
    bh = len(lines) * line_h + pad_y * 2
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(6, 10, 16, 185), outline=(255, 255, 255, 28), width=1)
    y = pad_y + 15
    for ln in lines:
        d.text((bw // 2, y), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="mm")
        y += line_h
    rgba = pil_to_rgba_np(im)
    return rgba, (W - bw) // 2, int(H * 0.87) - bh // 2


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
    """Decode audio, trim silence, and gently speed up via FFmpeg atempo if slightly longer than beat window."""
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
        pad = int(0.025 * SR)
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
        tag = f"vo4k_{idx:02d}_{b.id}"
        max_dur = (b.t1 - b.t0) - 0.35
        cached_mp3 = VO_CACHE / f"{tag}.mp3"
        if cached_mp3.exists() and cached_mp3.stat().st_size > 2000:
            audio = _decode_fitted_stereo(ffmpeg_exe, cached_mp3, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/7] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (cached)")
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
        print(f"    VO [{idx+1}/7] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (en-GB-RyanNeural)")

    if edge_failed:
        clips.clear()
        for idx, b in enumerate(beats):
            tag = f"vo4k_{idx:02d}_{b.id}"
            max_dur = (b.t1 - b.t0) - 0.35
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(b.vo_text, wav_p)
            audio = _decode_fitted_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur)
            clips.append(audio)
            print(f"    VO [{idx+1}/7] {b.t0:.0f}-{b.t1:.0f}s ({b.id}): {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_expensive_soundscape(total_sec: float) -> np.ndarray:
    """
    Expensive Apple-style soundscape:
      - Warm cinematic ambient bed (Dm9 -> Bbmaj9 -> Fmaj9 -> Csus4)
      - Minimalist pulse & glassy arpeggio entering at 4.0s
      - Low sub-bass reveal pulses (4.0s & 52.0s)
      - Soft airy whooshes (4.0s, 10.0s, 22.0s, 32.0s, 42.0s, 52.0s)
      - Precision subtle tactile clicks (1.8s, 10.4s, 14.5s, 18.5s, 35.0s, 46.0s)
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

        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.35
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.14 / (1.0 + fi * 0.25)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.16) * seg_t + fi * 0.6)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.16) * seg_t + fi * 1.1)

        sub_f = c_freqs[0] * 0.5
        sub = 0.24 * np.sin(2.0 * np.pi * sub_f * seg_t) * np.exp(-seg_t * 1.4) * (0.4 + 0.6 * in_groove)
        left[i0:i1] += sig_l * env_pad + sub
        right[i0:i1] += sig_r * env_pad + sub

        for ei in range(8):
            et = ci * bar_s + ei * eighth_s
            if et < 4.0:
                continue
            p0 = int(round(et * SR))
            p1 = min(n_samples, p0 + int(0.35 * SR))
            if p1 <= p0:
                continue
            dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
            nf = c_freqs[arp[ei] % len(c_freqs)]
            pe = np.exp(-dt * 12.0) * (1.0 - np.exp(-dt * 300.0))
            tone = (0.18 * np.sin(2.0 * np.pi * nf * dt) + 0.05 * np.sin(2.0 * np.pi * (nf * 2.0) * dt)) * pe
            left[p0:p1] += tone * (0.85 if ei % 2 == 0 else 1.15)
            right[p0:p1] += tone * (1.15 if ei % 2 == 0 else 0.85)

    rng = np.random.default_rng(24)
    total_beats = int(math.ceil(total_sec / beat_s))
    for bi in range(total_beats):
        bt_s = bi * beat_s
        if bt_s < 4.0:
            continue
        b0 = int(round(bt_s * SR))
        k_len = min(max(0, n_samples - b0), int(0.16 * SR))
        if k_len > 10:
            dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
            f_sw = 44.0 + 62.0 * np.exp(-dt * 35.0)
            ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
            kick = 0.30 * np.sin(ph) * np.exp(-dt * 20.0) * (1.0 - np.exp(-dt * 400.0))
            left[b0 : b0 + k_len] += kick
            right[b0 : b0 + k_len] += kick

    # 1. Soft airy whooshes at beat transitions
    for ws in [4.0, 10.0, 22.0, 32.0, 42.0, 52.0]:
        w_len = int(0.42 * SR)
        i0 = max(0, int(round((ws - 0.38) * SR)))
        i1 = min(n_samples, i0 + w_len)
        if i1 > i0 + 20:
            dt = np.linspace(0.0, 1.0, i1 - i0, endpoint=False)
            env = np.sin(np.pi * dt) ** 1.6
            ns = rng.standard_normal(i1 - i0)
            hp = np.diff(ns, prepend=ns[0])
            whoosh = 0.048 * hp * env
            left[i0:i1] += whoosh
            right[i0:i1] += whoosh

    # 2. Low sub-bass pulse on reveal (4.0s) and CTA hero (52.0s)
    for bs in [4.0, 52.0]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.65 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 34.0 + 50.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.45 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 180.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    # 3. Subtle precision UI clicks
    for cs in [1.8, 10.4, 14.5, 18.5, 35.0, 46.0]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.025 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.16 * np.sin(2.0 * np.pi * 1650.0 * dt) * np.exp(-dt * 240.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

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
    """Mix VO + soundscape with O(N) cumsum ducking, export SRT cues, and master to -14 LUFS."""
    n_samples = int(round(total_sec * SR))
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)
    srt_cues: list[tuple[float, float, str]] = []

    for idx, (clip, b) in enumerate(zip(vo_clips, beats)):
        st_s = b.t0 + 0.18
        dur_s = len(clip) / SR
        en_s = min(b.t1 - 0.10, st_s + dur_s)
        i0 = int(round(st_s * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]
        srt_cues.append((st_s, en_s, b.vo_text))

    # Write clean .srt subtitle file
    def _fmt_srt(s: float) -> str:
        ms = int(round((s - int(s)) * 1000))
        sec = int(s) % 60
        m = (int(s) // 60) % 60
        h = int(s) // 3600
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

    srt_lines = []
    for ci, (s0, s1, txt) in enumerate(srt_cues, 1):
        srt_lines.append(f"{ci}\n{_fmt_srt(s0)} --> {_fmt_srt(s1)}\n{txt}\n")
    OUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")

    # O(N) cumsum RMS ducking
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
    fi = min(n_samples, int(0.45 * SR))
    fo = min(n_samples, int(1.8 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    raw_wav = tmp_dir / "master_4k_raw.wav"
    master_wav = tmp_dir / "master_4k_14lufs.wav"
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


def main() -> None:
    print("Building 60s 4K 24fps Apple-Minimalist Interactive Launch Film for SmartRiver Command...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    beats = [
        BeatSpec(
            id="hook",
            t0=0.0,
            t1=4.0,
            title="Hook & Tension",
            super_txt="Take control.",
            vo_text="What if the moment everything stops… became the moment you take control?",
        ),
        BeatSpec(
            id="reveal",
            t0=4.0,
            t1=10.0,
            title="The Reveal",
            super_txt="Meet SmartRiver Command.",
            vo_text="Meet SmartRiver Command. Built to protect every river automatically.",
        ),
        BeatSpec(
            id="benefits",
            t0=10.0,
            t1=22.0,
            title="3 Benefit-Led Features",
            super_txt="Vision · Telemetry · Unified",
            vo_text="It detects waste in seconds, streams live gas and dust telemetry, and unites HQ with field teams — all in one off-grid system.",
        ),
        BeatSpec(
            id="outcome",
            t0=22.0,
            t1=32.0,
            title="Pain Removal & Outcome",
            super_txt="Zero wires. Total clarity.",
            vo_text="No blind patrols. No power bills. Just twenty-four seven clarity right in your pocket.",
        ),
        BeatSpec(
            id="proof",
            t0=32.0,
            t1=42.0,
            title="Field Proof & Audience",
            super_txt="Proven across Johor.",
            vo_text="Trusted across Sungai Johor and Sungai Skudai. Designed for environmental councils and response crews.",
        ),
        BeatSpec(
            id="brand",
            t0=42.0,
            t1=52.0,
            title="Brand Promise",
            super_txt="Smarter rivers start today.",
            vo_text="SmartRiver Command. Smarter rivers start today. See it now.",
        ),
        BeatSpec(
            id="cta",
            t0=52.0,
            t1=60.0,
            title="Conversion CTA",
            super_txt="smartriver-command.vercel.app",
            vo_text="Book a live field demo or explore the platform today at smartriver-command dot vercel dot app.",
        ),
    ]

    total_sec = 60.0
    total_frames = int(round(total_sec * FPS))  # Exact 1440 frames

    # Write interactive timing & 4-hotspot overlay map JSON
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
                "id": "how_it_works",
                "label": "See how it works",
                "inSec": 4.5,
                "outSec": 12.0,
                "pauseDurationMs": 4500,
                "cardTitle": "Autonomous Edge-to-Cloud Flow",
                "cardBody": "Solar ESP32 sensors + 4G camera stream every 2s to cloud YOLO11n AI, triggering instant work orders.",
                "badge": "MICRO-DEMO",
            },
            {
                "id": "explore_features",
                "label": "Explore features",
                "inSec": 12.5,
                "outSec": 25.0,
                "pauseDurationMs": 4800,
                "cardTitle": "Three Core Capabilities",
                "features": [
                    {"title": "YOLO11n Debris AI", "desc": "Detects floating trash & murky runoff automatically with CCTV photo proof."},
                    {"title": "Live Gas, Dust & Climate", "desc": "Streams MQ-2 gas, Sharp optical dust, and DHT11 readings 24/7."},
                    {"title": "HQ + Worker GPS Vault", "desc": "Unites Leaflet 100m geofence maps with GPS-locked enclosure PINs."},
                ],
                "badge": "3 FEATURES",
            },
            {
                "id": "why_trust",
                "label": "Why trust it",
                "inSec": 32.0,
                "outSec": 44.0,
                "pauseDurationMs": 4500,
                "cardTitle": "Proven Across Malaysian Rivers",
                "metrics": [
                    {"value": "2 Rivers", "label": "Validated at Sungai Johor & Sungai Skudai"},
                    {"value": "100m GPS", "label": "Geofence-gated padlock + SHA-256 audit log"},
                    {"value": "0W Grid", "label": "100% autonomous 18V solar + 12V SLA power"},
                ],
                "badge": "FIELD PROOF",
            },
            {
                "id": "get_product",
                "label": "Get SmartRiver Command",
                "inSec": 48.0,
                "outSec": 60.0,
                "pauseDurationMs": 5000,
                "cardTitle": "Deploy SmartRiver on Your Riverbank",
                "cardBody": "Explore the live multi-role command center or request an on-site Malaysia deployment demo.",
                "ctaUrl": "https://smartriver-command.vercel.app",
                "ctaText": "Launch Live App",
                "badge": "TAKE ACTION",
            },
        ],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Generating British keynote voiceover (0-60s synced)...")
        vo_clips = generate_timed_voiceovers(beats, ffmpeg_exe, tmp)

        print("  [Audio 2/3] Synthesizing soundscape + SFX cues & mastering to -14 LUFS...")
        bgm = synthesize_expensive_soundscape(total_sec)
        master_wav, srt_cues = mix_and_master_14lufs(ffmpeg_exe, bgm, vo_clips, beats, total_sec, tmp)

        # Prebuild reusable subtitle RGBA pills per cue
        sub_overlays = []
        for s0, s1, txt in srt_cues:
            rgba, sx, sy = make_subtitle_pill(txt)
            sub_overlays.append((s0, s1, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(136))

        print("  [Video 3/3] Compositing 1,440 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_4k.log"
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
                    blend_rgba_onto_bgr(frame, rgba, x=sx, y=sy, opacity=0.95)
                    break

        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None
            prev_tail: np.ndarray | None = None

            try:
                for bidx, b in enumerate(beats):
                    nf = b.n_frames
                    print(f"    Beat {bidx+1}/7: {b.t0:.0f}-{b.t1:.0f}s ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    if bidx == 0:
                        # 0-4s: Obsidian headline -> dark floating debris dolly
                        raw_deb = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.6, 3.0, nf - 38)
                        txt0 = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, H // 2 - 18), "When everything stops.", font=font(78, True), fill=(248, 250, 252, 255), anchor="mm"),
                            d.text((W // 2, H // 2 + 48), "TAKE CONTROL", font=font(24, True), fill=(45, 212, 191, 255), anchor="mm"),
                        ))
                        settled0 = obs_bg.copy()
                        blend_rgba_onto_bgr(settled0, txt0)
                        part_a = []
                        for i in range(44):
                            if i < 16:
                                fr = obs_bg.copy()
                                blend_rgba_onto_bgr(fr, txt0, opacity=ease_out_cubic(i / 16.0))
                                part_a.append(fr)
                            else:
                                part_a.append(settled0)
                        part_b = [cinema_grade(cover_resize(raw_deb[min(len(raw_deb) - 1, k)], W, H, 1.0 + 0.04 * (k / max(1, len(raw_deb) - 1))), matte_bars=82) for k in range(nf - 38)]
                        frames = part_a[:-6] + [cv2.addWeighted(part_a[-6 + k], 1 - (k + 1) / 7, part_b[k], (k + 1) / 7, 0) for k in range(6)] + part_b[6:]
                        frames = frames[:nf]

                    elif bidx == 1:
                        # 4-10s: Meet SmartRiver Command -> IMG_8878 solar dolly reveal
                        txt_rev = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, H // 2 + 34), "Meet", font=font(34, False), fill=(148, 163, 184, 255), anchor="mm"),
                            d.text((W // 2, H // 2 + 102), "SmartRiver Command", font=font(84, True), fill=(255, 255, 255, 255), anchor="mm"),
                        ))
                        settled_r = obs_bg.copy()
                        blend_rgba_onto_bgr(settled_r, emblem_rgba, x=W // 2 - 68, y=H // 2 - 140 - 68)
                        blend_rgba_onto_bgr(settled_r, txt_rev)
                        n_r = 68
                        part_a = []
                        for i in range(n_r):
                            if i < 20:
                                fr = obs_bg.copy()
                                op = ease_out_cubic(i / 20.0)
                                blend_rgba_onto_bgr(fr, emblem_rgba, x=W // 2 - 68, y=H // 2 - 140 - 68, opacity=op)
                                blend_rgba_onto_bgr(fr, txt_rev, y=int(round(18 * (1 - op))), opacity=op)
                                part_a.append(fr)
                            else:
                                part_a.append(settled_r)

                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 4.5, nf - n_r + 8)
                        sup = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, 128), "AUTONOMOUS · DAY & NIGHT", font=font(24, True), fill=(45, 212, 191, 255), anchor="mm"),
                        ))
                        part_b = []
                        for k, vfr in enumerate(v_sol):
                            fr = cinema_grade(cover_resize(vfr, W, H, 1.0 + 0.04 * (k / max(1, len(v_sol) - 1))), matte_bars=82)
                            blend_rgba_onto_bgr(fr, sup)
                            part_b.append(fr)
                        frames = part_a[:-8] + [cv2.addWeighted(part_a[-8 + k], 1 - (k + 1) / 9, part_b[k], (k + 1) / 9, 0) for k in range(8)] + part_b[8:]
                        frames = frames[:nf]

                    elif bidx == 2:
                        # 10-22s: 3 benefit-led features (Studio Display hq_tasks -> hq_overview -> Dual iPhones worker)
                        bez1 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_tasks.png")), 1280, 800, radius=18, bezel_pad=12, cover=False)
                        bez2 = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_overview.png")), 1280, 800, radius=18, bezel_pad=12, cover=False)
                        ph_a = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_portal.png")), 342, 740, radius=36, bezel_pad=12, cover=True, border_col=(45, 212, 191, 235))
                        ph_b = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_vault.png")), 342, 740, radius=36, bezel_pad=12, cover=True, border_col=(120, 134, 152, 230))

                        s1 = obs_bg.copy()
                        blend_rgba_onto_bgr(s1, make_text_layer(W, H, lambda d, im: (
                            d.text((88, 120), "BENEFIT 01", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((88, 152), "YOLO11n\nDebris Vision.", font=font(52, True), fill=(255, 255, 255, 255)),
                        )))
                        blend_rgba_onto_bgr(s1, bez1, x=530, y=72)

                        s2 = obs_bg.copy()
                        blend_rgba_onto_bgr(s2, make_text_layer(W, H, lambda d, im: (
                            d.text((88, 120), "BENEFIT 02", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((88, 152), "Live Gas &\nDust Streams.", font=font(52, True), fill=(255, 255, 255, 255)),
                        )))
                        blend_rgba_onto_bgr(s2, bez2, x=530, y=72)

                        s3 = obs_bg.copy()
                        blend_rgba_onto_bgr(s3, make_text_layer(W, H, lambda d, im: (
                            d.text((120, 320), "BENEFIT 03", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((120, 360), "HQ & Field\nUnified.", font=font(64, True), fill=(255, 255, 255, 255)),
                            d.text((120, 524), "Mobile PWA + 100m GPS Lock.", font=font(26, False), fill=(148, 163, 184, 255)),
                        )))
                        blend_rgba_onto_bgr(s3, ph_a, x=880, y=110)
                        blend_rgba_onto_bgr(s3, ph_b, x=1310, y=140)

                        n1, n2 = 96, 96
                        for i in range(nf):
                            if i < n1 - 8:
                                frames.append(s1)
                            elif i < n1:
                                a = (i - (n1 - 8) + 1) / 9.0
                                frames.append(cv2.addWeighted(s1, 1 - a, s2, a, 0))
                            elif i < n1 + n2 - 8:
                                frames.append(s2)
                            elif i < n1 + n2:
                                a = (i - (n1 + n2 - 8) + 1) / 9.0
                                frames.append(cv2.addWeighted(s2, 1 - a, s3, a, 0))
                            else:
                                frames.append(s3)

                    elif bidx == 3:
                        # 22-32s: No slow patrols. No wiring. Just 24/7 clarity (hardware + padlock macro)
                        raw_sp = cv2.imread(str(AD_ASSETS / "ad_char_hardware_pitch.jpg"))
                        n_sp = 96
                        sp_sup = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, 128), "NO MANUAL PATROLS · NO UTILITY BILLS", font=font(24, True), fill=(45, 212, 191, 255), anchor="mm"),
                        ))
                        part_a = []
                        for k in range(n_sp):
                            fr = cinema_grade(cover_resize(raw_sp, W, H, 1.0 + 0.05 * (k / max(1, n_sp - 1))), matte_bars=82)
                            blend_rgba_onto_bgr(fr, sp_sup)
                            part_a.append(fr)

                        hw_seq = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 3.5, 76) + read_video_frames(SRC_DIR / "IMG_8868.mp4", 1.5, 4.0, nf - n_sp + 8 - 76)
                        shell_rgba, inner_bool = make_bezel_shell(540, 780, radius=28, bezel_pad=12)
                        txt_r = make_text_layer(W, H, lambda d, im: (
                            d.text((880, 260), "PURE AUTONOMY", font=font(22, True), fill=(45, 212, 191, 255)),
                            d.text((880, 304), "Just 24/7 clarity\nin your pocket.", font=font(64, True), fill=(255, 255, 255, 255)),
                            d.text((880, 480), "18V Solar · IP65 · Tamper-Locked", font=font(26, False), fill=(148, 163, 184, 255)),
                        ))
                        base_hw = obs_bg.copy()
                        blend_rgba_onto_bgr(base_hw, shell_rgba, x=230, y=104)
                        blend_rgba_onto_bgr(base_hw, txt_r)
                        part_b = []
                        for vfr in hw_seq:
                            fr = base_hw.copy()
                            stamp_video_roi(fr, vfr, 230 + 12, 104 + 12, 540, 780, inner_bool)
                            part_b.append(fr)

                        frames = part_a[:-8] + [cv2.addWeighted(part_a[-8 + k], 1 - (k + 1) / 9, part_b[k], (k + 1) / 9, 0) for k in range(8)] + part_b[8:]
                        frames = frames[:nf]

                    elif bidx == 4:
                        # 32-42s: Field Proof across Sungai Johor & Sungai Skudai
                        bez_map = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_map.png")), 1160, 725, radius=18, bezel_pad=12, cover=False)
                        raw_sk = read_video_frames(SRC_DIR / "IMG_8893.mp4", 1.2, 4.5, nf // 2 + 8)
                        n_photo = nf - (nf // 2 + 8) + 8
                        p_jhr = cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg"))

                        shell_r, bool_r = make_bezel_shell(480, 590, radius=24, bezel_pad=10)
                        base_p = obs_bg.copy()
                        blend_rgba_onto_bgr(base_p, bez_map, x=96, y=126)
                        blend_rgba_onto_bgr(base_p, shell_r, x=1310, y=266)
                        blend_rgba_onto_bgr(base_p, make_text_layer(W, H, lambda d, im: (
                            d.text((1310, 102), "FIELD PROVEN", font=font(20, True), fill=(45, 212, 191, 255)),
                            d.text((1310, 134), "Sungai Johor &\nSungai Skudai.", font=font(42, True), fill=(255, 255, 255, 255)),
                        )))
                        part_a = []
                        for vfr in raw_sk:
                            fr = base_p.copy()
                            stamp_video_roi(fr, vfr, 1310 + 10, 266 + 10, 480, 590, bool_r)
                            part_a.append(fr)

                        sup_p = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, 128), "DESIGNED FOR COUNCILS & RESPONSE TEAMS", font=font(24, True), fill=(45, 212, 191, 255), anchor="mm"),
                        ))
                        part_b = []
                        for k in range(n_photo):
                            fr = cinema_grade(cover_resize(p_jhr, W, H, 1.0 + 0.04 * (k / max(1, n_photo - 1))), matte_bars=82)
                            blend_rgba_onto_bgr(fr, sup_p)
                            part_b.append(fr)

                        frames = part_a[:-8] + [cv2.addWeighted(part_a[-8 + k], 1 - (k + 1) / 9, part_b[k], (k + 1) / 9, 0) for k in range(8)] + part_b[8:]
                        frames = frames[:nf]

                    elif bidx == 5:
                        # 42-52s: SmartRiver Command. Smarter rivers start today. (Warm golden spokesperson -> hero desktop+phone lockup)
                        p_cta = cv2.imread(str(AD_ASSETS / "ad_char_cta.jpg"))
                        n_c = 110
                        part_a = [cinema_grade(cover_resize(p_cta, W, H, 1.0 + 0.04 * (k / max(1, n_c - 1))), matte_bars=82) for k in range(n_c)]

                        bez_d = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "hq_overview.png")), 1120, 700, radius=20, bezel_pad=12, cover=False)
                        bez_m = make_bezel_frame(cv2.imread(str(SHOTS_DIR / "worker_portal.png")), 310, 670, radius=34, bezel_pad=10, cover=True, border_col=(45, 212, 191, 240))
                        settled_lock = obs_bg.copy()
                        blend_rgba_onto_bgr(settled_lock, bez_d, x=150, y=130)
                        blend_rgba_onto_bgr(settled_lock, bez_m, x=1130, y=155)
                        blend_rgba_onto_bgr(settled_lock, make_text_layer(W, H, lambda d, im: (
                            d.text((1500, 310), "SMARTER RIVERS\nSTART TODAY.", font=font(38, True), fill=(255, 255, 255, 255)),
                        )))
                        n_l = nf - n_c + 8
                        part_b = [settled_lock] * n_l
                        frames = part_a[:-8] + [cv2.addWeighted(part_a[-8 + k], 1 - (k + 1) / 9, part_b[k], (k + 1) / 9, 0) for k in range(8)] + part_b[8:]
                        frames = frames[:nf]

                    else:
                        # 52-60s: Apple Conversion CTA End Slate
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((W // 2, H // 2 + 28), "SmartRiver Command", font=font(82, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((W // 2, H // 2 + 104), "Book a Field Demo  ·  Explore Live Platform", font=font(30, False), fill=(203, 213, 225, 255), anchor="mm"),
                            d.rounded_rectangle((W // 2 - 270, H // 2 + 158, W // 2 + 270, H // 2 + 220), radius=31, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((W // 2, H // 2 + 189), "smartriver-command.vercel.app", font=font(26, True), fill=(255, 255, 255, 255), anchor="mm"),
                        ))
                        settled_end = obs_bg.copy()
                        blend_rgba_onto_bgr(settled_end, emblem_rgba, x=W // 2 - 68, y=H // 2 - 156)
                        blend_rgba_onto_bgr(settled_end, end_txt)
                        for i in range(nf):
                            if i < 16:
                                fr = obs_bg.copy()
                                op = ease_out_cubic(i / 16.0)
                                blend_rgba_onto_bgr(fr, emblem_rgba, x=W // 2 - 68, y=H // 2 - 156, opacity=op)
                                blend_rgba_onto_bgr(fr, end_txt, opacity=op)
                                frames.append(fr)
                            else:
                                frames.append(settled_end)

                    # Apply clean 6-frame beat entry dissolve if prev_tail exists, then burn crisp subtitle & pipe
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
