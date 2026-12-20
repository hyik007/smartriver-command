"""
SmartRiver Command — ~65s Pure Live-Action Demo Video (1920x1080 @ 24fps, 100% Uncut VO)
Designed specifically to pair with SmartRiver_Command_FYP_15Min_Presentation.pptx (Slide 9)
with ZERO repetition of Problem, Circuit, ERD, AI PR Curve, Challenges, or Conclusion slides!

Outputs:
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Pure_Demo_Video_1080p.mp4
  - C:\\Users\\Hong Yik\\Desktop\\SmartRiver_Command_Pure_Demo_Video_1080p.mp4
  - C:\\Users\\Hong Yik\\Downloads\\fyp2\\SmartRiver_Command_Pure_Demo_Video_1080p.srt
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_real_evidence_master_4k as rev
from build_drama_commercial_4k import make_drama_subtitle_pill, master_drama_14lufs
from build_mcp_autocapture_4k_ad import (
    FPS,
    H,
    W,
    _load,
    blend_rgba_onto_bgr,
    font,
    make_bezel_frame,
    make_obsidian_bg,
    make_text_layer,
    read_video_frames,
)

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
CAP_DIR = SRC_DIR / "assets" / "captures"
UPD_DIR = SRC_DIR / "FYP_Report_Updates"
SCRATCH = Path(r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch")

VO_CACHE = SCRATCH / "pure_demo_vo_v1_uncut"
OUT_MP4 = SRC_DIR / "SmartRiver_Command_Pure_Demo_Video_1080p.mp4"
OUT_SRT = SRC_DIR / "SmartRiver_Command_Pure_Demo_Video_1080p.srt"
OUT_DESKTOP = Path(r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_Pure_Demo_Video_1080p.mp4")


def main() -> None:
    print("Building SmartRiver Command — 65s Pure Live-Action Demo Video (Zero Slide Overlap)...")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    rev.VO_CACHE = VO_CACHE

    # 5 pure live-action demo scenes — ZERO overlap with Slides 1-8 & 10-13!
    scene_specs = [
        ("d01_hardware", "Live Hardware", "Outdoor Solar Box & 12.6V Wiring",
         "First, look at our physical prototype running outdoors. The eighteen-volt solar panel and twelve-volt battery power our ESP32 sensors and four-G dome camera safely above the river.",
         "-4%", 0.40, 0.70),
        ("d02_live_ai", "Live AI Dashboard", "Sungai Skudai 4/4 Online + YOLO11n",
         "Here is the live web dashboard captured at Sungai Skudai. All four modules stream online while YOLO eleven tracks real floating debris inside the live camera feed.",
         "-4%", 0.40, 0.75),
        ("d03_debris_mob", "Debris & Mobile App", "Live Gas & Risk Alert Curves",
         "As floating waste drifts past the outfall, live gas history and risk alert curves update immediately on the field worker mobile app.",
         "-4%", 0.40, 0.70),
        ("d04_lock_rivers", "Padlock & 2 Rivers", "Physical Vault & Field Proof",
         "On site, our geofenced vault reveals the padlock PIN to unlock the waterproof enclosure, field-verified across both Sungai Johor and Sungai Skudai.",
         "-4%", 0.40, 0.70),
        ("d05_audit_pdf", "Audit & Compliance", "SHA-256 Chain & Printable PDF",
         "Finally, every alert and photo is sealed in the SHA-256 audit log and exported into a printable compliance report. Now let's return to our testing results.",
         "-4%", 0.40, 1.10),
    ]

    p_debris4 = _load(SRC_DIR / "photo_4_2026-12-19_12-36-58.jpg")
    p_mob5 = _load(SRC_DIR / "photo_5_2026-12-19_12-36-58.jpg")
    p_mob6 = _load(SRC_DIR / "photo_6_2026-12-19_12-36-58.jpg")
    p_mob7 = _load(SRC_DIR / "photo_7_2026-12-19_12-36-58.jpg")
    img_ev_johor = _load(UPD_DIR / "05_Evidence_Sungai_Johor_Kota_Tinggi.png")
    img_ev_skudai = _load(UPD_DIR / "06_Evidence_Sungai_Skudai_Data_Capture.png")
    img_audit = _load(CAP_DIR / "05_audit_log.png")
    img_report = _load(CAP_DIR / "08_reports.png")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        print("  [Audio 1/3] Synthesizing 100% UNCUT demo voiceover...")
        beats, voice_track, cues, total_sec = rev.build_uncut_narrator_and_timeline(scene_specs, ffmpeg_exe, tmp)
        rev.write_srt(cues, OUT_SRT)

        print("  [Audio 2/3] Synthesizing synced 72 BPM felt-piano bed (-14 LUFS)...")
        bgm = rev.synthesize_documentary_score(total_sec, [b.t0 for b in beats[1:]])
        master_wav = master_drama_14lufs(ffmpeg_exe, bgm, voice_track, cues, total_sec, tmp)

        nf_list = [int(round((b.t1 - b.t0) * FPS)) for b in beats]
        sub_overlays = []
        for s0_t, s1_t, _spk, txt in cues:
            rgba, sx, sy = make_drama_subtitle_pill("NARRATOR", txt)
            sub_overlays.append((s0_t, s1_t, rgba, sx, sy))

        obs_bg = make_obsidian_bg(W, H)
        ff_log = tmp / "ffmpeg_pure_demo.log"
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

        print(f"  [Video 3/3] Streaming {sum(nf_list)} frames ({total_sec:.2f}s) -> 1920x1080 @ 24fps...")
        prev_tail: np.ndarray | None = None
        with open(ff_log, "wb") as log_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_fh)
            assert proc.stdin is not None
            try:
                for bidx, b in enumerate(beats):
                    nf = nf_list[bidx]
                    print(f"    -> Demo Clip {bidx+1}/5 ({b.id}, {nf}f)...")
                    frames: list[np.ndarray] = []

                    # 0. REAL OUTDOOR HARDWARE (Bridge + Dome Cam + Live 12.6V Wiring)
                    if bidx == 0:
                        hdr = rev.make_scene_header("Outdoor Solar Prototype in Motion", "LIVE DEMO 01 · PHYSICAL HARDWARE")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        sh1, x1, y1, w1, h1 = rev.make_fast_video_shell(555, 700, "Sungai Johor Bridge Unit")
                        sh2, x2, y2, w2, h2 = rev.make_fast_video_shell(555, 700, "4G Dome CCTV + 18V Solar")
                        sh3, x3, y3, w3, h3 = rev.make_fast_video_shell(555, 700, "Live 12.6V Controller + ESP32")
                        blend_rgba_onto_bgr(base, sh1, 96, 185)
                        blend_rgba_onto_bgr(base, sh2, 682, 185)
                        blend_rgba_onto_bgr(base, sh3, 1268, 185)
                        v1 = rev.read_video_resized(SRC_DIR / "IMG_8878.mp4", 0.3, 8.0, nf, w1, h1, cover=True)
                        v2 = rev.read_video_resized(SRC_DIR / "IMG_9088.mp4", 0.1, 4.0, nf, w2, h2, cover=True)
                        v3 = rev.read_video_resized(SRC_DIR / "IMG_8868.mp4", 1.5, 11.5, nf, w3, h3, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[185 + y1 : 185 + y1 + h1, 96 + x1 : 96 + x1 + w1] = v1[i]
                            fr[185 + y2 : 185 + y2 + h2, 682 + x2 : 682 + x2 + w2] = v2[i]
                            fr[185 + y3 : 185 + y3 + h3, 1268 + x3 : 1268 + x3 + w3] = v3[i]
                            frames.append(fr)

                    # 1. LIVE 2026-12-19 SUNGAI SKUDAI DASHBOARD + YOLO11n BOXES
                    elif bidx == 1:
                        hdr = rev.make_scene_header("Live 4/4 Online Dashboard & YOLO11n", "LIVE DEMO 02 · SUNGAI SKUDAI (2026-12-19)")
                        live_tag = make_text_layer(W, H, lambda d, _im: (
                            d.rounded_rectangle((1460, 52, 1824, 96), radius=22, fill=(16, 185, 129, 235)),
                            d.ellipse((1480, 66, 1496, 82), fill=(255, 255, 255, 255)),
                            d.text((1656, 74), "LIVE · YOLO11n TRACKING", font=font(17, True), fill=(6, 16, 22, 255), anchor="mm"),
                        ))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, live_tag, 0, 0)
                        sh_rec, rx, ry, rw, rh = rev.make_fast_video_shell(1720, 765, border_col=(45, 212, 191, 240))
                        bx0 = (W - 1720) // 2
                        blend_rgba_onto_bgr(base, sh_rec, bx0, 168)
                        rec_dur = min(14.0, b.t1 - b.t0)
                        rec_clip_p = tmp / "rec19_demo.mp4"
                        subprocess.run([
                            ffmpeg_exe, "-y", "-ss", "30.0", "-t", f"{rec_dur:.2f}",
                            "-i", str(SRC_DIR / "Recording 2026-12-19 080515.mp4"),
                            "-an", "-r", "12", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16",
                            str(rec_clip_p),
                        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        v_rec_raw = read_video_frames(rec_clip_p, 0.0, rec_dur, nf)
                        for i in range(nf):
                            fr = base.copy()
                            masked = rev.mask_rec19_frame(v_rec_raw[i])
                            mh, mw = masked.shape[:2]
                            sc = min(rw / mw, rh / mh)
                            nw, nh = int(round(mw * sc)), int(round(mh * sc))
                            rs = cv2.resize(masked, (nw, nh), interpolation=cv2.INTER_AREA)
                            oy, ox = 168 + ry + (rh - nh) // 2, bx0 + rx + (rw - nw) // 2
                            fr[168 + ry : 168 + ry + rh, bx0 + rx : bx0 + rx + rw] = (248, 250, 252)
                            fr[oy : oy + nh, ox : ox + nw] = rs
                            frames.append(fr)

                    # 2. REAL RIVER DEBRIS + LIVE MOBILE CURVES
                    elif bidx == 2:
                        hdr = rev.make_scene_header("Real River Debris & Live Mobile Curves", "LIVE DEMO 03 · FIELD WORKER PWA")
                        bez_m5 = make_bezel_frame(p_mob5, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Live CCTV")
                        bez_m6 = make_bezel_frame(p_mob6, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Gas (ppm)")
                        bez_m7 = make_bezel_frame(p_mob7, 310, 680, radius=22, bezel_pad=8, cover=False, caption="Risk (%) Spike", border_col=(245, 158, 11, 240))
                        bez_deb = make_bezel_frame(p_debris4, 340, 235, radius=14, bezel_pad=6, cover=True, caption="Floating Plastic Evidence")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_m5, 815, 195)
                        blend_rgba_onto_bgr(base, bez_m6, 1160, 195)
                        blend_rgba_onto_bgr(base, bez_m7, 1505, 195)
                        sh_d, dx, dy, dw, dh = rev.make_fast_video_shell(680, 680, "Live Sungai Skudai Debris Drift")
                        blend_rgba_onto_bgr(base, sh_d, 96, 195)
                        v_deb = rev.read_video_resized(SRC_DIR / "IMG_9075.mp4", 0.4, 9.2, nf, dw, dh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[195 + dy : 195 + dy + dh, 96 + dx : 96 + dx + dw] = v_deb[i]
                            blend_rgba_onto_bgr(fr, bez_deb, 420, 610)
                            frames.append(fr)

                    # 3. PHYSICAL PADLOCK BOX + 2 JOHOR RIVERS FIELD PROOF
                    elif bidx == 3:
                        hdr = rev.make_scene_header("Padlocked Enclosure & 2 Johor Rivers", "LIVE DEMO 04 · FIELD VERIFICATION")
                        bez_j = make_bezel_frame(img_ev_johor, 535, 345, radius=16, bezel_pad=8, cover=False, caption="Site A · Sungai Johor (Kota Tinggi)")
                        bez_s = make_bezel_frame(img_ev_skudai, 535, 345, radius=16, bezel_pad=8, cover=False, caption="Site B · Sungai Skudai (JB)")
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_j, 1290, 180)
                        blend_rgba_onto_bgr(base, bez_s, 1290, 548)
                        sh_lk, lkx, lky, lkw, lkh = rev.make_fast_video_shell(565, 705, "IP65 Box + Steel Strap + 3-Dial Padlock")
                        sh_w, wx, wy, ww, wh = rev.make_fast_video_shell(565, 705, "Live Sungai Skudai Waterfront")
                        blend_rgba_onto_bgr(base, sh_lk, 96, 180)
                        blend_rgba_onto_bgr(base, sh_w, 690, 180)
                        v_lk = rev.read_video_resized(SRC_DIR / "IMG_9086.mp4", 0.2, 6.3, nf, lkw, lkh, cover=True)
                        v_w = rev.read_video_resized(SRC_DIR / "IMG_9102.mp4", 0.3, 8.8, nf, ww, wh, cover=True)
                        for i in range(nf):
                            fr = base.copy()
                            fr[180 + lky : 180 + lky + lkh, 96 + lkx : 96 + lkx + lkw] = v_lk[i]
                            fr[180 + wy : 180 + wy + wh, 690 + wx : 690 + wx + ww] = v_w[i]
                            frames.append(fr)

                    # 4. SHA-256 AUDIT & PRINTABLE COMPLIANCE PDF REPORT
                    else:
                        hdr = rev.make_scene_header("SHA-256 Audit & Printable Compliance PDF", "LIVE DEMO 05 · TAMPER-EVIDENT PROOF")
                        bez_aud = make_bezel_frame(img_audit, 825, 695, radius=18, bezel_pad=10, cover=False, caption="SHA-256 Hash-Chained Audit Ledger")
                        bez_rep = make_bezel_frame(img_report, 855, 695, radius=18, bezel_pad=10, cover=False, caption="1-Click Printable Evidence Report (CCTV Photos Attached)", border_col=(16, 185, 129, 240))
                        base = obs_bg.copy()
                        blend_rgba_onto_bgr(base, hdr, 0, 0)
                        blend_rgba_onto_bgr(base, bez_aud, 96, 190)
                        blend_rgba_onto_bgr(base, bez_rep, 965, 190)
                        frames = [base] * nf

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
                raise RuntimeError(f"FFmpeg failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1000:]}") from exc
            if rc != 0:
                raise RuntimeError(f"FFmpeg failed ({rc}):\n{ff_log.read_text(errors='ignore')[-1000:]}")

    shutil.copy2(OUT_MP4, OUT_DESKTOP)
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE! Created Pure Live-Demo Video: {OUT_MP4} ({sz_mb:.2f} MB, {total_sec:.2f}s @ 24fps, 1920x1080)")
    print(f"Desktop Copy: {OUT_DESKTOP}")


if __name__ == "__main__":
    main()
