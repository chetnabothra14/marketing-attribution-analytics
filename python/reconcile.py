"""Reconcile SQL, Excel, and Power BI totals and compute scenario lift metrics."""

import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import openpyxl
import pandas as pd
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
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
            cur.execute(
                """
                SELECT
                    COUNT(*),
                    SUM(spend_7d),
                    SUM(first_click_7d),
                    SUM(last_click_7d),
                    SUM(linear_7d)
                FROM mart.budget_decisions;
                """
            )
            sql_cnt, sql_spend, sql_fc, sql_lc, sql_lin = cur.fetchone()
            cur.execute("SELECT assumed_order_value_7d FROM mart.assumptions;")
            ov = float(cur.fetchone()[0])

            cur.execute(
                """
                SELECT
                    SUM(spend_7d) FILTER (WHERE decision_linear_7d = 'Cut') AS cut_spend,
                    SUM(spend_7d) FILTER (WHERE decision_linear_7d = 'Scale') AS scale_spend,
                    SUM(linear_7d) FILTER (WHERE decision_linear_7d = 'Cut') AS cut_conv,
                    SUM(linear_7d) FILTER (WHERE decision_linear_7d = 'Scale') AS scale_conv,
                    SUM(linear_7d) FILTER (WHERE decision_linear_7d NOT IN ('Cut', 'Scale')) AS other_conv
                FROM mart.budget_decisions;
                """
            )
            cut_spend, scale_spend, cut_conv, scale_conv, other_conv = [float(x) for x in cur.fetchone()]

    # Excel data check
    wb = openpyxl.load_workbook(PROJECT_ROOT / "excel" / "budget_scenario.xlsx", data_only=False)
    ws = wb["Campaign_Data"]
    xl_rows = list(ws.iter_rows(min_row=2, values_only=True))
    xl_cnt = len(xl_rows)
    xl_spend = sum(float(r[4]) for r in xl_rows)
    xl_fc = sum(float(r[5]) for r in xl_rows)
    xl_lc = sum(float(r[6]) for r in xl_rows)
    xl_lin = sum(float(r[7]) for r in xl_rows)

    # Power BI CSV check
    pbi_df = pd.read_csv(PROJECT_ROOT / "powerbi" / "data" / "campaign_attribution.csv")
    pbi_cnt = len(pbi_df)
    pbi_spend = float(pbi_df["spend_7d"].sum())
    pbi_fc = float(pbi_df["first_click_7d"].sum())
    pbi_lc = float(pbi_df["last_click_7d"].sum())
    pbi_lin = float(pbi_df["linear_7d"].sum())

    # Scenario calculation (20% Cut -> Scale, 0.85 diminishing returns)
    pct_moved = 0.20
    dim_factor = 0.85
    pool = cut_spend * pct_moved
    cur_rev = (cut_conv + scale_conv + other_conv) * ov
    proj_cut_rev = (cut_conv * ov) * (1.0 - pct_moved)
    proj_scale_rev = (scale_conv * ov) * (1.0 + (pool / scale_spend) * dim_factor)
    proj_other_rev = other_conv * ov
    proj_rev = proj_cut_rev + proj_scale_rev + proj_other_rev
    lift_pct = (proj_rev - cur_rev) / cur_rev * 100.0
    cur_roas = cur_rev / float(sql_spend)
    proj_roas = proj_rev / float(sql_spend)

    print("=== RECONCILIATION (7-DAY MAIN WINDOW) ===")
    print(f"SQL      : campaigns={sql_cnt}, spend={sql_spend:.4f}, FC={sql_fc:.4f}, LC={sql_lc:.4f}, Lin={sql_lin:.4f}")
    print(f"Excel    : campaigns={xl_cnt}, spend={xl_spend:.4f}, FC={xl_fc:.4f}, LC={xl_lc:.4f}, Lin={xl_lin:.4f}")
    print(f"Power BI : campaigns={pbi_cnt}, spend={pbi_spend:.4f}, FC={pbi_fc:.4f}, LC={pbi_lc:.4f}, Lin={pbi_lin:.4f}")

    assert sql_cnt == xl_cnt == pbi_cnt
    assert abs(float(sql_spend) - xl_spend) < 1e-6 and abs(float(sql_spend) - pbi_spend) < 1e-6
    assert abs(float(sql_lin) - xl_lin) < 1e-6 and abs(float(sql_lin) - pbi_lin) < 1e-6

    print("\n=== SCENARIO (20% CUT -> SCALE, 0.85 DIMINISHING RETURNS) ===")
    print(f"Pool moved     : {pool:.4f} (20% of Cut spend {cut_spend:.4f})")
    print(f"Current Rev    : {cur_rev:.4f} | Current ROAS   : {cur_roas:.4f}")
    print(f"Projected Rev  : {proj_rev:.4f} | Projected ROAS : {proj_roas:.4f}")
    print(f"Projected Lift : +{lift_pct:.2f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
