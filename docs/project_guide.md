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
*(Updated as files are added.)*

---

## 3. File Reference
*(Updated as files are created.)*

---

## 4. Step-by-Step Execution Log

### Step 1: Environment & Project Setup
- **What was done**: Created the `marketing-attribution-analytics` directory, `AGENTS.md`, `.gitignore`, `requirements.txt`, `docs/decisions.md`, and subfolders (`data`, `sql`, `python`, `powerbi`, `excel`, `docs`). Initialized Git and Python `.venv`, installed Python packages, verified Power BI Desktop (`2.160.1233.0`), and installed GitHub CLI (`2.108.0`).
- **Why**: Establishes a clean, reproducible workspace with secrets (`.env`) and large raw data (`data/`) excluded from version control.

### Step 2: Dataset Download & Verification
- **What was done**: Created and ran `python/download_data.py` to check disk space (`291.14 GB` free), save the Hugging Face dataset README (`CC-BY-NC-SA-4.0` license), download `criteo_attribution_dataset.tsv.gz` (`622.76 MB`, `653,015,824` bytes) with HTTP Range resume support, and verify the gzip header and 22 columns.
- **Why**: Ensures the raw dataset is intact, its license and schema are documented, and the download can resume if interrupted.

### Step 3: Reproducible 10% Sampling
- **What was done**: Created `python/load_sample.py` and `sql/01_schema.sql`. Streamed all `16,468,027` rows from the gzipped dataset and kept `1,649,248` rows (`10.01%`) using a deterministic MD5 hash on `uid` (`mod 10 == 0`).
- **Why**: Sampling by `uid` (never by row) keeps every user's complete impression and click history intact while making local PostgreSQL loading fast.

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
*(Updated as issues are encountered and resolved.)*

---

## 7. Interview Questions & Resume Bullets
*(Finalized after all results are verified.)*
