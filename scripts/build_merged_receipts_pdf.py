import io
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pypdf import PdfReader

PDF1 = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\.user_uploaded\media_1797763906946_572dcd58.pdf"
PDF2 = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\.user_uploaded\media_1797763915635_3ee12bb8.pdf"

OUT_PATHS = [
    r"C:\Users\Hong Yik\Downloads\SmartRiver_All_Hardware_Receipts_Merged.pdf",
    r"C:\Users\Hong Yik\Desktop\SmartRiver_All_Hardware_Receipts_Merged.pdf",
    r"C:\Users\Hong Yik\OneDrive - Southern University College\SmartRiver_All_Hardware_Receipts_Merged.pdf",
]
PREVIEW_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\receipts_preview"

# Chronological ledger (verified item-by-item against all 14 receipt images)
RECEIPTS = [
    (1,  "10/09/2026", "Hitectrons Sdn Bhd",               "SINV197000",          PDF1, 0, "DHT11 (8.00), MQ-2 (10.00), ESP32-CAM w/ USB (65.00)", 83.00),
    (2,  "10/09/2026", "GW Electric Sdn Bhd",              "T01-030500",          PDF1, 1, "XL6009 (25.00), LM2596 (25.00), 3.7V Batt (38.00), Cables x3 (45.00), ESP32 (40.00)", 173.00),
    (3,  "12/10/2026", "T.E. Electric Sdn Bhd",            "26/92539",            PDF1, 2, "GP 12V 7.2Ah SLA Battery (48.00), BF250 Disconnects x4 (1.20)", 49.20),
    (4,  "13/10/2026", "Popular / Harris AEON Tebrau",     "0000211904000046175", PDF1, 3, "Mercusys MC200 RTSP Camera (99.00)", 99.00),
    (5,  "02/12/2026", "BJ One Electrical Sdn Bhd",        "CS-851976",           PDF2, 9, "TC 9\"x12\"x2 Weatherproof Enclosure Box (25.00)", 25.00),
    (6,  "06/12/2026", "Sing Hardware",                    "03386",               PDF2, 0, "Mounting Screws (0.80)", 0.80),
    (7,  "06/12/2026", "BS Chee Hardware & Trading",       "20914",               PDF2, 1, "PVC Pipe 5 ft (15.00), ST Screw (1.50), Steel Band (15.00)", 31.50),
    (8,  "06/12/2026", "MR D.I.Y. (Puteri Mart)",          "T2 R001204821",       PDF2, 2, "Tapes x3 (7.90), 30mm Padlock (8.90), HD Brackets x2 (4.60)", 21.40),
    (9,  "07/12/2026", "MR D.I.Y. (Mydin Pelangi Indah)",  "T3 R000014620",       PDF2, 5, "Screwdriver (2.30), Screw Set (3.00), 27W Cable (11.90), Type-C Cable (4.90)", 22.10),
    (10, "10/12/2026", "MR D.I.Y. (Puteri Mart)",          "T1 R001407878",       PDF2, 4, "Sand Paper 80# (3.50)", 3.50),
    (11, "10/12/2026", "Giant ACE Hardware (Toppen)",      "17138263441700120",   PDF2, 7, "10A 2P Connectors 6pcs (3.90)", 3.90),
    (12, "10/12/2026", "Hitectrons Sdn Bhd",               "SINV198623",          PDF2, 8, "1x40W Housing x2 (5.40), Donut Board (2.00), Solder Paste (5.50), Soldering Gun (30.00)", 42.90),
    (13, "11/12/2026", "Hitectrons Sdn Bhd",               "SINV198635",          PDF2, 3, "Spare MQ-2 Gas Sensor (10.00), Spare DHT11 Sensor (8.00)", 18.00),
    (14, "11/12/2026", "Giant ACE Hardware (Toppen)",      "17138263451700117",   PDF2, 6, "Desoldering Pump AX108 (23.90), Digital Multimeter 551000 (89.90)", 113.80),
]

CATEGORIES = [
    ("Microcontroller, Sensors & Camera Hardware", "Receipts #01, #02 (ESP32), #04, #13", 240.00),
    ("Power Supply, Battery & Wiring", "Receipts #02 (excl. ESP32), #03, #09 (cables), #11, #12 (housing & board)", 210.30),
    ("Weatherproof Enclosure, Pole Mounting & Padlock", "Receipts #05, #06, #07, #08, #10", 82.20),
    ("Assembly, Soldering & Diagnostic Tools", "Receipts #09 (tools), #12 (tools), #14", 154.60),
]

# Verify arithmetic explicitly!
total_receipts = round(sum(r[7] for r in RECEIPTS), 2)
total_cats = round(sum(c[2] for c in CATEGORIES), 2)
assert total_receipts == 687.10, f"Receipt total mismatch: {total_receipts}"
assert total_cats == 687.10, f"Category total mismatch: {total_cats}"

# A4 at 180 DPI (crisp, fast, compact PDF)
A4_W, A4_H = 1488, 2105
NAVY = (15, 43, 70)
TEAL = (13, 115, 119)
SLATE = (51, 65, 85)
MUTED = (100, 116, 139)
BORDER = (203, 213, 225)
ZEBRA = (248, 250, 252)
TINT = (236, 253, 245)


def load_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def extract_clean_receipt(pdf_path, page_idx, trim_camscanner=False):
    reader = PdfReader(pdf_path)
    pg = reader.pages[page_idx]
    if not pg.images:
        raise RuntimeError(f"No extractable image on {pdf_path} page {page_idx+1}")
    # Pick largest image on the page
    best_img = max(pg.images, key=lambda x: len(x.data))
    im = Image.open(io.BytesIO(best_img.data))
    im = ImageOps.exif_transpose(im).convert("RGB")

    # Remove bottom CamScanner strip on PDF2 scans (~5.5% height)
    if trim_camscanner:
        w, h = im.size
        im = im.crop((0, 0, w, int(h * 0.945)))

    # Gently auto-trim pure white outer border (preserving receipt edges)
    arr = np.array(im)
    gray = arr.mean(axis=2)
    mask = gray < 248
    if mask.any():
        ys, xs = np.where(mask)
        pad = 16
        y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + pad)
        x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + pad)
        im = im.crop((x0, y0, x1, y1))
    return im


def wrap_text(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def build_summary_page():
    canvas = Image.new("RGB", (A4_W, A4_H), (255, 255, 255))
    d = ImageDraw.Draw(canvas)

    # Top Navy Banner
    d.rectangle([0, 0, A4_W, 210], fill=NAVY)
    d.rectangle([0, 210, A4_W, 222], fill=TEAL)
    d.text((70, 48), "SMARTRIVER COMMAND  ·  CSIS3103 PROJECT II", font=load_font(22, True), fill=(153, 246, 228))
    d.text((70, 86), "Hardware Expenditure & Official Receipts Ledger", font=load_font(42, True), fill=(255, 255, 255))
    d.text((70, 148), "Law Hong Yik (D250180B) & Tan Chun Kiat (D250184B)  |  Southern University College  |  Supervisor: Ts So Yong Quay", font=load_font(20), fill=(226, 232, 240))

    # KPI Row
    cards = [
        ("RM 687.10", "Total Verified Receipts", TEAL),
        ("14", "Official Retail Receipts", NAVY),
        ("Sep – Dec 2026", "Procurement Period", NAVY),
        ("8 Pages", "Chronological Archive", TEAL),
    ]
    cw, gap = 318, 25
    sx = 70
    for i, (val, lbl, col) in enumerate(cards):
        x0 = sx + i * (cw + gap)
        d.rounded_rectangle([x0, 258, x0 + cw, 368], radius=12, fill=ZEBRA, outline=BORDER, width=2)
        d.text((x0 + cw / 2, 294), val, font=load_font(31, True), fill=col, anchor="mm")
        d.text((x0 + cw / 2, 338), lbl, font=load_font(18), fill=SLATE, anchor="mm")

    # Section 1: Category Breakdown
    y = 408
    d.text((70, y), "1. Expenditure Summary by Category", font=load_font(25, True), fill=NAVY)
    y += 42
    d.rectangle([70, y, A4_W - 70, y + 46], fill=NAVY)
    d.text((88, y + 23), "Hardware / Material Category", font=load_font(19, True), fill=(255, 255, 255), anchor="lm")
    d.text((700, y + 23), "Receipt References", font=load_font(19, True), fill=(255, 255, 255), anchor="lm")
    d.text((A4_W - 90, y + 23), "Amount (RM)", font=load_font(19, True), fill=(255, 255, 255), anchor="rm")
    y += 46
    for idx, (cat, refs, amt) in enumerate(CATEGORIES):
        bg = ZEBRA if idx % 2 == 1 else (255, 255, 255)
        d.rectangle([70, y, A4_W - 70, y + 44], fill=bg, outline=BORDER, width=1)
        d.text((88, y + 22), cat, font=load_font(18, True), fill=NAVY, anchor="lm")
        d.text((700, y + 22), refs, font=load_font(17), fill=SLATE, anchor="lm")
        d.text((A4_W - 90, y + 22), f"{amt:,.2f}", font=load_font(18, True), fill=NAVY, anchor="rm")
        y += 44
    d.rectangle([70, y, A4_W - 70, y + 48], fill=TINT, outline=TEAL, width=2)
    d.text((88, y + 24), "TOTAL VERIFIED RECEIPTED EXPENDITURE (14 RECEIPTS)", font=load_font(19, True), fill=TEAL, anchor="lm")
    d.text((A4_W - 90, y + 24), f"RM {total_cats:,.2f}", font=load_font(21, True), fill=TEAL, anchor="rm")
    y += 80

    # Section 2: Chronological 14-Receipt Master Index
    d.text((70, y), "2. Chronological Master Receipt Index (#01 – #14)", font=load_font(25, True), fill=NAVY)
    y += 42
    cols_x = [70, 128, 256, 560, 760, 1272, A4_W - 70]
    hdrs = ["#", "Date", "Vendor", "Receipt / Inv No.", "Key Items Purchased", "RM"]
    d.rectangle([70, y, A4_W - 70, y + 44], fill=NAVY)
    for i, h in enumerate(hdrs):
        if i < 5:
            d.text((cols_x[i] + 10, y + 22), h, font=load_font(17, True), fill=(255, 255, 255), anchor="lm")
        else:
            d.text((cols_x[6] - 14, y + 22), h, font=load_font(17, True), fill=(255, 255, 255), anchor="rm")
    y += 44

    f_item = load_font(15.5)
    f_bold = load_font(16, True)
    f_reg = load_font(15.5)
    for idx, (num, dt, vendor, inv, _, _, desc, amt) in enumerate(RECEIPTS):
        lines = wrap_text(d, desc, f_item, cols_x[5] - cols_x[4] - 20)
        rh = max(48, 20 + len(lines) * 20)
        bg = ZEBRA if idx % 2 == 1 else (255, 255, 255)
        d.rectangle([70, y, A4_W - 70, y + rh], fill=bg, outline=BORDER, width=1)
        cy = y + rh / 2
        d.text((cols_x[0] + 12, cy), f"#{num:02d}", font=f_bold, fill=TEAL, anchor="lm")
        d.text((cols_x[1] + 10, cy), dt, font=f_reg, fill=SLATE, anchor="lm")
        v_lines = wrap_text(d, vendor, f_bold, cols_x[3] - cols_x[2] - 16)
        vy = cy - (len(v_lines) - 1) * 10
        for vl in v_lines:
            d.text((cols_x[2] + 10, vy), vl, font=load_font(15.5, True), fill=NAVY, anchor="lm")
            vy += 20
        d.text((cols_x[3] + 10, cy), inv[:21], font=load_font(14.5), fill=MUTED, anchor="lm")
        ly = cy - (len(lines) - 1) * 10
        for ln in lines:
            d.text((cols_x[4] + 10, ly), ln, font=f_item, fill=BODY_DARK if 'BODY_DARK' in globals() else SLATE, anchor="lm")
            ly += 20
        d.text((cols_x[6] - 14, cy), f"{amt:,.2f}", font=f_bold, fill=NAVY, anchor="rm")
        y += rh

    # Grand total bar
    d.rectangle([70, y, A4_W - 70, y + 48], fill=NAVY)
    d.text((88, y + 24), "GRAND TOTAL (14 VERIFIED OFFICIAL RECEIPTS)", font=load_font(19, True), fill=(255, 255, 255), anchor="lm")
    d.text((A4_W - 84, y + 24), f"RM {total_receipts:,.2f}", font=load_font(21, True), fill=(153, 246, 228), anchor="rm")

    # Note & Footer
    y += 72
    note = (
        "Notes: Receipts are ordered chronologically across Pages 2–8 (two receipts per page). Online-procured items "
        "(18V solar panel, PWM 12V charge controller, 4G MiFi router, and Sharp GP2Y1014AU0F optical dust sensor; "
        "estimated RM 250.00) are tracked separately in Section 3.6 Table 3.6.1 of FYP_Report_CSIS3103_2026B_FINAL.pdf."
    )
    for ln in wrap_text(d, note, load_font(16), A4_W - 140):
        d.text((70, y), ln, font=load_font(16), fill=MUTED)
        y += 23
    d.text((A4_W / 2, A4_H - 42), "Page 1 of 8  ·  SmartRiver Command FYP Hardware Receipt Archive", font=load_font(16), fill=MUTED, anchor="mm")
    return canvas


def build_receipt_pair_page(r_top, r_bot, page_no, total_pages=8):
    canvas = Image.new("RGB", (A4_W, A4_H), (255, 255, 255))
    d = ImageDraw.Draw(canvas)

    # Top thin header
    d.rectangle([0, 0, A4_W, 74], fill=NAVY)
    d.rectangle([0, 74, A4_W, 80], fill=TEAL)
    d.text((64, 37), "SMARTRIVER COMMAND  ·  OFFICIAL HARDWARE RECEIPTS ARCHIVE", font=load_font(19, True), fill=(255, 255, 255), anchor="lm")
    d.text((A4_W - 64, 37), f"Page {page_no} of {total_pages}", font=load_font(18), fill=(153, 246, 228), anchor="rm")

    slots = [(64, 112, A4_W - 64, 1054, r_top), (64, 1086, A4_W - 64, 2028, r_bot)]
    for x0, y0, x1, y1, rec in slots:
        num, dt, vendor, inv, pdf_path, p_idx, desc, amt = rec
        # Frame card
        d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(255, 255, 255), outline=BORDER, width=2)
        # Header bar
        d.rectangle([x0, y0, x1, y0 + 68], fill=(241, 245, 249))
        d.line([(x0, y0 + 68), (x1, y0 + 68)], fill=TEAL, width=3)
        d.text((x0 + 20, y0 + 24), f"RECEIPT #{num:02d}  ·  {dt}  ·  {vendor}", font=load_font(21, True), fill=NAVY, anchor="lm")
        d.text((x0 + 20, y0 + 50), f"Inv/Ref: {inv}   |   {desc[:110]}", font=load_font(14.5), fill=SLATE, anchor="lm")
        # Amount badge
        d.rounded_rectangle([x1 - 168, y0 + 13, x1 - 16, y0 + 55], radius=8, fill=TEAL)
        d.text((x1 - 92, y0 + 34), f"RM {amt:,.2f}", font=load_font(20, True), fill=(255, 255, 255), anchor="mm")

        # Receipt image fit proportionally inside box
        trim_cs = (pdf_path == PDF2)
        im = extract_clean_receipt(pdf_path, p_idx, trim_camscanner=trim_cs)
        avail_w = (x1 - x0) - 44
        avail_h = (y1 - y0) - 96
        scale = min(avail_w / im.width, avail_h / im.height)
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im_r = im.resize((nw, nh), Image.LANCZOS)
        px = x0 + 22 + (avail_w - nw) // 2
        py = y0 + 82 + (avail_h - nh) // 2
        canvas.paste(im_r, (px, py))
        d.rectangle([px, py, px + nw, py + nh], outline=(203, 213, 225), width=1)

    d.text((A4_W / 2, A4_H - 36), f"SmartRiver Command (CSIS3103)  ·  Verified Total: RM {total_receipts:,.2f}  ·  Page {page_no} of {total_pages}", font=load_font(15), fill=MUTED, anchor="mm")
    return canvas


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    pages = [build_summary_page()]
    for i in range(0, len(RECEIPTS), 2):
        pages.append(build_receipt_pair_page(RECEIPTS[i], RECEIPTS[i + 1], page_no=2 + i // 2, total_pages=8))

    # Save previews for visual verification
    pages[0].save(os.path.join(PREVIEW_DIR, "page_01_summary.png"))
    pages[1].save(os.path.join(PREVIEW_DIR, "page_02_receipts.png"))
    pages[4].save(os.path.join(PREVIEW_DIR, "page_05_receipts.png"))

    primary = OUT_PATHS[0]
    pages[0].save(primary, "PDF", resolution=180.0, save_all=True, append_images=pages[1:])
    for dst in OUT_PATHS[1:]:
        shutil.copy2(primary, dst)
    print(f"MERGED RECEIPTS PDF OK -> {len(pages)} pages, {os.path.getsize(primary)/1024/1024:.2f} MB")
    for p in OUT_PATHS:
        print("  -", p)


if __name__ == "__main__":
    main()
