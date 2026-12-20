"""
SmartRiver Command — Audio-First 4K 24fps Real-Footage & Real-Data Evidence Master Video
100% UNCUT Voiceover (each scene dynamically sized to exact decoded TTS length + breathing room),
100% Real Field Videos (including 2026-12-19 Sungai Skudai Live Recording & New Clips),
100% Real Photos, and 100% Verified FYP Data (Zero AI-generated fake scenes).

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Real_Evidence_Master_4K.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Real_Evidence_Master_4K.srt
  - C:\\Users\\Hong Yik\\Desktop\\SmartRiver_Command_Real_Evidence_Master_4K.mp4
"""
from __future__ import annotations

import asyncio
import math
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_mcp_autocapture_4k_ad as base_fx
from build_drama_commercial_4k import (
    make_drama_subtitle_pill,
    master_drama_14lufs,
)
from build_mcp_autocapture_4k_ad import (
    BeatSpec,
    FPS,
    H,
    SR,
    W,
    _load,
    apply_directional_scrim,
    blend_rgba_onto_bgr,
    cinema_grade,
    cover_resize,
    ease_out_cubic,
    font,
    make_bezel_frame,
    make_obsidian_bg,
    make_text_layer,
    pil_to_rgba_np,
    read_video_frames,
)

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
CAP_DIR = SRC_DIR / "assets" / "captures"
REAL_DIR = SRC_DIR / "RealProduct_Evidence_Assets"
UPD_DIR = SRC_DIR / "FYP_Report_Updates"
SCRATCH = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch")
ML_RUN = Path(r"C:\Users\Hong Yik\.gemini\antigravity\scratch\smartriver-command\ml\runs\smartriver_v2")
SUC_LOGO = SCRATCH / "fyp_docx_media" / "image1.png"
USER_CIRCUIT = SCRATCH / "user_circuit_rev5.png"

VO_CACHE = SCRATCH / "real_evidence_master_vo_v2_uncut"
OUT_MP4 = SRC_DIR / "SmartRiver_Command_Real_Evidence_Master_1080p.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_Command_Real_Evidence_Master_1080p.srt"
OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_Real_Evidence_Master_1080p.mp4")

NARRATOR_VOICE = "en-US-AndrewNeural"


def format_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: list[tuple[float, float, str, str]], out_path: Path) -> None:
    parts = []
    for idx, (s0, s1, _spk, txt) in enumerate(cues, 1):
        parts.append(f"{idx}\n{format_srt_ts(s0)} --> {format_srt_ts(s1)}\n{txt}\n")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def decode_full_uncut_stereo(ffmpeg_exe: str, audio_path: Path, tmp_dir: Path, tag: str) -> np.ndarray:
    """Decode audio to 44.1kHz stereo float64 at 100% FULL natural duration — ZERO truncation."""
    wav_p = tmp_dir / f"{tag}_full.wav"
    cmd = [
        ffmpeg_exe, "-y", "-i", str(audio_path),
        "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le",
        str(wav_p),
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0 or not wav_p.exists():
        raise RuntimeError(f"Failed decoding {audio_path}: {res.stderr.decode(errors='ignore')[-400:]}")
    with wave.open(str(wav_p), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    stereo = arr.reshape(-1, 2)
    # Trim only true leading/trailing dead silence (< 0.002) while keeping 0.12s natural tail
    mag = np.max(np.abs(stereo), axis=1)
    nz = np.where(mag > 0.0025)[0]
    if len(nz) > 0:
        i0 = max(0, int(nz[0]) - int(0.04 * SR))
        i1 = min(len(stereo), int(nz[-1]) + int(0.18 * SR))
        stereo = stereo[i0:i1]
    # Gentle 15ms fade-in/out to prevent clicks
    fade = min(int(0.015 * SR), len(stereo) // 4)
    if fade > 2:
        r = np.linspace(0.0, 1.0, fade)[:, None]
        stereo[:fade] *= r
        stereo[-fade:] *= r[::-1]
    return stereo


def build_uncut_narrator_and_timeline(
    scene_specs: list[tuple[str, str, str, str, str, float, float]],
    ffmpeg_exe: str,
    tmp_dir: Path,
) -> tuple[list[BeatSpec], np.ndarray, list[tuple[float, float, str, str]], float]:
    """
    Audio-first builder:
    1) Synthesizes every narration MP3 at natural rate (never truncated).
    2) Decodes full stereo waveform and measures exact spoken duration.
    3) Computes every scene's [t0, t1] dynamically = lead_in + exact_speech + tail_pad,
       rounded to exact 24fps integer frame counts.
    """
    import edge_tts

    VO_CACHE.mkdir(parents=True, exist_ok=True)

    async def _gen(text: str, rate: str, pitch: str, out_p: Path) -> None:
        comm = edge_tts.Communicate(text, voice=NARRATOR_VOICE, rate=rate, pitch=pitch)
        await comm.save(str(out_p))

    clips: list[np.ndarray] = []
    for idx, (sid, _title, _micro, text, rate, _lead, _tail) in enumerate(scene_specs):
        mp3_p = VO_CACHE / f"vo_{idx:02d}_{sid}.mp3"
        pitch = "-2Hz" if idx == len(scene_specs) - 1 else "-1Hz"
        if not (mp3_p.exists() and mp3_p.stat().st_size > 1500):
            for attempt in range(1, 4):
                try:
                    asyncio.run(_gen(text, rate, pitch, mp3_p))
                    break
                except Exception as exc:
                    print(f"    TTS retry {attempt}/3 ({sid}: {exc})...")
                    time.sleep(1.5 * attempt)
        if not (mp3_p.exists() and mp3_p.stat().st_size > 1500):
            raise RuntimeError(f"Failed generating TTS for {sid}")
        clip = decode_full_uncut_stereo(ffmpeg_exe, mp3_p, tmp_dir, f"vo_{idx:02d}_{sid}")
        clips.append(clip)

    beats: list[BeatSpec] = []
    cues_info: list[tuple[float, float, np.ndarray, str]] = []
    cursor_frames = 0

    for idx, ((sid, title, micro, text, _rate, lead_in, tail_pad), clip) in enumerate(zip(scene_specs, clips)):
        clip_dur = len(clip) / SR
        scene_min_s = lead_in + clip_dur + tail_pad
        # Snap scene length UP to an exact integer frame count @ 24fps
        nf = int(math.ceil(scene_min_s * FPS))
        t0 = cursor_frames / FPS
        t1 = (cursor_frames + nf) / FPS
        sp_start = t0 + lead_in
        sp_end = sp_start + clip_dur
        assert sp_end <= t1 - 0.35, f"Scene {sid} would clip audio: {sp_end:.2f} > {t1:.2f}"
        beats.append(BeatSpec(sid, t0, t1, title, micro))
        cues_info.append((sp_start, sp_end, clip, text))
        print(f"    Scene {idx+1:02d} [{sid}]: {t0:6.2f}s..{t1:6.2f}s ({t1-t0:5.2f}s) | VO={clip_dur:5.2f}s UNCUT OK")
        cursor_frames += nf

    total_sec = cursor_frames / FPS
    n_samples = int(round(total_sec * SR))
    voice_track = np.zeros((n_samples, 2), dtype=np.float64)
    cues: list[tuple[float, float, str, str]] = []
    total_words = 0
    total_speech_s = 0.0

    for sp_start, sp_end, clip, text in cues_info:
        i0 = int(round(sp_start * SR))
        i1 = i0 + len(clip)
        assert i1 <= n_samples, f"Audio overflow: {i1} > {n_samples}"
        voice_track[i0:i1] += clip
        cues.append((sp_start, sp_end, "NARRATOR", text))
        total_words += len(text.split())
        total_speech_s += len(clip) / SR

    print(f"    VERIFIED 100% UNCUT VO: {total_words} words over {total_speech_s:.2f}s ({total_words/total_speech_s*60:.1f} WPM) | Total Video = {total_sec:.2f}s ({cursor_frames} frames)")
    return beats, voice_track, cues, total_sec


def synthesize_documentary_score(total_sec: float, scene_cuts: list[float]) -> np.ndarray:
    """Lush, calm 72 BPM felt-piano & ambient pad spanning the FULL dynamic duration with soft scene transitions."""
    n_samples = int(round(total_sec * SR))
    t = np.linspace(0.0, total_sec, n_samples, endpoint=False)
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)
    rng = np.random.default_rng(2026)

    bpm = 72.0
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 246.94, 293.66, 329.63],  # Am9
        [87.31, 130.81, 164.81, 196.00, 220.00],   # Fmaj9
        [98.00, 146.83, 196.00, 246.94, 329.63],   # G6sus4
    ]
    mel_offsets = [1.5 * beat_s, 2.5 * beat_s, 3.5 * beat_s]
    mel_idx = [4, 3, 2]

    num_bars = int(math.ceil(total_sec / bar_s))
    for ci in range(num_bars):
        b_start = ci * bar_s
        c_freqs = chords[ci % len(chords)]
        i0 = int(round(b_start * SR))
        i1 = min(n_samples, int(round((ci + 1) * bar_s * SR)))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - b_start
        env_pad = np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.55
        sig_l = np.zeros_like(seg_t)
        sig_r = np.zeros_like(seg_t)
        for fi, f in enumerate(c_freqs):
            w = 0.13 / (1.0 + fi * 0.24)
            sig_l += w * np.sin(2.0 * np.pi * (f - 0.12) * seg_t + fi * 0.7)
            sig_r += w * np.sin(2.0 * np.pi * (f + 0.12) * seg_t + fi * 1.1)
        bass = 0.16 * np.sin(2.0 * np.pi * (c_freqs[0] * 0.5) * seg_t) * (np.sin(np.pi * np.clip(seg_t / bar_s, 0.0, 1.0)) ** 0.45)
        left[i0:i1] += sig_l * env_pad + bass
        right[i0:i1] += sig_r * env_pad + bass

        # Felt piano chords on beat 1 & beat 3
        for beat_off, vel in [(0.0, 0.92), (2.0 * beat_s, 0.58)]:
            p0 = int(round((b_start + beat_off) * SR))
            p1 = min(n_samples, p0 + int(round(2.3 * SR)))
            if p1 <= p0:
                continue
            dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
            att = 1.0 - np.exp(-dt * 40.0)
            cl = np.zeros_like(dt)
            cr = np.zeros_like(dt)
            for fi, f in enumerate(c_freqs):
                nd = np.maximum(0.0, dt - fi * 0.018)
                n_env = np.where(dt >= fi * 0.018, (1.0 - np.exp(-nd * 45.0)) * np.exp(-nd * 1.6), 0.0)
                tone = (0.14 * np.sin(2.0 * np.pi * f * nd) + 0.03 * np.sin(2.0 * np.pi * (f * 2.0) * nd) * np.exp(-nd * 3.0)) * n_env
                cl += tone * (1.0 - 0.10 * ((fi % 2) * 2 - 1)) * vel
                cr += tone * (1.0 + 0.10 * ((fi % 2) * 2 - 1)) * vel
            left[p0:p1] += cl * att * 0.85
            right[p0:p1] += cr * att * 0.85

        # Gentle high melody droplets (stop 5s before end for clean resolution)
        if 3.0 <= b_start <= total_sec - 5.5:
            for mi, (moff, nidx) in enumerate(zip(mel_offsets, mel_idx)):
                et = b_start + moff
                if et > total_sec - 5.0:
                    continue
                p0 = int(round(et * SR))
                p1 = min(n_samples, p0 + int(1.5 * SR))
                if p1 <= p0:
                    continue
                dt = np.linspace(0.0, (p1 - p0) / SR, p1 - p0, endpoint=False)
                nf = c_freqs[nidx % len(c_freqs)] * 2.0
                env_m = (1.0 - np.exp(-dt * 50.0)) * np.exp(-dt * 2.4)
                m_tone = 0.085 * np.sin(2.0 * np.pi * nf * dt) * env_m
                left[p0:p1] += m_tone * (0.90 if mi % 2 == 0 else 1.10)
                right[p0:p1] += m_tone * (1.10 if mi % 2 == 0 else 0.90)

    # Soft breath whooshes aligned to exact dynamic scene cuts
    for ws in scene_cuts:
        w_len = int(0.42 * SR)
        i0 = max(0, int(round((ws - 0.30) * SR)))
        i1 = min(n_samples, i0 + w_len)
        if i1 > i0 + 20:
            dt = np.linspace(0.0, 1.0, i1 - i0, endpoint=False)
            env = np.sin(np.pi * dt) ** 1.8
            sw = np.convolve(rng.standard_normal(i1 - i0), np.ones(14) / 14.0, mode="same") * 0.022 * env
            left[i0:i1] += sw
            right[i0:i1] += sw

    # Final resonant triad glass chime 2.2s before the end
    c0 = max(0, int(round((total_sec - 2.6) * SR)))
    c_len = n_samples - c0
    if c_len > 100:
        dt = np.linspace(0.0, c_len / SR, c_len, endpoint=False)
        chime = (
            0.10 * np.sin(2.0 * np.pi * 523.25 * dt)
            + 0.08 * np.sin(2.0 * np.pi * 659.25 * dt)
            + 0.07 * np.sin(2.0 * np.pi * 783.99 * dt)
        ) * (1.0 - np.exp(-dt * 40.0)) * np.exp(-dt * 1.4)
        left[c0:] += chime
        right[c0:] += chime

    # Smooth fade-in (1.0s) and fade-out (2.2s)
    fade_in = np.clip(t / 1.0, 0.0, 1.0)
    fade_out = np.clip((total_sec - t) / 2.2, 0.0, 1.0)
    env_all = fade_in * fade_out
    stereo = np.stack([left * env_all, right * env_all], axis=1)
    peak = float(np.max(np.abs(stereo))) + 1e-9
    return stereo * (0.42 / peak)


def mask_rec19_frame(fr: np.ndarray) -> np.ndarray:
    h, w = fr.shape[:2]
    crop = fr[int(h * 0.105) : int(h * 0.955), int(w * 0.015) : int(w * 0.985)].copy()
    ch, cw = crop.shape[:2]
    rx0, ry0 = int(cw * 0.042), int(ch * 0.478)
    rx1, ry1 = int(cw * 0.34), int(ch * 0.506)
    cv2.rectangle(crop, (rx0, ry0), (rx1, ry1), (255, 255, 255), -1)
    cv2.putText(
        crop,
        "rtsp://secured-4g-tunnel/stream2 (Encrypted)",
        (rx0 + 4, ry1 - 6),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (110, 128, 145),
        1,
        cv2.LINE_AA,
    )
    return crop


def make_scene_header(title: str, eyebrow: str, accent=(45, 212, 191, 255)) -> np.ndarray:
    def _draw(d: ImageDraw.ImageDraw, _im: Image.Image) -> None:
        d.rounded_rectangle((96, 46, 96 + 440, 82), radius=18, fill=(15, 36, 48, 220), outline=accent, width=2)
        d.text((116, 64), eyebrow, font=font(16, True), fill=accent, anchor="lm")
        d.text((96, 98), title, font=font(42, True), fill=(248, 250, 252, 255))

    return make_text_layer(W, H, _draw)


def make_pill_badge(label: str, sub: str = "", accent=(45, 212, 191, 255), w: int = 430, h: int = 92) -> np.ndarray:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=(14, 24, 34, 232), outline=(255, 255, 255, 42), width=1)
    d.rounded_rectangle((0, 14, 7, h - 14), radius=3, fill=accent)
    if sub:
        d.text((26, 20), label, font=font(24, True), fill=(248, 250, 252, 255))
        d.text((26, 54), sub, font=font(16, False), fill=(186, 204, 220, 255))
    else:
        d.text((26, h // 2), label, font=font(22, True), fill=(248, 250, 252, 255), anchor="lm")
    return pil_to_rgba_np(im)


def make_kpi_card(num: str, label: str, sub: str, accent=(45, 212, 191, 255), w: int = 385, h: int = 165) -> np.ndarray:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=20, fill=(14, 26, 38, 236), outline=(255, 255, 255, 45), width=1)
    d.rounded_rectangle((18, 12, w - 18, 18), radius=3, fill=accent)
    d.text((w // 2, 66), num, font=font(46, True), fill=accent, anchor="mm")
    d.text((w // 2, 114), label, font=font(20, True), fill=(248, 250, 252, 255), anchor="mm")
    d.text((w // 2, 142), sub, font=font(14, False), fill=(168, 192, 210, 255), anchor="mm")
    return pil_to_rgba_np(im)


def make_fast_video_shell(tw: int, th: int, caption: str = "", border_col=(45, 212, 191, 225)) -> tuple[np.ndarray, int, int, int, int]:
    """Precompute bezel frame once; return (rgba_shell, inner_x, inner_y, inner_w, inner_h) for instant BGR blit."""
    pad = 10
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, tw - 1, th - 1), radius=20, fill=(14, 22, 32, 245), outline=border_col, width=2)
    cap_h = 34 if caption else 0
    if caption:
        d.text((tw // 2, th - 19), caption, font=font(17, True), fill=(226, 232, 240, 255), anchor="mm")
    return pil_to_rgba_np(im), pad, pad, tw - pad * 2, th - pad * 2 - cap_h


def read_video_resized(path: Path, t_start: float, duration: float, out_count: int, tw: int, th: int, cover: bool = True) -> list[np.ndarray]:
    """Read video clip and immediately resize each sampled frame to (tw, th) to keep RAM < 100 MB."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    s_idx = min(total - 1, max(0, int(round(t_start * fps))))
    e_idx = min(total - 1, max(s_idx + 1, int(round((t_start + duration) * fps))))
    span = max(1, e_idx - s_idx)
    # Sample at most 120 unique frames per clip (still silky 10-24fps motion) to cut decode/RAM 4x
    cap.set(cv2.CAP_PROP_POS_FRAMES, s_idx)
    raw_seq: list[np.ndarray] = []
    step = max(1, span // 140)
    idx = 0
    for _ in range(span + 1):
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        if idx % step == 0:
            if cover:
                raw_seq.append(cover_resize(fr, tw, th))
            else:
                sh, sw = fr.shape[:2]
                sc = min(tw / sw, th / sh)
                nw, nh = max(1, int(round(sw * sc))), max(1, int(round(sh * sc)))
                rs = cv2.resize(fr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LINEAR)
                box_im = np.full((th, tw, 3), (248, 250, 252), dtype=np.uint8)
                oy, ox = (th - nh) // 2, (tw - nw) // 2
                box_im[oy : oy + nh, ox : ox + nw] = rs
                raw_seq.append(box_im)
        idx += 1
    cap.release()
    if not raw_seq:
        raw_seq = [np.zeros((th, tw, 3), dtype=np.uint8)]
    return [raw_seq[min(len(raw_seq) - 1, int((i / max(1, out_count)) * len(raw_seq)))] for i in range(out_count)]


def build_suc_logo_rgba(target_w: int = 290) -> np.ndarray:
    im = Image.open(SUC_LOGO).convert("RGBA")
    iw, ih = im.size
    th = int(round(target_w * ih / iw))
    rs = im.resize((target_w, th), Image.Resampling.LANCZOS)
    pad = 16
    card = Image.new("RGBA", (target_w + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, card.width - 1, card.height - 1), radius=18, fill=(255, 255, 255, 245))
    card.paste(rs, (pad, pad), rs)
    return pil_to_rgba_np(card)


def main() -> None:
    print("Building SmartRiver Command — Audio-First UNCUT 4K Real-Evidence Master...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    base_fx.SAFE_X0 = 96

    # (id, title, microcopy, narration_text, rate, lead_in_s, tail_pad_s)
    scene_specs = [
        ("s01_hook", "Hook · Johor River Reality", "Manual tests take 5 days.",
         "Traditional river lab tests take up to five days. By the time results return, pollution has already flowed downstream.",
         "-6%", 0.45, 0.75),
        ("s02_reveal", "Reveal · SmartRiver Command", "Contactless. Solar. Real-time.",
         "Meet SmartRiver Command — a contactless, solar-powered river surveillance system engineered for real-time predictive action.",
         "-6%", 0.45, 0.80),
        ("s03_hardware", "Real Hardware · Zero Contact", "18V Solar · ESP32 · 4G CCTV",
         "Mounted safely above the water, an eighteen-volt solar array powers our ESP32 microcontroller, gas, dust, and climate sensors, plus a four-G dome camera — with zero probe corrosion.",
         "-5%", 0.45, 0.80),
        ("s04_circuit_erd", "Engineering · Circuit & ERD", "Rev 5.0 Schematic & 8 Tables",
         "Every wire and database table is engineered end to end — from RC-filtered optical dust sensing and nine-volt regulation, to eight normalized tables in Supabase PostgreSQL.",
         "-5%", 0.45, 0.80),
        ("s05_live_ai", "Live Capture · Sungai Skudai", "4/4 Online · Live YOLO11n",
         "Here is the real system running live at Sungai Skudai. All four hardware modules stream online while our fine-tuned YOLO eleven model tracks actual floating debris inside the live camera feed.",
         "-5%", 0.45, 0.85),
        ("s06_debris_mobile", "Real Debris & Live Charts", "Gas PPM & Risk Index Curves",
         "As floating waste and elevated gas levels reach the riverbank, live gas history and risk curves update across both HQ desktop and field worker mobile apps instantly.",
         "-5%", 0.45, 0.80),
        ("s07_ai_proof", "Verified Benchmark · AI v2.0", "97.43% mAP@50 · 0.0% Murky",
         "Verified on unseen validation frames, SmartRiver AI achieved ninety-seven point four three percent accuracy, twenty-eight milliseconds per frame, and zero false-murky alarms.",
         "-5%", 0.45, 0.80),
        ("s08_geofence_lock", "Security · 100m Geofence", "GPS Drift Safe · 60s PIN",
         "Field security unites hardware and software. A one-hundred-meter Haversine geofence absorbs real bridge GPS drift while blocking off-site check-ins, revealing the padlock PIN for sixty seconds only.",
         "-5%", 0.45, 0.80),
        ("s09_two_rivers", "Field Proof · 2 Johor Rivers", "Sungai Johor & Sungai Skudai",
         "Every feature was field-verified across two real Johor rivers — from Kota Tinggi Bridge on Sungai Johor to live GPS relocation and debris alerts on Sungai Skudai.",
         "-5%", 0.45, 0.80),
        ("s10_audit_report", "Compliance · Audit & PDF", "SHA-256 Chain & Photo Proof",
         "Every alert, check-in, and spare part is sealed in a SHA-256 audit ledger and exported into a printable compliance report with real CCTV and site photos.",
         "-5%", 0.45, 0.90),
        ("s11_closing", "Closing · Real Impact", "SmartRiver Command",
         "SmartRiver Command. Real hardware. Real rivers. Real data. Turning passive river sampling into predictive action.",
         "-8%", 0.70, 1.50),
    ]

    # Load verified real photos & evidence assets
    p_solcam12 = _load(SRC_DIR / "photo_12_2026-12-19_12-36-58.jpg")
    p_debris4 = _load(SRC_DIR / "photo_4_2026-12-19_12-36-58.jpg")
    p_mob5 = _load(SRC_DIR / "photo_5_2026-12-19_12-36-58.jpg")
    p_mob6 = _load(SRC_DIR / "photo_6_2026-12-19_12-36-58.jpg")
    p_mob7 = _load(SRC_DIR / "photo_7_2026-12-19_12-36-58.jpg")
    p_skudai29 = _load(SRC_DIR / "photo_29_2026-12-19_12-36-59.jpg")

    img_circuit = _load(USER_CIRCUIT)
    img_erd = _load(UPD_DIR / "01_SmartRiver_ERD_Diagram.png")
    img_pr = _load(ML_RUN / "BoxPR_curve.png")
    img_hq_map = _load(REAL_DIR / "real_15_hq_map.png")
    img_vault = _load(REAL_DIR / "real_16_worker_vault.png")
    img_ev_johor = _load(UPD_DIR / "05_Evidence_Sungai_Johor_Kota_Tinggi.png")
    img_ev_skudai = _load(UPD_DIR / "06_Evidence_Sungai_Skudai_Data_Capture.png")
    img_audit = _load(CAP_DIR / "05_audit_log.png")
    img_report = _load(CAP_DIR / "08_reports.png")
    suc_rgba = build_suc_logo_rgba(290)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/4] Synthesizing & measuring 100% UNCUT voiceover timeline...")
        beats, voice_track, cues, total_sec = build_uncut_narrator_and_timeline(scene_specs, ffmpeg_exe, tmp)
        write_srt(cues, OUT_SRT)

        print("  [Audio 2/4] Synthesizing synced 72 BPM felt-piano score & mastering to -14 LUFS...")
        scene_cuts = [b.t0 for b in beats[1:]]
        bgm = synthesize_documentary_score(total_sec, scene_cuts)
        master_wav = master_drama_14lufs(ffmpeg_exe, bgm, voice_track, cues, total_sec, tmp)

        nf_list = [int(round((b.t1 - b.t0) * FPS)) for b in beats]
        sub_overlays = []
        for s0_t, s1_t, _spk, txt in cues:
            rgba, sx, sy = make_drama_subtitle_pill("NARRATOR", txt)
            sub_overlays.append((s0_t, s1_t, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)

        total_frames = sum(nf_list)
        print(f"  [Video 3/3] Streaming {total_frames} frames (lazy per-scene decode) -> Full HD (1920x1080 @ 24fps)...")
        ff_log = tmp / "ffmpeg_real_ev_uncut_1080p.log"
        cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
        ]

        prev_tail: np.ndarray | None = None
        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None
            try:
                for bidx, b in enumerate(beats):
                    nf = nf_list[bidx]
                    print(f"    -> Rendering Scene {bidx+1:02d}/11 ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    # 0. HOOK
                    if bidx == 0:
                        nf0_a = nf // 2
                        nf0_b = nf - nf0_a
                        v_a = read_video_resized(SRC_DIR / "IMG_9114.mp4", 0.0, 3.5, nf0_a, W, H, cover=True)
                        v_b = read_video_resized(SRC_DIR / "IMG_9078.mp4", 0.5, 5.5, nf0_b, W, H, cover=True)
                        txt_ov = make_text_layer(W, H, lambda d, _im: (
                            d.rounded_rectangle((96, 260, 465, 302), radius=20, fill=(190, 40, 45, 225)),
                            d.text((280, 281), "JOHOR RIVER FIELD REALITY", font=font(16, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((96, 326), "Lab tests take 5 days.", font=font(64, True), fill=(255, 255, 255, 255)),
                            d.text((96, 404), "Pollution flows in minutes.", font=font(44, False), fill=(253, 224, 71, 255)),
                            d.text((96, 474), "Source: Innovation World (2023) · Delauney et al. (2010)", font=font(18, False), fill=(203, 213, 225, 255)),
                        ))
                        for i in range(nf):
                            src_fr = v_a[i] if i < nf0_a else v_b[i - nf0_a]
                            fr = apply_directional_scrim(src_fr.copy(), mode="left", strength=0.76)
                            op = ease_out_cubic(min(1.0, i / 14.0))
                            blend_rgba_onto_bgr(fr, txt_ov, y=int(round(12 * (1 - op))), opacity=op)
                            frames.append(fr)

                    # 1. REVEAL
                    elif bidx == 1:
                        nf1_a = int(nf * 0.56)
                        v_br = read_video_resized(SRC_DIR / "IMG_8878.mp4", 0.4, 6.0, nf1_a, W, H, cover=True)
                        txt_ov = make_text_layer(W, H, lambda d, _im: (
                            d.text((96, 325), "SmartRiver Command", font=font(68, True), fill=(255, 255, 255, 255)),
                            d.text((96, 412), "Contactless IoT · AI Vision · Predictive Action", font=font(30, True), fill=(94, 234, 212, 255)),
                            d.text((96, 466), "A Smart River Surveillance Dashboard Utilizing AI Image Processing", font=font(20, False), fill=(226, 232, 240, 255)),
                            d.text((96, 496), "and IoT Gas Sensors for Predictive Action · CSIS3003 / CSIS3103", font=font(20, False), fill=(226, 232, 240, 255)),
                        ))
                        for i in range(nf):
                            if i < nf1_a:
                                raw = v_br[i].copy()
                            else:
                                p = (i - nf1_a) / max(1, nf - nf1_a)
                                raw = cover_resize(p_solcam12, W, H, zoom=1.02 + 0.05 * p, pan_x=0.14 * p)
                            fr = apply_directional_scrim(raw, mode="left", strength=0.78)
                            op = ease_out_cubic(min(1.0, i / 14.0))
                            blend_rgba_onto_bgr(fr, suc_rgba, x=96, y=155, opacity=op)
                            blend_rgba_onto_bgr(fr, txt_ov, y=int(round(10 * (1 - op))), opacity=op)
                            frames.append(fr)

                    # 2. REAL HARDWARE
                    elif bidx == 2:
                        hdr = make_scene_header("Contactless Solar Hardware", "REAL HARDWARE · ZERO WATER CONTACT")
                        b1 = make_pill_badge("18V Solar + 12V 7.2Ah SLA", "PWM charge controller · off-grid power", (45, 212, 191, 255), 520, 102)
                        b2 = make_pill_badge("ESP32S-CP2102 (38-Pin)", "MQ-2 Gas · Sharp Dust · DHT11", (14, 165, 233, 255), 520, 102)
                        b3 = make_pill_badge("4G RTSP Dome Camera", "LM2596 12V→9V buck · live stream", (245, 158, 11, 255), 520, 102)
                        b4 = make_pill_badge("Zero Submerged Probes", "Eliminates acid corrosion & biofouling", (16, 185, 129, 255), 520, 102)
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, b1, 1300, 210)
                        blend_rgba_onto_bgr(base, b2, 1300, 342)
                        blend_rgba_onto_bgr(base, b3, 1300, 474)
                        blend_rgba_onto_bgr(base, b4, 1300, 606)
                        sh_l, lx, ly, lw, lh = make_fast_video_shell(560, 700, "4G Dome CCTV + 18V Solar Panel")
                        sh_m, mx, my, mw, mh = make_fast_video_shell(560, 700, "Live 12.6V Controller + ESP32 Wiring")
                        blend_rgba_onto_bgr(base, sh_l, 96, 185)
                        blend_rgba_onto_bgr(base, sh_m, 692, 185)
                        v_cam = read_video_resized(SRC_DIR / "IMG_9088.mp4", 0.1, 4.0, nf, lw, lh, cover=True)
                        v_box = read_video_resized(SRC_DIR / "IMG_8868.mp4", 1.5, 11.5, nf, mw, mh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[185 + ly : 185 + ly + lh, 96 + lx : 96 + lx + lw] = v_cam[i]
                            fr[185 + my : 185 + my + mh, 692 + mx : 692 + mx + mw] = v_box[i]
                            frames.append(fr)

                    # 3. CIRCUIT & ERD
                    elif bidx == 3:
                        hdr1 = make_scene_header("Rev 5.0 Production Circuit Schematic", "HARDWARE ARCHITECTURE · ESP32S-CP2102")
                        hdr2 = make_scene_header("8 Normalized Supabase Tables (ERD)", "DATABASE DESIGN · POSTGRESQL 17.1")
                        bez_cir = make_bezel_frame(img_circuit, 1660, 735, radius=20, bezel_pad=12, cover=False, caption="DHT11 (GPIO4) · MQ-2 (GPIO34/27) · Sharp Dust + 150Ω/220µF (GPIO13/35)")
                        bez_erd = make_bezel_frame(img_erd, 1660, 735, radius=20, bezel_pad=12, cover=False, caption="Sensors · Work Orders & Rondas · HQ/Toolbox Inventory · RBAC & SHA-256 Audit")
                        fr_c = obs_bg.copy()
                        blend_rgba_onto_bgr(fr_c, hdr1, 0, 0)
                        blend_rgba_onto_bgr(fr_c, bez_cir, (W - bez_cir.shape[1]) // 2, 178)
                        fr_e = obs_bg.copy()
                        blend_rgba_onto_bgr(fr_e, hdr2, 0, 0)
                        blend_rgba_onto_bgr(fr_e, bez_erd, (W - bez_erd.shape[1]) // 2, 178)
                        half = nf // 2
                        frames = [fr_c] * half + [fr_e] * (nf - half)

                    # 4. LIVE AI RECORDING (2026-12-19)
                    elif bidx == 4:
                        hdr = make_scene_header("Live AI Surveillance at Sungai Skudai", "REAL LIVE RECORDING · 2026-12-19 · 4/4 ONLINE")
                        live_tag = make_text_layer(W, H, lambda d, _im: (
                            d.rounded_rectangle((1460, 52, 1824, 96), radius=22, fill=(16, 185, 129, 235)),
                            d.ellipse((1480, 66, 1496, 82), fill=(255, 255, 255, 255)),
                            d.text((1656, 74), "LIVE · YOLO11n TRACKING", font=font(17, True), fill=(6, 16, 22, 255), anchor="mm"),
                        ))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, live_tag, 0, 0)
                        sh_rec, rx, ry, rw, rh = make_fast_video_shell(1720, 765, border_col=(45, 212, 191, 240))
                        bx0 = (W - 1720) // 2
                        blend_rgba_onto_bgr(base, sh_rec, bx0, 168)
                        rec_dur = min(14.0, b.t1 - b.t0)
                        rec_clip_p = tmp / "rec19_cut.mp4"
                        subprocess.run([
                            ffmpeg_exe, "-y", "-ss", "30.0", "-t", f"{rec_dur:.2f}",
                            "-i", str(SRC_DIR / "Recording 2026-12-19 080515.mp4"),
                            "-an", "-r", "12", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16",
                            str(rec_clip_p),
                        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        v_rec_raw = read_video_frames(rec_clip_p, 0.0, rec_dur, nf)
                        for i in range(nf):
                            fr = base.copy()
                            masked = mask_rec19_frame(v_rec_raw[i])
                            sh_m_h, sh_m_w = masked.shape[:2]
                            sc = min(rw / sh_m_w, rh / sh_m_h)
                            nw, nh = int(round(sh_m_w * sc)), int(round(sh_m_h * sc))
                            rs = cv2.resize(masked, (nw, nh), interpolation=cv2.INTER_AREA)
                            oy, ox = 168 + ry + (rh - nh) // 2, bx0 + rx + (rw - nw) // 2
                            fr[168 + ry : 168 + ry + rh, bx0 + rx : bx0 + rx + rw] = (248, 250, 252)
                            fr[oy : oy + nh, ox : ox + nw] = rs
                            frames.append(fr)

                    # 5. FLOATING DEBRIS + LIVE MOBILE GRAPHS
                    elif bidx == 5:
                        hdr = make_scene_header("Real River Debris & Live Telemetry Curves", "FIELD CAPTURE + LIVE MOBILE APP")
                        bez_m5 = make_bezel_frame(p_mob5, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Live CCTV")
                        bez_m6 = make_bezel_frame(p_mob6, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Gas (ppm)")
                        bez_m7 = make_bezel_frame(p_mob7, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Risk (%) Spike", border_col=(245, 158, 11, 240))
                        bez_deb = make_bezel_frame(p_debris4, 340, 235, radius=14, bezel_pad=6, cover=True, caption="Floating Plastic Evidence")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_m5, 815, 195)
                        blend_rgba_onto_bgr(base, bez_m6, 1160, 195)
                        blend_rgba_onto_bgr(base, bez_m7, 1505, 195)
                        sh_d, dx, dy, dw, dh = make_fast_video_shell(680, 680, "Live Sungai Skudai Debris Drift")
                        blend_rgba_onto_bgr(base, sh_d, 96, 195)
                        v_deb = read_video_resized(SRC_DIR / "IMG_9075.mp4", 0.4, 9.2, nf, dw, dh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[195 + dy : 195 + dy + dh, 96 + dx : 96 + dx + dw] = v_deb[i]
                            blend_rgba_onto_bgr(fr, bez_deb, 420, 610)
                            frames.append(fr)

                    # 6. VERIFIED AI BENCHMARK & PR CURVE
                    elif bidx == 6:
                        hdr = make_scene_header("Verified AI Model Benchmark", "SMARTRIVER-AI V2.0 · EMPIRICAL PROOF")
                        kpis = [
                            ("97.43%", "mAP@50 Accuracy", "person 0.995 · debris 0.953", (45, 212, 191, 255)),
                            ("94.5%", "Precision", "Low false-positive rate", (56, 189, 248, 255)),
                            ("96.92%", "Recall", "Catches real river targets", (16, 185, 129, 255)),
                            ("28.28 ms", "Inference Speed", "Down from 35.96 ms", (245, 158, 11, 255)),
                            ("0.0%", "False-Murky Rate", "173 CIE-Lab river samples", (52, 211, 153, 255)),
                            ("456 / 48", "Train / Val Split", "Includes 175 hard negatives", (148, 163, 184, 255)),
                        ]
                        bez_pr = make_bezel_frame(img_pr, 910, 695, radius=20, bezel_pad=12, cover=False, caption="Ultralytics BoxPR_curve.png · All Classes 0.974 mAP@0.5")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_pr, 915, 190)
                        for idx_k, (kn, kl, ks, kc) in enumerate(kpis):
                            row, col = divmod(idx_k, 2)
                            kc_rgba = make_kpi_card(kn, kl, ks, kc, 385, 215)
                            blend_rgba_onto_bgr(base, kc_rgba, 96 + col * 405, 190 + row * 238)
                        frames = [base] * nf

                    # 7. 100M GEOFENCE & PADLOCK VAULT
                    elif bidx == 7:
                        hdr = make_scene_header("100 m Geofence & Padlock Vault", "PHYSICAL + SOFTWARE SECURITY")
                        bez_map = make_bezel_frame(img_hq_map, 675, 440, radius=18, bezel_pad=10, cover=False, caption="Leaflet Live Map: 21 m At Box vs 16,823 m Outside")
                        bez_vlt = make_bezel_frame(img_vault, 340, 700, radius=22, bezel_pad=10, cover=False, caption="At Box (33 m) · 60s PIN", border_col=(245, 158, 11, 240))
                        rule_card = make_pill_badge("≤ 100 m Haversine Rule", "Absorbs ±5–50 m bridge GPS drift · Blocks fake check-ins", (45, 212, 191, 255), 675, 112)
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_map, 775, 185)
                        blend_rgba_onto_bgr(base, rule_card, 775, 650)
                        blend_rgba_onto_bgr(base, bez_vlt, 1485, 185)
                        sh_lk, lkx, lky, lkw, lkh = make_fast_video_shell(645, 700, "IP65 Enclosure + Steel Strap + 3-Dial Padlock")
                        blend_rgba_onto_bgr(base, sh_lk, 96, 185)
                        v_lk = read_video_resized(SRC_DIR / "IMG_9086.mp4", 0.2, 6.3, nf, lkw, lkh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[185 + lky : 185 + lky + lkh, 96 + lkx : 96 + lkx + lkw] = v_lk[i]
                            frames.append(fr)

                    # 8. TWO-RIVER FIELD PROOF
                    elif bidx == 8:
                        hdr = make_scene_header("Field-Verified Across 2 Johor Rivers", "REAL DEPLOYMENT EVIDENCE")
                        bez_j = make_bezel_frame(img_ev_johor, 535, 345, radius=16, bezel_pad=8, cover=False, caption="Site A · Sungai Johor (Kota Tinggi Bridge)")
                        bez_s = make_bezel_frame(img_ev_skudai, 535, 345, radius=16, bezel_pad=8, cover=False, caption="Site B · Sungai Skudai (1.53429°N, 103.68179°E)")
                        bez_mbjb = make_bezel_frame(p_skudai29, 535, 215, radius=16, bezel_pad=6, cover=True, caption="Sungai Skudai · MBJB Landmark")
                        b_loc = make_pill_badge("2 Real Johor Rivers", "Solar box · 100 m GPS relocate · Live YOLO alerts", (45, 212, 191, 255), 590, 195)
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_j, 1290, 180)
                        blend_rgba_onto_bgr(base, bez_s, 1290, 548)
                        blend_rgba_onto_bgr(base, bez_mbjb, 718, 678)
                        blend_rgba_onto_bgr(base, b_loc, 96, 688)
                        sh_w, wx, wy, ww, wh = make_fast_video_shell(1160, 470, "Live Sungai Skudai Waterfront Deployment")
                        blend_rgba_onto_bgr(base, sh_w, 96, 180)
                        v_w = read_video_resized(SRC_DIR / "IMG_9102.mp4", 0.3, 8.8, nf, ww, wh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[180 + wy : 180 + wy + wh, 96 + wx : 96 + wx + ww] = v_w[i]
                            frames.append(fr)

                    # 9. AUDIT & PRINTABLE PDF
                    elif bidx == 9:
                        hdr = make_scene_header("Tamper-Evident Audit & PDF Report", "ACCOUNTABILITY & COMPLIANCE")
                        bez_aud = make_bezel_frame(img_audit, 825, 695, radius=18, bezel_pad=10, cover=False, caption="SHA-256 Hash-Chained Audit Ledger · PBKDF2 RBAC")
                        bez_rep = make_bezel_frame(img_report, 855, 695, radius=18, bezel_pad=10, cover=False, caption="Printable Evidence & Compliance Report (CCTV Proof Attached)", border_col=(16, 185, 129, 240))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_aud, 96, 190)
                        blend_rgba_onto_bgr(base, bez_rep, 965, 190)
                        frames = [base] * nf

                    # 10. CLOSING CREDITS
                    else:
                        v_riv = read_video_resized(SRC_DIR / "IMG_9110.mp4", 0.3, 7.8, nf, W, H, cover=True)
                        end_txt = make_text_layer(W, H, lambda d, _im: (
                            d.text((96, 305), "SmartRiver Command", font=font(68, True), fill=(255, 255, 255, 255)),
                            d.text((96, 392), "Real Hardware · Real Rivers · Real Data", font=font(30, True), fill=(94, 234, 212, 255)),
                            d.rounded_rectangle((96, 460, 740, 526), radius=32, fill=(13, 148, 136, 255), outline=(94, 234, 212, 235), width=2),
                            d.text((418, 493), "Live App  ·  smartriver-command.vercel.app", font=font(22, True), fill=(255, 255, 255, 255), anchor="mm"),
                            d.text((96, 560), "Law Hong Yik (D250180B)  ·  Tan Chun Kiat (D250184B)", font=font(22, True), fill=(241, 245, 249, 255)),
                            d.text((96, 598), "Supervisor: Ts. So Yong Quay  ·  UN SDG 6 & SDG 11", font=font(20, False), fill=(186, 206, 224, 255)),
                        ))
                        for i in range(nf):
                            fr = apply_directional_scrim(v_riv[i].copy(), mode="left", strength=0.82)
                            op = ease_out_cubic(min(1.0, i / 16.0))
                            blend_rgba_onto_bgr(fr, suc_rgba, x=96, y=148, opacity=op)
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
                                blend_rgba_onto_bgr(out_fr, rgba, x=sx, y=sy, opacity=0.95)
                                break
                        proc.stdin.write(out_fr.tobytes())

                proc.stdin.close()
                rc = proc.wait()
            except BrokenPipeError as exc:
                rc = proc.wait()
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}") from exc
            if rc != 0:
                raise RuntimeError(f"FFmpeg 4K failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1200:]}")

    shutil.copy2(OUT_MP4, OUT_DESKTOP)
    # Remove the interrupted partial 4K file if still present so user never opens a broken file
    partial_4k = SRC_DIR / "SmartRiver_Command_Real_Evidence_Master_4K.mp4"
    if partial_4k.exists() and partial_4k.stat().st_size < 90 * 1024 * 1024:
        partial_4k.unlink(missing_ok=True)
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Created UNCUT 1080p Real-Evidence Master: {OUT_MP4} ({sz_mb:.2f} MB, {total_sec:.2f}s @ 24fps, 1920x1080)")
    print(f"Desktop Copy: {OUT_DESKTOP}")
    print(f"Subtitles: {OUT_SRT}")


if __name__ == "__main__":
    main()
