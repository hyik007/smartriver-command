"""
SmartRiver Command — 5-Act Person-Drama 4K Commercial (84.0s @ 24fps)
Real-Scenario Character Story (Farah at HQ + Razak in Field + Warm Narrator)
Combined with Enlarged 100% Real System UI & Riverbank Hardware Footage.

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Drama_Commercial_4K.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Drama_Commercial_4K.srt
  - ...\\scratch\\drama_commercial_map.json
"""

from __future__ import annotations

import asyncio
import json
import math
import subprocess
import sys
import tempfile
import textwrap
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_mcp_autocapture_4k_ad as base_fx
from build_mcp_autocapture_4k_ad import (
    BeatSpec,
    FPS,
    H,
    SAFE_X0,
    SAFE_X1,
    SR,
    W,
    _decode_phrase_stereo,
    _load,
    _micro_card,
    add_amber_alert_bloom,
    add_teal_scan_beam,
    apply_directional_scrim,
    blend_rgba_onto_bgr,
    cinema_grade,
    cover_resize,
    crop_scroll_view,
    draw_cursor_and_highlight,
    draw_wave_emblem,
    ease_in_out_cubic,
    ease_out_cubic,
    font,
    make_bezel_frame,
    make_bezel_pill,
    make_bezel_shell,
    make_obsidian_bg,
    make_text_layer,
    mask_rtsp_line,
    pil_to_rgba_np,
    read_video_frames,
    render_perspective_card,
    stamp_video_roi,
)

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
CAP_DIR = SRC_DIR / "assets" / "captures"
REAL_DIR = SRC_DIR / "RealProduct_Evidence_Assets"
DRAMA_DIR = SRC_DIR / "Drama_Scenes"

VO_CACHE = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\drama_vo_v1"
)
TIMING_JSON = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\drama_commercial_map.json"
)

OUT_MP4 = SRC_DIR / "SmartRiver_Command_Drama_Commercial_4K.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_Command_Drama_Commercial_4K.srt"

CAST_VOICES = {
    "FARAH": "en-US-AvaNeural",
    "RAZAK": "en-US-BrianNeural",
    "NARRATOR": "en-US-AndrewNeural",
}


@dataclass
class DramaLine:
    id: str
    speaker: str
    t_start: float
    t_max_end: float
    text: str
    rate: str
    pitch: str
    radio_fx: bool = False


def apply_radio_bandpass(stereo: np.ndarray, add_squelch: bool = True) -> np.ndarray:
    """Applies clean 380-3100Hz walkie-talkie bandpass via numpy rfft (85% wet) + subtle squelch."""
    n = len(stereo)
    if n < 64:
        return stereo
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    mask = ((freqs >= 380.0) & (freqs <= 3100.0)).astype(np.float64)
    # Soft roll-off
    low_t = (freqs >= 240.0) & (freqs < 380.0)
    high_t = (freqs > 3100.0) & (freqs <= 3800.0)
    mask[low_t] = (freqs[low_t] - 240.0) / 140.0
    mask[high_t] = (3800.0 - freqs[high_t]) / 700.0

    filtered = np.empty_like(stereo)
    for ch in range(2):
        spec = np.fft.rfft(stereo[:, ch]) * mask
        filtered[:, ch] = np.fft.irfft(spec, n=n)

    out = 0.85 * filtered + 0.15 * stereo
    if add_squelch:
        rng = np.random.default_rng(7)
        sq_len = min(n, int(0.055 * SR))
        dt = np.linspace(0.0, 1.0, sq_len, endpoint=False)
        burst = rng.standard_normal(sq_len) * 0.045 * np.sin(np.pi * dt)
        out[:sq_len, 0] += burst
        out[:sq_len, 1] += burst
    return out


def build_cast_vo_track(lines: list[DramaLine], ffmpeg_exe: str, total_sec: float, tmp_dir: Path) -> tuple[np.ndarray, list[tuple[float, float, str, str]]]:
    import edge_tts

    VO_CACHE.mkdir(parents=True, exist_ok=True)
    n_samples = int(round(total_sec * SR))
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)
    cues: list[tuple[float, float, str, str]] = []

    async def _gen(text: str, voice: str, rate: str, pitch: str, out_p: Path) -> None:
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
        await comm.save(str(out_p))

    clips: list[np.ndarray] = []
    for idx, ln in enumerate(lines):
        tag = f"vodrama_{idx:02d}_{ln.speaker}_{ln.id}"
        max_dur = max(0.5, ln.t_max_end - ln.t_start)
        mp3_p = VO_CACHE / f"{tag}.mp3"
        voice = CAST_VOICES[ln.speaker]
        if not (mp3_p.exists() and mp3_p.stat().st_size > 1000):
            for attempt in range(1, 4):
                try:
                    asyncio.run(_gen(ln.text, voice, ln.rate, ln.pitch, mp3_p))
                    break
                except Exception as exc:
                    print(f"    TTS retry {attempt}/3 ({ln.id}: {exc})...")
                    time.sleep(1.5 * attempt)
        if mp3_p.exists() and mp3_p.stat().st_size > 1000:
            audio = _decode_phrase_stereo(ffmpeg_exe, mp3_p, tmp_dir, tag, max_dur)
        else:
            wav_p = tmp_dir / f"{tag}_sapi.wav"
            base_fx._tts_sapi_to_wav(ln.text, wav_p)
            audio = _decode_phrase_stereo(ffmpeg_exe, wav_p, tmp_dir, tag, max_dur)

        if ln.radio_fx:
            audio = apply_radio_bandpass(audio, add_squelch=True)
        clips.append(audio)

    total_words = 0
    total_speech_s = 0.0
    prev_end = 0.0
    for ln, clip in zip(lines, clips):
        dur_s = len(clip) / SR
        st_s = ln.t_start
        en_s = min(total_sec - 0.05, st_s + dur_s)
        i0 = int(round(st_s * SR))
        i1 = min(n_samples, i0 + len(clip))
        if i1 > i0:
            voice_track[i0:i1] += clip[: i1 - i0]
        cues.append((st_s, en_s, ln.speaker, ln.text))
        total_words += len(ln.text.split())
        total_speech_s += dur_s
        if ln.id == "cta_1":
            print(f"    Pause before CTA: {(st_s - prev_end):.2f}s (Target >= 1.50s)")
        prev_end = en_s

    wpm = (total_words / max(1.0, total_speech_s)) * 60.0
    print(f"    Cast Dialogue: {total_words} words over {total_speech_s:.2f}s active speech -> {wpm:.1f} WPM")
    return voice_track, cues


def make_drama_subtitle_pill(speaker: str, text: str) -> tuple[np.ndarray, int, int]:
    """Speaker-tagged dark-glass subtitle pill anchored cleanly at bottom center."""
    f_sub = font(22, False)
    f_tag = font(16, True)
    badge_txt = ""
    badge_bg = (45, 212, 191, 255)
    if speaker == "FARAH":
        badge_txt = "FARAH · HQ"
        badge_bg = (14, 165, 233, 255)
    elif speaker == "RAZAK":
        badge_txt = "RAZAK · FIELD"
        badge_bg = (245, 158, 11, 255)

    max_chars = 70 if badge_txt else 82
    lines = textwrap.wrap(text, width=max_chars)
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    max_w = max(td.textbbox((0, 0), ln, font=f_sub)[2] for ln in lines)
    tag_w = (td.textbbox((0, 0), badge_txt, font=f_tag)[2] + 24) if badge_txt else 0
    gap = 14 if badge_txt else 0
    pad_x, pad_y = 22, 10
    line_h = 27
    bw = min(SAFE_X1 - SAFE_X0, max_w + tag_w + gap + pad_x * 2)
    bh = max(44 if badge_txt else 38, len(lines) * line_h + pad_y * 2)

    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(6, 10, 16, 220), outline=(255, 255, 255, 42), width=1)
    tx_x = pad_x + tag_w + gap
    if badge_txt:
        by0 = (bh - 28) // 2
        d.rounded_rectangle((pad_x, by0, pad_x + tag_w, by0 + 28), radius=9, fill=badge_bg)
        d.text((pad_x + tag_w // 2, by0 + 14), badge_txt, font=f_tag, fill=(8, 14, 22, 255), anchor="mm")
        ty = pad_y + 12
        for ln in lines:
            d.text((tx_x, ty), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="lm")
            ty += line_h
    else:
        ty = pad_y + 13
        for ln in lines:
            d.text((bw // 2, ty), ln, font=f_sub, fill=(241, 245, 249, 255), anchor="mm")
            ty += line_h

    rgba = pil_to_rgba_np(im)
    sy = H - bh - 34
    return rgba, (W - bw) // 2, sy


def synthesize_drama_score(total_sec: float) -> np.ndarray:
    """
    5-Act Cinematic Score (84.0s):
      - 0-13s (Crisis): Low tension cello drone + subtle rain wash + urgent alert chime
      - 13-55s (Turning Point & Field Rescue): Warm 76 BPM felt piano + push/GPS/lock/tick SFX
      - 55-76s (Resolution & Relief): Uplifting major pad & gentle string swell
      - 76-84s (CTA): Resonant triad glass chime fading smoothly to silence
    """
    n_samples = int(round(total_sec * SR))
    t = np.linspace(0.0, total_sec, n_samples, endpoint=False)
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    rng = np.random.default_rng(108)

    # Act 1 Crisis Bed (0 - 13.5s): moody 55Hz/82.4Hz drone + soft rain ambiance
    n_cr = min(n_samples, int(13.8 * SR))
    cr_t = np.linspace(0.0, n_cr / SR, n_cr, endpoint=False)
    cr_env = np.clip(cr_t / 0.5, 0.0, 1.0) * np.clip((13.8 - cr_t) / 1.4, 0.0, 1.0)
    drone = (0.20 * np.sin(2.0 * np.pi * 55.0 * cr_t) + 0.09 * np.sin(2.0 * np.pi * 82.41 * cr_t)) * cr_env
    rain_raw = rng.standard_normal(n_cr)
    rain = np.convolve(rain_raw, np.ones(18) / 18.0, mode="same") * 0.025 * cr_env
    left[:n_cr] += drone + rain * 0.9
    right[:n_cr] += drone + rain * 1.1

    # Acts 2-5 Warm Felt Piano & Ambient Swell (12.5s - 84s, 76 BPM)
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

    num_bars = int(math.ceil(total_sec / bar_s))
    for ci in range(num_bars):
        b_start = ci * bar_s
        if b_start < 12.0:
            continue
        c_freqs = chords[ci % len(chords)]
        i0 = int(round(b_start * SR))
        i1 = min(n_samples, int(round((ci + 1) * bar_s * SR)))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - b_start
        abs_t = t[i0:i1]
        in_main = np.clip((abs_t - 12.2) / 1.8, 0.0, 1.0)
        relief_lift = 1.0 + 0.35 * ((abs_t >= 55.0) & (abs_t <= 72.0)).astype(np.float64)

        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.55
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.14 / (1.0 + fi * 0.22)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.14) * seg_t + fi * 0.7)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.14) * seg_t + fi * 1.2)
        cello = 0.18 * np.sin(2.0 * np.pi * (c_freqs[0] * 0.5) * seg_t) * (np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.45)
        left[i0:i1] += (sig_l * env_pad * relief_lift + cello) * in_main
        right[i0:i1] += (sig_r * env_pad * relief_lift + cello) * in_main

        for beat_off, vel in [(0.0, 1.0), (2.0 * beat_s, 0.62)]:
            p0 = int(round((b_start + beat_off) * SR))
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
            left[p0:p1] += chord_l * att * 0.9
            right[p0:p1] += chord_r * att * 0.9

        if 13.0 <= b_start <= 75.5:
            for mi, (moff, nidx) in enumerate(zip(mel_offsets, mel_idx)):
                et = b_start + moff
                if et > 76.5:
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

    # Act 1 Urgent Phone Ring & Alert Sub Pulse
    for ap in [0.35, 1.55, 6.60]:
        i0 = int(round(ap * SR))
        ln = min(max(0, n_samples - i0), int(0.40 * SR))
        if ln > 10:
            dt = np.linspace(0.0, ln / SR, ln, endpoint=False)
            f0 = 587.33 if ap < 5.0 else 740.0
            al = 0.14 * np.sin(2.0 * np.pi * f0 * dt) * np.exp(-dt * 7.0) * (1.0 - np.exp(-dt * 80.0))
            left[i0 : i0 + ln] += al
            right[i0 : i0 + ln] += al

    # Soft transitions & reveals
    for ws in [13.0, 25.0, 31.5, 39.0, 46.0, 55.0, 70.0, 76.0]:
        w_len = int(0.44 * SR)
        i0 = max(0, int(round((ws - 0.34) * SR)))
        i1 = min(n_samples, i0 + w_len)
        if i1 > i0 + 20:
            dt = np.linspace(0.0, 1.0, i1 - i0, endpoint=False)
            env = np.sin(np.pi * dt) ** 1.8
            sw = np.convolve(rng.standard_normal(i1 - i0), np.ones(12) / 12.0, mode="same") * 0.026 * env
            left[i0:i1] += sw
            right[i0:i1] += sw

    # Low impact pulses (Turning point, Lock verify, HQ Sync)
    for bs in [13.15, 25.20, 55.40, 62.60]:
        b0 = int(round(bs * SR))
        b_len = min(max(0, n_samples - b0), int(0.60 * SR))
        if b_len > 20:
            dt = np.linspace(0.0, b_len / SR, b_len, endpoint=False)
            f_bm = 36.0 + 44.0 * np.exp(-dt * 12.0)
            ph = 2.0 * np.pi * np.cumsum(f_bm) / SR
            pulse = 0.36 * np.sin(ph) * np.exp(-dt * 5.2) * (1.0 - np.exp(-dt * 140.0))
            left[b0 : b0 + b_len] += pulse
            right[b0 : b0 + b_len] += pulse

    # UI ticks & sequential Ronda ticks
    for cs in [19.5, 22.4, 26.8, 47.0, 47.6, 48.2, 48.8, 49.4, 51.8]:
        c0 = int(round(cs * SR))
        c_len = min(max(0, n_samples - c0), int(0.024 * SR))
        if c_len > 8:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            clk = 0.14 * np.sin(2.0 * np.pi * 1560.0 * dt) * np.exp(-dt * 230.0)
            left[c0 : c0 + c_len] += clk
            right[c0 : c0 + c_len] += clk

    # Padlock mechanical clicks & push/GPS chimes
    for ms in [35.8, 40.8]:
        c0 = int(round(ms * SR))
        c_len = min(max(0, n_samples - c0), int(0.042 * SR))
        if c_len > 10:
            dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
            mclk = 0.20 * np.sin(2.0 * np.pi * 1120.0 * dt) * np.exp(-dt * 140.0) + 0.15 * np.sin(2.0 * np.pi * 2350.0 * dt) * np.exp(-dt * 210.0)
            left[c0 : c0 + c_len] += mclk
            right[c0 : c0 + c_len] += mclk

    for scs in [25.6, 33.4, 52.8]:
        sc0 = int(round(scs * SR))
        sc_len = min(max(0, n_samples - sc0), int(0.13 * SR))
        if sc_len > 10:
            dt = np.linspace(0.0, sc_len / SR, sc_len, endpoint=False)
            env = np.sin(np.pi * np.linspace(0.0, 1.0, sc_len)) ** 0.6
            beep = 0.17 * (np.sin(2.0 * np.pi * 1318.5 * dt) + 0.45 * np.sin(2.0 * np.pi * 1975.5 * dt)) * env * np.exp(-dt * 12.0)
            left[sc0 : sc0 + sc_len] += beep
            right[sc0 : sc0 + sc_len] += beep

    # CTA Resonant Chime (77.0s)
    ch0 = int(round(77.0 * SR))
    ch_len = min(max(0, n_samples - ch0), int(3.8 * SR))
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


def master_drama_14lufs(
    ffmpeg_exe: str,
    bgm: np.ndarray,
    voice_track: np.ndarray,
    cues: list[tuple[float, float, str, str]],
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

    srt_blocks = []
    for ci, (s0, s1, spk, txt) in enumerate(cues, 1):
        prefix = f"[{spk}] " if spk in ("FARAH", "RAZAK") else ""
        srt_blocks.append(f"{ci}\n{_fmt_srt(s0)} --> {_fmt_srt(s1)}\n{prefix}{txt}\n")
    OUT_SRT.write_text("\n".join(srt_blocks), encoding="utf-8")

    mono_abs = np.max(np.abs(voice_track), axis=1)
    win = int(0.30 * SR)
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(mono_abs, (pad_l, pad_r), mode="edge")
    cs = np.concatenate(([0.0], np.cumsum(padded)))
    env = (cs[win:] - cs[:-win]) / win
    speech_active = np.clip(env / 0.045, 0.0, 1.0)

    bgm_gain = 0.36 - (0.36 - 0.13) * speech_active
    bgm_scaled = bgm[:n_samples] * bgm_gain[:, None]
    vo_peak = max(1e-6, float(np.max(np.abs(voice_track))))
    voice_scaled = voice_track * min(1.40, 0.80 / vo_peak)

    mixed = bgm_scaled + voice_scaled
    fi = min(n_samples, int(0.35 * SR))
    fo = min(n_samples, int(1.90 * SR))
    mixed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mixed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    m_peak = float(np.max(np.abs(mixed)))
    if m_peak > 0.89:
        mixed *= 0.89 / m_peak

    raw_wav = tmp_dir / "master_drama_raw.wav"
    master_wav = tmp_dir / "master_drama_14lufs.wav"
    pcm = np.clip(mixed * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [ffmpeg_exe, "-y", "-i", str(raw_wav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(master_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return master_wav


def make_act_header(title: str, sub: str, step_idx: int | None = None) -> np.ndarray:
    """Clean top-left header with optional subtle worker step indicator pill."""
    def _draw(d: ImageDraw.ImageDraw, im: Image.Image) -> None:
        d.text((SAFE_X0, 74), title, font=font(44, True), fill=(255, 255, 255, 255))
        d.text((SAFE_X0, 134), sub, font=font(19, True), fill=(45, 212, 191, 255))
        if step_idx is not None:
            sx = SAFE_X0 + 520
            sy = 78
            steps = ["1. Alert", "2. GPS", "3. Vault", "4. Ronda", "5. HQ Sync"]
            f_st = font(16, True)
            cx = sx
            for si, sl in enumerate(steps):
                tw = d.textbbox((0, 0), sl, font=f_st)[2] + 24
                if si < step_idx:
                    bg, brd, tc = (6, 46, 36, 235), (16, 185, 129, 240), (167, 243, 208, 255)
                elif si == step_idx:
                    bg, brd, tc = (13, 148, 136, 255), (94, 234, 212, 255), (255, 255, 255, 255)
                else:
                    bg, brd, tc = (15, 23, 36, 220), (51, 65, 85, 210), (148, 163, 184, 220)
                d.rounded_rectangle((cx, sy, cx + tw, sy + 32), radius=15, fill=bg, outline=brd, width=2)
                d.text((cx + tw // 2, sy + 16), sl, font=f_st, fill=tc, anchor="mm")
                cx += tw + 10

    return make_text_layer(W, 185, _draw)


def main() -> None:
    print("Building SmartRiver Command — 5-Act Person-Drama 4K Commercial (84.0s)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    # Set base_fx layout coordinates aligned nicely with the dramatic layout
    base_fx.SAFE_X0 = 115

    beats = [
        BeatSpec("act1a_hq_crisis", 0.0, 6.5, "Act 1 · Crisis at HQ", "Before SmartRiver."),
        BeatSpec("act1b_blind_patrol", 6.5, 13.0, "Act 1 · Blind Patrol", "Patrolling without data."),
        BeatSpec("act2a_turning_point", 13.0, 18.5, "Act 2 · The River Speaks", "Live station online."),
        BeatSpec("act2b_farah_command", 18.5, 25.0, "Act 2 · HQ Takes Control", "Live gas & AI alert."),
        BeatSpec("act3a_razak_alert", 25.0, 31.5, "Act 3 · Worker Receives Alert", "Instant mobile evidence."),
        BeatSpec("act3b_gps_hardware", 31.5, 39.0, "Act 3 · 100m GPS & Solar", "Verified on site."),
        BeatSpec("act3c_vault_unlock", 39.0, 46.0, "Act 3 · Padlock Vault Unlock", "GPS-gated access."),
        BeatSpec("act3d_ronda_inventory", 46.0, 55.0, "Act 3 · Ronda & Toolbox Stock", "Synced in real time."),
        BeatSpec("act4a_razak_sync", 55.0, 62.5, "Act 4 · Proof Synced to HQ", "5/5 Verified Closure."),
        BeatSpec("act4b_farah_relief", 62.5, 70.0, "Act 4 · Total Trust at HQ", "Our river is safe."),
        BeatSpec("act5a_riverbank_proof", 70.0, 76.0, "Act 5 · Johor & Skudai Proof", "Proven in the field."),
        BeatSpec("act5b_cta", 76.0, 84.0, "Act 5 · CTA End Card", "SmartRiver. Take control."),
    ]

    lines = [
        DramaLine("a1_farah", "FARAH", 0.40, 6.10, "Another pollution report on Sungai Skudai... and we still don't know where it's coming from.", rate="-14%", pitch="+2Hz"),
        DramaLine("a1_razak", "RAZAK", 6.90, 12.60, "Farah, the water's turning murky fast — without live readings, we're patrolling blind!", rate="-14%", pitch="+0Hz", radio_fx=True),
        DramaLine("a2_narr", "NARRATOR", 13.40, 18.20, "What if the river could warn you — before crisis strikes?", rate="-30%", pitch="-2Hz"),
        DramaLine("a2_farah", "FARAH", 18.90, 24.75, "Wait — NODE-01 just caught it! Live gas, dust, and AI debris alert. Dispatching Razak now.", rate="-16%", pitch="+1Hz"),
        DramaLine("a3_razak1", "RAZAK", 25.40, 31.20, "Got your alert, Farah — I see the live CCTV evidence right here. Heading to NODE-01!", rate="-16%", pitch="+1Hz"),
        DramaLine("a3_narr", "NARRATOR", 31.90, 38.65, "Off-grid solar power. Real-time ESP32 sensing. Verified within 100 meters.", rate="-30%", pitch="-1Hz"),
        DramaLine("a3_razak2", "RAZAK", 39.40, 45.65, "At the box. Location verified — unlocking the padlock vault now.", rate="-17%", pitch="+0Hz"),
        DramaLine("a3_razak3", "RAZAK", 46.40, 54.40, "Sensors calibrated, debris cleared — parts logged straight from my toolbox.", rate="-17%", pitch="+0Hz"),
        DramaLine("a4_razak", "RAZAK", 55.40, 62.10, "5 out of 5 complete. Photo proof synced straight to HQ!", rate="-17%", pitch="+2Hz"),
        DramaLine("a4_farah", "FARAH", 62.90, 69.65, "Every reading, every lock, every audit — verified in seconds. Our river is safe.", rate="-22%", pitch="-1Hz"),
        DramaLine("a5_narr", "NARRATOR", 70.40, 75.55, "From blind patrols — to total command. Trusted across Sungai Johor and Skudai.", rate="-30%", pitch="-1Hz"),
        # >= 1.50s Pause before CTA (ends <=75.55 -> CTA starts at 77.25)
        DramaLine("cta_1", "NARRATOR", 77.25, 83.85, "SmartRiver Command. Protect every river. Take control. smartriver-command dot vercel dot app.", rate="-31%", pitch="-2Hz"),
    ]

    total_sec = 84.0
    timing_map = {
        "title": "SmartRiver Command — 5-Act Real-Scenario Drama Commercial",
        "durationSec": 84.0,
        "fps": 24,
        "resolution": "3840x2160",
        "acts": [{"id": b.id, "t0": b.t0, "t1": b.t1, "title": b.title, "microcopy": b.microcopy} for b in beats],
        "dialogue": [{"id": l.id, "speaker": l.speaker, "t0": l.t_start, "tMax": l.t_max_end, "text": l.text} for l in lines],
    }
    TIMING_JSON.write_text(json.dumps(timing_map, indent=2), encoding="utf-8")

    # Load 6 Drama Stills + Real System & Field Assets
    d01_farah_c = _load(DRAMA_DIR / "drama_01_farah_crisis.jpg")
    d02_razak_b = _load(DRAMA_DIR / "drama_02_razak_blind_patrol.jpg")
    d03_farah_a = _load(DRAMA_DIR / "drama_03_farah_alert_control.jpg")
    d04_razak_d = _load(DRAMA_DIR / "drama_04_razak_alert_dispatch.jpg")
    d05_razak_r = _load(DRAMA_DIR / "drama_05_razak_mission_complete.jpg")
    d06_farah_r = _load(DRAMA_DIR / "drama_06_farah_relieved_smile.jpg")

    c01_dash = _load(CAP_DIR / "01_dashboard.png")
    c03_ctrl = _load(CAP_DIR / "03_control_flow.png")
    c05_aud = _load(CAP_DIR / "05_audit_log.png")
    c06_inv = _load(CAP_DIR / "06_inventory_grid.png")
    c07_scn = _load(CAP_DIR / "07_scan.png")
    c08_rep = _load(CAP_DIR / "08_reports.png")

    r_alert = _load(REAL_DIR / "real_06_phone_alert_evidence.jpg")
    r_geomap = _load(REAL_DIR / "real_09_geofence_map_mobile.jpg")
    r_solcam = _load(REAL_DIR / "real_02_solar_cam_closeup.jpg")
    r_vault = _load(REAL_DIR / "real_16_worker_vault.png")
    r_ronda = _load(REAL_DIR / "real_17_worker_stock.png")
    r_hq_map = _load(REAL_DIR / "real_15_hq_map.png")
    r_kotat = _load(REAL_DIR / "real_11_kota_tinggi_sign.jpg")
    r_bridge = _load(REAL_DIR / "real_10_bridge_landscape_hero.jpg")
    p08_br = _load(SRC_DIR / "photo_8_2026-12-14_10-25-09.jpg")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Synthesizing 3-voice dramatic cast dialogue (Farah, Razak + radio FX, Narrator)...")
        voice_track, cues = build_cast_vo_track(lines, ffmpeg_exe, total_sec, tmp)

        print("  [Audio 2/3] Synthesizing 5-act dramatic cinema score & mastering to -14 LUFS...")
        bgm = synthesize_drama_score(total_sec)
        master_wav = master_drama_14lufs(ffmpeg_exe, bgm, voice_track, cues, total_sec, tmp)

        sub_overlays = []
        for s0_t, s1_t, spk, txt in cues:
            rgba, sx, sy = make_drama_subtitle_pill(spk, txt)
            sub_overlays.append((s0_t, s1_t, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        emblem_rgba = pil_to_rgba_np(draw_wave_emblem(104))

        print("  [Video 3/3] Compositing 2,016 frames & encoding true 4K UHD (3840x2160 @ 24fps)...")
        ff_log = tmp / "ffmpeg_drama_4k.log"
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

        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None
            prev_tail: np.ndarray | None = None

            try:
                for bidx, b in enumerate(beats):
                    nf = b.n_frames
                    print(f"    Beat {bidx+1}/12: {b.t0:.1f}-{b.t1:.1f}s ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    # 1. ACT 1A (0-6.5s, 156f): Crisis at HQ (Full-bleed Farah anxious by rainy glass)
                    if bidx == 0:
                        txt_a1 = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 220), "Before\nSmartRiver.", font=font(56, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 360), "UNVERIFIED POLLUTION CALL", font=font(21, True), fill=(251, 191, 36, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(cover_resize(d01_farah_c, W, H, zoom=1.0 + 0.055 * p), mode="left", strength=0.66)
                            op = ease_out_cubic(min(1.0, i / 14.0))
                            blend_rgba_onto_bgr(fr, txt_a1, y=int(round(10 * (1 - op))), opacity=op)
                            frames.append(fr)

                    # 2. ACT 1B (6.5-13.0s, 156f): Blind Patrol (Razak Split w/ Real Murky Debris Footage)
                    elif bidx == 1:
                        hdr = make_act_header("Patrolling blind.", "NO LIVE SENSORS · UNVERIFIED RIVER RISK")
                        bez_rz = make_bezel_frame(d02_razak_b, 800, 620, radius=22, bezel_pad=10, cover=True, caption="Razak · Field Patrol Officer", border_col=(251, 191, 36, 220))
                        sh_riv, bl_riv = make_bezel_shell(800, 620, radius=22, bezel_pad=10, border_col=(251, 191, 36, 220))
                        cap_riv = make_bezel_pill("Sg. Skudai · Murky Debris Hazard", accent=(251, 191, 36, 230), with_check=False)
                        v_riv = read_video_frames(SRC_DIR / "IMG_8892.mp4", 0.5, 5.5, nf)
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(base, bez_rz, x=115, y=190)
                        blend_rgba_onto_bgr(base, sh_riv, x=985, y=190)
                        for vfr in v_riv:
                            fr = base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 995, 200, 800, 620, bl_riv)
                            blend_rgba_onto_bgr(fr, cap_riv, x=1012, y=772)
                            frames.append(fr)

                    # 3. ACT 2A (13.0-18.5s, 132f): Turning Point (Solar Station -> Live HQ River CCTV)
                    elif bidx == 2:
                        n_a = 66
                        n_b = nf - n_a + 10
                        v_sol = read_video_frames(SRC_DIR / "IMG_8878.mp4", 0.5, 3.6, n_a)
                        sup = _micro_card("Meet\nSmartRiver Command.", "THE RIVER WARNS YOU FIRST")
                        pa = []
                        for i, vfr in enumerate(v_sol):
                            p = i / max(1, n_a - 1)
                            fr = apply_directional_scrim(cinema_grade(cover_resize(vfr, W, H, zoom=1.0 + 0.05 * p)), mode="left", strength=0.65)
                            blend_rgba_onto_bgr(fr, sup, opacity=ease_out_cubic(min(1.0, i / 12.0)))
                            pa.append(fr)

                        sh_rec, bl_rec = make_bezel_shell(1180, 740, radius=18, bezel_pad=10, border_col=(45, 212, 191, 235))
                        cap_rec = make_bezel_pill("Live HQ River Camera · NODE-01", accent=(45, 212, 191, 240), with_check=False)
                        v_rec = read_video_frames(SRC_DIR / "Recording 2026-12-13 123522.mp4", 5.0, 8.5, n_b)
                        pb_base = obs_bg.copy()
                        blend_rgba_onto_bgr(pb_base, _micro_card("Real-time\nawareness.", "LIVE STATION TELEMETRY"))
                        blend_rgba_onto_bgr(pb_base, sh_rec, x=555, y=68)
                        pb = []
                        for vfr in v_rec:
                            fr = pb_base.copy()
                            stamp_video_roi(fr, mask_rtsp_line(vfr), 565, 78, 1180, 740, bl_rec)
                            blend_rgba_onto_bgr(fr, cap_rec, x=580, y=770)
                            pb.append(fr)
                        frames = pa[:-10] + [cv2.addWeighted(pa[-10 + k], 1 - (k + 1) / 11, pb[k], (k + 1) / 11, 0) for k in range(10)] + pb[10:]
                        frames = frames[:nf]

                    # 4. ACT 2B (18.5-25.0s, 156f): Farah at Command Desk + Scrolling Dashboard -> Work Orders
                    elif bidx == 3:
                        n_a = 78
                        n_b = nf - n_a + 10
                        bez_fa = make_bezel_frame(d03_farah_a, 540, 680, radius=22, bezel_pad=10, cover=True, caption="Farah · HQ Command", border_col=(45, 212, 191, 235))
                        pa = []
                        for k in range(n_a):
                            pr = k / max(1, n_a - 1)
                            view = crop_scroll_view(c01_dash, pr, start_frac=0.0, end_frac=0.35, aspect_w=16, aspect_h=10)
                            bez_ui = render_perspective_card(make_bezel_frame(view, 990, 640, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                            fr = obs_bg.copy()
                            blend_rgba_onto_bgr(fr, bez_fa, x=115, y=95)
                            blend_rgba_onto_bgr(fr, bez_ui, x=710, y=105)
                            c_pr = ease_in_out_cubic(min(1.0, k / 24.0))
                            cx = int(round(1050 + (1520 - 1050) * c_pr))
                            cy = int(round(450 + (205 - 450) * c_pr))
                            pa.append(draw_cursor_and_highlight(fr, cx, cy, max(0.0, (k - 24) / 18.0) if k >= 24 else 0.0, (1450, 180, 1615, 232), 0.75 if k >= 20 else 0.0))

                        pb = []
                        for k in range(n_b):
                            pr = k / max(1, n_b - 1)
                            view = crop_scroll_view(c03_ctrl, pr, start_frac=0.0, end_frac=0.30, aspect_w=16, aspect_h=10)
                            bez_ui2 = render_perspective_card(make_bezel_frame(view, 990, 640, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                            fr = obs_bg.copy()
                            blend_rgba_onto_bgr(fr, bez_fa, x=115, y=95)
                            blend_rgba_onto_bgr(fr, bez_ui2, x=710, y=105)
                            pb.append(fr)

                        frames = pa[:-10] + [cv2.addWeighted(pa[-10 + k], 1 - (k + 1) / 11, pb[k], (k + 1) / 11, 0) for k in range(10)] + pb[10:]
                        frames = frames[:nf]

                    # 5. ACT 3A (25.0-31.5s, 156f): Razak Receives Mobile Alert + Drop-In Toast + CCTV Highlight
                    elif bidx == 4:
                        hdr = make_act_header("Alert received.", "FIELD DISPATCH · MSN-36376", step_idx=0)
                        bez_rzd = make_bezel_frame(d04_razak_d, 760, 620, radius=22, bezel_pad=10, cover=True, caption="Razak · Dispatched to NODE-01", border_col=(45, 212, 191, 225))
                        bez_ph = make_bezel_frame(r_alert, 385, 700, radius=30, bezel_pad=10, cover=True, border_col=(251, 191, 36, 235))
                        toast = make_text_layer(355, 60, lambda d, im: (
                            d.rounded_rectangle((0, 0, 353, 58), radius=14, fill=(10, 18, 28, 245), outline=(251, 191, 36, 240), width=2),
                            d.ellipse((14, 21, 28, 35), fill=(239, 68, 68, 255)),
                            d.text((40, 18), "CRITICAL · MSN-36376", font=font(17, True), fill=(254, 243, 199, 255), anchor="lm"),
                            d.text((40, 41), "Tap to Accept Mission", font=font(14, False), fill=(203, 213, 225, 255), anchor="lm"),
                        ))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(base, bez_rzd, x=115, y=190)
                        blend_rgba_onto_bgr(base, bez_ph, x=1225, y=110)
                        for k in range(nf):
                            fr = base.copy()
                            cv2.line(fr, (897, 460), (1232, 460), (45, 212, 191), 2, cv2.LINE_AA)
                            if k <= 28:
                                dx_p = int(round(897 + (1232 - 897) * min(1.0, k / 24.0)))
                                cv2.circle(fr, (dx_p, 460), 9, (13, 148, 136), -1, cv2.LINE_AA)
                                cv2.circle(fr, (dx_p, 460), 5, (153, 246, 228), -1, cv2.LINE_AA)
                            if k >= 16:
                                t_pr = ease_out_cubic(min(1.0, (k - 16) / 14.0))
                                blend_rgba_onto_bgr(fr, toast, x=1250, y=int(round(105 + 32 * t_pr)), opacity=t_pr)
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 28) / 24.0)))
                            cx = int(round(1290 + (1428 - 1290) * c_pr))
                            cy = int(round(520 + (168 - 520) * c_pr))
                            clk = max(0.0, (k - 52) / 18.0) if k >= 52 else 0.0
                            hl = min(1.0, (k - 58) / 12.0) if k >= 58 else 0.0
                            frames.append(draw_cursor_and_highlight(fr, cx, cy, clk, (1248, 388, 1605, 608), hl))

                    # 6. ACT 3B (31.5-39.0s, 180f): 100m GPS Geofence Arrival + Solar Hardware Macro
                    elif bidx == 5:
                        n_a = 96
                        n_b = nf - n_a + 10
                        hdr = make_act_header("GPS verified.", "100M GEOFENCE & SOLAR TELEMETRY", step_idx=1)
                        sh_arr, bl_arr = make_bezel_shell(530, 620, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_arr = make_bezel_pill("Arriving at NODE-01 Station", accent=(45, 212, 191, 240), with_check=False)
                        bez_geo = make_bezel_frame(r_geomap, 385, 700, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        gps_pill = make_bezel_pill("GPS VERIFIED · 15m FROM BOX", accent=(16, 185, 129, 255), with_check=True)
                        v_arr = read_video_frames(SRC_DIR / "IMG_8876.mp4", 0.5, 4.2, n_a)
                        pa_base = obs_bg.copy()
                        blend_rgba_onto_bgr(pa_base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(pa_base, sh_arr, x=180, y=190)
                        blend_rgba_onto_bgr(pa_base, bez_geo, x=1195, y=110)
                        pa = []
                        for k, vfr in enumerate(v_arr):
                            fr = pa_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 190, 200, 530, 620, bl_arr)
                            blend_rgba_onto_bgr(fr, cap_arr, x=204, y=772)
                            m_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 4) / 38.0)))
                            wx = int(round(1515 + (1401 - 1515) * m_pr))
                            wy = int(round(630 + (480 - 630) * m_pr))
                            cv2.line(fr, (1515, 630), (wx, wy), (45, 212, 191), 3, cv2.LINE_AA)
                            if k >= 42:
                                rr = int(round(16 + ((k - 42) % 24) * 2.5))
                                al = max(0.0, 1.0 - ((k - 42) % 24) / 24.0)
                                ovr = fr.copy()
                                cv2.circle(ovr, (1401, 480), rr, (191, 212, 45), 3, cv2.LINE_AA)
                                fr = cv2.addWeighted(ovr, 0.72 * al, fr, 1.0 - 0.72 * al, 0.0)
                            cv2.circle(fr, (wx, wy), 11, (16, 185, 129), -1, cv2.LINE_AA)
                            cv2.circle(fr, (wx, wy), 11, (255, 255, 255), 2, cv2.LINE_AA)
                            if k >= 46:
                                pop = ease_out_cubic(min(1.0, (k - 46) / 10.0))
                                blend_rgba_onto_bgr(fr, gps_pill, x=1235, y=745, opacity=pop)
                            pa.append(fr)

                        bez_hw = make_bezel_frame(r_solcam, 530, 620, radius=22, bezel_pad=10, cover=True, caption="18V Solar + 4G Dome Cam")
                        sh_cam, bl_cam = make_bezel_shell(530, 620, radius=22, bezel_pad=10, border_col=(45, 212, 191, 235))
                        cap_cam = make_bezel_pill("4G Optical Zoom Cam", accent=(45, 212, 191, 230), with_check=False)
                        v_cam = read_video_frames(SRC_DIR / "IMG_8877.mp4", 0.5, 4.0, n_b)
                        pb_base = obs_bg.copy()
                        blend_rgba_onto_bgr(pb_base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(pb_base, bez_hw, x=590, y=175)
                        blend_rgba_onto_bgr(pb_base, sh_cam, x=1165, y=175)
                        pb = []
                        for vfr in v_cam:
                            fr = pb_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 1175, 185, 530, 620, bl_cam)
                            blend_rgba_onto_bgr(fr, cap_cam, x=1189, y=757)
                            pb.append(fr)

                        frames = pa[:-10] + [cv2.addWeighted(pa[-10 + k], 1 - (k + 1) / 11, pb[k], (k + 1) / 11, 0) for k in range(10)] + pb[10:]
                        frames = frames[:nf]

                    # 7. ACT 3C (39.0-46.0s, 168f): Verified Padlock Vault Unlock
                    elif bidx == 6:
                        hdr = make_act_header("Vault unlocked.", "GEOFENCE & 3-DIAL PADLOCK AUDIT", step_idx=2)
                        sh_lck, bl_lck = make_bezel_shell(530, 620, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_lck = make_bezel_pill("Unlocking 3-Dial Padlock", accent=(45, 212, 191, 230), with_check=False)
                        bez_vlt = make_bezel_frame(r_vault, 385, 700, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        unlock_card = make_text_layer(330, 96, lambda d, im: (
                            d.rounded_rectangle((0, 0, 328, 94), radius=16, fill=(6, 46, 36, 246), outline=(52, 211, 153, 255), width=2),
                            d.ellipse((20, 29, 54, 63), fill=(16, 185, 129, 255)),
                            d.line([(29, 46), (36, 53), (47, 39)], fill=(255, 255, 255, 255), width=3),
                            d.text((68, 35), "PADLOCK UNLOCKED", font=font(19, True), fill=(255, 255, 255, 255), anchor="lm"),
                            d.text((68, 62), "Geofence & PIN Audit Logged", font=font(14, False), fill=(167, 243, 208, 255), anchor="lm"),
                        ))
                        v_lck = read_video_frames(SRC_DIR / "IMG_8881.mp4", 0.2, 4.2, nf)
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(base, sh_lck, x=240, y=185)
                        blend_rgba_onto_bgr(base, bez_vlt, x=1195, y=110)
                        for k, vfr in enumerate(v_lck):
                            fr = base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 250, 195, 530, 620, bl_lck)
                            blend_rgba_onto_bgr(fr, cap_lck, x=264, y=767)
                            if k >= 58:
                                op_u = ease_out_cubic(min(1.0, (k - 58) / 12.0))
                                blend_rgba_onto_bgr(fr, unlock_card, x=1232, y=540 - int(round(10 * (1 - op_u))), opacity=op_u)
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 14) / 30.0)))
                            cx = int(round(1260 + (1398 - 1260) * c_pr))
                            cy = int(round(520 + (780 - 520) * c_pr))
                            clk = max(0.0, (k - 46) / 18.0) if k >= 46 else 0.0
                            frames.append(draw_cursor_and_highlight(fr, cx, cy, clk, (1222, 760, 1572, 802) if 44 <= k <= 68 else None, 0.85 if 44 <= k <= 68 else 0.0))

                    # 8. ACT 3D (46.0-55.0s, 216f): Sensor Ronda 5/5 + HQ/Toolbox Inventory Sync
                    elif bidx == 7:
                        n_a = 114
                        n_b = nf - n_a + 10
                        hdr = make_act_header("Ronda & stock.", "5/5 CHECKS & LIVE TOOLBOX SYNC", step_idx=3)
                        sh_sns, bl_sns = make_bezel_shell(530, 620, radius=22, bezel_pad=10, border_col=(45, 212, 191, 225))
                        cap_sns = make_bezel_pill("ESP32 & Gas/Dust Calibration", accent=(45, 212, 191, 230), with_check=False)
                        bez_rnd = make_bezel_frame(r_ronda, 385, 700, radius=30, bezel_pad=10, cover=True, border_col=(45, 212, 191, 235))
                        done_badge = make_bezel_pill("DONE", accent=(16, 185, 129, 255), with_check=True, width_pad=18)
                        prog_pills = [
                            make_bezel_pill(f"RONDA CHECKS  {cnt}/5 COMPLETED", accent=(45, 212, 191, 255) if cnt < 5 else (16, 185, 129, 255), with_check=(cnt == 5), width_pad=22)
                            for cnt in range(6)
                        ]
                        t_frames = [18, 36, 54, 72, 90]
                        by_coords = [342, 428, 514, 600, 686]
                        v_sns = read_video_frames(SRC_DIR / "IMG_8840.mp4", 0.5, 4.8, n_a)
                        pa_base = obs_bg.copy()
                        blend_rgba_onto_bgr(pa_base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(pa_base, sh_sns, x=240, y=185)
                        blend_rgba_onto_bgr(pa_base, bez_rnd, x=1195, y=110)
                        pa = []
                        for k, vfr in enumerate(v_sns):
                            fr = pa_base.copy()
                            stamp_video_roi(fr, cinema_grade(vfr), 250, 195, 530, 620, bl_sns)
                            blend_rgba_onto_bgr(fr, cap_sns, x=264, y=767)
                            done_cnt = sum(1 for tf in t_frames if k >= tf)
                            blend_rgba_onto_bgr(fr, prog_pills[done_cnt], x=1226, y=230)
                            for bi, tf in enumerate(t_frames):
                                if k >= tf:
                                    blend_rgba_onto_bgr(fr, done_badge, x=1472, y=by_coords[bi], opacity=ease_out_cubic(min(1.0, (k - tf) / 6.0)))
                            c_pr = ease_in_out_cubic(min(1.0, max(0.0, (k - 12) / 80.0)))
                            cx = 1510
                            cy = int(round(356 + (700 - 356) * c_pr))
                            clk = min(((k - tf) / 9.0 for tf in t_frames if tf <= k < tf + 9), default=0.0)
                            pa.append(draw_cursor_and_highlight(fr, cx, cy, clk, None, 0.0))

                        # Second half: Huge Inventory & Toolbox scan view
                        pb_base = obs_bg.copy()
                        blend_rgba_onto_bgr(pb_base, hdr, x=0, y=0)
                        pb = []
                        for k in range(n_b):
                            pr = k / max(1, n_b - 1)
                            src_img = c06_inv if k < n_b // 2 else c07_scn
                            view = crop_scroll_view(src_img, pr, start_frac=0.0, end_frac=0.60, aspect_w=16, aspect_h=10)
                            bez_inv = make_bezel_frame(view, 1140, 645, radius=18, bezel_pad=10, cover=False, border_col=(45, 212, 191, 235))
                            fr = pb_base.copy()
                            blend_rgba_onto_bgr(fr, bez_inv, x=380, y=178)
                            yn = 0.5 + 0.44 * math.sin(2.0 * math.pi * pr)
                            fr = add_teal_scan_beam(fr, yn, 390, 1530, 188, 833)
                            pb.append(fr)

                        frames = pa[:-10] + [cv2.addWeighted(pa[-10 + k], 1 - (k + 1) / 11, pb[k], (k + 1) / 11, 0) for k in range(10)] + pb[10:]
                        frames = frames[:nf]

                    # 9. ACT 4A (55.0-62.5s, 180f): Mission Complete — Smiling Razak -> HQ Evidence Report
                    elif bidx == 8:
                        hdr = make_act_header("Synced to HQ.", "VERIFIED EVIDENCE & AUDIT LOGGED", step_idx=4)
                        bez_rzr = make_bezel_frame(d05_razak_r, 560, 635, radius=22, bezel_pad=10, cover=True, caption="Razak · Mission Complete", border_col=(16, 185, 129, 240))
                        bez_rep = render_perspective_card(make_bezel_frame(c08_rep, 920, 610, radius=18, bezel_pad=10, cover=False), inset_v=0.035, side="right")
                        sync_banner = make_text_layer(540, 56, lambda d, im: (
                            d.rounded_rectangle((0, 0, 538, 54), radius=14, fill=(6, 46, 36, 246), outline=(52, 211, 153, 255), width=2),
                            d.ellipse((14, 15, 38, 39), fill=(16, 185, 129, 255)),
                            d.line([(20, 27), (24, 31), (32, 22)], fill=(255, 255, 255, 255), width=3),
                            d.text((50, 27), "PHOTO EVIDENCE & SHA-256 SYNCED TO HQ", font=font(18, True), fill=(255, 255, 255, 255), anchor="lm"),
                        ))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(base, bez_rzr, x=115, y=185)
                        blend_rgba_onto_bgr(base, bez_rep, x=755, y=175)
                        for k in range(nf):
                            fr = base.copy()
                            cv2.line(fr, (697, 480), (775, 480), (45, 212, 191), 3, cv2.LINE_AA)
                            for p_off in (0.0, 0.35, 0.70):
                                pr_d = ((k / 24.0) + p_off) % 1.0
                                dx_dot = int(round(697 + 78 * pr_d))
                                cv2.circle(fr, (dx_dot, 480), 7, (16, 185, 129), -1, cv2.LINE_AA)
                                cv2.circle(fr, (dx_dot, 480), 4, (167, 243, 208), -1, cv2.LINE_AA)
                            if k >= 36:
                                op_s = ease_out_cubic(min(1.0, (k - 36) / 12.0))
                                blend_rgba_onto_bgr(fr, sync_banner, x=955, y=710 - int(round(8 * (1 - op_s))), opacity=op_s)
                            frames.append(fr)

                    # 10. ACT 4B (62.5-70.0s, 180f): Total Trust — Smiling Farah + SHA-256 Chain & Geofence Map
                    elif bidx == 9:
                        hdr = make_act_header("Total trust.", "AUDIT CHAIN (71) & HQ GEOFENCE MAP")
                        bez_fr = make_bezel_frame(d06_farah_r, 560, 635, radius=22, bezel_pad=10, cover=True, caption="Farah · HQ Verified", border_col=(16, 185, 129, 240))
                        bez_hqm = render_perspective_card(make_bezel_frame(r_hq_map, 530, 580, radius=18, bezel_pad=10, cover=False, border_col=(45, 212, 191, 225)), inset_v=0.035, side="right")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, x=0, y=0)
                        blend_rgba_onto_bgr(base, bez_fr, x=115, y=185)
                        for k in range(nf):
                            pr = k / max(1, nf - 1)
                            view = crop_scroll_view(c05_aud, pr, start_frac=0.0, end_frac=0.80, aspect_w=1, aspect_h=1)
                            bez_aud = make_bezel_frame(view, 485, 580, radius=18, bezel_pad=10, cover=False)
                            fr = base.copy()
                            blend_rgba_onto_bgr(fr, bez_aud, x=710, y=205)
                            blend_rgba_onto_bgr(fr, bez_hqm, x=1225, y=180)
                            frames.append(fr)

                    # 11. ACT 5A (70.0-76.0s, 144f): Real Riverbank Proof (Kota Tinggi + Sungai Johor)
                    elif bidx == 10:
                        bez_br = make_bezel_frame(p08_br, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Kota Tinggi · Bridge Unit")
                        bez_kt = make_bezel_frame(r_kotat, 530, 700, radius=22, bezel_pad=10, cover=True, caption="Sungai Johor · Live")
                        sa = obs_bg.copy()
                        blend_rgba_onto_bgr(sa, _micro_card("Trusted\nacross Johor.", "SUNGAI JOHOR & SKUDAI"))
                        blend_rgba_onto_bgr(sa, bez_br, x=590, y=85)
                        blend_rgba_onto_bgr(sa, bez_kt, x=1165, y=85)
                        frames = [sa] * nf

                    # 12. ACT 5B (76.0-84.0s, 192f): Hero CTA End Card
                    else:
                        end_txt = make_text_layer(W, H, lambda d, im: (
                            d.text((SAFE_X0, 304), "SmartRiver Command", font=font(68, True), fill=(255, 255, 255, 255)),
                            d.text((SAFE_X0, 392), "Turn crisis into control.", font=font(30, False), fill=(203, 213, 225, 255)),
                            d.rounded_rectangle((SAFE_X0, 464, SAFE_X0 + 610, 528), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((SAFE_X0 + 305, 496), "Book Demo  ·  smartriver-command.vercel.app", font=font(22, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((SAFE_X0, 558), "Real Scenario · Real Hardware · Live Today", font=font(20, False), fill=(186, 198, 214, 255)),
                        ))
                        for i in range(nf):
                            p = i / max(1, nf - 1)
                            fr = apply_directional_scrim(cinema_grade(cover_resize(r_bridge, W, H, zoom=1.0 + 0.045 * p)), mode="left", strength=0.84)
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
                        for s0_t, s1_t, rgba, sx, sy in sub_overlays:
                            if s0_t <= t_now <= s1_t:
                                blend_rgba_onto_bgr(out_fr, rgba, x=sx, y=sy, opacity=0.96)
                                break
                        proc.stdin.write(out_fr.tobytes())

                proc.stdin.close()
                rc = proc.wait()
            except BrokenPipeError as exc:
                rc = proc.wait()
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}") from exc
            if rc != 0:
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}")

    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Created Drama Commercial 4K Master: {OUT_MP4} ({sz_mb:.2f} MB, {total_sec:.1f}s @ 24fps, 3840x2160)")
    print(f"Subtitles: {OUT_SRT}")
    print(f"Timing Map: {TIMING_JSON}")


if __name__ == "__main__":
    main()
