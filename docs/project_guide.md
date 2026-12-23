# Marketing Attribution & Budget Optimization — Project Guide

## 1. Overview
This project answers two practical marketing questions using real ad-impression and conversion data:
1. **Do budget decisions change depending on the attribution method** (First-Click, Last-Click, or Linear)?
2. **Which campaigns should we scale, cut, or test?**

### Data Source
We use the **Criteo Attribution Modeling for Bidding Dataset** (~623 MB compressed), which records ~30 days of anonymized online ad impressions, clicks, relative costs, and conversions. We take a **reproducible 10% user-level sample** (hashed by `uid`) so all touchpoints for a sampled user remain intact.

### Pipeline Flow
```
Criteo TSV.GZ (Hugging Face)
   │
   ▼  [Python: download + 10% uid-hash sample + COPY]
PostgreSQL (criteo_attr)
   ├── raw.impressions
   ├── staging.eligible_conversions / touchpoints / journeys
   └── mart.campaign_kpis / attribution_comparison / budget_decisions
   │
   ├──► Excel (excel/budget_scenario.xlsx) — live what-if reallocation model
   └──► Power BI (powerbi/criteo_attribution.pbip) — 3-page interactive dashboard
```

---

## 2. Folder Tree
```text
marketing-attribution-analytics/
├── .env                  # Local PostgreSQL credentials (gitignored)
├── .gitignore
├── AGENTS.md             # Project rules and constraints
├── README.md             # Project summary, findings, and reproduction steps
├── requirements.txt
├── data/                 # Raw dataset, 10% sample, Power BI CSVs (gitignored)
├── docs/
│   ├── decisions.md      # Recorded defaults and economic assumptions
│   └── project_guide.md  # Step-by-step execution log and glossary
├── excel/
│   └── budget_scenario.xlsx
├── powerbi/
│   ├── criteo_attribution.pbip
│   ├── criteo_attribution.Report/
│   └── criteo_attribution.SemanticModel/
├── python/
│   ├── download_data.py
│   ├── load_sample.py
│   ├── run_sql.py
│   ├── build_excel.py
│   ├── export_powerbi_data.py
│   └── build_pbip_report.py
└── sql/
    ├── 01_schema.sql
    ├── 02_data_checks.sql
    ├── 03_model.sql
    ├── 04_kpis.sql
    ├── 05_attribution.sql
    └── 06_analysis.sql
```

---

## 3. File Reference
- `python/download_data.py`: Downloads the Criteo dataset with HTTP Range resume support and verifies the gzip header and 22 columns.
- `python/load_sample.py`: Streams the gzipped TSV, keeps a deterministic 10% `uid`-hash sample, and loads `raw.impressions` via `COPY`.
- `python/run_sql.py`: Executes SQL scripts in `sql/` against PostgreSQL and prints query outputs.
- `sql/01_schema.sql` – `06_analysis.sql`: Builds `raw`, `staging`, and `mart` tables for 7-day and 14-day attribution and budget decisions.
- `python/build_excel.py`: Generates `excel/budget_scenario.xlsx` with live what-if reallocation formulas and a summary chart.
- `python/export_powerbi_data.py` & `python/build_pbip_report.py`: Exports mart CSVs to `data/powerbi/` and generates the 3-page `.pbip` dashboard.

---

## 4. Step-by-Step Execution Log

### Step 1: Environment & Project Setup
- **What was done**: Created the `marketing-attribution-analytics` directory, `AGENTS.md`, `.gitignore`, `requirements.txt`, `docs/decisions.md`, and subfolders (`data`, `sql`, `python`, `powerbi`, `excel`, `docs`). Initialized Git and Python `.venv`, installed Python packages, verified Power BI Desktop (`2.160.1233.0`), and installed GitHub CLI (`2.108.0`).
- **Why**: Establishes a clean, reproducible workspace with secrets (`.env`) and large raw data (`data/`) excluded from version control.

### Step 2: Dataset Download & Verification
- **What was done**: Created and ran `python/download_data.py` to check disk space (`291.14 GB` free), save the Hugging Face dataset README (`CC-BY-NC-SA-4.0` license), download `criteo_attribution_dataset.tsv.gz` (`622.76 MB`, `653,015,824` bytes) with HTTP Range resume support, and verify the gzip header and 22 columns.
- **Why**: Ensures the raw dataset is intact, its license and schema are documented, and the download can resume if interrupted.

### Step 3: Reproducible 10% Sampling & PostgreSQL Load
- **What was done**: Created `python/load_sample.py` and `sql/01_schema.sql`. Streamed all `16,468,027` rows from the gzipped dataset, kept `1,649,248` rows (`10.01%`) using a deterministic MD5 hash on `uid` (`mod 10 == 0`), and loaded them into `raw.impressions` via `COPY`.
- **Why**: Sampling by `uid` (never by row) keeps every user's complete impression and click history intact while making local PostgreSQL loading fast.

### Step 4: SQL Attribution & Decision Pipeline
- **What was done**: Ran `sql/02_data_checks.sql` through `sql/06_analysis.sql` via `python/run_sql.py`. Verified `0` nulls and `0` duplicate events, discovered `31` shared `conversion_id` values across users (so we keyed conversions by `(uid, conversion_id)`), and built First-Click, Last-Click, and Linear attribution for 7-day (`25,041` eligible conversions) and 14-day (`19,612`) windows.
- **Why**: Isolating full-lookback conversions and matching spend to the same window prevents lookback bias and lets us compare campaign decisions fairly across models.

### Step 5: Excel & Power BI Deliverables
- **What was done**: Built `excel/budget_scenario.xlsx` (`python/build_excel.py`) and the 3-page Power BI Project `powerbi/criteo_attribution.pbip` (`python/export_powerbi_data.py` + `python/build_pbip_report.py` + TMDL semantic model).
- **Why**: Provides both an editable what-if spreadsheet (`+26.88%` projected lift at `0.85` diminishing returns) and an interactive 3-page dashboard (`Executive Overview`, `Attribution Comparison`, `Budget Reallocation`).

---

## 5. Key Terms
- **CTR (Click-Through Rate)**: `clicks / impressions` — share of ad impressions that resulted in a click.
- **Conversion Rate (CVR)**: `conversions / clicks` — share of clicks that led to a conversion.
- **CAC Proxy (Cost per Conversion)**: `total_cost / attributed_conversions` — relative cost to acquire one conversion.
- **ROAS (Return on Ad Spend)**: `attributed_revenue / total_cost` — revenue generated per unit of ad spend (using an assumed order value calibrated so blended ROAS = 3.0).
- **Lookback Window**: How many days before a conversion we look back to credit clicks (7 days main, 14 days sensitivity).
- **First-Click Attribution**: Gives 100% of the conversion credit to the first click in the user's lookback window.
- **Last-Click Attribution**: Gives 100% of the conversion credit to the last click before conversion.
- **Linear Attribution**: Splits conversion credit equally (`1 / N`) across all `N` clicks in the user's lookback window.

---

## 6. Problems Faced & Fixes
- **Interrupted initial `COPY` load**: The first `COPY` into `raw.impressions` closed mid-stream at line `1,047,770` with `0` committed rows. Re-running `python/load_sample.py --load-only` completed the full `1,649,248`-row load cleanly.
- **Shared `conversion_id` across users**: `02_data_checks.sql` found `31` `conversion_id` values shared by more than one `uid`. Keying conversions by `(uid, conversion_id)` in `03_model.sql` prevented cross-user journey mixing.

---

## 7. Interview Questions & Resume Bullets

### Resume Bullets
- Built an end-to-end marketing attribution pipeline in **PostgreSQL**, **Python**, **Excel**, and **Power BI** on a reproducible 10% user-level sample (`1.65M` rows, `613.9K` users, `674` campaigns) of the Criteo Attribution dataset.
- Compared **First-Click**, **Last-Click**, and **Linear** attribution across 7-day and 14-day lookback windows, finding that **45 of 537 eligible campaigns (8.4%)** change their Scale/Hold/Cut decision by model and individual campaign rankings shift by up to **162 places**.
- Modeled a budget-neutral **20% spend reallocation** (`46.67` relative units) from Cut to Scale campaigns with a `0.85` diminishing-returns factor, projecting a **+26.88%** revenue lift (blended ROAS `3.00` to `3.81`) as an illustrative scenario.

### Practice Interview Questions
1. **Why sample by `uid` hash instead of taking the first 10% of rows?**
   Row-level sampling breaks user journeys by dropping earlier or later clicks. Hashing `uid` (`md5(uid) % 10 == 0`) keeps every sampled user's complete touchpoint history intact and is 100% reproducible.
2. **Why exclude conversions in the first 7 days or after `max_ts`?**
   Conversions in the first 7 days lack a full 7-day lookback history, and conversions after `max_ts` have truncated click logs. Filtering to `[min_ts + 7d, max_ts]` (and matching spend to the same window) keeps the comparison fair.
3. **Does attribution prove that cutting a campaign will save money without hurting revenue?**
   No. Attribution only assigns credit to observed clicks; it does not measure incrementality. A holdout or geo-lift test is needed—especially for the 45 campaigns where First-Click and Last-Click disagree.
