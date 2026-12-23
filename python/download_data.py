"""Download and verify the Criteo Attribution Modeling dataset (resumable)."""

import gzip
import os
import shutil
import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATASET_URL = (
    "https://huggingface.co/datasets/criteo/criteo-attribution-dataset/"
    "resolve/main/criteo_attribution_dataset.tsv.gz"
)
README_URL = (
    "https://huggingface.co/datasets/criteo/criteo-attribution-dataset/"
    "raw/main/README.md"
)
TARGET_FILE = DATA_DIR / "criteo_attribution_dataset.tsv.gz"
README_FILE = DATA_DIR / "dataset_readme.md"


def check_disk_space(path: Path, min_gb: float = 5.0) -> float:
    """Ensure enough free disk space is available before downloading."""
    usage = shutil.disk_usage(path)
    free_gb = usage.free / (1024**3)
    print(f"Free disk space on {path.drive}: {free_gb:.2f} GB")
    if free_gb < min_gb:
        raise RuntimeError(f"Insufficient disk space: {free_gb:.2f} GB < {min_gb} GB")
    return free_gb


def fetch_readme() -> None:
    """Download the dataset README from Hugging Face to inspect license and schema."""
    resp = requests.get(README_URL, timeout=30)
    resp.raise_for_status()
    README_FILE.write_text(resp.text, encoding="utf-8")
    print(f"Saved dataset README to {README_FILE} ({len(resp.text)} chars)")
    for line in resp.text.splitlines():
        low = line.lower()
        if any(k in low for k in ("license", "licence", "criteo", "attribution", "cost")):
            print(f"  [README] {line[:120]}")


def download_resumable(url: str, dest: Path) -> None:
    """Download a large file with HTTP Range resume support."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    head = requests.head(url, allow_redirects=True, timeout=30)
    head.raise_for_status()
    total_size = int(head.headers.get("Content-Length", 0))
    print(f"Remote file size: {total_size / (1024**2):.2f} MB ({total_size} bytes)")

    existing = dest.stat().st_size if dest.exists() else 0
    if total_size and existing == total_size:
        print("File already downloaded completely.")
        return
    if total_size and existing > total_size:
        print("Local file larger than remote; restarting download.")
        existing = 0

    headers = {}
    mode = "wb"
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        mode = "ab"
        print(f"Resuming download from byte {existing} ({existing / (1024**2):.2f} MB)...")
    else:
        print("Starting fresh download...")

    with requests.get(url, headers=headers, stream=True, timeout=60) as resp:
        if existing > 0 and resp.status_code == 200:
            # Server ignored Range header; restart from scratch
            mode = "wb"
            existing = 0
        resp.raise_for_status()

        downloaded = existing
        next_report = downloaded + 50 * 1024 * 1024
        with open(dest, mode) as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)
                if downloaded >= next_report:
                    pct = (downloaded / total_size * 100) if total_size else 0
                    print(f"  Downloaded {downloaded / (1024**2):.1f} MB ({pct:.1f}%)")
                    next_report += 50 * 1024 * 1024

    final_size = dest.stat().st_size
    print(f"Download complete: {final_size / (1024**2):.2f} MB ({final_size} bytes)")
    if total_size and final_size != total_size:
        raise RuntimeError(f"Size mismatch: got {final_size}, expected {total_size}")


def verify_and_inspect(dest: Path) -> None:
    """Verify gzip integrity and print the header + first 3 rows."""
    print("Verifying gzip header and inspecting first rows...")
    with gzip.open(dest, "rt", encoding="utf-8", errors="replace") as gz:
        for idx in range(4):
            line = gz.readline().rstrip("\r\n")
            if not line:
                raise RuntimeError("Unexpected empty line in dataset")
            cols = line.split("\t")
            label = "HEADER" if idx == 0 else f"ROW {idx}"
            print(f"  [{label}] ({len(cols)} cols): {cols}")


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    check_disk_space(DATA_DIR)
    fetch_readme()
    download_resumable(DATASET_URL, TARGET_FILE)
    verify_and_inspect(TARGET_FILE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
