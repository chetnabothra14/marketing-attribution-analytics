# Marketing Attribution & Budget Optimization

I built this project to answer two practical questions using real online advertising data:
1. **Do budget decisions change depending on the attribution method** (First-Click, Last-Click, or Linear)?
2. **Which campaigns should we scale, cut, or test?**

## Data & Method
- **Dataset:** [Criteo Attribution Modeling for Bidding Dataset](https://huggingface.co/datasets/criteo/criteo-attribution-dataset) (`622.76 MB` compressed, `16,468,027` total rows, ~30.92 days of traffic, CC-BY-NC-SA-4.0).
- **Reproducible 10% Sample:** I sampled `1,649,248` rows (`10.01%`) across `613,928` users and `674` campaigns using a deterministic MD5 hash on `uid` (`mod 10 == 0`) so each user's full click history stays intact.
- **Data Quality & Lookback Windows:**
  - `0` NULLs and `0` exact duplicate rows in core columns.
  - `31` `conversion_id` values were shared across different users, so conversions are keyed by `(uid, conversion_id)` (`43,971` unique conversions).
  - `8,693` conversions occurred after the impression window ended and `6,573` fell inside the first 7 days without a full lookback window; after requiring at least 1 click in the lookback window, **`25,041` eligible conversions** remain for the 7-day main analysis (`19,612` for the 14-day sensitivity check).
  - Cost and impression totals are filtered to the exact same `[min_ts + 7d, max_ts]` window as eligible conversions.
- **Attribution in SQL:** First-Click, Last-Click, and Linear (`1 / N` per click) are computed directly from click history in `sql/05_attribution.sql`. Each model sums to exactly `25,041.0000` conversions in 7d (`19,612.0000` in 14d).

## Key Results (7-Day Main Window)
- **Model disagreement:** Out of `537` campaigns with `>= 100` clicks, **44 campaigns (8.2%)** change their Scale / Hold / Cut decision between First-Click and Last-Click, and **21 campaigns (3.9%)** change between Linear and Last-Click.
- **Decision breakdown (Linear 7d):** `126` Scale (`75.52` spend), `116` Hold / Test (`60.57` spend), `295` Cut (`233.35` spend), `137` Low Volume (`7.24` spend).
- **What-if reallocation scenario:** Moving `20%` of Cut spend (`46.67` relative units) into Scale campaigns with a `0.85` diminishing-returns factor projects blended ROAS rising from `3.00` to `3.81` (`+26.88%` assumed revenue).

## Limitations & Assumptions
- **Relative cost & assumed revenue:** Criteo's `cost` column is normalized, not real currency, and the dataset has no revenue column. I calibrated an assumed order value (`0.045128` in 7d) so blended ROAS equals `3.0`.
- **Anonymous campaigns:** Campaign IDs are anonymized, so no channel names are inferred.
- **Observational data:** Attribution is not causation; the projected `+26.88%` lift is a scenario model that should be validated with a holdout experiment (see [docs/recommendation.md](docs/recommendation.md)).
- **Time span:** Covers ~30.92 days of traffic.

## How to Reproduce
1. Create a Python virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```
2. Configure `.env` with PostgreSQL credentials (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`).
3. Download and sample the dataset:
   ```powershell
   .\.venv\Scripts\python.exe python\download_data.py
   .\.venv\Scripts\python.exe python\load_sample.py
   ```
4. Run the SQL pipeline in order (`sql/01_schema.sql` through `sql/06_analysis.sql`):
   ```powershell
   .\.venv\Scripts\python.exe python\run_sql.py
   ```
5. Generate Excel, Power BI data/PBIP, and reconcile totals:
   ```powershell
   .\.venv\Scripts\python.exe python\build_excel.py
   .\.venv\Scripts\python.exe python\export_powerbi_data.py
   .\.venv\Scripts\python.exe python\build_powerbi.py
   .\.venv\Scripts\python.exe python\reconcile.py
   ```
6. Open `powerbi/criteo_attribution.pbip` in Power BI Desktop.
