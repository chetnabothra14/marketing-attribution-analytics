"""Execute project SQL scripts against PostgreSQL and print query outputs."""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"


def get_conn():
    load_dotenv(PROJECT_ROOT / ".env")
    password = os.getenv("PGPASSWORD")
    if not password:
        raise RuntimeError("PGPASSWORD is missing in .env")
    return psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "criteo_attr"),
        user=os.getenv("PGUSER", "postgres"),
        password=password,
    )


def run_sql_file(conn, path: Path) -> None:
    print(f"\n=== Running {path.name} ===")
    sql_text = path.read_text(encoding="utf-8")
    # Split on semicolons at statement boundaries for readable output
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    with conn.cursor() as cur:
        for stmt in statements:
            # Skip comment-only blocks
            non_comment = [
                ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")
            ]
            if not non_comment:
                continue
            cur.execute(stmt)
            if cur.description is not None:
                cols = [d.name for d in cur.description]
                rows = cur.fetchall()
                print(" | ".join(cols))
                print("-" * 80)
                for r in rows[:25]:
                    print(" | ".join(str(x) for x in r))
                if len(rows) > 25:
                    print(f"... ({len(rows)} rows total)")
    conn.commit()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="*", help="Optional SQL filenames inside sql/")
    args = parser.parse_args()

    if args.files:
        targets = [SQL_DIR / f for f in args.files]
    else:
        targets = sorted(SQL_DIR.glob("*.sql"))

    with get_conn() as conn:
        for path in targets:
            run_sql_file(conn, path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
