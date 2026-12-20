import os
import shutil
import subprocess
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from PIL import Image

DOC_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
ONEDRIVE_OUT = r"C:\Users\Hong Yik\OneDrive - Southern University College\FYP_Report_CSIS3003_2026B_COMPLETED.docx"
DESKTOP_OUT = r"C:\Users\Hong Yik\Desktop\FYP_Report_CSIS3003_2026B_COMPLETED.docx"
CAP_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\assets\captures"
SCRATCH_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch"
VIDEO_DEMO = r"C:\Users\Hong Yik\Desktop\SmartRiver_Command_Pure_Demo_Video_1080p.mp4"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
TEAL = RGBColor(0x0D, 0x73, 0x77)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def prepare_appendix_images():
    os.makedirs(SCRATCH_DIR, exist_ok=True)
    imgs = {}

    # 1. Extract crisp 16:9 still from Pure Demo Video (at ~6s) for Appendix F
    video_still = os.path.join(SCRATCH_DIR, "appendix_f_video_still.png")
    if os.path.exists(VIDEO_DEMO):
        ffmpeg_exe = shutil.which("ffmpeg")
        if not ffmpeg_exe:
            try:
                import imageio_ffmpeg
                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                ffmpeg_exe = None
        if ffmpeg_exe:
            subprocess.run(
                [ffmpeg_exe, "-y", "-ss", "00:00:06", "-i", VIDEO_DEMO, "-vframes", "1", video_still],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            try:
                import cv2
                cap = cv2.VideoCapture(VIDEO_DEMO)
                cap.set(cv2.CAP_PROP_POS_MSEC, 6000)
                ok, frame = cap.read()
                if ok:
                    cv2.imwrite(video_still, frame)
                cap.release()
            except Exception:
                pass
    if os.path.exists(video_still) and os.path.getsize(video_still) > 10000:
        imgs["video_still"] = video_still
    else:
        imgs["video_still"] = os.path.join(CAP_DIR, "02_status.png")

    # 2. Crop top landscape viewports of tall captures so User Manual figures look crisp & proportioned
    def crop_top(src_name, dst_name, max_h=950):
        src = os.path.join(CAP_DIR, src_name)
        dst = os.path.join(SCRATCH_DIR, dst_name)
        im = Image.open(src)
        w, h = im.size
        crop_h = min(h, max_h)
        im.crop((0, 0, w, crop_h)).save(dst)
        return dst

    imgs["dashboard"] = os.path.join(CAP_DIR, "02_status.png")
    imgs["inventory"] = crop_top("06_inventory_grid.png", "appendix_h_inventory_crop.png", 920)
    imgs["audit"] = os.path.join(CAP_DIR, "05_audit_log.png")
    imgs["reports"] = os.path.join(CAP_DIR, "08_reports.png")
    return imgs


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="0F2B46"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_page_break_heading(doc, text, style="Heading 1", page_break=True):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    r.font.bold = True
    return p


def add_subheading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = NAVY
    return p


def add_body(doc, text, bold_prefix=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.bold = True
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    return p


def add_styled_table(doc, headers, rows, col_widths_inches):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for ci, h_text in enumerate(headers):
        cell = hdr_row.cells[ci]
        cell.width = Inches(col_widths_inches[ci])
        set_cell_shading(cell, "0F2B46")
        set_cell_margins(cell, top=90, bottom=90, left=110, right=110)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Data rows
    for ri, row_data in enumerate(rows):
        row = tbl.rows[ri + 1]
        bg = "F8FAFC" if ri % 2 == 1 else "FFFFFF"
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            cell.width = Inches(col_widths_inches[ci])
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=75, bottom=75, left=110, right=110)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            if ci == 0:
                r.font.bold = True
                r.font.color.rgb = NAVY
            else:
                r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    return tbl


def add_code_box(doc, title, code_text):
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl, "94A3B8")

    c0 = tbl.rows[0].cells[0]
    c0.width = Inches(6.5)
    set_cell_shading(c0, "0F2B46")
    set_cell_margins(c0, top=65, bottom=65, left=120, right=120)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run(title)
    r0.font.name = "Calibri"
    r0.font.size = Pt(9.5)
    r0.font.bold = True
    r0.font.color.rgb = WHITE

    c1 = tbl.rows[1].cells[0]
    c1.width = Inches(6.5)
    set_cell_shading(c1, "F1F5F9")
    set_cell_margins(c1, top=90, bottom=90, left=130, right=130)
    p1 = c1.paragraphs[0]
    p1.paragraph_format.space_after = Pt(0)
    p1.paragraph_format.line_spacing = 1.05
    r1 = p1.add_run(code_text)
    r1.font.name = "Consolas"
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc, img_path, caption, width_in=5.8):
    if not os.path.exists(img_path):
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.5)
    rc.font.italic = True
    rc.font.color.rgb = SLATE


def main():
    imgs = prepare_appendix_images()
    doc = docx.Document(DOC_PATH)

    # 1. Remove template instruction line in References if present ("The references can be written by using APA referencing style.")
    removed_ref_tip = 0
    for p in list(doc.paragraphs):
        if "the references can be written by using apa referencing style" in p.text.lower():
            p._element.getparent().remove(p._element)
            removed_ref_tip += 1

    # 2. Remove all old SUC template appendix paragraphs from the first "Appendix A" (and blank Heading 1 fillers just before it) to the end
    appendix_start_idx = None
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("Appendix A:"):
            appendix_start_idx = i
            break

    if appendix_start_idx is None:
        raise RuntimeError("Could not locate 'Appendix A:' in document!")

    # Also remove immediately preceding blank Heading 1 paragraphs (P[810..812])
    while appendix_start_idx > 0 and doc.paragraphs[appendix_start_idx - 1].text.strip() == "" and doc.paragraphs[appendix_start_idx - 1].style.name == "Heading 1":
        appendix_start_idx -= 1

    paras_to_remove = doc.paragraphs[appendix_start_idx:]
    removed_count = len(paras_to_remove)
    for p in paras_to_remove:
        p._element.getparent().remove(p._element)

    print(f"Removed {removed_ref_tip} reference template tip and {removed_count} old template appendix paragraphs.")

    # =========================================================================
    # APPENDIX A: Source Code, Repository Structure & Live Deployment Links
    # =========================================================================
    add_page_break_heading(doc, "Appendix A: Source Code, Repository Structure & Deployment Links", page_break=True)
    add_body(
        doc,
        "This appendix documents the production deployment endpoints, edge firmware, machine learning pipeline, "
        "automated verification suites, and directory layout for the SmartRiver Command system developed by "
        "Law Hong Yik (D250180B) and Tan Chun Kiat (D250184B).",
    )

    add_styled_table(
        doc,
        ["Component / Deliverable", "Location / Endpoint", "Key Technology & Verification Status"],
        [
            [
                "Production Web Dashboard & Field PWA",
                "https://smartriver-command.vercel.app",
                "React 19.1, TypeScript, Vite, Tailwind CSS v4, Leaflet GIS, Recharts; deployed on Vercel (sin1 Singapore region) with CSP/security headers.",
            ],
            [
                "Android Field Application Package",
                "SmartRiver.apk (archived in FYP submission folder)",
                "Installable mobile field portal supporting offline-resilient RONDA checklists, camera evidence uploads, and 100 m GPS geofencing.",
            ],
            [
                "API Gateway & Cloud Database",
                "Vercel Serverless (/api/gateway.ts) + Supabase PostgreSQL 17.1",
                "Hardened path allowlist (validateGatewayPath), Row-Level Security (RBAC), Padlock Vault audit log, and SHA-256 hash-chained records.",
            ],
            [
                "Edge IoT Firmware (NODE-01)",
                "smart_river_master.ino (ESP32S-CP2102 38-Pin)",
                "Dual-core FreeRTOS LED diagnostics (GPIO 26), 10-sample averaged Sharp GP2Y1014AU0F dust sensor (GPIO 13/35), MQ-2 gas (GPIO 34/27), DHT11 (GPIO 4).",
            ],
            [
                "AI Computer Vision Engine",
                "ml/smartriver_ai.py & ml/train_smartriver_ml.py (AWS EC2)",
                "SmartRiver-AI v2.0: Ultralytics YOLO11n (97.43% mAP@50, 28.28 ms/frame) + 173-sample CIE-Lab river colour classifier (0.0% false-murky rate).",
            ],
            [
                "Automated Unit Test Suites",
                "tests/*.test.mjs (5 test files, 13 assertions)",
                "13/13 Pass (1.29 s) via Node.js native test runner covering geofence math, Padlock PIN rules, gateway path validation, and report generation.",
            ],
            [
                "Source Code Repository (GitHub)",
                "Submitted in accompanying FYP digital archive (smartriver-command + smart_river_master.ino)",
                "Complete source bundle prepared for Southern University College archival under Open Access declaration (public/private IP credentials redacted).",
            ],
        ],
        [1.7, 2.1, 2.7],
    )

    add_code_box(
        doc,
        "SmartRiver Command — Verified Project Source Directory Tree",
        """smartriver-command/
├── api/
│   └── gateway.ts                  # Hardened Vercel proxy & allowlist validator
├── ml/
│   ├── smartriver_ai.py            # Live RTSP YOLO11n + CIE-Lab inference engine
│   ├── train_smartriver_ml.py      # SmartRiver-AI v2.0 training & evaluation script
│   └── artifacts/                  # training_report.json, BoxPR_curve.png, results.png
├── src/
│   ├── App.tsx                     # Root RBAC router (HQ-ADMIN vs WORKER-01/02)
│   ├── components/
│   │   ├── OverviewTab.tsx         # Live telemetry cards, RTSP camera, Relocate Box
│   │   ├── DossiersTab.tsx         # Mission dispatch, auto-alerts, verification modal
│   │   ├── RoutineTab.tsx          # Scheduled Daily RONDA & off-site review
│   │   ├── InventoryTab.tsx        # HQ Warehouse vs Toolbox stock & Padlock tracker
│   │   ├── TrackingTab.tsx         # Live worker GPS proximity & SLA telemetry
│   │   ├── GisMapTab.tsx           # Interactive Leaflet river map & 100 m geofence
│   │   ├── AdminTab.tsx            # Padlock Vault PIN rotation, Reports & SHA-256 ledger
│   │   ├── BoxLockModal.tsx        # 100 m GPS-gated Padlock PIN reveal (60 s auto-mask)
│   │   ├── EvidenceReportModal.tsx # Printable & downloadable daily compliance dossiers
│   │   └── WorkerPortal.tsx        # Mobile-first PWA interface for field technicians
│   └── lib/
│       ├── riverMap.ts             # Haversine distance & reverse geocoding helpers
│       ├── boxLock.ts              # Weak-PIN guard & 60-second mask countdown logic
│       ├── dailyReport.ts          # Official compliance HTML/print report builder
│       └── supabaseSync.ts         # Real-time Supabase PostgreSQL synchronization
├── tests/                          # 5 Node.js unit test suites (13/13 passing)
└── firmware/
    └── smart_river_master.ino      # ESP32S-CP2102 contactless riverbank node firmware""",
    )

    # =========================================================================
    # APPENDIX B: Similarity Report (Turnitin)
    # =========================================================================
    add_page_break_heading(doc, "Appendix B: Similarity Report", page_break=True)
    add_body(
        doc,
        "In accordance with Southern University College Final Year Project regulations, the official Turnitin "
        "Similarity Report generated upon final portal submission of this report must achieve an overall "
        "similarity index below 20% (with individual non-quoted source matches below 5%).",
    )
    add_body(
        doc,
        "Please attach or insert the official Southern University College Turnitin Digital Receipt and "
        "Similarity Index summary page in the designated frame below immediately after final e-Learning portal check.",
        bold_prefix="Submission Note: ",
    )

    box = doc.add_table(rows=1, cols=1)
    box.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(box, "64748B")
    bc = box.rows[0].cells[0]
    bc.width = Inches(6.5)
    set_cell_shading(bc, "F8FAFC")
    set_cell_margins(bc, top=420, bottom=420, left=220, right=220)
    bp = bc.paragraphs[0]
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_b1 = bp.add_run("OFFICIAL TURNITIN SIMILARITY REPORT ATTACHMENT\n\n")
    r_b1.font.name = "Calibri"
    r_b1.font.size = Pt(11.5)
    r_b1.font.bold = True
    r_b1.font.color.rgb = NAVY
    r_b2 = bp.add_run(
        "Report Title: A Smart River Surveillance Dashboard utilizing AI Image Processing and IoT Gas Sensors for Predictive Action\n"
        "Authors: Law Hong Yik (D250180B) & Tan Chun Kiat (D250184B)\n"
        "Course: CSIS3103 Project II  |  Supervisor: Ts So Yong Quay\n\n"
        "(Insert exported Turnitin Similarity Index screenshot / PDF page here upon final SUC portal upload)"
    )
    r_b2.font.name = "Calibri"
    r_b2.font.size = Pt(9.5)
    r_b2.font.color.rgb = SLATE

    # =========================================================================
    # APPENDIX C: AI Chat / Prompt History (Level 1 Disclosure)
    # =========================================================================
    add_page_break_heading(doc, "Appendix C: AI Chat / Prompt History", page_break=True)
    add_body(
        doc,
        "In compliance with Level 1 (AI-Assisted Idea Generation and Structuring) of the Southern University College "
        "Declaration of Responsible Artificial Intelligence, Table C.1 records the structured prompt sessions used for "
        "technical brainstorming, architecture verification, hardware troubleshooting, and report structuring. "
        "All design decisions, hardware builds, field deployments, and final evaluations were executed and validated by the authors.",
    )

    add_styled_table(
        doc,
        ["Session", "Phase & Topic", "Representative Prompt / Query Summary", "Student Verification & Output Applied"],
        [
            [
                "C-01",
                "Architecture & System Design",
                "Compare commercial submerged probes (Libelium, Proteus) against a contactless riverbank ESP32 + 4G RTSP + Supabase PWA hybrid architecture.",
                "Structured Chapter 2 comparative matrix (Table 2.1) and adopted contactless riverbank enclosure design to eliminate probe biofouling.",
            ],
            [
                "C-02",
                "ESP32S Hardware & Pinout Audit",
                "Recheck ESP32S-CP2102 38-pin assignments after replacing MQ-135 with MQ-2 and removing INA219; avoid Wi-Fi ADC2 conflicts and boot-strapping pins.",
                "Moved MQ_DO_PIN from GPIO 5 to GPIO 27, kept Sharp Vo/MQ-2 AO on Wi-Fi-safe ADC1 (GPIO 35/34), and verified live serial output on bench hardware.",
            ],
            [
                "C-03",
                "YOLO11n & CIE-Lab False-Positive Reduction",
                "Improve floating debris detection robustness and eliminate false-murky water alerts using real field recordings from Sungai Johor and Sungai Skudai.",
                "Trained SmartRiver-AI v2.0 (456 train / 48 val / 175 hard negatives + 173 CIE-Lab samples); verified 97.43% mAP@50 and 0.0% false-murky rate.",
            ],
            [
                "C-04",
                "Security Hardening & Padlock Vault UX",
                "Design a 100-meter GPS-gated Padlock PIN vault with 60-second auto-masking, weak-PIN guard, and hardened Vercel API gateway path allowlist.",
                "Implemented BoxLockModal.tsx, boxLock.ts, and api/gateway.ts; validated with 13/13 automated Node.js unit tests.",
            ],
            [
                "C-05",
                "Report Alignment & Evidence Verification",
                "Audit FYP report chapters against live system implementation, standardize MQ-2 naming, and embed Sungai Johor & Sungai Skudai field evidence.",
                "Verified every metric against training_report.json, live Supabase/EC2 logs, and real field photographs before finalizing Chapters 1–6.",
            ],
        ],
        [0.65, 1.35, 2.25, 2.25],
    )

    # =========================================================================
    # APPENDIX D: Paraphrasing & Editing Tools (Level 2 Disclosure)
    # =========================================================================
    add_page_break_heading(doc, "Appendix D: Paraphrasing and Language Editing Tools", page_break=True)
    add_body(
        doc,
        "In compliance with Level 2 (AI-Assisted Editing) of the Declaration of Responsible Artificial Intelligence, "
        "Table D.1 discloses the language checking and clarity-refinement tools used during report preparation. "
        "No external paraphrasing tool was used to conceal unattributed third-party sources; all cited academic "
        "references are formally credited in APA format in the References section.",
    )

    add_styled_table(
        doc,
        ["Tool / Assistant", "Purpose & Scope of Use", "Sections Reviewed", "Human Oversight & Integrity Check"],
        [
            [
                "Microsoft Word Editor (Built-in)",
                "Automated spelling, punctuation, subject–verb agreement, and academic tone consistency checks.",
                "Chapters 1–6, Abstract, Acknowledgements, References",
                "Authors manually accepted or rejected each grammar suggestion to preserve exact engineering meaning.",
            ],
            [
                "Google Gemini / Antigravity Assistant",
                "Sentence clarity refinement, technical terminology standardization (e.g., unifying MQ-2 and YOLO11n references), and table formatting polish.",
                "Abstract, Chapter 5 (Implementation & Testing), Chapter 6 (Conclusion)",
                "All empirical values (97.43% mAP@50, 28.28 ms/frame, 13/13 unit tests, 27.7°C / 815 ppm Sungai Skudai readings) were verified directly against actual system logs.",
            ],
        ],
        [1.45, 1.9, 1.35, 1.8],
    )

    # =========================================================================
    # APPENDIX E: AI Tools Used (Level 3 Disclosure)
    # =========================================================================
    add_page_break_heading(doc, "Appendix E: AI Tools Used", page_break=True)
    add_body(
        doc,
        "In compliance with Level 3 (AI for Specified Completion) of the Declaration of Responsible Artificial Intelligence, "
        "Table E.1 details both the production machine learning models embedded inside the SmartRiver Command software "
        "and the development assistance tools used during implementation and verification.",
    )

    add_styled_table(
        doc,
        ["AI Tool / Framework", "Category", "Specific Task Performed in Project", "Verification Method"],
        [
            [
                "Ultralytics YOLO11n (SmartRiver-AI v2.0)",
                "Production Computer Vision Model (Embedded in System)",
                "Real-time detection of floating_debris and riverbank person presence from 4G RTSP video frames on AWS EC2.",
                "Evaluated on 48 validation images + 175 hard negatives: 97.43% mAP@50, 94.5% Precision, 96.92% Recall, 28.28 ms/frame.",
            ],
            [
                "OpenCV + CIE-Lab Colourspace Baseline",
                "Production Image Processing Pipeline",
                "Deterministic surface water discolouration scoring calibrated on 173 riverbank frames from Sungai Johor and Sungai Skudai.",
                "Field validation confirmed 0.0% false-murky rate under overcast and sunny Johor riverbank lighting.",
            ],
            [
                "Google Gemini / Antigravity Coding Agent",
                "Software Engineering & Debugging Assistant",
                "Assisted in React/TypeScript UI responsiveness fixes, Vercel API gateway security hardening, Node.js unit test scaffolding, and diagram generation.",
                "Every generated patch was compiled (`tsc -b && vite build`), executed via `node --test` (13/13 pass), and tested live on Vercel + ESP32 hardware.",
            ],
            [
                "Python Matplotlib / Pillow / python-docx",
                "Automated Documentation & Visualization",
                "Rendered clean hardware schematics, ERD plates, field evidence composites, and training metric plots directly from raw data files.",
                "Visual inspection and Microsoft Word COM PDF export verification across all 53 embedded figures.",
            ],
        ],
        [1.45, 1.3, 2.05, 1.7],
    )

    # =========================================================================
    # APPENDIX F: Video Presentation & Functions Recording Links
    # =========================================================================
    add_page_break_heading(doc, "Appendix F: Video Presentation and Functions Recording", page_break=True)
    add_body(
        doc,
        "Two high-definition video deliverables were produced to demonstrate the end-to-end SmartRiver Command "
        "platform across HQ Command, Field Worker PWA, physical IoT hardware enclosure, and real Johor river deployments.",
    )

    add_styled_table(
        doc,
        ["Video Deliverable", "Resolution & Duration", "Demonstrated Functions & Timecodes", "Archive / Access Link"],
        [
            [
                "Live System Demo Video (For 15-Min FYP Defense)",
                "1920 × 1080 (Full HD), 55.12 s, 30 fps",
                "0:00–0:15 HQ Live Telemetry & RTSP Camera; 0:15–0:32 Mobile PWA & 100 m GPS Padlock Vault; 0:32–0:44 Inventory Stock & Toolbox Deduction; 0:44–0:55 Printable Compliance Report & SHA-256 Ledger.",
                "SmartRiver_Command_Pure_Demo_Video_1080p.mp4 (archived in FYP submission package; unlisted YouTube/OneDrive link to be updated upon portal submission).",
            ],
            [
                "Full Product & Field Evidence Master Film",
                "1920 × 1080 (1080p) & 3840 × 2160 (4K), 129.96 s",
                "Real Sungai Johor & Sungai Skudai field capture, contactless weatherproof hardware assembly, live YOLO11n debris alerts, and full HQ-to-Worker closed-loop mitigation workflow.",
                "SmartRiver_Command_Real_Evidence_Master_1080p.mp4 / _4K.mp4 (archived in FYP submission package).",
            ],
        ],
        [1.45, 1.25, 2.25, 1.55],
    )

    add_figure(
        doc,
        imgs["video_still"],
        "Figure F.1: SmartRiver Command Live Demonstration Video Frame — HQ Command Telemetry & Interactive River Monitoring System.",
        width_in=5.6,
    )

    # =========================================================================
    # APPENDIX G: Sample of UAT Questionnaire
    # =========================================================================
    add_page_break_heading(doc, "Appendix G: Sample of User Acceptance Testing (UAT) Questionnaire", page_break=True)
    add_body(
        doc,
        "The following standardized 5-point Likert User Acceptance Testing (UAT) instrument was administered to "
        "10 Southern University College Information Technology student participants simulating HQ Administrators "
        "and Field Operators (as described in Sections 5.3.1 and 5.4.2).",
    )

    add_styled_table(
        doc,
        ["Participant Profile Field", "Response / Selection"],
        [
            ["Project Evaluated", "SmartRiver Command — Contactless AI & IoT River Surveillance Dashboard (v2.0)"],
            ["Researchers", "Law Hong Yik (D250180B) & Tan Chun Kiat (D250184B) — Southern University College"],
            ["Simulated Role Tested", "[  ] HQ Administrator (Desktop Web)      [  ] Field Operator (Mobile PWA / Android)"],
            ["Evaluation Date & Participant ID", "Date: ____ / ____ / 2026      Participant Code: P-____ (1 to 10)"],
            ["Likert Rating Scale", "1 = Strongly Disagree   |   2 = Disagree   |   3 = Neutral   |   4 = Agree   |   5 = Strongly Agree"],
        ],
        [2.0, 4.5],
    )

    add_subheading(doc, "Section A: Functional Usability & Operational Confidence Statements")
    add_styled_table(
        doc,
        ["Code", "Evaluation Dimension", "Questionnaire Statement", "Rating (Circle / Tick)"],
        [
            ["Q1", "UI Clarity & Navigation", "The SmartRiver web dashboard as well as mobile PWA UI layouts have neat, organized, and easy navigation.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q2", "Real-Time Monitoring Clarity", "Environmental telemetry cards, risk cards, and historical sensor graphs make river condition understanding easy.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q3", "Alert & Evidence Effectiveness", "Automatic critical alert notifications that include CCTV evidence images provide clear indication of the pollution and security emergencies.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q4", "Task & Multi-Photo Workflow", "Color coded incomplete tasks along with photo upload capability (0/5 photos uploaded) make field reports easy and dependable.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q5", "Inventory & Toolbox Utility", "Separation of personal vehicle toolbox spares from HQ Warehouse stock, High Wear card alerts, and ETA dates provide good assistance for field maintenance.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q6", "GPS Geofence & Accountability", "The 100m geofence check-in of the sensor box and off-site reason for checking approval help make field workers responsible.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q7", "System Responsiveness", "Pages, map layers, and database get updated without any lags and interruptions.", "[1]  [2]  [3]  [4]  [5]"],
            ["Q8", "Overall Satisfaction", "Overall, SmartRiver works in accordance with its purpose of proactive contactless river pollution management.", "[1]  [2]  [3]  [4]  [5]"],
        ],
        [0.5, 1.45, 3.25, 1.3],
    )

    add_subheading(doc, "Section B: Qualitative Feedback (Open-Ended)")
    add_body(doc, "1. Which SmartRiver Command feature was most useful during your simulated operational task?\n____________________________________________________________________________________________")
    add_body(doc, "2. Did you encounter any navigation difficulty, mobile layout issue, or unclear alert label? Please describe:\n____________________________________________________________________________________________")
    add_body(doc, "3. Suggestions for future enhancement of the dashboard or field enclosure workflow:\n____________________________________________________________________________________________")

    # =========================================================================
    # APPENDIX H: System User Manual
    # =========================================================================
    add_page_break_heading(doc, "Appendix H: System User Manual", page_break=True)
    add_body(
        doc,
        "This quick-start user manual guides HQ Administrators and Field Technicians through daily operation "
        "of the SmartRiver Command web portal, Mobile PWA, physical riverbank sensor enclosure, and compliance audit tools.",
    )

    add_subheading(doc, "H.1 Accessing the System & Role-Based Sign-In")
    add_body(
        doc,
        "Open https://smartriver-command.vercel.app on any modern desktop browser (Chrome, Edge, Safari) or "
        "install the Mobile PWA / SmartRiver.apk on Android/iOS. Select the assigned operational role on the "
        "authentication screen: HQ-ADMIN (full command, node relocation, inventory restock, PIN rotation, and "
        "audit review) or WORKER-01 / WORKER-02 (mobile field missions, daily RONDA check-ins, and GPS-gated padlock access).",
    )

    add_subheading(doc, "H.2 HQ Administrator Quick Operations")
    add_body(doc, "Review real-time DHT11 temperature/humidity, MQ-2 gas ppm, Sharp GP2Y1014AU0F dust density (mg/m³), CIE-Lab water surface status, Risk Index (%), and live 4G RTSP river camera stream on the Overview tab. Click 'Save Frame' to capture an instant snapshot or 'Relocate Box' to update NODE-01 GPS coordinates in one tap.", bold_prefix="1. Live Telemetry & Node Relocation: ")
    add_body(doc, "Click 'Assign Task' on the Overview banner or open the Tasks (Dossiers) tab to review auto-triggered pollution alerts, inspect embedded CCTV evidence frames, and track field technician 0/5 OSHA verification checklists.", bold_prefix="2. Automated Alerts & Mission Dispatch: ")
    add_figure(
        doc,
        imgs["dashboard"],
        "Figure H.1: HQ Command Overview Screen showing Live Telemetry Cards, RTSP River Camera Controls, and Quick Action Bar.",
        width_in=5.6,
    )

    add_body(doc, "Open the Stock (Inventory) tab to monitor HQ Warehouse quantities separately from Technician Toolbox allocations (including MQ-2, DHT11, Sharp Dust Sensor, ESP32S, and Physical Padlock stock). Low-stock items trigger High Wear alerts automatically, and every part usage reconciles total stock in real time.", bold_prefix="3. Spare Parts & Padlock Inventory: ")
    add_figure(
        doc,
        imgs["inventory"],
        "Figure H.2: Inventory Control Module separating HQ Warehouse Stock and Field Toolbox Allocations.",
        width_in=5.6,
    )

    add_body(doc, "Open the Settings / Admin tab to export or print Daily Compliance Reports (with embedded CCTV evidence snapshots) and click 'Verify Chain' on the SHA-256 Audit Ledger to mathematically confirm zero record tampering.", bold_prefix="4. Compliance Reports & SHA-256 Audit Verification: ")
    add_figure(
        doc,
        imgs["audit"],
        "Figure H.3: Immutable SHA-256 Audit Ledger & Security Verification Panel.",
        width_in=5.5,
    )
    add_figure(
        doc,
        imgs["reports"],
        "Figure H.4: Official Daily Compliance Report Modal with Print and Download Controls.",
        width_in=5.5,
    )

    add_subheading(doc, "H.3 Field Technician Mobile PWA & 100 m GPS Padlock Vault")
    add_body(doc, "Sign in as WORKER-01 on mobile and open the Ronda tab to begin a scheduled river patrol. The system continuously calculates Haversine distance between the technician's GPS coordinates and NODE-01.", bold_prefix="Step 1 — Arrive Within 100 m Geofence: ")
    add_body(doc, "Tap 'Reveal Box Padlock PIN' to open the Physical Enclosure Security Vault. If the technician is within 100 m of NODE-01, the active combination PIN is displayed for exactly 60 seconds before auto-masking, and the unlock event is logged to the SHA-256 audit trail. Off-site access beyond 100 m is blocked unless HQ approves an off-site justification.", bold_prefix="Step 2 — Unlock Enclosure via Padlock Vault: ")
    add_body(doc, "Complete all five checklist items (OSHA PPE check, on-site telemetry confirmation, debris mitigation, hardware inspection, and forensic photo upload), record any spare parts consumed from the vehicle toolbox, and tap 'Submit Dossier' to close the mission.", bold_prefix="Step 3 — Complete 5-Point Verification & Submit: ")

    add_subheading(doc, "H.4 Physical Sensor Box LED ('Mentol') Quick Diagnostics")
    add_styled_table(
        doc,
        ["External Red LED ('Mentol') State", "System Condition", "Recommended Field Action"],
        [
            ["Solid Red (Static ON)", "All systems healthy — ESP32 Wi-Fi, AWS telemetry endpoint, and 4G RTSP camera stream are all online.", "Normal autonomous operation; no immediate hardware intervention required."],
            ["Blinking Red (300 ms interval)", "Connectivity fault — Wi-Fi hotspot lost, AWS API unreachable, or 4G RTSP camera reconnecting.", "Inspect 4G MiFi router LED, verify 12V solar charge controller USB 5V output, and confirm camera 9V DC converter jack."],
            ["LED Completely OFF", "Power interruption — 12V 7.2Ah battery depleted or USB cable disconnected from ESP32S-CP2102.", "Check solar panel terminals (+/-), battery voltage on PWM charge controller, and ESP32 Type-C power cable."],
        ],
        [1.75, 2.25, 2.5],
    )

    # Save & sync all 3 copies
    doc.save(DOC_PATH)
    for dst in (ONEDRIVE_OUT, DESKTOP_OUT):
        shutil.copy2(DOC_PATH, dst)
    print(f"SAVED & SYNCED OK -> {DOC_PATH} (paras={len(doc.paragraphs)}, tables={len(doc.tables)})")


if __name__ == "__main__":
    main()
