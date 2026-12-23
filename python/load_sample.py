"""Create a reproducible 10% uid-hash sample and load it into PostgreSQL via COPY."""

import argparse
import gzip
import hashlib
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_GZ = PROJECT_ROOT / "data" / "criteo_attribution_dataset.tsv.gz"
SAMPLE_TSV = PROJECT_ROOT / "data" / "sample_10pct.tsv"


@lru_cache(maxsize=262144)
def is_sampled_uid(uid: str) -> bool:
    """Deterministic 10% user-level hash so all events for a user stay together."""
    digest = hashlib.md5(uid.encode("utf-8")).hexdigest()[:8]
    return int(digest, 16) % 10 == 0


def build_sample(chunk_lines: int = 500_000) -> tuple[int, int]:
    """Stream the gzipped TSV in chunks and write the 10% uid-hash sample."""
    if not RAW_GZ.exists():
        raise FileNotFoundError(f"Missing raw dataset: {RAW_GZ}")

    total_rows = 0
    kept_rows = 0

    with gzip.open(RAW_GZ, "rt", encoding="utf-8", errors="replace") as src, open(
        SAMPLE_TSV, "w", encoding="utf-8", newline="\n"
    ) as dst:
        header = src.readline()
        dst.write(header)
        cols = header.rstrip("\r\n").split("\t")
        uid_idx = cols.index("uid")

        buffer: list[str] = []
        for line in src:
            total_rows += 1
            parts = line.split("\t", uid_idx + 2)
            if len(parts) > uid_idx and is_sampled_uid(parts[uid_idx]):
                buffer.append(line)
                kept_rows += 1

            if total_rows % chunk_lines == 0:
                if buffer:
                    dst.writelines(buffer)
                    buffer.clear()
                print(f"  Processed {total_rows:,} rows | Kept {kept_rows:,} rows...")

        if buffer:
            dst.writelines(buffer)

    pct = (kept_rows / total_rows * 100) if total_rows else 0.0
    print(f"Sampling complete: kept {kept_rows:,} / {total_rows:,} rows ({pct:.2f}%).")
    return total_rows, kept_rows


def load_to_postgres() -> int:
    """Load data/sample_10pct.tsv into raw.impressions using COPY."""
    load_dotenv(PROJECT_ROOT / ".env")
    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "5432")
    dbname = os.getenv("PGDATABASE", "criteo_attr")
    user = os.getenv("PGUSER", "postgres")
    password = os.getenv("PGPASSWORD")

    if not password:
        raise RuntimeError("PGPASSWORD is missing in .env")

    conninfo = f"host={host} port={port} dbname={dbname} user={user} password={password}"
    with psycopg.connect(conninfo) as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE raw.impressions;")
            with open(SAMPLE_TSV, "rb") as f:
                header = f.readline().decode("utf-8").strip().split("\t")
                col_list = ", ".join(f'"{c}"' if c == "timestamp" else c for c in header)
                copy_sql = (
                    f"COPY raw.impressions ({col_list}) "
                    "FROM STDIN WITH (FORMAT text, DELIMITER E'\\t')"
                )
                with cur.copy(copy_sql) as copy:
                    while chunk := f.read(4 * 1024 * 1024):
                        copy.write(chunk)
            cur.execute("SELECT COUNT(*) FROM raw.impressions;")
            loaded = cur.fetchone()[0]
        conn.commit()
    print(f"Loaded {loaded:,} rows into raw.impressions.")
    return loaded


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-only", action="store_true", help="Only build sample TSV.")
    parser.add_argument("--load-only", action="store_true", help="Only COPY existing sample TSV.")
    args = parser.parse_args()

    if not args.load_only:
        build_sample()
    if not args.sample_only:
        load_to_postgres()
    return 0


if __name__ == "__main__":
    sys.exit(main())
