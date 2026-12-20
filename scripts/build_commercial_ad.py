"""
SmartRiver Command — Multi-Role Commercial Advertisement Video Generator (v2)
Combines consistent AI SmartRiver field worker spokesperson scenes, fresh live multi-role
screenshots captured from HQ-ADMIN-01 (Desktop) & WORKER-01 (Mobile), real riverbank
hardware videos, persuasive commercial voiceover (edge-tts), and 120 BPM pop-tech BGM.
"""

from __future__ import annotations

import asyncio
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
OUT_PATH = SRC_DIR / "SmartRiver_Commercial_Ad_MultiRole_v2.mp4"

W, H = 1280, 720
FPS = 30
SR = 44100
XFADE_FRAMES = 12  # 0.40s punchy commercial crossfade
VOICE_NAME = "en-US-AndrewNeural"
VOICE_RATE = "+8%"
VOICE_PITCH = "+2Hz"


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


def to_bgr(pil_rgba: Image.Image) -> np.ndarray:
    rgb = np.array(pil_rgba.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def make_glass_backdrop(img_bgr: np.ndarray, darken: float = 0.30) -> Image.Image:
    """Create a deep teal-slate blurred 1280x720 RGBA backdrop."""
    bg = cover_resize(img_bgr, W, H, zoom=1.08)
    bg = cv2.GaussianBlur(bg, (51, 51), 0)
    tint = np.full_like(bg, (30, 20, 10))
    bg = cv2.addWeighted(bg, darken, tint, 1.0 - darken, 0)
    return Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert("RGBA")


def paste_rounded_card(
    canvas: Image.Image,
    src_bgr: np.ndarray,
    box: tuple[int, int, int, int],
    radius: int = 20,
    border_rgba: tuple[int, int, int, int] = (45, 212, 191, 145),
    border_w: int = 2,
    cover: bool = True,
    zoom: float = 1.0,
) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if cover:
        fitted = cover_resize(src_bgr, bw, bh, zoom=zoom)
    else:
        ih, iw = src_bgr.shape[:2]
        sc = min(bw / iw, bh / ih)
        nw, nh = max(1, int(iw * sc)), max(1, int(ih * sc))
        rs = cv2.resize(src_bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LINEAR)
        fitted = np.full((bh, bw, 3), (245, 248, 250), dtype=np.uint8)
        ox, oy = (bw - nw) // 2, (bh - nh) // 2
        fitted[oy : oy + nh, ox : ox + nw] = rs

    tile = Image.fromarray(cv2.cvtColor(fitted, cv2.COLOR_BGR2RGB)).convert("RGBA")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)

    shadow = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((10, 12, bw + 9, bh + 11), radius=radius + 2, fill=(0, 0, 0, 125))
    canvas.alpha_composite(shadow, (x0 - 10, y0 - 6))

    canvas.paste(tile, (x0, y0), mask)
    if border_w > 0:
        ImageDraw.Draw(canvas).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=border_rgba, width=border_w)


def draw_ad_banner(
    canvas: Image.Image,
    kicker: str,
    headline: str,
    subtext: str,
    role_pill: str = "",
    accent: tuple[int, int, int, int] = (20, 184, 166, 255),
) -> None:
    """Bold punchy commercial lower-third banner with optional crisp role badge pill."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((34, H - 116, W - 34, H - 18), radius=16, fill=(8, 16, 26, 230), outline=(45, 212, 191, 140), width=2)
    d.rounded_rectangle((48, H - 103, 56, H - 31), radius=4, fill=accent)

    d.text((70, H - 106), kicker.upper(), font=font(13, bold=True), fill=(94, 234, 212, 255))
    d.text((70, H - 88), headline, font=font(24, bold=True), fill=(255, 255, 255, 255))
    d.text((70, H - 54), subtext, font=font(16, bold=False), fill=(226, 232, 240, 245))

    if role_pill:
        pill_w = max(170, len(role_pill) * 10 + 36)
        px0 = W - 52 - pill_w
        d.rounded_rectangle((px0, H - 107, W - 52, H - 80), radius=13, fill=(13, 72, 72, 245), outline=(45, 212, 191, 210), width=1)
        d.text(((px0 + W - 52) // 2, H - 93), role_pill.upper(), font=font(12, bold=True), fill=(153, 246, 228, 255), anchor="mm")

    canvas.alpha_composite(ov)


def make_avatar_rgba(img_path: Path, cx_frac: float, cy_frac: float, half_h_frac: float, size: int = 124) -> Image.Image:
    """Extract clean square head-and-shoulders crop with circular alpha mask for spokesperson PiP."""
    raw = cv2.imread(str(img_path))
    ih, iw = raw.shape[:2]
    half = int(round(half_h_frac * ih))
    cx = int(round(cx_frac * iw))
    cy = int(round(cy_frac * ih))
    x0 = max(0, min(iw - 2 * half, cx - half))
    y0 = max(0, min(ih - 2 * half, cy - half))
    crop = raw[y0 : y0 + 2 * half, x0 : x0 + 2 * half]
    rs = cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)
    rgba = Image.fromarray(cv2.cvtColor(rs, cv2.COLOR_BGR2RGB)).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(rgba, (0, 0), mask)
    return out


def composite_pip_spokesperson(
    canvas: Image.Image,
    avatar: Image.Image,
    energy: float,
    center: tuple[int, int] = (W - 114, H - 196),
) -> None:
    """Render circular AI worker spokesperson PiP with glowing audio-reactive voice ring."""
    size = avatar.width
    cx, cy = center
    r = size // 2
    pad = 22
    ov = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ox, oy = pad + r, pad + r

    pulse_r = r + 5 + int(round(9.0 * energy))
    ring_alpha = int(round(80 + 155 * energy))
    d.ellipse((ox - pulse_r, oy - pulse_r, ox + pulse_r, oy + pulse_r), outline=(45, 212, 191, ring_alpha), width=4)
    d.ellipse((ox - r - 3, oy - r - 3, ox + r + 3, oy + r + 3), fill=(10, 18, 28, 240), outline=(45, 212, 191, 245), width=3)
    ov.alpha_composite(avatar, (pad, pad))

    lbl_w, lbl_h = 132, 22
    d2 = ImageDraw.Draw(ov)
    d2.rounded_rectangle((ox - lbl_w // 2, oy + r - 8, ox + lbl_w // 2, oy + r - 8 + lbl_h), radius=10, fill=(10, 18, 28, 240), outline=(45, 212, 191, 210), width=1)
    d2.text((ox, oy + r + 3), "SMARTRIVER FIELD", font=font(11, bold=True), fill=(153, 246, 228, 255), anchor="mm")
    canvas.alpha_composite(ov, (cx - ox, cy - oy))


def read_video_frames(path: Path, t_start: float, duration: float, out_count: int) -> list[np.ndarray]:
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
        seq.append(fr)
    cap.release()
    if not seq:
        seq = [np.zeros((720, 1280, 3), dtype=np.uint8)]
    return [seq[min(len(seq) - 1, int((i / max(1, out_count)) * len(seq)))] for i in range(out_count)]


@dataclass
class AdSceneSpec:
    id: str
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
        "$s.Rate = 2; "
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
        gain = min(0.88 / max(1e-5, float(np.max(np.abs(stereo)))), 0.21 / rms)
        stereo = stereo * gain
    return stereo


def generate_voiceovers(specs: list[AdSceneSpec], ffmpeg_exe: str, tmp_dir: Path) -> list[np.ndarray]:
    clips: list[np.ndarray] = []
    edge_failed = False
    for idx, sp in enumerate(specs):
        tag = f"ad2_vo_{idx:02d}_{sp.id}"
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
                print(f"    edge-tts retry {attempt}/3 for {sp.id} ({exc})...")
                time.sleep(1.5 * attempt)
        if audio is None:
            print(f"    edge-tts exhausted ({last_exc}); falling back to Windows SAPI for all clips...")
            edge_failed = True
            break
        clips.append(audio)
        print(f"    Ad VO [{idx+1}/{len(specs)}] {sp.id}: {len(audio)/SR:.2f}s (edge-tts)")

    if edge_failed:
        clips.clear()
        for idx, sp in enumerate(specs):
            tag = f"ad2_vo_{idx:02d}_{sp.id}"
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            _tts_sapi_to_wav(sp.narration, wav_p)
            audio = _decode_to_stereo_f64(ffmpeg_exe, wav_p, tmp_dir, tag)
            clips.append(audio)
            print(f"    Ad VO [{idx+1}/{len(specs)}] {sp.id}: {len(audio)/SR:.2f}s (Windows SAPI)")
    return clips


def synthesize_commercial_bgm(total_sec: float) -> np.ndarray:
    """Energetic 120 BPM uplifting commercial pop-tech soundtrack (Gmaj -> Dmaj -> Em7 -> Cadd9)."""
    n_samples = int(round((total_sec + 0.5) * SR))
    t = np.linspace(0.0, n_samples / SR, n_samples, endpoint=False)

    bpm = 120.0
    beat_s = 60.0 / bpm
    sixteenth_s = beat_s / 4.0
    bar_s = beat_s * 4.0

    chords = [
        [196.00, 246.94, 293.66, 392.00, 587.33],  # G
        [146.83, 220.00, 293.66, 369.99, 587.33],  # D
        [164.81, 246.94, 293.66, 392.00, 493.88],  # Em7
        [130.81, 196.00, 261.63, 329.63, 392.00],  # Cadd9
    ]
    mel_pattern = [4, 2, 3, 2, 4, 3, 2, 1]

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

        pump = 0.62 + 0.38 * np.clip((seg_t % beat_s) / (beat_s * 0.45), 0.0, 1.0)
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.15 / (1.0 + fi * 0.25)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.28) * seg_t + fi * 0.5)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.28) * seg_t + fi * 1.1)

        bass_f = c_freqs[0] * 0.5
        bass = np.zeros_like(seg_t)
        for bi in range(8):
            bt = bi * (beat_s * 0.5)
            mask = seg_t >= bt
            dt = seg_t[mask] - bt
            f_use = bass_f * (2.0 if bi % 2 == 1 else 1.0)
            env_b = np.exp(-dt * 8.5) * (1.0 - np.exp(-dt * 200.0))
            bass[mask] += 0.25 * (np.sin(2.0 * np.pi * f_use * dt) + 0.3 * np.sin(2.0 * np.pi * f_use * 2.0 * dt)) * env_b

        left[i0:i1] += sig_l * pump + bass
        right[i0:i1] += sig_r * pump + bass

        for ei in range(8):
            e_t0 = ei * (beat_s * 0.5)
            p_i0 = i0 + int(round(e_t0 * SR))
            p_i1 = min(n_samples, p_i0 + int(round(0.38 * SR)))
            if p_i1 <= p_i0:
                continue
            dt = np.linspace(0.0, (p_i1 - p_i0) / SR, p_i1 - p_i0, endpoint=False)
            note_f = c_freqs[mel_pattern[ei] % len(c_freqs)]
            pluck_env = np.exp(-dt * 12.0) * (1.0 - np.exp(-dt * 300.0))
            tone = (
                0.22 * np.sin(2.0 * np.pi * note_f * dt)
                + 0.10 * np.sin(2.0 * np.pi * (note_f * 2.0) * dt)
            ) * pluck_env
            pan_l = 0.84 if ei % 2 == 0 else 1.16
            pan_r = 1.16 if ei % 2 == 0 else 0.84
            left[p_i0:p_i1] += tone * pan_l
            right[p_i0:p_i1] += tone * pan_r

    rng = np.random.default_rng(108)
    total_beats = int(math.ceil((total_sec + 0.5) / beat_s))
    for bi in range(total_beats):
        bt0 = int(round(bi * beat_s * SR))
        k_len = min(max(0, n_samples - bt0), int(0.15 * SR))
        if k_len > 10:
            dt = np.linspace(0.0, k_len / SR, k_len, endpoint=False)
            f_sw = 48.0 + 82.0 * np.exp(-dt * 42.0)
            ph = 2.0 * np.pi * np.cumsum(f_sw) / SR
            kick = 0.36 * np.sin(ph) * np.exp(-dt * 24.0) * (1.0 - np.exp(-dt * 450.0))
            left[bt0 : bt0 + k_len] += kick
            right[bt0 : bt0 + k_len] += kick

        if bi % 2 == 1:
            c_len = min(max(0, n_samples - bt0), int(0.11 * SR))
            if c_len > 10:
                dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
                n_clap = rng.standard_normal(c_len)
                hp_clap = np.diff(n_clap, prepend=n_clap[0])
                snap = 0.11 * hp_clap * np.exp(-dt * 32.0)
                left[bt0 : bt0 + c_len] += snap
                right[bt0 : bt0 + c_len] += snap

        for sub in range(4):
            s_t0 = bt0 + int(round(sub * sixteenth_s * SR))
            s_len = min(max(0, n_samples - s_t0), int(0.04 * SR))
            if s_len > 8:
                dt = np.linspace(0.0, s_len / SR, s_len, endpoint=False)
                n_sh = rng.standard_normal(s_len)
                hp_sh = np.diff(n_sh, prepend=n_sh[0])
                amp_s = 0.046 if sub in (1, 3) else 0.024
                sh = amp_s * hp_sh * np.exp(-dt * 80.0)
                left[s_t0 : s_t0 + s_len] += sh
                right[s_t0 : s_t0 + s_len] += sh

    stereo = np.stack([left, right], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    return stereo / peak


def mix_voiceover_and_bgm(
    bgm: np.ndarray,
    vo_clips: list[np.ndarray],
    scene_start_frames: list[int],
    total_frames: int,
    out_wav: Path,
) -> list[float]:
    n_samples = len(bgm)
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)

    for idx, (clip, sf) in enumerate(zip(vo_clips, scene_start_frames)):
        offset_s = 0.35 if idx == 0 else 0.32
        i0 = int(round((sf / FPS + offset_s) * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]

    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.24 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.055, 0.0, 1.0)

    bgm_gain = 0.36 - (0.36 - 0.14) * speech_active
    bgm_scaled = bgm * bgm_gain[:, None]

    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.35, 0.82 / vo_peak)

    mixed = bgm_scaled + voice_scaled
    fi = min(n_samples, int(0.5 * SR))
    fo = min(n_samples, int(2.0 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    pcm = np.clip(mixed * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    frame_energy: list[float] = []
    spf = int(round(SR / FPS))
    for f in range(total_frames):
        s_idx = min(len(speech_active) - 1, f * spf + spf // 2)
        frame_energy.append(float(speech_active[s_idx]))
    return frame_energy


def build_split_photo_to_video_scene(
    photo_path: Path,
    vid_path: Path,
    t_start: float,
    vid_dur_s: float,
    n_frames: int,
    kicker: str,
    headline: str,
    subtext: str,
    photo_frac: float = 0.48,
    role_pill: str = "",
    accent: tuple[int, int, int, int] = (20, 184, 166, 255),
) -> list[np.ndarray]:
    n_p = max(18, int(round(n_frames * photo_frac)))
    n_v = max(18, n_frames - n_p + 10)
    raw_p = cv2.imread(str(photo_path))
    raw_v = read_video_frames(vid_path, t_start, vid_dur_s, n_v)

    overlay_static = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_ad_banner(overlay_static, kicker, headline, subtext, role_pill=role_pill, accent=accent)

    p_frames = [cover_resize(raw_p, W, H, zoom=1.0 + 0.06 * (i / max(1, n_p - 1))) for i in range(n_p)]
    v_frames = [cover_resize(fr, W, H, zoom=1.0) for fr in raw_v]

    k_ov = 10
    combined: list[np.ndarray] = p_frames[:-k_ov]
    for k in range(k_ov):
        a = (k + 1) / (k_ov + 1)
        combined.append(cv2.addWeighted(p_frames[-k_ov + k], 1.0 - a, v_frames[k], a, 0.0))
    combined.extend(v_frames[k_ov:])
    combined = combined[:n_frames]

    out: list[np.ndarray] = []
    for fr in combined:
        canvas = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        canvas.alpha_composite(overlay_static)
        out.append(to_bgr(canvas))
    return out


def build_dual_screenshot_role_scene(
    img1_path: Path,
    img2_path: Path,
    n_frames: int,
    start_frame: int,
    energy_arr: list[float],
    avatar: Image.Image,
    kicker: str,
    headline: str,
    subtext: str,
    role_pill: str,
    view1_tag: str,
    view2_tag: str,
) -> list[np.ndarray]:
    """Showcase two crisp live 1440x900 HQ screenshots with subtle Ken Burns zoom, switchover & AI PiP."""
    raw1 = cv2.imread(str(img1_path))
    raw2 = cv2.imread(str(img2_path))

    # Card fills almost full width centered neatly above banner
    card_box = (116, 18, W - 116, H - 134)  # 1048 x 568 (~1.84 aspect)
    base_bg = make_glass_backdrop(raw1, darken=0.22)
    draw_ad_banner(base_bg, kicker, headline, subtext, role_pill=role_pill)

    n1 = n_frames // 2 + 6
    n2 = n_frames - n1 + 12

    seq: list[tuple[np.ndarray, str]] = []
    # Part 1 frames
    part1 = []
    for i in range(n1):
        z = 1.0 + 0.04 * (i / max(1, n1 - 1))
        part1.append(cover_resize(raw1, raw1.shape[1], raw1.shape[0], zoom=z))
    part2 = []
    for i in range(n2):
        z = 1.0 + 0.04 * (i / max(1, n2 - 1))
        part2.append(cover_resize(raw2, raw2.shape[1], raw2.shape[0], zoom=z))

    k_ov = 12
    for i in range(n1 - k_ov):
        seq.append((part1[i], view1_tag))
    for k in range(k_ov):
        a = (k + 1) / (k_ov + 1)
        seq.append((cv2.addWeighted(part1[-k_ov + k], 1.0 - a, part2[k], a, 0.0), view2_tag if a > 0.5 else view1_tag))
    for i in range(k_ov, n2):
        seq.append((part2[i], view2_tag))
    seq = seq[:n_frames]

    f_tag = font(13, bold=True)
    out: list[np.ndarray] = []
    for i, (img_fr, vtag) in enumerate(seq):
        canvas = base_bg.copy()
        paste_rounded_card(canvas, img_fr, card_box, radius=18, border_rgba=(45, 212, 191, 165), border_w=2, cover=False)
        # Top-left floating view pill
        ov_t = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dt = ImageDraw.Draw(ov_t)
        tw = max(180, len(vtag) * 9 + 34)
        dt.rounded_rectangle((132, 28, 132 + tw, 56), radius=12, fill=(10, 18, 28, 232), outline=(45, 212, 191, 200), width=1)
        dt.text((132 + tw // 2, 42), vtag.upper(), font=f_tag, fill=(153, 246, 228, 255), anchor="mm")
        canvas.alpha_composite(ov_t)

        en = energy_arr[min(len(energy_arr) - 1, start_frame + i)]
        composite_pip_spokesperson(canvas, avatar, en, center=(W - 96, H - 202))
        out.append(to_bgr(canvas))
    return out


def build_field_worker_3phone_scene(
    n_frames: int,
    start_frame: int,
    energy_arr: list[float],
    avatar_hw: Image.Image,
) -> list[np.ndarray]:
    """Scene 5: Dedicated Field Worker Mobile Role — 3 crisp live 412x892 phones + AI worker PiP."""
    p_left = cv2.imread(str(SHOTS_DIR / "worker_vault.png"))
    p_center = cv2.imread(str(SHOTS_DIR / "worker_portal.png"))
    p_right = cv2.imread(str(SHOTS_DIR / "worker_ronda_or_stock.png"))

    base_bg = make_glass_backdrop(cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg")), darken=0.22)
    draw_ad_banner(
        base_bg,
        "BUILT FOR RIVERBANK CREWS · ZERO FRICTION",
        "Every Field Worker Gets Mission Clarity & Padlock Security",
        "Check live readings, inspect scheduled RONDA checks & unlock the box only on site via GPS",
        role_pill="FIELD WORKER ROLE · WORKER-01",
    )
    f_lbl = font(13, bold=True)

    out: list[np.ndarray] = []
    for i in range(n_frames):
        canvas = base_bg.copy()
        bob_c = int(round(math.sin(i * 0.06) * 5))
        bob_s = int(round(math.cos(i * 0.06) * 4))

        # Aspect ratio 412:892 = 0.4619 -> 226x489 side phones, 250x541 center hero phone
        paste_rounded_card(canvas, p_left, (76, 52 + bob_s, 302, 541 + bob_s), radius=24, border_rgba=(148, 163, 184, 175), border_w=2, cover=True)
        paste_rounded_card(canvas, p_right, (784, 52 + bob_s, 1010, 541 + bob_s), radius=24, border_rgba=(148, 163, 184, 175), border_w=2, cover=True)
        paste_rounded_card(canvas, p_center, (418, 32 + bob_c, 668, 573 + bob_c), radius=26, border_rgba=(45, 212, 191, 225), border_w=3, cover=True)

        ov_lbl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov_lbl)
        for cx, cy, txt in [
            (189, 32 + bob_s, "GPS PADLOCK VAULT"),
            (543, 16 + bob_c, "FIELD WORKER PORTAL"),
            (897, 32 + bob_s, "RONDA & CHECKLISTS"),
        ]:
            d.rounded_rectangle((cx - 105, cy - 11, cx + 105, cy + 11), radius=10, fill=(10, 18, 28, 232), outline=(45, 212, 191, 180))
            d.text((cx, cy), txt, font=f_lbl, fill=(153, 246, 228, 255), anchor="mm")
        canvas.alpha_composite(ov_lbl)

        en = energy_arr[min(len(energy_arr) - 1, start_frame + i)]
        composite_pip_spokesperson(canvas, avatar_hw, en, center=(1154, 488))
        out.append(to_bgr(canvas))
    return out


def build_benefit_hardware_scene(n_frames: int) -> list[np.ndarray]:
    """Scene 6: AI worker beside hardware -> real riverbank operator, steel padlock & internals."""
    n_char = max(24, int(round(n_frames * 0.40)))
    n_field = n_frames - n_char + 10
    n_f1 = int(round(n_field * 0.40))
    n_f2 = int(round(n_field * 0.30))
    n_f3 = n_field - n_f1 - n_f2

    raw_char = cv2.imread(str(AD_ASSETS / "ad_char_hardware_pitch.jpg"))
    char_frames = [cover_resize(raw_char, W, H, zoom=1.0 + 0.05 * (i / max(1, n_char - 1))) for i in range(n_char)]

    v_op = read_video_frames(SRC_DIR / "IMG_8868.mp4", 0.5, 6.2, n_f1)
    v_lock = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 3.8, n_f2)
    v_inside = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.2, 4.5, n_f3)
    field_seq = v_op + v_lock + v_inside

    p_bg = make_glass_backdrop(v_op[0], darken=0.28)
    ov_panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov_panel)
    d.rounded_rectangle((454, 26, W - 46, H - 134), radius=22, fill=(10, 18, 28, 226), outline=(45, 212, 191, 130), width=2)
    d.rounded_rectangle((482, 50, 772, 80), radius=14, fill=(13, 72, 72, 240), outline=(45, 212, 191, 195))
    d.text((627, 65), "OFF-GRID SOLAR + HARDWARE", font=font(13, bold=True), fill=(153, 246, 228, 255), anchor="mm")
    d.text((482, 94), "Zero Power Bills. Tamper-Proof.", font=font(30, bold=True), fill=(255, 255, 255, 255))

    cards = [
        ("Zero Wiring & Zero Power Bills", "12V solar controller & battery run nonstop rain or shine"),
        ("Anti-Tamper Steel Padlock", "Heavy steel strap + combination lock shield ESP32 electronics"),
        ("4G RTSP River Streaming", "Real-time climate, MQ-2 gas, dust & HD river video over 4G"),
    ]
    cy = 152
    for ct, cd in cards:
        d.rounded_rectangle((482, cy, W - 74, cy + 92), radius=14, fill=(20, 33, 48, 218), outline=(51, 65, 85, 170))
        d.ellipse((500, cy + 20, 512, cy + 32), fill=(45, 212, 191, 255))
        d.text((524, cy + 12), ct, font=font(20, bold=True), fill=(248, 250, 252, 255))
        d.text((524, cy + 44), cd, font=font(16, bold=False), fill=(148, 163, 184, 255))
        cy += 106
    p_bg.alpha_composite(ov_panel)

    field_composed: list[np.ndarray] = []
    for fr in field_seq:
        c = p_bg.copy()
        paste_rounded_card(c, fr, (56, 26, 420, H - 134), radius=24, border_rgba=(45, 212, 191, 195), border_w=3, cover=True)
        field_composed.append(to_bgr(c))

    k_ov = 10
    combined: list[np.ndarray] = char_frames[:-k_ov]
    for k in range(k_ov):
        a = (k + 1) / (k_ov + 1)
        combined.append(cv2.addWeighted(char_frames[-k_ov + k], 1.0 - a, field_composed[k], a, 0.0))
    combined.extend(field_composed[k_ov:])
    combined = combined[:n_frames]

    banner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_ad_banner(
        banner,
        "100% OFF-GRID SOLAR · BUILT FOR OUTDOOR RELIABILITY",
        "Mounts in Minutes — Runs Nonstop with Zero Utility Bills",
        "Weatherproof IP65 hardware paired seamlessly with SmartRiver role-based security",
        role_pill="EDGE HARDWARE",
    )

    out: list[np.ndarray] = []
    for fr in combined:
        canvas = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        canvas.alpha_composite(banner)
        out.append(to_bgr(canvas))
    return out


def build_cta_close_scene(n_frames: int) -> list[np.ndarray]:
    """Scene 7: Johor validation pan -> AI spokesperson hero portrait + high-contrast CTA brand card."""
    n_val = max(24, int(round(n_frames * 0.28)))
    n_cta = n_frames - n_val + 10

    v_val = read_video_frames(SRC_DIR / "IMG_8877.mp4", 0.8, 3.5, n_val)
    val_frames: list[np.ndarray] = []
    val_banner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_ad_banner(
        val_banner,
        "PROVEN IN MALAYSIA",
        "Field-Tested Across Sungai Tiram & Johor Bahru Riverbanks",
        "Connecting HQ leaders, field workers & off-grid solar sensors on one platform",
        role_pill="LIVE DEPLOYMENT",
    )
    for fr in v_val:
        c = Image.fromarray(cv2.cvtColor(cover_resize(fr, W, H, zoom=1.0), cv2.COLOR_BGR2RGB)).convert("RGBA")
        c.alpha_composite(val_banner)
        val_frames.append(to_bgr(c))

    raw_cta = cv2.imread(str(AD_ASSETS / "ad_char_cta.jpg"))
    cta_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cta_ov)
    card_box = (520, 56, W - 46, H - 56)
    d.rounded_rectangle(card_box, radius=26, fill=(10, 18, 28, 228), outline=(45, 212, 191, 175), width=2)
    d.rounded_rectangle((554, 88, 845, 122), radius=16, fill=(13, 72, 72, 245), outline=(45, 212, 191, 210), width=1)
    d.text((700, 105), "FIELD-PROVEN IN MALAYSIA", font=font(15, bold=True), fill=(153, 246, 228, 255), anchor="mm")

    d.text((554, 144), "SmartRiver Command", font=font(46, bold=True), fill=(255, 255, 255, 255))
    d.text((554, 206), "HQ Admin · Field Worker · Solar AI Hardware", font=font(21, bold=True), fill=(94, 234, 212, 255))

    value_pills = [
        ("Save Manpower", "Eliminate blind manual riverbank patrol trips"),
        ("Cut Response Time", "Instant YOLO11n + 4G CCTV problem alerts"),
        ("Protect Waterways", "Solar off-grid edge sensing that works 24/7"),
    ]
    py = 260
    for vt, vd in value_pills:
        d.rounded_rectangle((554, py, W - 80, py + 76), radius=14, fill=(20, 33, 48, 224), outline=(51, 65, 85, 175))
        d.ellipse((574, py + 17, 586, py + 29), fill=(45, 212, 191, 255))
        d.text((600, py + 11), vt, font=font(20, bold=True), fill=(248, 250, 252, 255))
        d.text((600, py + 41), vd, font=font(15, bold=False), fill=(203, 213, 225, 245))
        py += 88

    d.rounded_rectangle((554, 548, W - 80, 616), radius=16, fill=(13, 148, 136, 245), outline=(94, 234, 212, 235), width=2)
    d.text((877, 582), "smartriver-command.vercel.app", font=font(24, bold=True), fill=(255, 255, 255, 255), anchor="mm")

    cta_frames: list[np.ndarray] = []
    for i in range(n_cta):
        zoom = 1.0 + 0.04 * (i / max(1, n_cta - 1))
        fr = cover_resize(raw_cta, W, H, zoom=zoom)
        c = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        c.alpha_composite(cta_ov)
        cta_frames.append(to_bgr(c))

    k_ov = 10
    combined: list[np.ndarray] = val_frames[:-k_ov]
    for k in range(k_ov):
        a = (k + 1) / (k_ov + 1)
        combined.append(cv2.addWeighted(val_frames[-k_ov + k], 1.0 - a, cta_frames[k], a, 0.0))
    combined.extend(cta_frames[k_ov:])
    return combined[:n_frames]


def main() -> None:
    print("Building SmartRiver Multi-Role Commercial Ad Video v2 (Live Multi-Role Screenshots + AI Worker)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    specs = [
        AdSceneSpec(
            id="hook",
            narration="Still relying on slow manual patrols to protect your rivers? Floating trash and toxic hazards strike fast — and by the time anyone notices, it's already too late.",
            min_dur_s=7.5,
        ),
        AdSceneSpec(
            id="hero_reveal",
            narration="Meet SmartRiver Command — the all-in-one, twenty-four seven AI river guardian built to connect HQ managers and field teams in real time.",
            min_dur_s=6.5,
        ),
        AdSceneSpec(
            id="role_hq_command",
            narration="For HQ managers, SmartRiver delivers live gas, dust, heat, 4G river video, and an interactive GIS map — giving leadership complete oversight across every station from one command screen.",
            min_dur_s=8.5,
        ),
        AdSceneSpec(
            id="role_ai_tasks",
            narration="When our custom YOLO eleven AI detects floating waste or water hazards, it instantly dispatches the nearest crew with CCTV photo proof while keeping spare parts and safety gear tracked.",
            min_dur_s=8.5,
        ),
        AdSceneSpec(
            id="role_field_worker",
            narration="Out on the riverbank, field workers get their own dedicated mobile portal — with live safety readings, guided checklists, instant photo reporting, and GPS-protected padlock access right in their pocket.",
            min_dur_s=9.0,
        ),
        AdSceneSpec(
            id="benefit_hardware",
            narration="Best of all, there's zero wiring and zero power bills. Mount our weatherproof solar station with its heavy steel padlock on any riverbank railing in minutes, and it runs nonstop, rain or shine.",
            min_dur_s=9.0,
        ),
        AdSceneSpec(
            id="cta_close",
            narration="Already field-proven across Sungai Tiram and Johor Bahru, SmartRiver Command saves manpower, cuts response time, and keeps our rivers clean. Upgrade to smarter river protection today at smartriver-command dot vercel dot app!",
            min_dur_s=10.5,
        ),
    ]

    avatar_app = make_avatar_rgba(AD_ASSETS / "ad_char_app_pitch.jpg", cx_frac=0.625, cy_frac=0.31, half_h_frac=0.25, size=124)
    avatar_hw = make_avatar_rgba(AD_ASSETS / "ad_char_hardware_pitch.jpg", cx_frac=0.340, cy_frac=0.37, half_h_frac=0.25, size=124)

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmp_dir = Path(tmpdir_str)
        print("  [Audio 1/3] Generating upbeat commercial voiceover clips...")
        vo_clips = generate_voiceovers(specs, ffmpeg_exe, tmp_dir)

        n_frames_list: list[int] = []
        for sp, vo in zip(specs, vo_clips):
            dur = max(sp.min_dur_s, len(vo) / SR + 0.90)
            n_frames_list.append(max(XFADE_FRAMES + 15, int(round(dur * FPS))))

        scene_start_frames: list[int] = [0]
        for nf in n_frames_list[:-1]:
            scene_start_frames.append(scene_start_frames[-1] + nf - XFADE_FRAMES)
        total_frames = scene_start_frames[-1] + n_frames_list[-1]
        total_sec = total_frames / FPS
        print(f"  Planned commercial timeline: {total_frames} frames ({total_sec:.2f}s @ {FPS}fps)")

        print("  [Audio 2/3] Synthesizing 120 BPM commercial pop-tech BGM & RMS ducking...")
        bgm = synthesize_commercial_bgm(total_sec)
        final_wav = tmp_dir / "ad_v2_mix.wav"
        energy_arr = mix_voiceover_and_bgm(bgm, vo_clips, scene_start_frames, total_frames, final_wav)

        print("  [Video 3/3] Streaming rendered multi-role commercial scenes to FFmpeg...")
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

        ff_log = tmp_dir / "ffmpeg_ad_v2.log"
        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None

            tail_buf: list[np.ndarray] = []
            written_frames = 0
            try:
                for idx, (sp, nf, sf) in enumerate(zip(specs, n_frames_list, scene_start_frames)):
                    print(f"    Rendering scene {idx+1}/{len(specs)}: {sp.id} ({nf/FPS:.2f}s)...")
                    if idx == 0:
                        sc_frames = build_split_photo_to_video_scene(
                            AD_ASSETS / "ad_char_hook.jpg",
                            SRC_DIR / "IMG_8892.mp4",
                            t_start=0.6,
                            vid_dur_s=4.8,
                            n_frames=nf,
                            kicker="THE REAL-WORLD PROBLEM",
                            headline="RIVER POLLUTION STRIKES IN MINUTES",
                            subtext="Slow manual patrols miss sudden floating waste, toxic gas spikes & turbidity surges",
                            photo_frac=0.47,
                            accent=(244, 63, 94, 255),
                        )
                    elif idx == 1:
                        sc_frames = build_split_photo_to_video_scene(
                            AD_ASSETS / "ad_char_app_pitch.jpg",
                            SRC_DIR / "IMG_8878.mp4",
                            t_start=0.5,
                            vid_dur_s=5.5,
                            n_frames=nf,
                            kicker="ONE UNIFIED PLATFORM",
                            headline="MEET SMARTRIVER COMMAND · BUILT FOR EVERY TEAM ROLE",
                            subtext="Connecting HQ managers, field workers & autonomous solar river stations in real time",
                            photo_frac=0.48,
                        )
                    elif idx == 2:
                        sc_frames = build_dual_screenshot_role_scene(
                            SHOTS_DIR / "hq_overview.png",
                            SHOTS_DIR / "hq_map.png",
                            n_frames=nf,
                            start_frame=sf,
                            energy_arr=energy_arr,
                            avatar=avatar_app,
                            kicker="EXECUTIVE & DISPATCH OVERSIGHT",
                            headline="Complete Command Across Every River Station",
                            subtext="Live telemetry, 4G video feed & interactive Leaflet GIS geofence mapping",
                            role_pill="HQ ADMIN ROLE · HQ-ADMIN-01",
                            view1_tag="HQ OVERVIEW TELEMETRY",
                            view2_tag="INTERACTIVE GIS RIVER MAP",
                        )
                    elif idx == 3:
                        sc_frames = build_dual_screenshot_role_scene(
                            SHOTS_DIR / "hq_tasks.png",
                            SHOTS_DIR / "hq_inventory.png",
                            n_frames=nf,
                            start_frame=sf,
                            energy_arr=energy_arr,
                            avatar=avatar_app,
                            kicker="FAST AI ACTION & ASSET CONTROL",
                            headline="Instant Debris Alerts, Photo Proof & Stock Control",
                            subtext="YOLO11n auto-captures evidence & dispatches crews while tracking parts and PPE",
                            role_pill="AI ALERTS + INVENTORY",
                            view1_tag="YOLO11N CCTV PROBLEM PROOF",
                            view2_tag="WAREHOUSE & TOOLBOX STOCK",
                        )
                    elif idx == 4:
                        sc_frames = build_field_worker_3phone_scene(nf, sf, energy_arr, avatar_hw)
                    elif idx == 5:
                        sc_frames = build_benefit_hardware_scene(nf)
                    else:
                        sc_frames = build_cta_close_scene(nf)

                    if idx == 0:
                        to_write = sc_frames[:-XFADE_FRAMES]
                        tail_buf = sc_frames[-XFADE_FRAMES:]
                    else:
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
