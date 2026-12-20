import os
import re
import shutil
import zipfile
from PIL import Image, ImageDraw
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement

SRC_DOCX = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
REDACT_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\redact_check"

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NAVY = RGBColor(0x0F, 0x2B, 0x46)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY_DARK = RGBColor(0x1E, 0x29, 0x3B)


def replace_across_runs(p, old, new):
    changed = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            changed = True
    if not changed and old in p.text:
        f_name = p.runs[0].font.name if p.runs else None
        f_size = p.runs[0].font.size if p.runs else None
        f_bold = p.runs[0].font.bold if p.runs else None
        f_italic = p.runs[0].font.italic if p.runs else None
        f_color = p.runs[0].font.color.rgb if (p.runs and p.runs[0].font.color and p.runs[0].font.color.rgb) else None
        new_t = p.text.replace(old, new)
        p.clear()
        nr = p.add_run(new_t)
        if f_name: nr.font.name = f_name
        if f_size: nr.font.size = f_size
        if f_bold is not None: nr.font.bold = f_bold
        if f_italic is not None: nr.font.italic = f_italic
        if f_color: nr.font.color.rgb = f_color
        changed = True
    return changed


def make_final_redacted_images():
    def redact_pill(im, box, fill_rgb):
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(box, radius=3, fill=fill_rgb)

    im29 = Image.open(os.path.join(REDACT_DIR, "image29.png")).convert("RGB")
    redact_pill(im29, (111, 405, 184, 417), (226, 232, 240))
    redact_pill(im29, (377, 588, 438, 600), (30, 41, 59))
    redact_pill(im29, (242, 604, 281, 616), (30, 41, 59))
    out29 = os.path.join(REDACT_DIR, "image29_redacted.png")
    im29.save(out29)

    im35 = Image.open(os.path.join(REDACT_DIR, "image35.png")).convert("RGBA")
    for (y0, y1) in [(583, 597), (704, 718), (825, 839)]:
        redact_pill(im35, (172, y0, 292, y1), (226, 232, 240, 255))
    out35 = os.path.join(REDACT_DIR, "image35_redacted.png")
    im35.save(out35)
    return out29, out35


def main():
    out29, out35 = make_final_redacted_images()
    doc = docx.Document(SRC_DOCX)
    log = []

    # 1. Fix Page 3 duplicate date textbox ('7 December 20267 December 2026ID No.:')
    #    & unify EVERY '7 December 2026' -> '20 December 2026' cleanly
    fixed_txbx = 0
    for t_el in doc.element.iter(f"{W_NS}t"):
        if not t_el.text:
            continue
        orig = t_el.text
        txt = orig
        if "7 December 20267 December 2026" in txt:
            txt = txt.replace("7 December 20267 December 2026", "20 December 2026 ")
            fixed_txbx += 1
        elif "7 December 2026" in txt:
            txt = txt.replace("7 December 2026", "20 December 2026")
            fixed_txbx += 1
        if "0 71124-01-0955" in txt:
            txt = txt.replace("0 71124-01-0955", "071124-01-0955")
        if txt != orig:
            t_el.text = txt
    # Also ensure P[69] Choice textbox cleanly puts '20 December 2026' without gluing 'ID No.:'
    for p_el in doc.element.iter(f"{W_NS}txbxContent"):
        for sub_p in p_el.iter(f"{W_NS}p"):
            ts = list(sub_p.iter(f"{W_NS}t"))
            full = "".join(t.text or "" for t in ts)
            if "20 December 2026" in full and "ID No.:" in full:
                # Separate them into clean two-part text with ID No.: removed from date box?
                # No — keep ID No.: intact (it's the label on p.3!) with clean spacing!
                if ts:
                    ts[0].text = "20 December 2026"
                    for extra in ts[1:]:
                        extra.text = ""
                log.append("Cleaned Page 3 duplicate date textbox -> single '20 December 2026' (removed glued duplicate).")
    log.append(f"Unified {fixed_txbx} text nodes from '7 December 2026' -> '20 December 2026'.")

    # 2. Fix Page 4 Declaration of Responsible AI: remove 'NOT'
    for p in doc.paragraphs:
        if "NOT involving artificial intelligence (AI)" in p.text or ("NOT" in p.text and "involving artificial intelligence (AI)" in p.text):
            # Remove the 'NOT' run cleanly (and collapse double space)
            for r in list(p.runs):
                if r.text.strip() == "NOT":
                    r.text = ""
            # Also clean any leading double space before 'involving'
            for r in p.runs:
                if "  involving" in r.text:
                    r.text = r.text.replace("  involving", " involving")
            # Remove stray space if run before was '” ' and run after was ' '
            full_runs = p.runs
            for idx in range(len(full_runs) - 1):
                if full_runs[idx].text.endswith(" ") and full_runs[idx + 1].text == " ":
                    full_runs[idx + 1].text = ""
            log.append("Removed 'NOT' from Declaration of Responsible AI on Page 4.")
            break

    # 3. Rewrite Section 4.4 ERD bullets to match the exact 8 tables in Figure 4.3
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t.startswith("Contactless Environmental Monitoring and Work Orders:") and "SENSOR_STATION" in t:
            p.clear()
            rb = p.add_run("Edge IoT Node & Live Telemetry (sensor_nodes, station_telemetry): ")
            rb.font.name = "Times New Roman"; rb.font.size = Pt(11); rb.font.bold = True
            r = p.add_run(
                "The sensor_nodes entity (primary key node_id) stores riverbank metadata including "
                "location_name, river_sector, box_lat, box_lon, geofence_radius_m (default 100 m), "
                "padlock_pin_hash, and rtsp_status. It maintains a one-to-many (1:N) relationship with "
                "station_telemetry (id PK, node_id FK), which captures contactless atmospheric and optical "
                "readings — esp32_state, temperature_c, humidity_pct, gas_ppm, dust_mg, risk_score, status, "
                "payload (JSONB), and recorded_at — without any submerged water probes."
            )
            r.font.name = "Times New Roman"; r.font.size = Pt(11)
            log.append("Synced ERD bullet 1 to sensor_nodes & station_telemetry.")

        elif t.startswith("Daily Patrols and Geofence Accountability:") and "OPERATOR (" in t:
            p.clear()
            rb = p.add_run("AI Dispatch & Work Orders (work_orders, operators): ")
            rb.font.name = "Times New Roman"; rb.font.size = Pt(11); rb.font.bold = True
            r = p.add_run(
                "Each station in sensor_nodes triggers one-to-many (1:N) records in work_orders "
                "(task_id PK, node_id FK, assigned_to FK, verified_by FK), tracking title, severity, status, "
                "parts_used, trigger_cctv_img, completed_at, and up to five verification photos embedded in "
                "the proof_imgs JSONB column (replacing a separate photo table). All tasks link to operators "
                "(operator_id PK, auth_user_id, display_name, role, gps_lat/gps_lon, trust_score, merit_points, "
                "rank_title, streak_days, and last_seen_at) under Supabase Row Level Security."
            )
            r.font.name = "Times New Roman"; r.font.size = Pt(11)
            log.append("Synced ERD bullet 2 to work_orders & operators.")

        elif t.startswith("Warehouse-to-Toolbox Inventory Reconciliation:") or "INVENTORY_ITEM" in t:
            p.clear()
            rb = p.add_run("Shift Patrols & Warehouse-to-Toolbox Inventory (daily_rondas, inventory_items, worker_toolbox_items): ")
            rb.font.name = "Times New Roman"; rb.font.size = Pt(11); rb.font.bold = True
            r = p.add_run(
                "The operators table links 1:N to daily_rondas (id PK, operator_id FK, ronda_code WF-01 to WF-05, "
                "scheduled_time, shift_date, done, gps_distance_m, proof_img, done_at) to log scheduled patrol "
                "attendance and 100 m geofence compliance. Spare parts are normalized between central "
                "inventory_items (sku PK, name, category, warehouse_qty, par_per_toolbox, critical, image_url) "
                "and per-technician worker_toolbox_items (id PK, operator_id FK, sku FK, qty, par_qty, zone, "
                "last_refill_proof), guaranteeing live stock reconciliation (Warehouse + Toolboxes = Total)."
            )
            r.font.name = "Times New Roman"; r.font.size = Pt(11)
            log.append("Synced ERD bullet 3 to daily_rondas, inventory_items & worker_toolbox_items.")

        elif t.startswith("Tamper-Evident Audit Chain:") and "AUDIT_CHAIN_LOG" in t:
            p.clear()
            rb = p.add_run("Tamper-Evident Audit Ledger (audit_ledger): ")
            rb.font.name = "Times New Roman"; rb.font.size = Pt(11); rb.font.bold = True
            r = p.add_run(
                "The operators table connects 1:N to audit_ledger (seq PK, actor_id FK, event_type, target_id, "
                "payload JSONB, prev_hash, entry_hash, created_at). Every stock movement, patrol check-in, "
                "padlock PIN reveal, off-site note, and work-order closure is cryptographically chained via "
                "SHA-256 hashes (prev_hash -> entry_hash) for tamper-evident integrity verification."
            )
            r.font.name = "Times New Roman"; r.font.size = Pt(11)
            log.append("Synced ERD bullet 4 to audit_ledger.")

    # 4. Abstract end sentence
    for p in doc.paragraphs:
        if "and solar energy harvesting." in p.text:
            replace_across_runs(
                p,
                "and solar energy harvesting.",
                "and optimizing deep-sleep power autonomy under prolonged overcast weather.",
            )
            log.append("Updated Abstract final sentence (removed already-built solar energy harvesting).")

    # 5. Pagination & TOC fixes
    for p in doc.paragraphs:
        t = p.text.strip()
        if t == "Chapter 2: Literature Review" and p.style.name == "Heading 1":
            p.paragraph_format.page_break_before = True
            log.append("Set page_break_before=True on Chapter 2: Literature Review.")
        if t == "5.5 Summary":
            p.style = doc.styles["Heading 2"]
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(12)
                r.font.color.rgb = RGBColor(0x2F, 0x54, 0x96)
            log.append("Promoted '5.5 Summary' to Heading 2 (now included in TOC).")
        if t == "System Requirements Analysis:" and p.style.name == "Heading 2":
            replace_across_runs(p, "System Requirements Analysis:", "System Requirements Analysis")
            log.append("Removed trailing colon from 3.4 System Requirements Analysis.")

    # 6. Section 2.4.2 & 2.4.3 URL/caption cleanups
    for p in doc.paragraphs:
        if "EnMiYu0kqgUFOWHRUIl5QUaEILYkKeaFRFZ&s=10" in p.text:
            replace_across_runs(p, "EnMiYu0kqgUFOWHRUIl5QUaEILYkKeaFRFZ&s=10", "")
            log.append("Stripped garbage suffix from Section 2.4.2 PWA image URL.")
        if "FYPI" in p.text and "Figure 2.4.3" in p.text:
            replace_across_runs(p, "FYPI", "FYP1")
            log.append("Fixed FYPI -> FYP1 in Figure 2.4.3 caption.")
        if "ANd9GcQ6yEiGZiphBi7Wz2Y8HWg3pFdHtqH5UMix5JJIuaj3uw" in p.text:
            p.clear()
            r = p.add_run("Retrieved from https://docs.ultralytics.com/models/yolo11/")
            r.font.name = "Times New Roman"; r.font.size = Pt(10); r.font.italic = True; r.font.color.rgb = BODY_DARK
            log.append("Replaced legacy TensorFlow thumbnail URL in 2.4.3 with Ultralytics YOLO11 docs URL.")

    # 7. Section 5.2.2 DHT11 hardware wording fix
    for p in doc.paragraphs:
        if "DHT11 temperature and humidity sensor with a supply of 3.3V from GPIO 4" in p.text:
            replace_across_runs(
                p,
                "DHT11 temperature and humidity sensor with a supply of 3.3V from GPIO 4",
                "DHT11 temperature and humidity sensor powered at 3.3V with its data pin connected to GPIO 4",
            )
            log.append("Fixed DHT11 pin description in Section 5.2.2.")

    # 8. Section 1.1 & References (remove Wikipedia, add Table 2.1 caption)
    for p in doc.paragraphs:
        if "(Wikipedia Contributors, 2019)" in p.text:
            replace_across_runs(p, "(Wikipedia Contributors, 2019)", "(Safri, 2019; Abu Bakar et al., 2021)")
            log.append("Replaced Wikipedia citation in Section 1.1 with (Safri, 2019; Abu Bakar et al., 2021).")
    for p in list(doc.paragraphs):
        if p.text.strip().startswith("Wikipedia Contributors. (2019)."):
            p._element.getparent().remove(p._element)
            log.append("Removed Wikipedia Contributors entry from References.")

    # Add Table 2.1 caption right above doc.tables[3] (Compare Between 3 Existing Systems)
    t3 = doc.tables[3]
    cap_el = OxmlElement("w:p")
    t3._tbl.addprevious(cap_el)
    cap_p = docx.text.paragraph.Paragraph(cap_el, doc._body)
    cap_p.paragraph_format.space_before = Pt(4)
    cap_p.paragraph_format.space_after = Pt(4)
    cap_p.paragraph_format.keep_with_next = True
    rc = cap_p.add_run("Table 2.1: Comparative Analysis of Existing Water Monitoring Systems and the Proposed Hybrid Sentinel")
    rc.font.name = "Calibri"; rc.font.size = Pt(9.8); rc.font.bold = True; rc.font.color.rgb = NAVY
    log.append("Added Table 2.1 caption above Section 2.3 comparison table.")

    # 9. Appendix E figure count wording
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if "across all 53 embedded figures." in p.text:
                        replace_across_runs(p, "across all 53 embedded figures.", "across all embedded figures and composite plates.")
                        log.append("Updated Appendix E figure count wording.")

    # Save DOCX first, then swap redacted PNGs inside the ZIP cleanly
    doc.save(SRC_DOCX)

    # 10. Swap word/media/image29.png & word/media/image35.png with redacted versions
    tmp_zip = SRC_DOCX + ".tmp"
    with zipfile.ZipFile(SRC_DOCX, "r") as zin, zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "word/media/image29.png":
                zout.writestr(item, open(out29, "rb").read())
            elif item.filename == "word/media/image35.png":
                zout.writestr(item, open(out35, "rb").read())
            else:
                zout.writestr(item, zin.read(item.filename))
    shutil.move(tmp_zip, SRC_DOCX)
    log.append("Swapped redacted image29.png (Fig 5.5) & image35.png (Fig 5.11) inside DOCX zip.")

    print(f"ALL FIXES APPLIED -> {SRC_DOCX}")
    for line in log:
        print("  -", line)


if __name__ == "__main__":
    main()
