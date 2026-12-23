"""Export mart tables to data/powerbi/ CSVs for the Power BI PBIP semantic model."""

import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "data" / "powerbi"


def export_query(cur, sql: str, out_path: Path) -> int:
    cur.execute(sql)
    cols = [d.name for d in cur.description]
    rows = cur.fetchall()
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        writer.writerows(rows)
    return len(rows)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    load_dotenv(PROJECT_ROOT / ".env")
    conn = psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5433"),
        dbname=os.getenv("PGDATABASE", "criteo_attr"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    with conn.cursor() as cur:
        n1 = export_query(cur, "SELECT * FROM mart.assumptions", OUT_DIR / "assumptions.csv")
        n2 = export_query(
            cur,
            "SELECT * FROM mart.budget_decisions ORDER BY spend_7d DESC",
            OUT_DIR / "budget_decisions.csv",
        )
        n3 = export_query(
            cur,
            """
            SELECT campaign, 'First-Click' AS model, 7 AS window_days,
                   spend_7d AS spend, first_click_7d AS conversions,
                   COALESCE(roas_first_click_7d, 0) AS roas,
                   decision_first_click_7d AS decision
            FROM mart.budget_decisions
            UNION ALL
            SELECT campaign, 'Last-Click' AS model, 7 AS window_days,
                   spend_7d AS spend, last_click_7d AS conversions,
                   COALESCE(roas_last_click_7d, 0) AS roas,
                   decision_last_click_7d AS decision
            FROM mart.budget_decisions
            UNION ALL
            SELECT campaign, 'Linear' AS model, 7 AS window_days,
                   spend_7d AS spend, linear_7d AS conversions,
                   COALESCE(roas_linear_7d, 0) AS roas,
                   decision_linear_7d AS decision
            FROM mart.budget_decisions
            """,
            OUT_DIR / "attribution_long.csv",
        )
    conn.close()
    print(f"Exported assumptions ({n1}), budget_decisions ({n2}), attribution_long ({n3}) to {OUT_DIR}")


if __name__ == "__main__":
    main()
