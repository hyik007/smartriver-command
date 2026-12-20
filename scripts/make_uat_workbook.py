import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, Reference

OUT_XLSX = r"C:\Users\Hong Yik\Downloads\SmartRiver_UAT_Response_Sheet.xlsx"

QUESTIONS = [
    ("Q1", "UI Clarity & Navigation", "The SmartRiver web dashboard as well as mobile PWA UI layouts have neat, organized, and easy navigation."),
    ("Q2", "Real-Time Monitoring Clarity", "Environmental telemetry cards, risk cards, and historical sensor graphs make river condition understanding easy."),
    ("Q3", "Alert & Evidence Effectiveness", "Automatic critical alert notifications that include CCTV evidence images provide clear indication of the pollution and security emergencies."),
    ("Q4", "Task & Multi-Photo Workflow", "Color coded incomplete tasks along with photo upload capability (0/5 photos uploaded) make field reports easy and dependable."),
    ("Q5", "Inventory & Toolbox Utility", "Separation of personal vehicle toolbox spares from HQ Warehouse stock, High Wear card alerts, and ETA dates provide good assistance for field maintenance."),
    ("Q6", "GPS Geofence & Accountability", "The 100m geofence check-in of the sensor box and off-site reason for checking approval help make field workers responsible."),
    ("Q7", "System Responsiveness", "Pages, map layers, and database get updated without any lags and interruptions."),
    ("Q8", "Overall Satisfaction", "Overall, SmartRiver works in accordance with its purpose of proactive contactless river pollution management."),
]

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Responses"

navy_fill = PatternFill("solid", fgColor="0F2B46")
teal_fill = PatternFill("solid", fgColor="0D7377")
zebra_fill = PatternFill("solid", fgColor="F8FAFC")
input_fill = PatternFill("solid", fgColor="FFFBEB")
thin = Side(border_style="thin", color="CBD5E1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

# Title Banner
ws.merge_cells("A1:K1")
ws["A1"] = "SmartRiver Command FYP — User Acceptance Testing (UAT) Raw Responses (N = 10)"
ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
ws["A1"].fill = navy_fill
ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[1].height = 28

ws.merge_cells("A2:K2")
ws["A2"] = "Instructions: Enter each REAL participant's 1–5 Likert rating (1=Strongly Disagree ... 5=Strongly Agree) in the yellow cells below. Summary formulas & chart update automatically!"
ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="1E293B")
ws["A2"].fill = PatternFill("solid", fgColor="E2E8F0")
ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[2].height = 22

# Header Row
headers = ["Participant ID", "Role Tested", "Date"] + [q[0] for q in QUESTIONS] + ["Qualitative Comment (Optional)"]
for ci, h in enumerate(headers, start=1):
    cell = ws.cell(row=4, column=ci, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    cell.fill = teal_fill if 4 <= ci <= 11 else navy_fill
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border
ws.row_dimensions[4].height = 24

# Input rows P-01 to P-10
dv_score = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True)
dv_score.error = "Enter an integer between 1 and 5."
dv_score.errorTitle = "Invalid Likert Score"
ws.add_data_validation(dv_score)

dv_role = DataValidation(type="list", formula1='"HQ-Admin,Field Worker"', allow_blank=True)
ws.add_data_validation(dv_role)

for idx in range(1, 11):
    r = 4 + idx
    c_id = ws.cell(row=r, column=1, value=f"P-{idx:02d}")
    c_id.font = Font(name="Calibri", size=10, bold=True, color="0F2B46")
    c_id.alignment = Alignment(horizontal="center", vertical="center")
    c_id.fill = zebra_fill if idx % 2 == 0 else PatternFill("solid", fgColor="FFFFFF")
    c_id.border = border

    c_role = ws.cell(row=r, column=2, value="HQ-Admin" if idx <= 5 else "Field Worker")
    c_role.alignment = Alignment(horizontal="center", vertical="center")
    c_role.fill = input_fill
    c_role.border = border
    dv_role.add(c_role)

    c_date = ws.cell(row=r, column=3, value="")
    c_date.number_format = "yyyy-mm-dd"
    c_date.alignment = Alignment(horizontal="center", vertical="center")
    c_date.fill = input_fill
    c_date.border = border

    for q_idx in range(8):
        col = 4 + q_idx
        c = ws.cell(row=r, column=col, value=None)
        c.fill = input_fill
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border
        dv_score.add(c)

    c_note = ws.cell(row=r, column=12, value="")
    c_note.fill = input_fill
    c_note.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    c_note.border = border
    ws.row_dimensions[r].height = 22

# Column widths
col_widths = [14, 15, 13] + [7] * 8 + [38]
for ci, w in enumerate(col_widths, start=1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = w

# Summary Sheet
ws2 = wb.create_sheet("Summary")
ws2.merge_cells("A1:G1")
ws2["A1"] = "Table 5.5 — Auto-Calculated UAT Summary Statistics (Matches FYP Report Section 5.4.2)"
ws2["A1"].font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
ws2["A1"].fill = navy_fill
ws2["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws2.row_dimensions[1].height = 26

sum_headers = ["Code", "Evaluation Dimension", "n", "Mean (1–5)", "Std Dev (SD)", "% Agree (4–5)", "Questionnaire Statement"]
for ci, h in enumerate(sum_headers, start=1):
    cell = ws2.cell(row=3, column=ci, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    cell.fill = navy_fill
    cell.alignment = Alignment(horizontal="center" if ci <= 6 else "left", vertical="center", wrap_text=True)
    cell.border = border
ws2.row_dimensions[3].height = 24

for i, (code, dim, stmt) in enumerate(QUESTIONS):
    r = 4 + i
    col_letter = openpyxl.utils.get_column_letter(4 + i)
    rng = f"Responses!${col_letter}$5:${col_letter}$14"
    vals = [
        code,
        dim,
        f'=COUNT({rng})',
        f'=IF(COUNT({rng})>0,ROUND(AVERAGE({rng}),2),"")',
        f'=IF(COUNT({rng})>1,ROUND(STDEV.S({rng}),2),"")',
        f'=IF(COUNT({rng})>0,ROUND(COUNTIF({rng},">=4")/COUNT({rng}),4),"")',
        stmt,
    ]
    for ci, v in enumerate(vals, start=1):
        cell = ws2.cell(row=r, column=ci, value=v)
        cell.font = Font(name="Calibri", size=10, bold=(ci == 1), color="0F2B46" if ci == 1 else "1E293B")
        cell.fill = zebra_fill if i % 2 == 1 else PatternFill("solid", fgColor="FFFFFF")
        cell.alignment = Alignment(horizontal="center" if ci in (1, 3, 4, 5, 6) else "left", vertical="center", wrap_text=True)
        cell.border = border
        if ci == 6:
            cell.number_format = "0.0%"
        elif ci in (4, 5):
            cell.number_format = "0.00"
    ws2.row_dimensions[r].height = 30

# Overall row
ro = 12
overall_vals = [
    "Overall",
    "Composite Mean (Q1–Q8)",
    '=COUNT(Responses!$D$5:$K$14)',
    '=IF(COUNT(D4:D11)>0,ROUND(AVERAGE(D4:D11),2),"")',
    '=IF(COUNT(E4:E11)>0,ROUND(AVERAGE(E4:E11),2),"")',
    '=IF(COUNT(F4:F11)>0,ROUND(AVERAGE(F4:F11),4),"")',
    "Overall composite average across all 8 evaluation dimensions.",
]
for ci, v in enumerate(overall_vals, start=1):
    cell = ws2.cell(row=ro, column=ci, value=v)
    cell.font = Font(name="Calibri", size=10, bold=True, color="0F2B46")
    cell.fill = PatternFill("solid", fgColor="E2E8F0")
    cell.alignment = Alignment(horizontal="center" if ci in (1, 3, 4, 5, 6) else "left", vertical="center", wrap_text=True)
    cell.border = border
    if ci == 6:
        cell.number_format = "0.0%"
    elif ci in (4, 5):
        cell.number_format = "0.00"
ws2.row_dimensions[ro].height = 24

for ci, w in enumerate([10, 28, 6, 13, 14, 15, 58], start=1):
    ws2.column_dimensions[openpyxl.utils.get_column_letter(ci)].width = w

# Add Excel Bar Chart
chart = BarChart()
chart.type = "col"
chart.style = 10
chart.title = "SmartRiver Command UAT Mean Scores (1–5 Likert Scale)"
chart.y_axis.title = "Mean Score"
chart.y_axis.scaling.min = 0
chart.y_axis.scaling.max = 5
chart.x_axis.title = "Evaluation Question"
data = Reference(ws2, min_col=4, min_row=3, max_row=11)
cats = Reference(ws2, min_col=1, min_row=4, max_row=11)
chart.add_data(data, titles_from_data=True)
chart.set_categories(cats)
chart.legend = None
chart.width = 20
chart.height = 10
chart.series[0].graphicalProperties.solidFill = "0D7377"
ws2.add_chart(chart, "A14")

wb.save(OUT_XLSX)
print(f"CREATED: {OUT_XLSX}")
