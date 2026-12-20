"""
SmartRiver Command — FYP Report CSIS3003 Update Pack Generator
Generates:
  1. 01_SmartRiver_ERD_Diagram.png (Vector Crow's Foot ERD matching src/types/supabase.ts)
  2. 02_SmartRiver_Circuit_Schematic_Latest.png (Rev 5.0 clean schematic, INA219 removed)
  3. 03_MultiRole_HQ_Admin_Plate.png (2x2 live HQ-ADMIN-01 desktop plate)
  4. 04_MultiRole_Field_Worker_Plate.png (4x1 live WORKER-01 mobile plate)
  5. 05_Evidence_Sungai_Johor_Kota_Tinggi.png (2x2 Sungai Johor real field evidence)
  6. 06_Evidence_Sungai_Skudai_Data_Capture.png (2x2 Sungai Skudai real debris & map evidence)
  7. FYP_Report_CSIS3003_2026B_Insert_Pack.docx (Formatted Academic Word Insert Pack)
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import cv2
import numpy as np
import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2")
OUT_DIR = SRC_DIR / "FYP_Report_Updates"
SHOTS_DIR = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_screenshots"
)
OLD_CIRCUIT_SVG = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\smartriver_circuit_schematic.svg"
)
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def _find_font(bold: bool = False) -> str:
    win_fonts = Path(r"C:\Windows\Fonts")
    for fn in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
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


def render_svg_via_chrome(svg_text: str, out_png: Path, width: int, height: int) -> None:
    """Wrap SVG in a margin-free HTML document and rasterize cleanly at 2x scale via headless Chrome."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        html_p = tmp / "render.html"
        b64_svg = svg_text.encode("utf-8")
        svg_file = tmp / "diagram.svg"
        svg_file.write_bytes(b64_svg)
        html = f"""<!doctype html>
<html>
<head><meta charset="utf-8"><style>
html, body {{ margin: 0; padding: 0; width: {width}px; height: {height}px; overflow: hidden; background: #ffffff; }}
img {{ display: block; width: {width}px; height: {height}px; }}
</style></head>
<body><img src="diagram.svg" width="{width}" height="{height}"></body>
</html>"""
        html_p.write_text(html, encoding="utf-8")
        uri = html_p.as_uri()
        cmd = [
            str(CHROME_EXE),
            "--headless=new",
            "--disable-gpu",
            f"--window-size={width},{height}",
            "--force-device-scale-factor=2",
            "--hide-scrollbars",
            f"--screenshot={str(out_png)}",
            uri,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if res.returncode != 0 or not out_png.exists():
            raise RuntimeError(f"Chrome headless failed ({res.returncode}): {res.stderr}")


# =====================================================================
# 1. SMART RIVER ERD DIAGRAM (SVG -> 3200x2040 PNG)
# =====================================================================
def build_erd_svg() -> str:
    """Author a zero-crossing Crow's Foot SVG ERD reflecting Supabase + Edge Schema."""
    # Schema entities: (id, x, y, w, header_bg, tag, title, attrs[(kind, name, typ)])
    # kind in {"PK", "FK", "COL"}
    entities = [
        (
            "sensor_nodes",
            45,
            118,
            320,
            "#0f766e",
            "EDGE IOT NODE",
            "sensor_nodes",
            [
                ("PK", "node_id", "VARCHAR(24)"),
                ("COL", "location_name", "TEXT"),
                ("COL", "river_sector", "TEXT"),
                ("COL", "box_lat", "DOUBLE PRECISION"),
                ("COL", "box_lon", "DOUBLE PRECISION"),
                ("COL", "geofence_radius_m", "INTEGER (100m)"),
                ("COL", "padlock_pin_hash", "TEXT"),
                ("COL", "rtsp_status", "VARCHAR(20)"),
            ],
        ),
        (
            "station_telemetry",
            45,
            465,
            320,
            "#0f766e",
            "SENSOR STREAM",
            "station_telemetry",
            [
                ("PK", "id", "BIGSERIAL"),
                ("FK", "node_id", "VARCHAR(24)"),
                ("COL", "esp32_state", "VARCHAR(16)"),
                ("COL", "temperature_c", "NUMERIC(5,2)"),
                ("COL", "humidity_pct", "NUMERIC(5,2)"),
                ("COL", "gas_ppm", "NUMERIC(7,2)"),
                ("COL", "dust_ug", "NUMERIC(7,3)"),
                ("COL", "risk_score", "INTEGER (0-100)"),
                ("COL", "status", "VARCHAR(24)"),
                ("COL", "payload", "JSONB"),
                ("COL", "recorded_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "work_orders",
            435,
            118,
            340,
            "#1d4ed8",
            "AI & DISPATCH",
            "work_orders",
            [
                ("PK", "task_id", "VARCHAR(32)"),
                ("FK", "node_id", "VARCHAR(24)"),
                ("FK", "assigned_to", "VARCHAR(32)"),
                ("FK", "verified_by", "VARCHAR(32)"),
                ("COL", "title", "TEXT"),
                ("COL", "severity", "VARCHAR(16)"),
                ("COL", "status", "VARCHAR(24)"),
                ("COL", "parts_used", "TEXT"),
                ("COL", "trigger_cctv_img", "TEXT"),
                ("COL", "proof_imgs", "JSONB"),
                ("COL", "completed_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "operators",
            435,
            495,
            340,
            "#1e293b",
            "RBAC IDENTITY",
            "operators",
            [
                ("PK", "operator_id", "VARCHAR(32)"),
                ("COL", "auth_user_id", "UUID (Auth)"),
                ("COL", "display_name", "TEXT"),
                ("COL", "role", "HQ_ADMIN | FIELD_WORKER"),
                ("COL", "gps_lat / gps_lon", "DOUBLE PRECISION"),
                ("COL", "trust_score", "INTEGER"),
                ("COL", "merit_points", "INTEGER"),
                ("COL", "rank_title", "TEXT"),
                ("COL", "streak_days", "INTEGER"),
                ("COL", "last_seen_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "daily_rondas",
            845,
            118,
            325,
            "#0284c7",
            "SHIFT PATROLS",
            "daily_rondas",
            [
                ("PK", "id", "BIGSERIAL"),
                ("FK", "operator_id", "VARCHAR(32)"),
                ("COL", "ronda_code", "VARCHAR(16)"),
                ("COL", "title", "TEXT"),
                ("COL", "scheduled_time", "VARCHAR(16)"),
                ("COL", "shift_date", "DATE"),
                ("COL", "done", "BOOLEAN"),
                ("COL", "gps_distance_m", "INTEGER"),
                ("COL", "proof_img", "TEXT"),
                ("COL", "done_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "audit_ledger",
            845,
            495,
            325,
            "#b45309",
            "TAMPER-EVIDENT LOG",
            "audit_ledger",
            [
                ("PK", "seq", "BIGSERIAL"),
                ("FK", "actor_id", "VARCHAR(32)"),
                ("COL", "event_type", "VARCHAR(40)"),
                ("COL", "target_id", "VARCHAR(40)"),
                ("COL", "payload", "JSONB"),
                ("COL", "prev_hash", "CHAR(64)"),
                ("COL", "entry_hash", "CHAR(64)"),
                ("COL", "created_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "inventory_items",
            1240,
            118,
            315,
            "#6d28d9",
            "WAREHOUSE STOCK",
            "inventory_items",
            [
                ("PK", "sku", "VARCHAR(32)"),
                ("COL", "name", "TEXT"),
                ("COL", "category", "PPE | SENSOR | LOCK"),
                ("COL", "warehouse_qty", "INTEGER"),
                ("COL", "par_per_toolbox", "INTEGER"),
                ("COL", "critical", "BOOLEAN"),
                ("COL", "image_url", "TEXT"),
                ("COL", "updated_at", "TIMESTAMPTZ"),
            ],
        ),
        (
            "worker_toolbox_items",
            1240,
            495,
            315,
            "#6d28d9",
            "FIELD TOOLBOX",
            "worker_toolbox_items",
            [
                ("PK", "id", "BIGSERIAL"),
                ("FK", "operator_id", "VARCHAR(32)"),
                ("FK", "sku", "VARCHAR(32)"),
                ("COL", "qty", "INTEGER"),
                ("COL", "par_qty", "INTEGER"),
                ("COL", "zone", "TEXT"),
                ("COL", "last_refill_proof", "TEXT"),
                ("COL", "updated_at", "TIMESTAMPTZ"),
            ],
        ),
    ]

    parts: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1020" width="1600" height="1020" '
        'font-family="\'Segoe UI\', -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif">',
        """  <defs>
    <pattern id="gSmall" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#f1f5f9" stroke-width="1"/>
    </pattern>
    <pattern id="gMajor" width="120" height="120" patternUnits="userSpaceOnUse">
      <rect width="120" height="120" fill="url(#gSmall)"/>
      <path d="M 120 0 L 0 0 0 120" fill="none" stroke="#e2e8f0" stroke-width="1.2"/>
    </pattern>
    <filter id="cardShadow" x="-4%" y="-4%" width="108%" height="110%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0f172a" flood-opacity="0.08"/>
    </filter>
  </defs>""",
        '  <rect width="1600" height="1020" fill="#ffffff"/>',
        '  <rect x="20" y="20" width="1560" height="980" rx="10" fill="url(#gMajor)" stroke="#cbd5e1" stroke-width="2"/>',
        '  <rect x="38" y="34" width="1524" height="66" rx="8" fill="#0f172a"/>',
        '  <text x="64" y="64" fill="#ffffff" font-size="22" font-weight="700" letter-spacing="0.3">SMARTRIVER COMMAND — ENTITY RELATIONSHIP DIAGRAM (ERD)</text>',
        '  <text x="64" y="86" fill="#94a3b8" font-size="13" font-weight="500">Supabase PostgreSQL Schema • Edge Telemetry • AI Work Orders • Field Ronda • Inventory • Hash-Chained Security Audit Ledger</text>',
        '  <rect x="1325" y="47" width="214" height="40" rx="6" fill="#0d9488"/>',
        '  <text x="1432" y="72" fill="#ffffff" font-size="13" font-weight="700" text-anchor="middle">8 ENTITIES · CROW\'S FOOT</text>',
    ]

    # Orthogonal relationship connectors drawn BEFORE entity boxes (endpoints sit cleanly at box borders)
    def draw_crowsfoot_v(x: float, y_one: float, y_many: float, go_down: bool, color: str, label: str, ly_offset: float = 0.0) -> None:
        d_dir = 1 if go_down else -1
        parts.append(f'  <line x1="{x}" y1="{y_one}" x2="{x}" y2="{y_many}" stroke="{color}" stroke-width="2.4"/>')
        # One bar at y_one
        y_bar = y_one + d_dir * 10
        parts.append(f'  <line x1="{x-8}" y1="{y_bar}" x2="{x+8}" y2="{y_bar}" stroke="{color}" stroke-width="2.4"/>')
        # Crow's foot + 0-circle at y_many
        y_join = y_many - d_dir * 14
        parts.append(f'  <line x1="{x}" y1="{y_join}" x2="{x-9}" y2="{y_many}" stroke="{color}" stroke-width="2.2"/>')
        parts.append(f'  <line x1="{x}" y1="{y_join}" x2="{x+9}" y2="{y_many}" stroke="{color}" stroke-width="2.2"/>')
        parts.append(f'  <circle cx="{x}" cy="{y_join - d_dir*7}" r="4.5" fill="#ffffff" stroke="{color}" stroke-width="2"/>')
        ym = (y_one + y_many) / 2 + ly_offset
        bw = max(92, len(label) * 7 + 18)
        parts.append(f'  <rect x="{x - bw/2}" y="{ym - 11}" width="{bw}" height="22" rx="11" fill="#ffffff" stroke="{color}" stroke-width="1.3"/>')
        parts.append(f'  <text x="{x}" y="{ym + 4}" fill="{color}" font-size="11.5" font-weight="700" text-anchor="middle">{escape(label)}</text>')

    def draw_crowsfoot_h(x_one: float, x_many: float, y: float, go_right: bool, color: str, label: str) -> None:
        d_dir = 1 if go_right else -1
        parts.append(f'  <line x1="{x_one}" y1="{y}" x2="{x_many}" y2="{y}" stroke="{color}" stroke-width="2.4"/>')
        x_bar = x_one + d_dir * 10
        parts.append(f'  <line x1="{x_bar}" y1="{y-8}" x2="{x_bar}" y2="{y+8}" stroke="{color}" stroke-width="2.4"/>')
        x_join = x_many - d_dir * 14
        parts.append(f'  <line x1="{x_join}" y1="{y}" x2="{x_many}" y2="{y-9}" stroke="{color}" stroke-width="2.2"/>')
        parts.append(f'  <line x1="{x_join}" y1="{y}" x2="{x_many}" y2="{y+9}" stroke="{color}" stroke-width="2.2"/>')
        parts.append(f'  <circle cx="{x_join - d_dir*7}" cy="{y}" r="4.5" fill="#ffffff" stroke="{color}" stroke-width="2"/>')
        xm = (x_one + x_many) / 2
        bw = max(62, len(label) * 7 + 16)
        parts.append(f'  <rect x="{xm - bw/2}" y="{y - 24}" width="{bw}" height="20" rx="10" fill="#ffffff" stroke="{color}" stroke-width="1.3"/>')
        parts.append(f'  <text x="{xm}" y="{y - 10}" fill="{color}" font-size="11" font-weight="700" text-anchor="middle">{escape(label)}</text>')

    # Entity bottom coordinates:
    # sensor_nodes: x=45..365, y=118..366
    # station_telemetry: x=45..365, y=465..780
    # work_orders: x=435..775, y=118..432
    # operators: x=435..775, y=495..785
    # daily_rondas: x=845..1170, y=118..408
    # audit_ledger: x=845..1170, y=495..740
    # inventory_items: x=1240..1555, y=118..366
    # worker_toolbox_items: x=1240..1555, y=495..740

    # 1. sensor_nodes -> station_telemetry (vertical at x=205)
    draw_crowsfoot_v(205, 366, 465, True, "#0f766e", "1 : 0..N streams")

    # 2. sensor_nodes -> work_orders (horizontal at y=220)
    draw_crowsfoot_h(365, 435, 220, True, "#0f766e", "triggers")

    # 3. operators -> work_orders (two clean verticals bottom-to-top: assigned_to & verified_by)
    draw_crowsfoot_v(535, 495, 438, False, "#1d4ed8", "assigned_to", ly_offset=-1)
    draw_crowsfoot_v(675, 495, 438, False, "#3b82f6", "verified_by", ly_offset=-1)

    # 4. operators -> daily_rondas (orthogonal corridor in x=808 gap between Col2 & Col3)
    parts.append('  <polyline points="775,525 810,525 810,245 845,245" fill="none" stroke="#0284c7" stroke-width="2.4"/>')
    parts.append('  <line x1="785" y1="517" x2="785" y2="533" stroke="#0284c7" stroke-width="2.4"/>')
    parts.append('  <line x1="831" y1="245" x2="845" y2="236" stroke="#0284c7" stroke-width="2.2"/>')
    parts.append('  <line x1="831" y1="245" x2="845" y2="254" stroke="#0284c7" stroke-width="2.2"/>')
    parts.append('  <circle cx="825" cy="245" r="4.5" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>')
    parts.append('  <rect x="760" y="365" width="100" height="22" rx="11" fill="#ffffff" stroke="#0284c7" stroke-width="1.3"/>')
    parts.append('  <text x="810" y="380" fill="#0284c7" font-size="11" font-weight="700" text-anchor="middle">1 : 0..N shifts</text>')

    # 5. operators -> audit_ledger (horizontal at y=620)
    draw_crowsfoot_h(775, 845, 620, True, "#b45309", "logs")

    # 6. inventory_items -> worker_toolbox_items (vertical at x=1398)
    draw_crowsfoot_v(1398, 366, 495, True, "#6d28d9", "1 : 0..N stock")

    # 7. operators -> worker_toolbox_items (clean corridor underneath row 2 at y=836)
    parts.append('  <polyline points="605,791 605,836 1398,836 1398,743" fill="none" stroke="#475569" stroke-width="2.4"/>')
    parts.append('  <line x1="597" y1="802" x2="613" y2="802" stroke="#475569" stroke-width="2.4"/>')
    parts.append('  <line x1="1398" y1="757" x2="1389" y2="743" stroke="#475569" stroke-width="2.2"/>')
    parts.append('  <line x1="1398" y1="757" x2="1407" y2="743" stroke="#475569" stroke-width="2.2"/>')
    parts.append('  <circle cx="1398" cy="764" r="4.5" fill="#ffffff" stroke="#475569" stroke-width="2"/>')
    parts.append('  <rect x="920" y="825" width="176" height="22" rx="11" fill="#ffffff" stroke="#475569" stroke-width="1.3"/>')
    parts.append('  <text x="1008" y="840" fill="#334155" font-size="11.5" font-weight="700" text-anchor="middle">1 : 0..N carries toolbox</text>')

    # Render each entity card cleanly
    for eid, x, y, w, hbg, tag, title, attrs in entities:
        row_h = 24
        head_h = 46
        card_h = head_h + len(attrs) * row_h + 10
        parts.append(f'  <g transform="translate({x}, {y})" filter="url(#cardShadow)">')
        parts.append(f'    <rect width="{w}" height="{card_h}" rx="8" fill="#ffffff" stroke="{hbg}" stroke-width="2"/>')
        parts.append(f'    <path d="M 0 8 Q 0 0 8 0 L {w-8} 0 Q {w} 0 {w} 8 L {w} {head_h} L 0 {head_h} Z" fill="{hbg}"/>')
        parts.append(f'    <text x="14" y="18" fill="#cbd5e1" font-size="10" font-weight="700" letter-spacing="0.8">{escape(tag)}</text>')
        parts.append(f'    <text x="14" y="37" fill="#ffffff" font-size="15.5" font-weight="700">{escape(title)}</text>')

        ry = head_h + 6
        for k, col_name, col_type in attrs:
            if k == "PK":
                parts.append(f'    <rect x="10" y="{ry+3}" width="26" height="16" rx="4" fill="#fef3c7" stroke="#d97706" stroke-width="1"/>')
                parts.append(f'    <text x="23" y="{ry+15}" fill="#92400e" font-size="10" font-weight="700" text-anchor="middle">PK</text>')
            elif k == "FK":
                parts.append(f'    <rect x="10" y="{ry+3}" width="26" height="16" rx="4" fill="#ccfbf1" stroke="#0d9488" stroke-width="1"/>')
                parts.append(f'    <text x="23" y="{ry+15}" fill="#0f766e" font-size="10" font-weight="700" text-anchor="middle">FK</text>')
            else:
                parts.append(f'    <circle cx="23" cy="{ry+11}" r="2.8" fill="#94a3b8"/>')
            parts.append(
                f'    <text x="44" y="{ry+15}" fill="#0f172a" font-size="12" font-family="Consolas, monospace" font-weight="{"700" if k in ("PK","FK") else "600"}">{escape(col_name)}</text>'
            )
            parts.append(
                f'    <text x="{w-12}" y="{ry+15}" fill="#64748b" font-size="11" font-family="Consolas, monospace" text-anchor="end">{escape(col_type)}</text>'
            )
            ry += row_h
        parts.append("  </g>")

    # Bottom Academic Legend Bar
    parts.append('  <g transform="translate(38, 882)">')
    parts.append('    <rect width="1524" height="98" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>')
    parts.append('    <text x="22" y="27" fill="#0f172a" font-size="13" font-weight="700">NOTATION &amp; ARCHITECTURAL NOTES:</text>')

    parts.append('    <rect x="22" y="42" width="28" height="16" rx="4" fill="#fef3c7" stroke="#d97706"/>')
    parts.append('    <text x="36" y="54" fill="#92400e" font-size="10" font-weight="700" text-anchor="middle">PK</text>')
    parts.append('    <text x="58" y="55" fill="#1e293b" font-size="12.5" font-weight="600">Primary Key</text>')

    parts.append('    <rect x="175" y="42" width="28" height="16" rx="4" fill="#ccfbf1" stroke="#0d9488"/>')
    parts.append('    <text x="189" y="54" fill="#0f766e" font-size="10" font-weight="700" text-anchor="middle">FK</text>')
    parts.append('    <text x="211" y="55" fill="#1e293b" font-size="12.5" font-weight="600">Foreign Key Reference</text>')

    parts.append('    <line x1="400" y1="50" x2="465" y2="50" stroke="#0f766e" stroke-width="2.4"/>')
    parts.append('    <line x1="410" y1="43" x2="410" y2="57" stroke="#0f766e" stroke-width="2.4"/>')
    parts.append('    <circle cx="445" cy="50" r="4.5" fill="#ffffff" stroke="#0f766e" stroke-width="2"/>')
    parts.append('    <line x1="452" y1="50" x2="465" y2="42" stroke="#0f766e" stroke-width="2.2"/>')
    parts.append('    <line x1="452" y1="50" x2="465" y2="58" stroke="#0f766e" stroke-width="2.2"/>')
    parts.append('    <text x="478" y="55" fill="#1e293b" font-size="12.5" font-weight="600">One-to-Many (1 : 0..N) Crow\'s Foot Relationship</text>')

    parts.append('    <text x="22" y="81" fill="#475569" font-size="12">• Database: Supabase PostgreSQL 17.1 with Row-Level Security (RLS)  |  Edge-to-Cloud Sync: EC2 REST Bridge &amp; Dual-Write Ledger  |  Field Security: 100m GPS Geofence + SHA-256 Hash Chain (audit_ledger)</text>')
    parts.append("  </g>")
    parts.append("</svg>")
    return "\n".join(parts)


# =====================================================================
# 2. LATEST CIRCUIT SCHEMATIC SVG (REV 5.0)
# =====================================================================
def build_latest_circuit_svg() -> str:
    raw = OLD_CIRCUIT_SVG.read_text(encoding="utf-8")
    raw = raw.replace("REV 4.0 · VERIFIED PINOUT", "REV 5.0 · PRODUCTION")
    raw = raw.replace(
        "rtsp://&lt;CAMERA-IP&gt;:554/stream2",
        "4G RTSP Stream (H.264 / Ch.2)",
    )
    raw = raw.replace(
        "4G MiFi (SSID: &lt;REDACTED&gt;)",
        "4G LTE Wi-Fi Hotspot (Private)",
    )
    raw = raw.replace(
        "• Server Endpoint: POST http://&lt;CLOUD-SERVER-IP&gt;:8080/api/sensors  |  Device ID: NODE-01  |  INA219 Removed (Clean 3-Sensor Setup)",
        "• Telemetry Link: HTTPS REST API → Cloud Server (Device ID: NODE-01)  |  INA219 Removed (Clean 3-Sensor Setup)  |  Security: IP65 Enclosure + Mechanical Padlock Vault",
    )
    return raw


# =====================================================================
# 3. ACADEMIC MULTI-ROLE & FIELD EVIDENCE PLATES (HIGH-RES PIL)
# =====================================================================
def fit_contain(bgr: np.ndarray, bw: int, bh: int, bg_rgb=(248, 250, 252)) -> Image.Image:
    ih, iw = bgr.shape[:2]
    sc = min(bw / iw, bh / ih)
    nw, nh = max(1, int(round(iw * sc))), max(1, int(round(ih * sc)))
    rs = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LANCZOS4)
    rgb = cv2.cvtColor(rs, cv2.COLOR_BGR2RGB)
    canvas = Image.new("RGB", (bw, bh), bg_rgb)
    tile = Image.fromarray(rgb)
    canvas.paste(tile, ((bw - nw) // 2, (bh - nh) // 2))
    return canvas


def fit_cover(bgr: np.ndarray, bw: int, bh: int) -> Image.Image:
    ih, iw = bgr.shape[:2]
    sc = max(bw / iw, bh / ih)
    nw, nh = max(bw, int(round(iw * sc))), max(bh, int(round(ih * sc)))
    rs = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LANCZOS4)
    x0, y0 = (nw - bw) // 2, (nh - bh) // 2
    crop = rs[y0 : y0 + bh, x0 : x0 + bw]
    return Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))


def read_frame_at(vid_path: Path, t_sec: float, crop_browser: bool = False) -> np.ndarray:
    cap = cv2.VideoCapture(str(vid_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    idx = min(total - 1, max(0, int(round(t_sec * fps))))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, fr = cap.read()
    cap.release()
    if not ok or fr is None:
        raise RuntimeError(f"Failed to read {vid_path} at {t_sec}s")
    if crop_browser:
        fr = fr[82:-48, 0:-1].copy()
    return fr


def build_2x2_plate(
    out_path: Path,
    header_title: str,
    header_sub: str,
    panels: list[tuple[np.ndarray, str, str, bool]],
) -> None:
    pw, ph = 2400, 1580
    canvas = Image.new("RGB", (pw, ph), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    # Clean header strip
    d.rounded_rectangle((36, 24, pw - 36, 114), radius=12, fill=(15, 23, 42))
    d.text((64, 42), header_title, font=font(30, True), fill=(255, 255, 255))
    d.text((64, 82), header_sub, font=font(18, False), fill=(148, 163, 184))

    margin_x, top_y, gap_x, gap_y = 36, 138, 32, 30
    cw = (pw - 2 * margin_x - gap_x) // 2
    ch = (ph - top_y - 36 - gap_y) // 2
    cap_h = 54

    f_badge = font(20, True)
    f_cap = font(21, True)

    for idx, (bgr, sub_letter, label, is_cover) in enumerate(panels[:4]):
        r, c = divmod(idx, 2)
        x0 = margin_x + c * (cw + gap_x)
        y0 = top_y + r * (ch + gap_y)
        img_h = ch - cap_h
        tile = fit_cover(bgr, cw - 8, img_h - 8) if is_cover else fit_contain(bgr, cw - 8, img_h - 8)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=12, fill=(248, 250, 252), outline=(203, 213, 225), width=2)
        canvas.paste(tile, (x0 + 4, y0 + 4))
        # Caption bar
        d.rectangle((x0 + 2, y0 + img_h, x0 + cw - 2, y0 + ch - 2), fill=(241, 245, 249))
        d.line((x0 + 2, y0 + img_h, x0 + cw - 2, y0 + img_h), fill=(203, 213, 225), width=2)
        d.rounded_rectangle((x0 + 14, y0 + img_h + 11, x0 + 58, y0 + ch - 11), radius=8, fill=(13, 148, 136))
        d.text((x0 + 36, y0 + img_h + cap_h // 2), sub_letter, font=f_badge, fill=(255, 255, 255), anchor="mm")
        d.text((x0 + 72, y0 + img_h + cap_h // 2), label, font=f_cap, fill=(15, 23, 42), anchor="lm")

    canvas.save(str(out_path), quality=95)


def build_4phone_plate(out_path: Path) -> None:
    pw, ph = 2400, 1280
    canvas = Image.new("RGB", (pw, ph), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((36, 24, pw - 36, 114), radius=12, fill=(15, 23, 42))
    d.text((64, 42), "FIELD WORKER MOBILE ROLE (WORKER-01) — LIVE PWA SCREENS", font=font(30, True), fill=(255, 255, 255))
    d.text((64, 82), "Captured live from https://smartriver-command.vercel.app at 412x892 mobile viewport", font=font(18, False), fill=(148, 163, 184))

    items = [
        (SHOTS_DIR / "login_rbac.png", "(a)", "RBAC Multi-Role Sign-In"),
        (SHOTS_DIR / "worker_portal.png", "(b)", "Field Worker Portal & Box Distance"),
        (SHOTS_DIR / "worker_vault.png", "(c)", "GPS-Gated Padlock Security Vault"),
        (SHOTS_DIR / "worker_ronda_or_stock.png", "(d)", "Scheduled Daily RONDA Patrols"),
    ]
    margin_x, top_y, gap = 42, 142, 34
    cw = (pw - 2 * margin_x - 3 * gap) // 4
    ch = ph - top_y - 36
    cap_h = 58
    f_badge = font(19, True)
    f_cap = font(20, True)

    for idx, (img_p, badge, lbl) in enumerate(items):
        bgr = cv2.imread(str(img_p))
        x0 = margin_x + idx * (cw + gap)
        y0 = top_y
        img_h = ch - cap_h
        tile = fit_contain(bgr, cw - 10, img_h - 10, bg_rgb=(241, 245, 249))
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=14, fill=(241, 245, 249), outline=(203, 213, 225), width=2)
        canvas.paste(tile, (x0 + 5, y0 + 5))
        d.rectangle((x0 + 2, y0 + img_h, x0 + cw - 2, y0 + ch - 2), fill=(248, 250, 252))
        d.line((x0 + 2, y0 + img_h, x0 + cw - 2, y0 + img_h), fill=(203, 213, 225), width=2)
        d.rounded_rectangle((x0 + 12, y0 + img_h + 13, x0 + 54, y0 + ch - 13), radius=8, fill=(13, 148, 136))
        d.text((x0 + 33, y0 + img_h + cap_h // 2), badge, font=f_badge, fill=(255, 255, 255), anchor="mm")
        d.text((x0 + 66, y0 + img_h + cap_h // 2), lbl, font=f_cap, fill=(15, 23, 42), anchor="lm")

    canvas.save(str(out_path), quality=95)


# =====================================================================
# 4. ACADEMIC WORD DOCUMENT GENERATOR (.DOCX INSERT PACK)
# =====================================================================
def _set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _add_table(doc: docx.Document, headers: list[str], rows: list[list[str]], col_widths_in: list[float]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        cell.width = Inches(col_widths_in[ci])
        _set_cell_shading(cell, "0F172A")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for ri, row in enumerate(rows):
        bg = "F8FAFC" if ri % 2 == 1 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = tbl.rows[ri + 1].cells[ci]
            cell.width = Inches(col_widths_in[ci])
            _set_cell_shading(cell, bg)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.0)
            r.font.color.rgb = RGBColor(15, 23, 42)
    doc.add_paragraph()


def _add_body(doc: docx.Document, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(8)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(12)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)


def _add_heading(doc: docx.Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.name = "Times New Roman"
        r.font.color.rgb = RGBColor(15, 23, 42)


def _add_figure(doc: docx.Document, img_path: Path, caption: str, width_in: float = 6.3) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(12)
    rc = p_cap.add_run(caption)
    rc.bold = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(10.5)
    rc.font.color.rgb = RGBColor(51, 65, 85)


def build_insert_docx(out_docx: Path) -> None:
    doc = docx.Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.85)
    sec.bottom_margin = Inches(0.85)
    sec.left_margin = Inches(0.95)
    sec.right_margin = Inches(0.95)

    # Banner Title
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = t.add_run("CSIS3003 Project — Updated Chapters, Figures & Acknowledgements Pack\n(SmartRiver Command: AI Image Processing & IoT River Surveillance)")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(14)
    rt.font.color.rgb = RGBColor(15, 23, 42)

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rn = note.add_run("Ready-to-paste replacement sections for FYP_Report_CSIS3003_2026B.docx")
    rn.italic = True
    rn.font.name = "Times New Roman"
    rn.font.size = Pt(10.5)
    rn.font.color.rgb = RGBColor(71, 85, 105)

    # 1. ACKNOWLEDGEMENTS
    _add_heading(doc, "Acknowledgements", level=1)
    _add_body(
        doc,
        "First and foremost, we would like to express our deepest appreciation and sincere gratitude to our project supervisor and lecturer, Dr. So Yong Quay, of the Faculty of Engineering and Information Technology, Southern University College. His continuous academic guidance, constructive feedback, technical insights, and patient mentorship throughout CSIS3003 were instrumental in shaping this system from initial concept through live riverbank deployment.",
    )
    _add_body(
        doc,
        "We also owe heartfelt gratitude to Law Hong Yik's mother, who served as an invaluable personal advisor to this project, providing steady encouragement, practical decision-making perspective, and unwavering moral support across every milestone and field test.",
    )
    _add_body(
        doc,
        "Special appreciation is dedicated to Law Hong Yik's father, as the financial stakeholder of this project, whose generous funding made it possible to procure the ESP32 microcontrollers, environmental gas and optical dust sensors, 18V solar panel, 12V SLA battery, 4G LTE camera hardware, weatherproof enclosure, and multiple field deployment trips across Johor riverbanks.",
    )
    _add_body(
        doc,
        "Furthermore, we extend our sincere thanks to our cousin, serving as the project's electrical advisor and technical expert, for his hands-on consultation regarding solar charge controller wiring, LM2596 DC-DC step-down power regulation, optical dust RC filter protection, ADC 3.3V safety dividers, and enclosure field troubleshooting.",
    )
    _add_body(
        doc,
        "Finally, we thank project teammate Tan Chun Kiat (D250184B) as well as our fellow students and laboratory staff at Southern University College for their collaboration and constructive feedback during system testing and evaluation.",
    )

    doc.add_page_break()

    # 2. CHAPTER 4: ERD
    _add_heading(doc, "Chapter 4 Addition — Database Schema & Entity Relationship Diagram (ERD)", level=1)
    _add_body(
        doc,
        "To support multi-role access control (HQ Admin and Field Worker), real-time IoT telemetry streaming, automated YOLO11n anomaly dispatch, inventory tracking, and tamper-evident padlock auditing, the backend persists operational data in a normalized Supabase PostgreSQL database paired with EC2 state synchronization. Figure 4.1 illustrates the complete Entity Relationship Diagram (ERD) using Crow's Foot cardinality notation across eight core entities.",
    )
    _add_figure(
        doc,
        OUT_DIR / "01_SmartRiver_ERD_Diagram.png",
        "Figure 4.1 SmartRiver Command Entity Relationship Diagram (Supabase PostgreSQL Relational Schema)",
    )
    _add_table(
        doc,
        ["Entity Name", "Primary Key", "Foreign Key(s)", "Core Responsibility in SmartRiver"],
        [
            ["sensor_nodes", "node_id", "—", "Edge station registry storing GPS coordinates, 100m geofence radius, padlock hash, and river sector metadata."],
            ["station_telemetry", "id", "node_id → sensor_nodes", "Time-series sensor readings from ESP32 (DHT11 temp/humidity, MQ-2 gas, Sharp dust, risk index, JSONB payload)."],
            ["operators", "operator_id", "auth_user_id (Supabase Auth)", "RBAC operator profiles (HQ_ADMIN, FIELD_WORKER), live GPS coordinates, trust score, merit points, and streak rank."],
            ["work_orders", "task_id", "node_id, assigned_to, verified_by", "Auto-generated AI alerts and manual tasks linking trigger CCTV evidence, SOP checklist, parts used, and photo proof."],
            ["daily_rondas", "id", "operator_id → operators", "Scheduled daily inspection rounds (WF-01 to WF-05) logging completion status, GPS box proximity, and verification photo."],
            ["inventory_items", "sku", "—", "Central warehouse spare parts (MQ-2, DHT11, Sharp Dust, ESP32, 4G Cam, PART-LOCK padlock) and PPE stock thresholds."],
            ["worker_toolbox_items", "id", "operator_id, sku", "Per-worker mobile toolbox allocations, compartment zones, par quantities, and refill proof tracking."],
            ["audit_ledger", "seq", "actor_id → operators", "SHA-256 hash-chained audit trail recording padlock PIN reveals, station relocations, sign-ins, and lock verifications."],
        ],
        [1.45, 0.95, 1.5, 2.6],
    )

    # 3. CHAPTER 4: LATEST CIRCUIT DIAGRAM
    _add_heading(doc, "Chapter 4 Addition — Latest Production Hardware Circuit Schematic (Rev 5.0)", level=1)
    _add_body(
        doc,
        "Following physical field validation, the hardware architecture was streamlined into Revision 5.0 by removing the external INA219 current sensor module to simplify internal wiring and reduce I2C bus failure points inside humid riverbank enclosures, while migrating the MQ-2 digital alarm signal off ESP32 boot-strapping pin GPIO 5 onto GPIO 27. As shown in Figure 4.2, an 18V solar panel feeds a 12V PWM solar charge controller and 7.2Ah SLA battery, supplying regulated 5V USB power to both the 4G Wi-Fi hotspot and ESP32S-CP2102 microcontroller alongside an LM2596 12V-to-9V step-down buck converter for the 4G RTSP CCTV camera.",
    )
    _add_figure(
        doc,
        OUT_DIR / "02_SmartRiver_Circuit_Schematic_Latest.png",
        "Figure 4.2 Latest Production Hardware Circuit Schematic (Rev 5.0 — INA219 Removed, Clean 3-Sensor Setup)",
    )
    _add_table(
        doc,
        ["Module / Component", "Power Rail", "ESP32S-CP2102 Pin(s)", "Signal & Safety Conditioning"],
        [
            ["Sharp GP2Y1014AU0F Optical Dust", "5V (VIN) / GND", "GPIO 13 (LED), GPIO 35 (Vo)", "150Ω current-limiting resistor + 220µF RC decoupling cap on V-LED; optional 10kΩ+20kΩ ADC divider."],
            ["MQ-2 Flammable Gas & Smoke", "5V (VIN) / GND", "GPIO 34 (AO), GPIO 27 (DO)", "Moved DO off GPIO 5 boot pin to GPIO 27; ADC1_CH6 safe during Wi-Fi TX."],
            ["DHT11 Temperature & Humidity", "3.3V (3V3) / GND", "GPIO 4 (DATA)", "Single-wire digital bus with last-valid-reading glitch filter in firmware."],
            ["Red Status Indicator LED (Mentol)", "GPIO 26 / GND", "GPIO 26 + Board LED GPIO 2", "220Ω series resistor; blinks when offline/reconnecting, static ON when all links OK."],
            ["4G RTSP Camera & 4G Hotspot", "9V Buck / 5V USB", "Wireless 4G Wi-Fi / RTSP", "LM2596 steps 12V LOAD down to 9V DC for camera; hotspot powered via controller USB 1."],
        ],
        [1.8, 1.1, 1.5, 2.1],
    )

    doc.add_page_break()

    # 4. CHAPTER 5: MULTI-ROLE SYSTEM SCREENSHOTS
    _add_heading(doc, "Chapter 5 Addition — Multi-Role System Interface Verification", level=1)
    _add_body(
        doc,
        "The deployed web and Progressive Web App (PWA) platform was verified live on production URL smartriver-command.vercel.app across two distinct Role-Based Access Control (RBAC) workspaces: Headquarters Administration (HQ-ADMIN-01) on desktop and Field Operations (WORKER-01) on mobile. Figure 5.1 presents the HQ Admin desktop suite covering real-time sensor telemetry, interactive Leaflet GIS mapping with 100m geofence visualization, automated YOLO11n CCTV task evidence modals, and central warehouse/toolbox inventory management.",
    )
    _add_figure(
        doc,
        OUT_DIR / "03_MultiRole_HQ_Admin_Plate.png",
        "Figure 5.1 HQ Admin Desktop Role Screens: (a) Overview Telemetry, (b) Leaflet GIS Map, (c) YOLO11n Problem Alert Modal, and (d) Inventory Catalog",
    )
    _add_body(
        doc,
        "Correspondingly, Figure 5.2 demonstrates the responsive Field Worker mobile portal (412×892 viewport), highlighting role selection, real-time GPS proximity calculation ('At Box · 21m–33m'), the geofence-locked Sensor Box Padlock Vault (requiring on-site proximity before revealing the 3-digit padlock PIN for 60 seconds), and scheduled daily RONDA checklists.",
    )
    _add_figure(
        doc,
        OUT_DIR / "04_MultiRole_Field_Worker_Plate.png",
        "Figure 5.2 Field Worker Mobile PWA Screens: (a) RBAC Login, (b) Worker Portal, (c) Geofence Padlock Security Vault, and (d) Scheduled Daily RONDA Shifts",
    )

    doc.add_page_break()

    # 5. CHAPTER 5: SUNGAI JOHOR & SUNGAI SKUDAI FIELD EVIDENCE
    _add_heading(doc, "Chapter 5 Addition — Field Data Collection Evidence (Sungai Johor & Sungai Skudai)", level=1)
    _add_body(
        doc,
        "To evaluate real-world robustness across varying river environments, telemetry rates, and floating debris conditions, the SmartRiver hardware node was physically deployed and tested across two distinct river locations in Johor, Malaysia: Sungai Johor (Kota Tinggi Bridge Sector) and Sungai Skudai (Jalan Selatan Utama Sector, Johor Bahru).",
    )
    _add_figure(
        doc,
        OUT_DIR / "05_Evidence_Sungai_Johor_Kota_Tinggi.png",
        "Figure 5.3 Field Deployment Evidence at Sungai Johor (Kota Tinggi Bridge): (a) Bridge Landmark, (b) Solar Panel & 4G Dome Camera, (c) On-Site Laptop Telemetry Verification, and (d) Internal ESP32 Array & Mechanical Padlock Strap",
    )
    _add_figure(
        doc,
        OUT_DIR / "06_Evidence_Sungai_Skudai_Data_Capture.png",
        "Figure 5.4 Field Data Capture Evidence at Sungai Skudai (Jalan Selatan Utama, Johor Bahru): (a) Live Leaflet GPS Map Pin, (b) Outfall & Floating Debris Sector, (c) Surface Turbidity & Floating Waste Sampling, and (d) Live YOLO11n Detection & Alert Dashboard",
    )
    _add_table(
        doc,
        ["Field Parameter", "Site A: Sungai Johor (Kota Tinggi)", "Site B: Sungai Skudai (Johor Bahru)"],
        [
            ["Deployment Zone", "Kota Tinggi Waterfront / Bridge Railing Sector", "Jalan Selatan Utama Riverbank Sector (1.53429°N, 103.68179°E)"],
            ["Primary Test Objective", "Full off-grid solar autonomy, railing mount stability, 4G RTSP baseline, & padlock vault audit.", "1-Tap GPS relocation workflow, multi-item floating debris AI detection, & CIE-Lab water scoring."],
            ["Hardware Validation", "18V PV + 12V SLA powered ESP32 + 4G camera continuously; laptop field-verified packets on site.", "Confirmed live floating waste triggers Auto Problem Alert work orders with worker GPS proximity."],
            ["Key Findings", "Zero external AC wiring needed; shielded air intake stabilized optical dust & MQ-2 readings.", "YOLO11n model accurately flagged floating plastic items despite surface glare & murky runoff."],
        ],
        [1.55, 2.45, 2.5],
    )

    doc.save(str(out_docx))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/6] Rendering SmartRiver ERD diagram via headless Chrome...")
    erd_svg_p = OUT_DIR / "01_SmartRiver_ERD_Diagram.svg"
    erd_png_p = OUT_DIR / "01_SmartRiver_ERD_Diagram.png"
    erd_svg = build_erd_svg()
    erd_svg_p.write_text(erd_svg, encoding="utf-8")
    render_svg_via_chrome(erd_svg, erd_png_p, width=1600, height=1020)

    print("[2/6] Rendering Latest Production Circuit Schematic (Rev 5.0) via headless Chrome...")
    cir_svg_p = OUT_DIR / "02_SmartRiver_Circuit_Schematic_Latest.svg"
    cir_png_p = OUT_DIR / "02_SmartRiver_Circuit_Schematic_Latest.png"
    cir_svg = build_latest_circuit_svg()
    cir_svg_p.write_text(cir_svg, encoding="utf-8")
    render_svg_via_chrome(cir_svg, cir_png_p, width=1800, height=1120)

    print("[3/6] Building HQ Admin 2x2 screenshot plate...")
    build_2x2_plate(
        OUT_DIR / "03_MultiRole_HQ_Admin_Plate.png",
        "HQ ADMIN ROLE (HQ-ADMIN-01) — LIVE WEB COMMAND SCREENS",
        "Captured live from https://smartriver-command.vercel.app at 1440x900 desktop viewport",
        [
            (cv2.imread(str(SHOTS_DIR / "hq_overview.png")), "(a)", "HQ Overview Telemetry & River Camera", False),
            (cv2.imread(str(SHOTS_DIR / "hq_map.png")), "(b)", "Interactive Leaflet GIS Map & 100m Geofence", False),
            (cv2.imread(str(SHOTS_DIR / "hq_tasks.png")), "(c)", "YOLO11n Auto Problem Alert & CCTV Proof", False),
            (cv2.imread(str(SHOTS_DIR / "hq_inventory.png")), "(d)", "Warehouse Stock & Field Toolbox Catalog", False),
        ],
    )

    print("[4/6] Building Field Worker 4-panel mobile screenshot plate...")
    build_4phone_plate(OUT_DIR / "04_MultiRole_Field_Worker_Plate.png")

    print("[5/6] Building Sungai Johor & Sungai Skudai river field evidence plates...")
    # Sungai Johor (Kota Tinggi) 2x2: photo_16, photo_15, photo_12 (full laptop+box), side-by-side wiring + padlock
    fr_inside = read_frame_at(SRC_DIR / "IMG_8840.mp4", 6.8)
    p_lock = cv2.imread(str(SRC_DIR / "photo_1_2026-12-14_10-25-09.jpg"))
    split_d = Image.new("RGB", (1140, 620), (248, 250, 252))
    split_d.paste(fit_cover(fr_inside, 566, 620), (0, 0))
    split_d.paste(fit_cover(p_lock, 566, 620), (574, 0))
    split_d_bgr = cv2.cvtColor(np.array(split_d), cv2.COLOR_RGB2BGR)

    build_2x2_plate(
        OUT_DIR / "05_Evidence_Sungai_Johor_Kota_Tinggi.png",
        "FIELD DEPLOYMENT EVIDENCE — SUNGAI JOHOR (KOTA TINGGI SECTOR)",
        "Physical Solar Edge Hardware, Live Telemetry Verification & Anti-Tamper Padlock Integration",
        [
            (cv2.imread(str(SRC_DIR / "photo_16_2026-12-14_10-25-09.jpg")), "(a)", "Sungai Johor Bridge Waterfront Deployment Site", True),
            (cv2.imread(str(SRC_DIR / "photo_15_2026-12-14_10-25-09.jpg")), "(b)", "Mounted 18V Solar Panel & 4G Dome CCTV Camera", True),
            (cv2.imread(str(SRC_DIR / "photo_12_2026-12-14_10-25-09.jpg")), "(c)", "On-Site Riverbank Telemetry Check via Laptop", False),
            (split_d_bgr, "(d)", "Internal ESP32 Wiring & Mechanical Padlock Vault", True),
        ],
    )

    # Sungai Skudai 2x2: hq_map.png, IMG_8892.mp4 @ 2.5s, IMG_8893.mp4 @ 2.0s, 154816.mp4 cropped @ 85s
    fr_skudai_1 = read_frame_at(SRC_DIR / "IMG_8892.mp4", 2.5)
    fr_skudai_2 = read_frame_at(SRC_DIR / "IMG_8893.mp4", 2.0)
    fr_skudai_ai = read_frame_at(SRC_DIR / "Screen Recording 2026-12-13 154816.mp4", 85.0, crop_browser=True)

    build_2x2_plate(
        OUT_DIR / "06_Evidence_Sungai_Skudai_Data_Capture.png",
        "FIELD DATA CAPTURE EVIDENCE — SUNGAI SKUDAI (JALAN SELATAN UTAMA, JB)",
        "Live GPS Station Relocation (1.53429°N, 103.68179°E), River Debris Sampling & YOLO11n Detection",
        [
            (cv2.imread(str(SHOTS_DIR / "hq_map.png")), "(a)", "GPS Relocation Pin: Jalan Selatan Utama (Sungai Skudai)", False),
            (fr_skudai_1, "(b)", "Sungai Skudai Outfall & Floating Debris Capture Zone", True),
            (fr_skudai_2, "(c)", "Close-Up Surface Turbidity & Floating Waste Sampling", True),
            (fr_skudai_ai, "(d)", "Live YOLO11n Floating Debris Inference & Telemetry Alert", False),
        ],
    )

    print("[6/6] Generating FYP_Report_CSIS3003_2026B_Insert_Pack.docx...")
    out_docx = OUT_DIR / "FYP_Report_CSIS3003_2026B_Insert_Pack.docx"
    build_insert_docx(out_docx)

    for fn in sorted(OUT_DIR.iterdir()):
        print(f"  Created: {fn.name} ({fn.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
