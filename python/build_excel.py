"""Build excel/budget_scenario.xlsx with live formulas from PostgreSQL mart tables."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXCEL_PATH = PROJECT_ROOT / "excel" / "budget_scenario.xlsx"


def fetch_data():
    load_dotenv(PROJECT_ROOT / ".env")
    conn = psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "criteo_attr"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT assumed_order_value_7d FROM mart.assumptions;")
            order_value_7d = float(cur.fetchone()[0])

            cur.execute(
                """
                SELECT
                    b.campaign,
                    b.impressions_7d,
                    b.clicks_7d,
                    COALESCE(k.ctr, 0.0) AS ctr,
                    b.spend_7d,
                    b.first_click_7d,
                    b.last_click_7d,
                    b.linear_7d,
                    COALESCE(b.roas_first_click_7d, 0.0) AS roas_first_click_7d,
                    COALESCE(b.roas_last_click_7d, 0.0) AS roas_last_click_7d,
                    COALESCE(b.roas_linear_7d, 0.0) AS roas_linear_7d,
                    b.rank_first_click_7d,
                    b.rank_last_click_7d,
                    b.rank_linear_7d,
                    b.rank_shift_fc_vs_lc,
                    b.decision_linear_7d,
                    b.decision_last_click_7d,
                    b.decision_first_click_7d
                FROM mart.budget_decisions b
                LEFT JOIN mart.campaign_kpis k ON k.campaign = b.campaign
                ORDER BY b.spend_7d DESC;
                """
            )
            rows = cur.fetchall()
    return order_value_7d, rows


def build_workbook(order_value_7d: float, rows: list) -> None:
    wb = openpyxl.Workbook()

    # Sheet 1: Assumptions & Summary
    ws_sum = wb.active
    ws_sum.title = "Assumptions & Summary"

    # Sheet 2: Campaign_Data
    ws_data = wb.create_sheet(title="Campaign_Data")

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    input_fill = PatternFill("solid", fgColor="FFF2CC")
    input_font = Font(bold=True, color="0000FF")
    bold_font = Font(bold=True)
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    # Populate Campaign_Data first so row count is known
    headers = [
        "Campaign",
        "Impressions_7d",
        "Clicks_7d",
        "CTR",
        "Spend_7d",
        "First_Click_7d",
        "Last_Click_7d",
        "Linear_7d",
        "ROAS_First_Click_7d",
        "ROAS_Last_Click_7d",
        "ROAS_Linear_7d",
        "Rank_First_Click",
        "Rank_Last_Click",
        "Rank_Linear",
        "Rank_Shift_FC_vs_LC",
        "Decision_Linear_7d",
        "Decision_Last_Click_7d",
        "Decision_First_Click_7d",
        "Spend_Change",
        "New_Spend",
        "Current_Revenue_Linear",
        "Projected_Revenue_Linear",
        "Projected_ROAS_Linear",
    ]
    ws_data.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws_data.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    last_row = len(rows) + 1
    for r_idx, r in enumerate(rows, start=2):
        for c_idx, val in enumerate(r, start=1):
            ws_data.cell(row=r_idx, column=c_idx, value=val)

        # Live formulas referencing Assumptions & Summary inputs:
        # B4 = % Spend Moved (default 0.20), B5 = Order Value, B6 = Diminishing Returns (0.85)
        # B9 = Total Cut Spend Moved, B10 = Total Scale Current Spend
        ws_data.cell(
            row=r_idx,
            column=19,
            value=(
                f'=IF(P{r_idx}="Cut",-E{r_idx}*\'Assumptions & Summary\'!$B$4,'
                f'IF(P{r_idx}="Scale",\'Assumptions & Summary\'!$B$9*(E{r_idx}/\'Assumptions & Summary\'!$B$10),0))'
            ),
        )
        ws_data.cell(row=r_idx, column=20, value=f"=E{r_idx}+S{r_idx}")
        ws_data.cell(row=r_idx, column=21, value=f"=H{r_idx}*'Assumptions & Summary'!$B$5")
        ws_data.cell(
            row=r_idx,
            column=22,
            value=(
                f"=IF(E{r_idx}<=0,0,IF(S{r_idx}<0,U{r_idx}*(T{r_idx}/E{r_idx}),"
                f"U{r_idx}*(1+(S{r_idx}/E{r_idx})*'Assumptions & Summary'!$B$6)))"
            ),
        )
        ws_data.cell(row=r_idx, column=23, value=f"=IF(T{r_idx}>0,V{r_idx}/T{r_idx},0)")

        # Number formats
        ws_data.cell(row=r_idx, column=2).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=3).number_format = "#,##0"
        ws_data.cell(row=r_idx, column=4).number_format = "0.00%"
        ws_data.cell(row=r_idx, column=5).number_format = "0.0000"
        for col in (6, 7, 8):
            ws_data.cell(row=r_idx, column=col).number_format = "0.00"
        for col in (9, 10, 11, 23):
            ws_data.cell(row=r_idx, column=col).number_format = "0.00"
        for col in (19, 20, 21, 22):
            ws_data.cell(row=r_idx, column=col).number_format = "0.0000"

    ws_data.freeze_panes = "B2"

    # Build Assumptions & Summary sheet
    ws_sum["A1"] = "Marketing Attribution & Budget Reallocation Scenario (7-Day Linear Main Model)"
    ws_sum["A1"].font = Font(bold=True, size=14, color="1F4E78")

    ws_sum["A3"] = "Editable Model Inputs (Yellow Cells)"
    ws_sum["A3"].font = bold_font

    inputs = [
        ("% Spend Moved from Cut to Scale", 0.20, "0.0%"),
        ("Assumed Order Value (Blended ROAS = 3.0)", order_value_7d, "0.000000"),
        ("Diminishing Returns Factor (Scale)", 0.85, "0.00"),
    ]
    for idx, (label, val, num_fmt) in enumerate(inputs, start=4):
        ws_sum.cell(row=idx, column=1, value=label).border = thin_border
        c = ws_sum.cell(row=idx, column=2, value=val)
        c.fill = input_fill
        c.font = input_font
        c.number_format = num_fmt
        c.border = thin_border

    ws_sum["A8"] = "Reallocation Pool Helpers"
    ws_sum["A8"].font = bold_font
    ws_sum["A9"] = "Total Spend Moved from Cut Campaigns"
    ws_sum["B9"] = f'=SUMIF(Campaign_Data!P2:P{last_row},"Cut",Campaign_Data!E2:E{last_row})*B4'
    ws_sum["B9"].number_format = "0.0000"

    ws_sum["A10"] = "Total Current Spend in Scale Campaigns"
    ws_sum["B10"] = f'=SUMIF(Campaign_Data!P2:P{last_row},"Scale",Campaign_Data!E2:E{last_row})'
    ws_sum["B10"].number_format = "0.0000"

    ws_sum["A12"] = "Portfolio Scenario Summary (7-Day Window)"
    ws_sum["A12"].font = bold_font
    sum_headers = ["Metric", "Current", "Projected", "Delta / Lift"]
    for c_idx, h in enumerate(sum_headers, start=1):
        cell = ws_sum.cell(row=13, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    summary_rows = [
        (
            "Total Spend (Relative Units)",
            f"=SUM(Campaign_Data!E2:E{last_row})",
            f"=SUM(Campaign_Data!T2:T{last_row})",
            "=C14-B14",
            "0.0000",
            "0.0000",
        ),
        (
            "Assumed Revenue (Relative Units)",
            f"=SUM(Campaign_Data!U2:U{last_row})",
            f"=SUM(Campaign_Data!V2:V{last_row})",
            "=(C15-B15)/B15",
            "0.0000",
            "0.00%",
        ),
        (
            "Blended ROAS",
            "=B15/B14",
            "=C15/C14",
            "=C16-B16",
            "0.00",
            "+0.00;-0.00;0.00",
        ),
    ]
    for idx, (label, cur_f, proj_f, delta_f, fmt_main, fmt_delta) in enumerate(summary_rows, start=14):
        ws_sum.cell(row=idx, column=1, value=label).border = thin_border
        c_cur = ws_sum.cell(row=idx, column=2, value=cur_f)
        c_proj = ws_sum.cell(row=idx, column=3, value=proj_f)
        c_del = ws_sum.cell(row=idx, column=4, value=delta_f)
        c_cur.number_format = fmt_main
        c_proj.number_format = fmt_main
        c_del.number_format = fmt_delta
        for c in (c_cur, c_proj, c_del):
            c.border = thin_border

    ws_sum["A18"] = "Breakdown by Decision Group (Linear 7-Day)"
    ws_sum["A18"].font = bold_font
    grp_headers = ["Decision", "Campaigns", "Current Spend", "Projected Spend", "Current Revenue", "Projected Revenue"]
    for c_idx, h in enumerate(grp_headers, start=1):
        cell = ws_sum.cell(row=19, column=c_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    for idx, grp in enumerate(["Scale", "Hold / Test", "Cut", "Low Volume"], start=20):
        ws_sum.cell(row=idx, column=1, value=grp).border = thin_border
        c_cnt = ws_sum.cell(row=idx, column=2, value=f'=COUNTIF(Campaign_Data!P2:P{last_row},"{grp}")')
        c_cs = ws_sum.cell(row=idx, column=3, value=f'=SUMIF(Campaign_Data!P2:P{last_row},"{grp}",Campaign_Data!E2:E{last_row})')
        c_ps = ws_sum.cell(row=idx, column=4, value=f'=SUMIF(Campaign_Data!P2:P{last_row},"{grp}",Campaign_Data!T2:T{last_row})')
        c_cr = ws_sum.cell(row=idx, column=5, value=f'=SUMIF(Campaign_Data!P2:P{last_row},"{grp}",Campaign_Data!U2:U{last_row})')
        c_pr = ws_sum.cell(row=idx, column=6, value=f'=SUMIF(Campaign_Data!P2:P{last_row},"{grp}",Campaign_Data!V2:V{last_row})')
        c_cnt.number_format = "#,##0"
        for c in (c_cs, c_ps, c_cr, c_pr):
            c.number_format = "0.0000"
        for c in (c_cnt, c_cs, c_ps, c_cr, c_pr):
            c.border = thin_border

    ws_sum["A25"] = "Note: Cost is relative (not real currency). Order value is assumed so blended ROAS = 3.0. Projected lift is a scenario estimate, not causal."
    ws_sum["A25"].font = Font(italic=True, color="595959")

    # Auto-fit columns
    for ws in (ws_sum, ws_data):
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col[:50]:
                val = str(cell.value or "")
                if val.startswith("="):
                    val = "123456.7890"
                max_len = max(max_len, len(val))
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 42)

    EXCEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(EXCEL_PATH)
    print(f"Saved {EXCEL_PATH} ({len(rows)} campaigns)")


def main() -> int:
    order_value_7d, rows = fetch_data()
    build_workbook(order_value_7d, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
