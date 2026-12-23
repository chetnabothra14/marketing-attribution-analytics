"""Build excel/budget_scenario.xlsx from mart.assumptions and mart.budget_decisions."""

import os
from pathlib import Path

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = PROJECT_ROOT / "excel" / "budget_scenario.xlsx"


def fetch_data():
    load_dotenv(PROJECT_ROOT / ".env")
    conn = psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5433"),
        dbname=os.getenv("PGDATABASE", "criteo_attr"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    with conn.cursor() as cur:
        cur.execute(
            "SELECT eligible_conversions_7d, total_spend_7d, assumed_order_value_7d, target_blended_roas "
            "FROM mart.assumptions"
        )
        assumptions = cur.fetchone()

        cur.execute(
            """
            SELECT
                campaign,
                impressions_7d,
                clicks_7d,
                spend_7d,
                meets_volume_threshold,
                first_click_7d,
                last_click_7d,
                linear_7d,
                roas_first_click_7d,
                roas_last_click_7d,
                roas_linear_7d,
                rank_first_click_7d,
                rank_last_click_7d,
                rank_linear_7d,
                rank_shift_fc_vs_lc,
                decision_first_click_7d,
                decision_last_click_7d,
                decision_linear_7d
            FROM mart.budget_decisions
            ORDER BY spend_7d DESC
            """
        )
        rows = cur.fetchall()
    conn.close()
    return assumptions, rows


def build_workbook(assumptions, rows):
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(bold=True, color="FFFFFF")
    section_font = Font(bold=True, size=12, color="1F4E78")
    bold_font = Font(bold=True)
    input_fill = PatternFill("solid", fgColor="FFF2CC")

    # ------------------------------------------------------------------
    # Sheet 1: Assumptions
    # ------------------------------------------------------------------
    ws_asm = wb.active
    ws_asm.title = "Assumptions"
    ws_asm["A1"] = "Marketing Attribution & Budget Reallocation — Assumptions"
    ws_asm["A1"].font = Font(bold=True, size=14, color="1F4E78")

    asm_rows = [
        ("Parameter", "Value", "Notes"),
        ("Lookback Window (Main)", 7, "Days before conversion; sensitivity check uses 14 days"),
        ("Target Blended ROAS", float(assumptions[3]), "Calibrated baseline across eligible 7d conversions"),
        ("Assumed Order Value", float(assumptions[2]), "Set so blended ROAS = 3.0 (cost is relative, not real $)"),
        ("Reallocation % from Cut", 0.20, "Editable: share of Cut campaign spend moved to Scale"),
        ("Diminishing Returns Factor", 0.85, "Editable: 15% efficiency haircut on incremental Scale spend"),
        ("Min Clicks Threshold", 100, "Minimum 7d clicks required to make a Scale/Cut decision"),
        ("Eligible Conversions (7d)", int(assumptions[0]), "Unique (uid, conversion_id) with >= 1 click in 7d window"),
        ("Total 7d Relative Spend", float(assumptions[1]), "Sum of Criteo relative cost in [min_ts + 7d, max_ts]"),
    ]
    for r_idx, row in enumerate(asm_rows, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws_asm.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 3:
                cell.fill = header_fill
                cell.font = header_font
            elif c_idx == 2 and r_idx in (7, 8):
                cell.fill = input_fill
                cell.font = bold_font

    ws_asm["B6"].number_format = "0.000000"
    ws_asm["B7"].number_format = "0.0%"
    ws_asm["B8"].number_format = "0.00"
    ws_asm["B10"].number_format = "#,##0"
    ws_asm["B11"].number_format = "0.0000"

    ws_asm.column_dimensions["A"].width = 28
    ws_asm.column_dimensions["B"].width = 16
    ws_asm.column_dimensions["C"].width = 58

    # ------------------------------------------------------------------
    # Sheet 2: Campaign_Data
    # ------------------------------------------------------------------
    ws_data = wb.create_sheet("Campaign_Data")
    headers = [
        "campaign",
        "impressions_7d",
        "clicks_7d",
        "spend_7d",
        "meets_volume_threshold",
        "first_click_7d",
        "last_click_7d",
        "linear_7d",
        "roas_first_click_7d",
        "roas_last_click_7d",
        "roas_linear_7d",
        "rank_first_click_7d",
        "rank_last_click_7d",
        "rank_linear_7d",
        "rank_shift_fc_vs_lc",
        "decision_first_click_7d",
        "decision_last_click_7d",
        "decision_linear_7d",
        "spend_change",
        "new_spend",
        "current_revenue",
        "projected_revenue",
        "revenue_delta",
    ]
    for c_idx, h in enumerate(headers, start=1):
        cell = ws_data.cell(row=1, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    last_row = len(rows) + 1
    for r_idx, row in enumerate(rows, start=2):
        for c_idx, val in enumerate(row, start=1):
            ws_data.cell(row=r_idx, column=c_idx, value=val)

        # Column S (19): spend_change (budget-neutral: cut 20% of Cut, allocate pro-rata to Scale)
        ws_data.cell(
            row=r_idx,
            column=19,
            value=(
                f'=IF(R{r_idx}="Cut",-Assumptions!$B$7*D{r_idx},'
                f'IF(R{r_idx}="Scale",'
                f'(Assumptions!$B$7*SUMIF($R$2:$R${last_row},"Cut",$D$2:$D${last_row}))'
                f'*(D{r_idx}/SUMIF($R$2:$R${last_row},"Scale",$D$2:$D${last_row})),0))'
            ),
        )
        # Column T (20): new_spend
        ws_data.cell(row=r_idx, column=20, value=f"=D{r_idx}+S{r_idx}")
        # Column U (21): current_revenue (using Linear 7d conversions * Assumed Order Value)
        ws_data.cell(row=r_idx, column=21, value=f"=H{r_idx}*Assumptions!$B$6")
        # Column V (22): projected_revenue (diminishing returns on incremental Scale spend)
        ws_data.cell(
            row=r_idx,
            column=22,
            value=(
                f"=IF(S{r_idx}>0,"
                f"U{r_idx}+S{r_idx}*IFERROR(K{r_idx},0)*Assumptions!$B$8,"
                f"IF(S{r_idx}<0,T{r_idx}*IFERROR(K{r_idx},0),U{r_idx}))"
            ),
        )
        # Column W (23): revenue_delta
        ws_data.cell(row=r_idx, column=23, value=f"=V{r_idx}-U{r_idx}")

        for col_i in (4, 19, 20, 21, 22, 23):
            ws_data.cell(row=r_idx, column=col_i).number_format = "0.0000"
        for col_i in (9, 10, 11):
            ws_data.cell(row=r_idx, column=col_i).number_format = "0.00"

    ws_data.freeze_panes = "B2"
    ws_data.auto_filter.ref = f"A1:W{last_row}"
    for c_idx in range(1, len(headers) + 1):
        ws_data.column_dimensions[get_column_letter(c_idx)].width = 18

    # ------------------------------------------------------------------
    # Sheet 3: Scenario_Summary
    # ------------------------------------------------------------------
    ws_sum = wb.create_sheet("Scenario_Summary")
    ws_sum["A1"] = "Budget Reallocation Scenario Summary (Linear 7-Day Attribution)"
    ws_sum["A1"].font = Font(bold=True, size=14, color="1F4E78")
    ws_sum["A2"] = (
        "Note: Cost is relative (not real currency). Order value is assumed so blended ROAS = 3.0. "
        "Projected lift is a scenario assuming 0.85 diminishing returns on reallocated spend."
    )
    ws_sum["A2"].font = Font(italic=True, color="595959")

    sum_headers = [
        "Decision Bucket",
        "Campaigns",
        "Current Spend",
        "Spend Change",
        "New Spend",
        "Current Revenue",
        "Projected Revenue",
        "Revenue Delta",
        "Current ROAS",
        "Projected ROAS",
    ]
    for c_idx, h in enumerate(sum_headers, start=1):
        cell = ws_sum.cell(row=4, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    buckets = ["Scale", "Hold / Test", "Cut", "Low Volume"]
    for idx, b in enumerate(buckets, start=5):
        ws_sum.cell(row=idx, column=1, value=b)
        ws_sum.cell(row=idx, column=2, value=f'=COUNTIF(Campaign_Data!$R$2:$R${last_row},A{idx})')
        ws_sum.cell(row=idx, column=3, value=f'=SUMIF(Campaign_Data!$R$2:$R${last_row},A{idx},Campaign_Data!$D$2:$D${last_row})')
        ws_sum.cell(row=idx, column=4, value=f'=SUMIF(Campaign_Data!$R$2:$R${last_row},A{idx},Campaign_Data!$S$2:$S${last_row})')
        ws_sum.cell(row=idx, column=5, value=f'=SUMIF(Campaign_Data!$R$2:$R${last_row},A{idx},Campaign_Data!$T$2:$T${last_row})')
        ws_sum.cell(row=idx, column=6, value=f'=SUMIF(Campaign_Data!$R$2:$R${last_row},A{idx},Campaign_Data!$U$2:$U${last_row})')
        ws_sum.cell(row=idx, column=7, value=f'=SUMIF(Campaign_Data!$R$2:$R${last_row},A{idx},Campaign_Data!$V$2:$V${last_row})')
        ws_sum.cell(row=idx, column=8, value=f"=G{idx}-F{idx}")
        ws_sum.cell(row=idx, column=9, value=f"=IFERROR(F{idx}/C{idx},0)")
        ws_sum.cell(row=idx, column=10, value=f"=IFERROR(G{idx}/E{idx},0)")

    # Total row (row 9)
    ws_sum.cell(row=9, column=1, value="Total").font = bold_font
    for col_i in range(2, 9):
        col_let = get_column_letter(col_i)
        c = ws_sum.cell(row=9, column=col_i, value=f"=SUM({col_let}5:{col_let}8)")
        c.font = bold_font
    ws_sum.cell(row=9, column=9, value="=IFERROR(F9/C9,0)").font = bold_font
    ws_sum.cell(row=9, column=10, value="=IFERROR(G9/E9,0)").font = bold_font

    for r_i in range(5, 10):
        ws_sum.cell(row=r_i, column=2).number_format = "#,##0"
        for col_i in range(3, 9):
            ws_sum.cell(row=r_i, column=col_i).number_format = "0.00"
        for col_i in (9, 10):
            ws_sum.cell(row=r_i, column=col_i).number_format = "0.00"

    # Headline KPIs block
    ws_sum["A12"] = "Scenario Headline Metrics"
    ws_sum["A12"].font = section_font
    kpis = [
        ("Budget Reallocated (from Cut to Scale)", "=ABS(D7)", "0.00"),
        ("Projected Revenue Lift (Absolute)", "=H9", "0.00"),
        ("Projected Revenue Lift (%)", "=IFERROR(H9/F9,0)", "0.0%"),
        ("Blended ROAS Before", "=I9", "0.00"),
        ("Blended ROAS After", "=J9", "0.00"),
    ]
    for offset, (label, formula, fmt) in enumerate(kpis, start=13):
        ws_sum.cell(row=offset, column=1, value=label)
        c = ws_sum.cell(row=offset, column=2, value=formula)
        c.font = bold_font
        c.number_format = fmt

    # Add BarChart comparing Current vs Projected Revenue by Decision Bucket
    chart = BarChart()
    chart.type = "col"
    chart.title = "Current vs. Projected Revenue by Decision Bucket"
    chart.y_axis.title = "Assumed Revenue (Relative)"
    chart.x_axis.title = "Decision Bucket"
    data_ref = Reference(ws_sum, min_col=6, max_col=7, min_row=4, max_row=8)
    cats_ref = Reference(ws_sum, min_col=1, min_row=5, max_row=8)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 16
    chart.height = 10
    ws_sum.add_chart(chart, "D12")

    for c_idx in range(1, 11):
        ws_sum.column_dimensions[get_column_letter(c_idx)].width = 18
    ws_sum.column_dimensions["A"].width = 36

    wb.save(OUT_PATH)
    print(f"Saved Excel workbook to {OUT_PATH}")


if __name__ == "__main__":
    asm, data_rows = fetch_data()
    build_workbook(asm, data_rows)
