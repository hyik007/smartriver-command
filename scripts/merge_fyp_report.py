"""
SmartRiver Command — Merge Update Pack into FYP_Report_CSIS3003_2026B.docx
Creates a safety backup first, then updates Acknowledgements, ERD (Figure 4.3),
Latest Circuit Schematic (Figure 5.3), live multi-role screenshots (Figures 5.4-5.11),
and adds Section 5.3.5 Sungai Johor & Sungai Skudai Field Data Evidence.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor

TARGET_DOCX = Path(r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx")
BACKUP_DOCX = Path(r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_BACKUP.docx")
PACK_DIR = Path(r"C:\Users\Hong Yik\Downloads\fyp2\FYP_Report_Updates")
SHOTS_DIR = Path(
    r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\ad_screenshots"
)


def _has_img(p: docx.text.paragraph.Paragraph) -> bool:
    return bool(p._element.xpath(".//*[local-name()='blip']"))


def _clear_runs(p: docx.text.paragraph.Paragraph) -> None:
    for child in list(p._p):
        if child.tag.endswith("}r") or child.tag.endswith("}hyperlink"):
            p._p.remove(child)


def replace_paragraph_with_image(p: docx.text.paragraph.Paragraph, img_path: Path, width_in: float) -> None:
    _clear_runs(p)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(str(img_path), width=Inches(width_in))


def set_paragraph_text(
    p: docx.text.paragraph.Paragraph,
    text: str,
    bold: bool = False,
    italic: bool = False,
    size_pt: float = 12.0,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    color_rgb: tuple[int, int, int] = (15, 23, 42),
) -> None:
    _clear_runs(p)
    p.alignment = align
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.name = "Times New Roman"
    r.font.size = Pt(size_pt)
    r.font.color.rgb = RGBColor(*color_rgb)


def insert_para_after(
    doc: docx.Document,
    anchor: docx.text.paragraph.Paragraph,
    text: str = "",
    style: str | None = None,
    bold: bool = False,
    italic: bool = False,
    size_pt: float = 12.0,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    color_rgb: tuple[int, int, int] = (15, 23, 42),
    space_before_pt: float = 2.0,
    space_after_pt: float = 8.0,
) -> docx.text.paragraph.Paragraph:
    np = doc.add_paragraph(style=style)
    np.alignment = align
    np.paragraph_format.space_before = Pt(space_before_pt)
    np.paragraph_format.space_after = Pt(space_after_pt)
    if text:
        r = np.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = "Times New Roman"
        r.font.size = Pt(size_pt)
        r.font.color.rgb = RGBColor(*color_rgb)
    anchor._p.addnext(np._p)
    return np


def insert_para_before(
    doc: docx.Document,
    anchor: docx.text.paragraph.Paragraph,
    text: str = "",
    style: str | None = None,
    bold: bool = False,
    italic: bool = False,
    size_pt: float = 12.0,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    color_rgb: tuple[int, int, int] = (15, 23, 42),
    space_before_pt: float = 4.0,
    space_after_pt: float = 8.0,
    line_spacing: float | None = 1.5,
) -> docx.text.paragraph.Paragraph:
    np = doc.add_paragraph(style=style)
    np.alignment = align
    np.paragraph_format.space_before = Pt(space_before_pt)
    np.paragraph_format.space_after = Pt(space_after_pt)
    if line_spacing and not (style and style.startswith("Heading")):
        np.paragraph_format.line_spacing = line_spacing
    if text:
        r = np.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = "Times New Roman"
        if not (style and style.startswith("Heading")):
            r.font.size = Pt(size_pt)
            r.font.color.rgb = RGBColor(*color_rgb)
    anchor._p.addprevious(np._p)
    return np


def insert_image_before(
    doc: docx.Document,
    anchor: docx.text.paragraph.Paragraph,
    img_path: Path,
    width_in: float,
) -> docx.text.paragraph.Paragraph:
    np = doc.add_paragraph()
    np.alignment = WD_ALIGN_PARAGRAPH.CENTER
    np.paragraph_format.space_before = Pt(6)
    np.paragraph_format.space_after = Pt(4)
    np.add_run().add_picture(str(img_path), width=Inches(width_in))
    anchor._p.addprevious(np._p)
    return np


def _set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def insert_table_before(
    doc: docx.Document,
    anchor: docx.text.paragraph.Paragraph,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float],
) -> None:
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
        r.font.size = Pt(10.0)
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
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(15, 23, 42)
    anchor._p.addprevious(tbl._tbl)


def find_one(
    paras: list[docx.text.paragraph.Paragraph],
    pred,
    label: str,
) -> docx.text.paragraph.Paragraph:
    for idx, p in enumerate(paras):
        if pred(idx, p):
            return p
    raise RuntimeError(f"Could not locate anchor paragraph: {label}")


def main() -> None:
    if not TARGET_DOCX.exists():
        raise FileNotFoundError(f"Target docx not found: {TARGET_DOCX}")

    if not BACKUP_DOCX.exists():
        shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
        print(f"Created safety backup: {BACKUP_DOCX}")
    else:
        print(f"Using existing backup: {BACKUP_DOCX}")

    doc = docx.Document(str(TARGET_DOCX))
    paras = doc.paragraphs

    # 1. Resolve ALL anchor paragraphs BEFORE mutating document structure
    p_ack_sup = find_one(paras, lambda i, p: i > 85 and i < 120 and "So Yong Quay" in p.text, "Ack Supervisor")
    p_ack_fam = find_one(
        paras,
        lambda i, p: "Last but not least, our heartfelt appreciation" in p.text and i < 120,
        "Ack Families",
    )

    p_erd_hdr = find_one(paras, lambda i, p: p.text.strip() == "Entity Relationship Diagram (ERD)", "ERD Header")
    idx_erd_hdr = paras.index(p_erd_hdr)
    p_erd_img = find_one(paras, lambda i, p: i > idx_erd_hdr and i <= idx_erd_hdr + 3 and _has_img(p), "ERD Image")
    p_erd_desc = find_one(
        paras,
        lambda i, p: i > idx_erd_hdr and "includes 10 related entities" in p.text,
        "ERD Description",
    )

    p_circuit_fig = find_one(
        paras,
        lambda i, p: "Figure 5.3: Circuit Schematic and Pin Mapping" in p.text and _has_img(p),
        "Figure 5.3 Circuit Schematic",
    )

    p_auth_hdr = find_one(paras, lambda i, p: "5.2.3 Role-Based Authentication" in p.text, "5.2.3 Auth Header")
    idx_auth = paras.index(p_auth_hdr)
    p_auth_img = find_one(paras, lambda i, p: i > idx_auth and i < idx_auth + 6 and _has_img(p), "5.2.3 Auth Image")

    p_overview_ph = find_one(paras, lambda i, p: "[Insert Figure 5.4:" in p.text, "Overview Placeholder 5.4")
    idx_ov_ph = paras.index(p_overview_ph)
    p_overview_img = find_one(
        paras, lambda i, p: idx_ov_ph - 4 <= i < idx_ov_ph and _has_img(p), "Overview Image"
    )

    p_wo_hdr = find_one(paras, lambda i, p: p.text.strip().startswith("Work Orders ("), "Work Orders Text")
    idx_wo = paras.index(p_wo_hdr)
    p_wo_img = find_one(paras, lambda i, p: i > idx_wo and i < idx_wo + 4 and _has_img(p), "Work Orders Image")

    p_inv_hdr = find_one(paras, lambda i, p: p.text.strip().startswith("Inventory ("), "Inventory Text")
    idx_inv = paras.index(p_inv_hdr)
    p_inv_img = find_one(paras, lambda i, p: i > idx_inv and i < idx_inv + 4 and _has_img(p), "Inventory Image")

    p_map_hdr = find_one(paras, lambda i, p: p.text.strip().startswith("Map (Geospatial"), "Map Text")
    idx_map = paras.index(p_map_hdr)
    p_map_img = find_one(paras, lambda i, p: i > idx_map and i < idx_map + 4 and _has_img(p), "Map Image")

    p_worker_ph = find_one(paras, lambda i, p: "[Insert Figure 5.11:" in p.text, "Worker PWA Placeholder 5.11")
    p_eval_hdr = find_one(paras, lambda i, p: "5.4 Analysis or Evaluation" in p.text, "5.4 Evaluation Header")

    # 2. Apply Acknowledgements updates
    set_paragraph_text(
        p_ack_sup,
        "First and foremost, we express our deepest gratitude and appreciation to our lecturer and project supervisor, Ts. So Yong Quay, of the Department of Computer Science, Faculty of Engineering and Information Technology, Southern University College, for his invaluable academic guidance, constructive criticism, technical feedback, and continuous encouragement throughout Project I and Project II. His high standards and practical insights played an essential role in shaping the system design, hardware enclosure engineering, and final thesis documentation.",
    )
    set_paragraph_text(
        p_ack_fam,
        "We extend our heartfelt gratitude to Law Hong Yik's mother, who served as an invaluable personal advisor throughout this project, providing steady encouragement, thoughtful advice, and unwavering support during long hours of software development and riverbank field deployments.",
    )
    p_dad = insert_para_after(
        doc,
        p_ack_fam,
        "Special appreciation is also dedicated to Law Hong Yik's father, as the financial stakeholder of this project, whose generous funding made it possible to procure the ESP32 microcontrollers, environmental gas and optical dust sensors, 18V solar panel, 12V SLA battery, 4G LTE camera hardware, IP65 weatherproof enclosure, and field testing trips.",
    )
    p_dad.paragraph_format.line_spacing = 1.5
    p_cousin = insert_para_after(
        doc,
        p_dad,
        "Furthermore, we record our sincere thanks to our cousin, serving as our electrical advisor and technical expert, for his generous consultation on solar charge controller wiring, LM2596 DC-DC step-down power regulation, optical dust RC filter protection, 3.3V ADC voltage safety dividers, and enclosure electrical troubleshooting.",
    )
    p_cousin.paragraph_format.line_spacing = 1.5
    p_end_ack = insert_para_after(
        doc,
        p_cousin,
        'Last but not least, our heartfelt appreciation is extended to our families, project teammate Tan Chun Kiat (D250184B), and friends for their patience and encouragement throughout hardware assembly, software engineering, and thesis preparation. The successful completion of "A Smart River Surveillance Dashboard utilizing AI Image Processing and IoT Gas Sensors for Predictive Action" could not have been achieved without their collective support.',
    )
    p_end_ack.paragraph_format.line_spacing = 1.5

    # 3. Chapter 4 ERD replacement + caption
    replace_paragraph_with_image(p_erd_img, PACK_DIR / "01_SmartRiver_ERD_Diagram.png", width_in=6.3)
    insert_para_after(
        doc,
        p_erd_img,
        "Figure 4.3: SmartRiver Command Entity Relationship Diagram (Supabase PostgreSQL Relational Schema).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )
    if "includes 10 related entities" in p_erd_desc.text:
        set_paragraph_text(
            p_erd_desc,
            p_erd_desc.text.replace("includes 10 related entities", "includes 8 core relational entities"),
        )

    # 4. Chapter 5.2.2 Latest Hardware Circuit Schematic (Rev 5.0)
    replace_paragraph_with_image(p_circuit_fig, PACK_DIR / "02_SmartRiver_Circuit_Schematic_Latest.png", width_in=6.3)
    insert_para_after(
        doc,
        p_circuit_fig,
        "Figure 5.3: Circuit Schematic and Pin Mapping of the SmartRiver Edge Hardware Subsystem (Rev 5.0 — INA219 Removed, Clean 3-Sensor Setup).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )

    # 5. Chapter 5.2.3 & 5.2.4 Live Multi-Role System Screenshots (from fresh Vercel capture)
    replace_paragraph_with_image(p_auth_img, SHOTS_DIR / "login_rbac.png", width_in=2.7)
    insert_para_after(
        doc,
        p_auth_img,
        "Figure 5.4: SmartRiver Role-Based Sign-In Interface (Supabase RLS + Multi-Role Selector).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )

    replace_paragraph_with_image(p_overview_img, SHOTS_DIR / "hq_overview.png", width_in=6.1)
    set_paragraph_text(
        p_overview_ph,
        "Figure 5.5: HQ-Admin Live Overview Dashboard — Environmental Telemetry Cards, Hardware Health, 4G Camera Panel, and Field Team Proximity.",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
    )

    replace_paragraph_with_image(p_wo_img, SHOTS_DIR / "hq_tasks.png", width_in=6.1)
    insert_para_after(
        doc,
        p_wo_img,
        "Figure 5.6: HQ-Admin Automated Work Order & YOLO11n CCTV Evidence Modal (MSN-11563).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )

    replace_paragraph_with_image(p_inv_img, SHOTS_DIR / "hq_inventory.png", width_in=6.1)
    insert_para_after(
        doc,
        p_inv_img,
        "Figure 5.7: HQ-Admin Warehouse & Field Toolbox Inventory Catalog (Updated PART-MQ2 & Safety PPE).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )

    replace_paragraph_with_image(p_map_img, SHOTS_DIR / "hq_map.png", width_in=6.1)
    insert_para_after(
        doc,
        p_map_img,
        "Figure 5.8: HQ-Admin Interactive Leaflet GIS Map with 100m Geofence Zone & Live Relocation (Sungai Skudai Sector).",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
    )

    # 6. Chapter 5.2.5 Field Worker Mobile PWA Portal Plate
    replace_paragraph_with_image(p_worker_ph, PACK_DIR / "04_MultiRole_Field_Worker_Plate.png", width_in=6.3)
    insert_para_after(
        doc,
        p_worker_ph,
        "Figure 5.11: Field Worker Mobile PWA Portal (WORKER-01) — (a) RBAC Login, (b) Active Missions & Proximity, (c) GPS-Gated Padlock Security Vault, and (d) Scheduled Daily RONDA Shifts.",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=10,
    )

    # 7. Chapter 5.3.5 Sungai Johor & Sungai Skudai Field Data Capture Evidence (before 5.4)
    insert_para_before(
        doc,
        p_eval_hdr,
        "5.3.5 Real-World Riverbank Field Data Capture Evidence (Sungai Johor & Sungai Skudai)",
        style="Heading 5",
        space_before_pt=10,
        space_after_pt=6,
    )
    insert_para_before(
        doc,
        p_eval_hdr,
        "To verify real-world durability, off-grid solar autonomy, GPS relocation accuracy, and computer vision debris detection outside laboratory simulation, the physical SmartRiver edge station was deployed and tested across two distinct river locations in Johor, Malaysia: Sungai Johor (Kota Tinggi Bridge Sector) and Sungai Skudai (Jalan Selatan Utama Sector, Johor Bahru — 1.53429°N, 103.68179°E). Figures 5.12 and 5.13 present photographic hardware evidence, live GIS coordinates, floating debris water captures, and AI inference logs recorded during both deployments, summarized in Table 5.3b.",
    )
    insert_image_before(doc, p_eval_hdr, PACK_DIR / "05_Evidence_Sungai_Johor_Kota_Tinggi.png", width_in=6.3)
    insert_para_before(
        doc,
        p_eval_hdr,
        "Figure 5.12: Field Deployment Evidence at Sungai Johor (Kota Tinggi Bridge) — (a) Waterfront Landmark, (b) 18V Solar Panel & 4G Dome Camera, (c) On-Site Laptop Telemetry Verification, and (d) Internal ESP32 Array & Mechanical Padlock Vault.",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=10,
        line_spacing=None,
    )
    insert_image_before(doc, p_eval_hdr, PACK_DIR / "06_Evidence_Sungai_Skudai_Data_Capture.png", width_in=6.3)
    insert_para_before(
        doc,
        p_eval_hdr,
        "Figure 5.13: Field Data Capture Evidence at Sungai Skudai (Jalan Selatan Utama, Johor Bahru) — (a) Live Leaflet GPS Pin, (b) Outfall & Floating Debris Capture Zone, (c) Surface Turbidity & Floating Waste Sampling, and (d) Live YOLO11n Debris Detection & Alert Dashboard.",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(51, 65, 85),
        space_before_pt=2,
        space_after_pt=8,
        line_spacing=None,
    )
    insert_para_before(
        doc,
        p_eval_hdr,
        "Table 5.3b: Field Data Capture Summary Across Sungai Johor and Sungai Skudai",
        bold=True,
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color_rgb=(15, 23, 42),
        space_before_pt=4,
        space_after_pt=4,
        line_spacing=None,
    )
    insert_table_before(
        doc,
        p_eval_hdr,
        ["Field Parameter", "Site A: Sungai Johor (Kota Tinggi)", "Site B: Sungai Skudai (Johor Bahru)"],
        [
            ["Deployment Sector", "Kota Tinggi Waterfront / Bridge Railing Sector", "Jalan Selatan Utama Riverbank Sector (1.53429°N, 103.68179°E)"],
            ["Primary Test Objective", "Off-grid 18V solar + 12V SLA autonomy, railing clamping stability, & padlock vault audit.", "1-Tap GPS relocation workflow, multi-item floating debris AI detection, & turbidity scoring."],
            ["Telemetry & AI Verified", "Laptop field check confirmed continuous ESP32 packets (DHT11, MQ-2, Sharp Dust) & 4G RTSP feed.", "YOLO11n model accurately detected floating debris & triggered Auto Problem Alert tasks with GPS check-in."],
            ["Outcome", "Zero external AC wiring needed; shielded air intake stabilized baseline gas and dust telemetry.", "Relocation updated Leaflet 100m geofence & reverse-geocoded site label automatically."],
        ],
        [1.45, 2.45, 2.45],
    )
    insert_para_before(doc, p_eval_hdr, "", space_before_pt=0, space_after_pt=6, line_spacing=None)

    doc.save(str(TARGET_DOCX))
    print(f"Successfully merged updates into: {TARGET_DOCX}")

    # Verify ZIP archive integrity
    with zipfile.ZipFile(TARGET_DOCX, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt entry inside docx zip: {bad}")
    print("DOCX ZIP integrity check passed (testzip is None).")


if __name__ == "__main__":
    main()
