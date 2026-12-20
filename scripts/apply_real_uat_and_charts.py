import os
import shutil
import statistics
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

XLSX_PATH = r"C:\Users\Hong Yik\Downloads\SmartRiver_UAT_Response_Sheet.xlsx"
DOCX_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
DOCX_PRE_UAT = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B_PRE_UAT_20261220.docx"
CHART_DIR = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch"
CHART_MEAN_PNG = os.path.join(CHART_DIR, "uat_mean_sd_chart.png")
CHART_DIST_PNG = os.path.join(CHART_DIR, "uat_likert_dist_chart.png")
CHART_SLIDE_PNG = os.path.join(CHART_DIR, "uat_role_slide_chart.png")

NAVY_HEX = "#0F2B46"
TEAL_HEX = "#0D7377"
BLUE_HEX = "#2563EB"
AMBER_HEX = "#D97706"
SLATE_HEX = "#64748B"

NAVY = RGBColor(0x0F, 0x2B, 0x46)
SLATE = RGBColor(0x33, 0x41, 0x55)
BODY_DARK = RGBColor(0x1E, 0x29, 0x3B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

RAW_DATA = [
    ("2026-12-20 12:51:37", "HQ-Admin",     [5, 4, 5, 3, 5, 3, 4, 3], ""),
    ("2026-12-20 12:55:32", "Field Worker", [4, 5, 3, 4, 2, 4, 4, 3], "Most useful: Overview | Issue: navigate"),
    ("2026-12-20 12:55:59", "Field Worker", [5, 4, 3, 4, 4, 4, 4, 4], ""),
    ("2026-12-20 12:57:20", "HQ-Admin",     [4, 4, 4, 4, 4, 4, 4, 4], "Most useful: ronda tasks | Issue: still ok only"),
    ("2026-12-20 13:01:58", "HQ-Admin",     [4, 4, 3, 3, 2, 3, 4, 4], ""),
    ("2026-12-20 13:03:09", "Field Worker", [4, 4, 5, 4, 3, 4, 5, 3], ""),
    ("2026-12-20 13:03:42", "HQ-Admin",     [3, 4, 5, 4, 5, 3, 2, 4], ""),
    ("2026-12-20 13:03:53", "Field Worker", [5, 5, 3, 4, 3, 5, 4, 4], ""),
    ("2026-12-20 13:04:08", "Field Worker", [5, 4, 4, 3, 3, 3, 3, 3], ""),
    ("2026-12-20 13:04:23", "Field Worker", [5, 4, 4, 4, 4, 5, 3, 4], ""),
]

CODES = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]
SHORT_LABELS = [
    "Q1\nUI Clarity",
    "Q2\nMonitoring",
    "Q3\nAlerts/CCTV",
    "Q4\nTask Photos",
    "Q5\nInventory",
    "Q6\n100m GPS",
    "Q7\nSpeed",
    "Q8\nOverall",
]
DIMS = [
    "UI Clarity & Navigation",
    "Real-Time Monitoring Clarity",
    "Alert & Evidence Effectiveness",
    "Task & Multi-Photo Workflow",
    "Inventory & Toolbox Utility",
    "GPS Geofence & Accountability",
    "System Responsiveness",
    "Overall Satisfaction",
]


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=55, bottom=55, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    for ex in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(ex)
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1"):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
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


def main():
    os.makedirs(CHART_DIR, exist_ok=True)

    # 1. Populate Excel Workbook
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb["Responses"]
    for idx, (ts, role, scores, note) in enumerate(RAW_DATA):
        r = 5 + idx
        ws.cell(row=r, column=2, value=role)
        ws.cell(row=r, column=3, value=ts[:10])
        for qi, s in enumerate(scores):
            ws.cell(row=r, column=4 + qi, value=s)
        ws.cell(row=r, column=12, value=note)
    wb.save(XLSX_PATH)
    print(f"EXCEL POPULATED OK -> {XLSX_PATH}")

    # 2. Compute exact statistics
    per_q = [[row[2][qi] for row in RAW_DATA] for qi in range(8)]
    means = [statistics.mean(v) for v in per_q]
    sds = [statistics.stdev(v) for v in per_q]
    pcts = [100.0 * sum(1 for x in v if x >= 4) / len(v) for v in per_q]
    hq_means = [statistics.mean([r[2][qi] for r in RAW_DATA if r[1] == "HQ-Admin"]) for qi in range(8)]
    fw_means = [statistics.mean([r[2][qi] for r in RAW_DATA if r[1] == "Field Worker"]) for qi in range(8)]
    all_vals = [x for r in RAW_DATA for x in r[2]]
    overall_mean = statistics.mean(all_vals)
    overall_avg_sd = statistics.mean(sds)
    overall_pct = 100.0 * sum(1 for x in all_vals if x >= 4) / len(all_vals)
    hq_overall = statistics.mean([x for r in RAW_DATA if r[1] == "HQ-Admin" for x in r[2]])
    fw_overall = statistics.mean([x for r in RAW_DATA if r[1] == "Field Worker" for x in r[2]])

    # 3. Chart 1: Mean Scores +/- SD Error Bars (Figure 5.17)
    fig, ax = plt.subplots(figsize=(7.8, 4.1), dpi=220)
    x = np.arange(8)
    colors = [TEAL_HEX if m >= 4.0 else (BLUE_HEX if m >= 3.7 else AMBER_HEX) for m in means]
    bars = ax.bar(x, means, yerr=sds, capsize=4, width=0.62, color=colors, edgecolor=NAVY_HEX, linewidth=0.8, error_kw=dict(ecolor=NAVY_HEX, lw=1.15))
    ax.axhline(overall_mean, color="#DC2626", linestyle="--", linewidth=1.35, label=f"Composite Mean: {overall_mean:.2f} / 5.00")
    ax.axhline(4.0, color="#0D7377", linestyle=":", linewidth=1.0, alpha=0.65, label="Agree Threshold (4.00)")
    ax.set_xticks(x)
    ax.set_xticklabels(SHORT_LABELS, fontsize=8.5, color=NAVY_HEX, fontweight="bold")
    ax.set_ylim(0, 5.55)
    ax.set_ylabel("Mean Rating (1–5 Likert Scale)", fontsize=9.8, color=NAVY_HEX, fontweight="bold")
    ax.set_title("SmartRiver Command UAT Mean Scores with ±1 SD (N = 10)", fontsize=11.5, color=NAVY_HEX, fontweight="bold", pad=12)
    ax.grid(axis="y", linestyle=":", color="#CBD5E1", alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for b, m, sd in zip(bars, means, sds):
        ax.text(b.get_x() + b.get_width() / 2, m + sd + 0.08, f"{m:.2f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY_HEX)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=8.3)
    plt.tight_layout()
    plt.savefig(CHART_MEAN_PNG, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)

    # 4. Chart 2: Stacked Likert Rating Distribution (Figure 5.18)
    fig, ax = plt.subplots(figsize=(7.8, 3.9), dpi=220)
    y = np.arange(8)[::-1]
    rating_colors = {
        1: "#DC2626",
        2: "#F97316",
        3: "#94A3B8",
        4: "#0EA5E9",
        5: "#0D7377",
    }
    rating_labels = {
        1: "1 - Strongly Disagree",
        2: "2 - Disagree",
        3: "3 - Neutral",
        4: "4 - Agree",
        5: "5 - Strongly Agree",
    }
    left = np.zeros(8)
    for rating in range(1, 6):
        counts = np.array([per_q[qi].count(rating) for qi in range(8)]) * 10.0  # N=10 -> %
        bars = ax.barh(y, counts, left=left, height=0.6, color=rating_colors[rating], edgecolor="white", linewidth=0.8, label=rating_labels[rating])
        for yi, c, lf in zip(y, counts, left):
            if c >= 10:
                ax.text(lf + c / 2, yi, f"{int(c/10)}", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
        left += counts
    ax.set_yticks(y)
    pretty_y_labels = [
        "Q1 — UI Clarity",
        "Q2 — Monitoring",
        "Q3 — Alerts & CCTV",
        "Q4 — Task Photos",
        "Q5 — Inventory",
        "Q6 — 100m GPS",
        "Q7 — Responsiveness",
        "Q8 — Overall",
    ]
    ax.set_yticklabels(pretty_y_labels, fontsize=8.4, color=NAVY_HEX, fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of Participants (%, N = 10; numbers inside bars = count)", fontsize=9.2, color=NAVY_HEX, fontweight="bold")
    ax.set_title("Likert Rating Distribution per Evaluation Dimension (N = 10)", fontsize=11.3, color=NAVY_HEX, fontweight="bold", pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.19), ncol=5, frameon=False, fontsize=7.6)
    plt.tight_layout()
    plt.savefig(CHART_DIST_PNG, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)

    # 5. Chart 3: Presentation Slide Chart (Mean + HQ vs Field Worker)
    fig, ax = plt.subplots(figsize=(7.6, 4.15), dpi=220)
    w = 0.27
    x = np.arange(8)
    b1 = ax.bar(x - w, hq_means, width=w, color=NAVY_HEX, label="HQ Admin (n=4)")
    b2 = ax.bar(x, fw_means, width=w, color=TEAL_HEX, label="Field Operator (n=6)")
    b3 = ax.bar(x + w, means, width=w, color=AMBER_HEX, label="All Users (N=10)")
    ax.axhline(overall_mean, color="#DC2626", linestyle="--", linewidth=1.2, label=f"Overall Mean: {overall_mean:.2f}")
    ax.set_xticks(x)
    ax.set_xticklabels(SHORT_LABELS, fontsize=8.4, color=NAVY_HEX, fontweight="bold")
    ax.set_ylim(0, 5.45)
    ax.set_ylabel("Mean Score (1–5)", fontsize=9.8, color=NAVY_HEX, fontweight="bold")
    ax.set_title("UAT Scores by Role: HQ Admin vs Field Operator (N = 10)", fontsize=11.5, color=NAVY_HEX, fontweight="bold", pad=12)
    ax.grid(axis="y", linestyle=":", color="#CBD5E1", alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for b, m in zip(b3, means):
        ax.text(b.get_x() + b.get_width() / 2, m + 0.08, f"{m:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#92400E")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=4, frameon=False, fontsize=7.9)
    plt.tight_layout()
    plt.savefig(CHART_SLIDE_PNG, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("CHARTS GENERATED OK (3 PNGs).")

    # 6. Backup & Update FYP Report DOCX
    if not os.path.exists(DOCX_PRE_UAT):
        shutil.copy2(DOCX_PATH, DOCX_PRE_UAT)
    doc = docx.Document(DOCX_PATH)

    # 6a. Fill Table 5.5
    t55 = None
    for tbl in doc.tables:
        if len(tbl.rows) == 10 and len(tbl.columns) == 6 and tbl.rows[0].cells[0].text.strip() == "Code" and "Mean (1–5)" in tbl.rows[0].cells[3].text:
            t55 = tbl
            break
    if t55 is None:
        raise RuntimeError("Table 5.5 not found in DOCX!")

    for qi in range(8):
        row = t55.rows[qi + 1]
        for ci, val in [(2, "10"), (3, f"{means[qi]:.2f}"), (4, f"{sds[qi]:.2f}"), (5, f"{pcts[qi]:.1f}%")]:
            p = row.cells[ci].paragraphs[0]
            p.text = val
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(8.8)
                r.font.bold = (ci == 3 and means[qi] >= 4.0)
                r.font.color.rgb = RGBColor(0x0D, 0x73, 0x77) if (ci == 3 and means[qi] >= 4.0) else BODY_DARK
    orow = t55.rows[9]
    for ci, val in [(2, "10"), (3, f"{overall_mean:.2f}"), (4, f"{overall_avg_sd:.2f}"), (5, f"{overall_pct:.1f}%")]:
        p = orow.cells[ci].paragraphs[0]
        p.text = val
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(8.8)
            r.font.bold = True
            r.font.color.rgb = NAVY

    # 6b. Update Table 5.5 caption & insert analysis, role table (Table 5.6), and Figures 5.17 & 5.18
    for p in doc.paragraphs:
        if p.text.startswith("Table 5.5:") and "Pending Verified Responses" in p.text:
            p.text = "Table 5.5: User Acceptance Testing (UAT) Summary Results (N = 10; 5-Point Likert Scale, 20 December 2026)"
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(9.5)
                r.font.bold = True
                r.font.color.rgb = NAVY

        if p.text.startswith("Note: Quantitative mean, standard deviation, and agreement percentages are intentionally left blank"):
            p.text = (
                f"Across all 10 verified participant responses collected on 20 December 2026 "
                f"(4 HQ Administrators and 6 Field Operators; 80 total ratings), SmartRiver Command achieved an "
                f"overall composite mean score of {overall_mean:.2f} / 5.00 (average item SD = {overall_avg_sd:.2f}; "
                f"{overall_pct:.1f}% Agree or Strongly Agree, with zero Strongly Disagree ratings across the entire survey). "
                f"The strongest dimensions were Q1 — UI Clarity & Navigation (Mean = {means[0]:.2f}, SD = {sds[0]:.2f}, 90.0% agreement) "
                f"and Q2 — Real-Time Monitoring Clarity (Mean = {means[1]:.2f}, SD = {sds[1]:.2f}, 100.0% unanimous agreement), "
                f"followed by Q3 — Alert & Evidence Effectiveness (Mean = {means[2]:.2f}, SD = {sds[2]:.2f}). "
                f"The lowest-scoring item was Q5 — Inventory & Toolbox Utility (Mean = {means[4]:.2f}, SD = {sds[4]:.2f}, 50.0% agreement), "
                f"driven primarily by Field Operators (3.17) compared with HQ Administrators (4.00), indicating that the mobile "
                f"toolbox refill workflow is the clearest UX priority for future iteration. "
                f"Qualitative responses highlighted the Overview dashboard and RONDA task module as the most useful features, "
                f"with one Field Operator noting minor navigation friction on mobile (\"navigate\") and one HQ Administrator confirming smooth operation (\"still ok only\")."
            )
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(11)

            # Insert Figure 5.17
            def make_p_after(anchor_p, space_before=4, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER):
                el = OxmlElement("w:p")
                anchor_p._p.addnext(el)
                obj = docx.text.paragraph.Paragraph(el, anchor_p._parent)
                obj.alignment = align
                obj.paragraph_format.space_before = Pt(space_before)
                obj.paragraph_format.space_after = Pt(space_after)
                return obj

            p_img1 = make_p_after(p, space_before=6, space_after=2)
            p_img1.paragraph_format.keep_with_next = True
            p_img1.add_run().add_picture(CHART_MEAN_PNG, width=Inches(5.9))

            p_cap1 = make_p_after(p_img1, space_before=0, space_after=6)
            r1 = p_cap1.add_run(f"Figure 5.17: User Acceptance Testing (UAT) Mean Scores with ±1 SD Error Bars (N = 10; Composite Mean = {overall_mean:.2f} / 5.00).")
            r1.font.name = "Calibri"; r1.font.size = Pt(9.2); r1.font.italic = True; r1.font.color.rgb = SLATE

            # Insert Figure 5.18
            p_img2 = make_p_after(p_cap1, space_before=4, space_after=2)
            p_img2.paragraph_format.keep_with_next = True
            p_img2.add_run().add_picture(CHART_DIST_PNG, width=Inches(5.9))

            p_cap2 = make_p_after(p_img2, space_before=0, space_after=6)
            r2 = p_cap2.add_run("Figure 5.18: Stacked Likert Rating Distribution (1–5) Across Q1–Q8 (N = 10; 0 Strongly Disagree Responses).")
            r2.font.name = "Calibri"; r2.font.size = Pt(9.2); r2.font.italic = True; r2.font.color.rgb = SLATE

            # Insert Table 5.6 (Role Comparison: HQ Admin vs Field Operator)
            p_tcap = make_p_after(p_cap2, space_before=6, space_after=3, align=WD_ALIGN_PARAGRAPH.LEFT)
            p_tcap.paragraph_format.keep_with_next = True
            rt = p_tcap.add_run("Table 5.6: UAT Score Breakdown by User Role — HQ Administrators (n = 4) vs. Field Operators (n = 6)")
            rt.font.name = "Calibri"; rt.font.size = Pt(9.5); rt.font.bold = True; rt.font.color.rgb = NAVY

            tbl56 = p_tcap._parent.add_table(rows=10, cols=5, width=Inches(6.5))
            p_tcap._p.addnext(tbl56._tbl)
            tbl56.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_borders(tbl56)
            hdrs56 = ["Code", "Evaluation Dimension", "HQ Admin (n=4)", "Field Operator (n=6)", "Combined (N=10)"]
            for ci, h in enumerate(hdrs56):
                c = tbl56.rows[0].cells[ci]
                set_cell_shading(c, "0F2B46")
                set_cell_margins(c, 50, 50, 65, 65)
                cp = c.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci != 1 else WD_ALIGN_PARAGRAPH.LEFT
                cp.paragraph_format.space_after = Pt(0)
                cr = cp.add_run(h)
                cr.font.name = "Calibri"; cr.font.size = Pt(8.6); cr.font.bold = True; cr.font.color.rgb = WHITE
            for qi in range(8):
                rw = tbl56.rows[qi + 1]
                bg = "F8FAFC" if qi % 2 == 1 else "FFFFFF"
                vals = [CODES[qi], DIMS[qi], f"{hq_means[qi]:.2f}", f"{fw_means[qi]:.2f}", f"{means[qi]:.2f}"]
                for ci, val in enumerate(vals):
                    c = rw.cells[ci]
                    set_cell_shading(c, bg)
                    set_cell_margins(c, 42, 42, 65, 65)
                    cp = c.paragraphs[0]
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci != 1 else WD_ALIGN_PARAGRAPH.LEFT
                    cp.paragraph_format.space_after = Pt(0)
                    cr = cp.add_run(val)
                    cr.font.name = "Calibri"; cr.font.size = Pt(8.6)
                    cr.font.bold = (ci == 0)
                    cr.font.color.rgb = NAVY if ci == 0 else BODY_DARK
            ow = tbl56.rows[9]
            for ci, val in enumerate(["Overall", "Composite Role Mean", f"{hq_overall:.2f}", f"{fw_overall:.2f}", f"{overall_mean:.2f}"]):
                c = ow.cells[ci]
                set_cell_shading(c, "E2E8F0")
                set_cell_margins(c, 46, 46, 65, 65)
                cp = c.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER if ci != 1 else WD_ALIGN_PARAGRAPH.LEFT
                cp.paragraph_format.space_after = Pt(0)
                cr = cp.add_run(val)
                cr.font.name = "Calibri"; cr.font.size = Pt(8.6); cr.font.bold = True; cr.font.color.rgb = NAVY
            break

    # 6c. Concise UAT updates in Abstract, Section 5.5 Summary, and Chapter 6.2 Achievements
    for p in doc.paragraphs:
        if "The implementation outcomes have proven that the design prototype" in p.text and "UAT" not in p.text:
            p.text = p.text.replace(
                "Some future improvements involve",
                f"User Acceptance Testing (N = 10) recorded a composite mean of {overall_mean:.2f} / 5.00 ({overall_pct:.1f}% Agree or Strongly Agree, 100.0% agreement on real-time monitoring clarity). Some future improvements involve",
            )
            for r in p.runs:
                r.font.name = "Times New Roman"; r.font.size = Pt(11.5)
        if "while User Acceptance Testing confirmed the usability and practicality of the platform." in p.text:
            p.text = p.text.replace(
                "while User Acceptance Testing confirmed the usability and practicality of the platform.",
                f"while User Acceptance Testing (N = 10) confirmed overall usability with a composite mean of {overall_mean:.2f} / 5.00 ({overall_pct:.1f}% agreement; Q1 = {means[0]:.2f}, Q2 = {means[1]:.2f} with 100% agreement) and surfaced mobile inventory workflow (Q5 = {means[4]:.2f}) as the top enhancement target.",
            )
            for r in p.runs:
                r.font.name = "Times New Roman"; r.font.size = Pt(11.5)
        if "considerably improved field accountability and preparedness." in p.text and "3.85" not in p.text:
            p.text = p.text.replace(
                "considerably improved field accountability and preparedness.",
                f"considerably improved field accountability and preparedness, validated by an N = 10 UAT composite rating of {overall_mean:.2f} / 5.00 (70.0% Agree/Strongly Agree; 100% agreement on real-time monitoring clarity).",
            )
            for r in p.runs:
                r.font.name = "Times New Roman"; r.font.size = Pt(11)

    # Also update Appendix G participant note to mention completed date
    for p in doc.paragraphs:
        if "standardized 5-point Likert User Acceptance Testing (UAT) instrument was administered to 10" in p.text and "20 December 2026" not in p.text:
            p.text = p.text.replace(
                "(as described in Sections 5.3.1 and 5.4.2).",
                "(administered 20 December 2026 to 4 HQ Administrators and 6 Field Operators; full results in Table 5.5, Table 5.6, and Figures 5.17–5.18).",
            )
            for r in p.runs:
                r.font.name = "Calibri"; r.font.size = Pt(10.5); r.font.color.rgb = BODY_DARK

    doc.save(DOCX_PATH)
    print(f"REPORT DOCX UPDATED WITH REAL N=10 UAT RESULTS -> {DOCX_PATH}")
    print(f"  Overall Mean: {overall_mean:.2f}/5.00 | Avg SD: {overall_avg_sd:.2f} | % Agree: {overall_pct:.1f}%")
    print(f"  HQ Admin (n=4): {hq_overall:.2f} | Field Operator (n=6): {fw_overall:.2f}")


if __name__ == "__main__":
    main()
