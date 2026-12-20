"""Reads REAL responses from SmartRiver_UAT_Response_Sheet.xlsx, computes Mean/SD/% Agree,
renders a publication-grade UAT bar chart PNG, fills Table 5.5 + Section 5.4.2 narrative
inside FYP_Report_CSIS3003_2026B.docx, refreshes Word TOC, syncs copies, and exports PDF.

Usage:
    python fill_uat_into_report.py
"""
import os
import shutil
import statistics
import openpyxl
import matplotlib.pyplot as plt
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import win32com.client

XLSX_PATH = r"C:\Users\Hong Yik\Downloads\SmartRiver_UAT_Response_Sheet.xlsx"
DOCX_PATH = r"C:\Users\Hong Yik\Documents\FYP_Report_CSIS3003_2026B.docx"
CHART_PNG = r"C:\Users\Hong Yik\.gemini\antigravity\brain\b5088a1b-2614-4319-a861-4ca08f81482d\scratch\uat_results_chart.png"
PDF_DL = r"C:\Users\Hong Yik\Downloads\FYP_Report_CSIS3003_2026B_COMPLETED.pdf"

CODES = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]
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


def main():
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=False)
    ws = wb["Responses"]
    per_q = [[] for _ in range(8)]
    for r in range(5, 15):
        for qi in range(8):
            v = ws.cell(row=r, column=4 + qi).value
            if isinstance(v, (int, float)) and 1 <= v <= 5:
                per_q[qi].append(float(v))

    counts = [len(vals) for vals in per_q]
    if min(counts) == 0:
        raise SystemExit(
            f"No complete real responses yet in {XLSX_PATH} (counts per Q1-Q8: {counts}). "
            "Fill in participant scores first, then re-run."
        )

    means = [round(statistics.mean(vals), 2) for vals in per_q]
    sds = [round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0 for vals in per_q]
    pcts = [round(100.0 * sum(1 for v in vals if v >= 4) / len(vals), 1) for vals in per_q]
    n_total = counts[0]
    overall_mean = round(statistics.mean(means), 2)
    overall_sd = round(statistics.mean(sds), 2)
    overall_pct = round(statistics.mean(pcts), 1)

    # Generate publication-grade bar chart
    os.makedirs(os.path.dirname(CHART_PNG), exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.6, 4.0), dpi=200)
    bars = ax.bar(CODES, means, yerr=sds, capsize=4, color="#0D7377", edgecolor="#0F2B46", linewidth=0.8, error_kw=dict(ecolor="#0F2B46", lw=1.1))
    ax.axhline(overall_mean, color="#D97706", linestyle="--", linewidth=1.2, label=f"Composite Mean: {overall_mean:.2f} / 5.00")
    ax.set_ylim(0, 5.45)
    ax.set_ylabel("Mean Score (1–5 Likert Scale)", fontsize=10, color="#0F2B46", fontweight="bold")
    ax.set_title(f"SmartRiver Command UAT Evaluation Results (n = {n_total})", fontsize=12, color="#0F2B46", fontweight="bold", pad=12)
    ax.grid(axis="y", linestyle=":", color="#CBD5E1", alpha=0.8)
    ax.set_axisbelow(True)
    for b, m in zip(bars, means):
        ax.text(b.get_x() + b.get_width() / 2, m + 0.14, f"{m:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#0F2B46")
    ax.legend(loc="lower right", frameon=True, fontsize=8.5)
    plt.tight_layout()
    plt.savefig(CHART_PNG, dpi=200)
    plt.close(fig)

    # Update Table 5.5 + narrative + embed Figure 5.17
    doc = docx.Document(DOCX_PATH)
    updated_tbl = False
    for tbl in doc.tables:
        if len(tbl.rows) == 10 and len(tbl.columns) == 6 and tbl.rows[0].cells[0].text.strip() == "Code" and "Mean (1–5)" in tbl.rows[0].cells[3].text:
            for qi in range(8):
                row = tbl.rows[qi + 1]
                for ci, txt in [(2, str(counts[qi])), (3, f"{means[qi]:.2f}"), (4, f"{sds[qi]:.2f}"), (5, f"{pcts[qi]:.1f}%")]:
                    p = row.cells[ci].paragraphs[0]
                    p.text = txt
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.name = "Calibri"
                        r.font.size = Pt(8.8)
            # Overall row
            orow = tbl.rows[9]
            for ci, txt in [(2, str(n_total)), (3, f"{overall_mean:.2f}"), (4, f"{overall_sd:.2f}"), (5, f"{overall_pct:.1f}%")]:
                p = orow.cells[ci].paragraphs[0]
                p.text = txt
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    r.font.name = "Calibri"
                    r.font.size = Pt(8.8)
                    r.font.bold = True
                    r.font.color.rgb = RGBColor(0x0F, 0x2B, 0x46)
            updated_tbl = True
            break

    if not updated_tbl:
        raise RuntimeError("Could not locate Table 5.5 in document.")

    for p in doc.paragraphs:
        if p.text.startswith("Table 5.5:") and "Pending Verified Responses" in p.text:
            p.text = f"Table 5.5: User Acceptance Testing (UAT) Summary Results (n = {n_total}; 5-Point Likert Scale)"
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(9.5)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0x0F, 0x2B, 0x46)
        if p.text.startswith("Note: Quantitative mean, standard deviation, and agreement percentages are intentionally left blank"):
            best_i = max(range(8), key=lambda i: means[i])
            low_i = min(range(8), key=lambda i: means[i])
            p.text = (
                f"Across n = {n_total} verified participant responses, SmartRiver Command achieved a composite "
                f"mean score of {overall_mean:.2f} / 5.00 (mean SD = {overall_sd:.2f}; {overall_pct:.1f}% Agree or Strongly Agree). "
                f"The highest-rated dimension was {CODES[best_i]} ({DIMS[best_i]}: {means[best_i]:.2f}), while "
                f"{CODES[low_i]} ({DIMS[low_i]}: {means[low_i]:.2f}) scored lowest and indicates the clearest priority for future refinement."
            )
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(11)
            # Insert Figure 5.17 right after this analysis paragraph
            p_img = docx.text.paragraph.Paragraph(docx.oxml.OxmlElement("w:p"), p._parent)
            p._p.addnext(p_img._p)
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(2)
            p_img.paragraph_format.keep_with_next = True
            p_img.add_run().add_picture(CHART_PNG, width=Inches(6.0))

            p_fcap = docx.text.paragraph.Paragraph(docx.oxml.OxmlElement("w:p"), p._parent)
            p_img._p.addnext(p_fcap._p)
            p_fcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_fcap.paragraph_format.space_before = Pt(0)
            p_fcap.paragraph_format.space_after = Pt(6)
            rc = p_fcap.add_run(f"Figure 5.17: User Acceptance Testing (UAT) Mean Scores with Standard Deviation Error Bars (n = {n_total}).")
            rc.font.name = "Calibri"
            rc.font.size = Pt(9.5)
            rc.font.italic = True
            rc.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
            break

    doc.save(DOCX_PATH)

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        wdoc = word.Documents.Open(DOCX_PATH)
        wdoc.Repaginate()
        for i in range(1, wdoc.TablesOfContents.Count + 1):
            wdoc.TablesOfContents(i).Update()
        wdoc.Fields.Update()
        wdoc.Repaginate()
        for i in range(1, wdoc.TablesOfContents.Count + 1):
            wdoc.TablesOfContents(i).UpdatePageNumbers()
        wdoc.Save()
        wdoc.ExportAsFixedFormat(PDF_DL, 17)
        wdoc.Close(False)
    finally:
        word.Quit()

    for dst in (
        r"C:\Users\Hong Yik\OneDrive - Southern University College\FYP_Report_CSIS3003_2026B_COMPLETED.docx",
        r"C:\Users\Hong Yik\Desktop\FYP_Report_CSIS3003_2026B_COMPLETED.docx",
    ):
        shutil.copy2(DOCX_PATH, dst)
    print(f"UAT RESULTS POPULATED & PDF EXPORTED -> {PDF_DL} (overall mean={overall_mean:.2f})")


if __name__ == "__main__":
    main()
