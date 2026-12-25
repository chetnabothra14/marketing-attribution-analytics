"""Export PostgreSQL mart tables to powerbi/data CSVs for the PBIP semantic model."""

import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "powerbi" / "data"


def export_query(cur, sql: str, dest: Path) -> int:
    cur.execute(sql)
    cols = [d.name for d in cur.description]
    rows = cur.fetchall()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        writer.writerows(rows)
    print(f"Exported {len(rows)} rows -> {dest}")
    return len(rows)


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
            export_query(
                cur,
                """
                SELECT
                    b.campaign::TEXT AS campaign,
                    b.impressions_7d,
                    b.clicks_7d,
                    COALESCE(k.ctr, 0.0) AS ctr,
                    b.spend_7d,
                    b.meets_volume_threshold,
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
                """,
                OUT_DIR / "campaign_attribution.csv",
            )
            export_query(
                cur,
                "SELECT * FROM mart.assumptions;",
                OUT_DIR / "assumptions.csv",
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
