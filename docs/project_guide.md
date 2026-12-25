# Marketing Attribution & Budget Optimization — Project Guide

## 1. Overview
This project answers two practical marketing questions using real ad-impression and conversion data:
1. **Do budget decisions change depending on the attribution method** (First-Click, Last-Click, or Linear)?
2. **Which campaigns should we scale, cut, or test?**

### Data Source
We use the **Criteo Attribution Modeling for Bidding Dataset** (`622.76 MB` compressed, `16,468,027` rows), which records `30.92` days of anonymized online ad impressions, clicks, relative costs, and conversions. We take a **reproducible 10% user-level sample** (`1,649,248` rows, `613,928` users, `674` campaigns) hashed by `uid` so all touchpoints for a sampled user remain intact.

### Pipeline Flow
```
Criteo TSV.GZ (Hugging Face, 622.76 MB)
   │
   ▼  [python/download_data.py]
data/criteo_attribution_dataset.tsv.gz
   │
   ▼  [python/load_sample.py: 10% uid-hash sample + COPY]
PostgreSQL (criteo_attr, port 5433)
   ├── raw.impressions (1,649,248 rows)
   ├── staging.touchpoints / conversions / journeys_7d / journeys_14d
   └── mart.assumptions / campaign_kpis / attribution_comparison / budget_decisions
   │
   ├──► [python/build_excel.py] ──► excel/budget_scenario.xlsx
   └──► [python/export_powerbi_data.py + build_powerbi.py] ──► powerbi/criteo_attribution.pbip
```

---

## 2. Folder Tree
```
marketing-attribution-analytics/
├── .gitignore
├── AGENTS.md
├── README.md
├── requirements.txt
├── .env                          (local only, gitignored)
├── .venv/                        (local only, gitignored)
├── data/                         (local only, gitignored)
│   ├── criteo_attribution_dataset.tsv.gz
│   ├── dataset_readme.md
│   ├── pg.log
│   ├── pgdata/
│   └── sample_10pct.tsv
├── docs/
│   ├── decisions.md
│   ├── project_guide.md
│   └── recommendation.md
├── excel/
│   └── budget_scenario.xlsx
├── powerbi/
│   ├── criteo_attribution.pbip
│   ├── data/
│   │   ├── assumptions.csv
│   │   └── campaign_attribution.csv
│   ├── criteo_attribution.Report/
│   │   ├── definition.pbir
│   │   └── definition/
│   │       ├── report.json
│   │       ├── version.json
│   │       └── pages/ (Overview, AttributionComparison, BudgetReallocation)
│   └── criteo_attribution.SemanticModel/
│       ├── definition.pbism
│       └── definition/
│           ├── database.tmdl
│           ├── model.tmdl
│           └── tables/ (campaign_attribution, assumptions, 3 Param tables)
├── python/
│   ├── build_excel.py
│   ├── build_powerbi.py
│   ├── download_data.py
│   ├── export_powerbi_data.py
│   ├── load_sample.py
│   ├── reconcile.py
│   └── run_sql.py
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

- **`AGENTS.md`**: Project rules and constraints. Needed to keep scope, tone, and safety rules clear. Input/output: none. Runs: reference only.
- **`.gitignore`**: Excludes `.env`, `.venv/`, `data/`, and Power BI local cache from Git.
- **`requirements.txt`**: Python package list (`psycopg[binary]`, `pandas`, `numpy`, `openpyxl`, `python-dotenv`, `requests`). Run: `.\.venv\Scripts\pip install -r requirements.txt`.
- **`README.md`**: Plain-English project summary, real results, limitations, and reproduction steps.
- **`docs/decisions.md`**: Records default choices (port `5433`, MD5 `uid` hash, 7d/14d windows, `ROAS = 3.0` assumption, `20%` reallocation, `0.85` diminishing returns).
- **`docs/recommendation.md`**: One-page business recommendation and proposed 2-week holdout A/B test.
- **`docs/project_guide.md`**: This complete guide.
- **`python/download_data.py`**: Checks disk space, downloads README and `criteo_attribution_dataset.tsv.gz` with HTTP Range resume, verifies gzip header. Runs before `load_sample.py`. Run: `.\.venv\Scripts\python.exe python\download_data.py`.
- **`python/load_sample.py`**: Streams the 16.47M-row gzipped TSV, keeps 10% of users (`md5(uid) % 10 == 0`) in `data/sample_10pct.tsv`, and loads `raw.impressions` via `COPY`. Runs after `01_schema.sql`, before `02_data_checks.sql`. Run: `.\.venv\Scripts\python.exe python\load_sample.py`.
- **`python/run_sql.py`**: Executes SQL files in `sql/` against PostgreSQL and prints query outputs. Run: `.\.venv\Scripts\python.exe python\run_sql.py`.
- **`python/build_excel.py`**: Queries `mart.budget_decisions`, `mart.campaign_kpis`, and `mart.assumptions` to build `excel/budget_scenario.xlsx` with live formulas. Runs after `06_analysis.sql`. Run: `.\.venv\Scripts\python.exe python\build_excel.py`.
- **`python/export_powerbi_data.py`**: Exports `mart.budget_decisions` + `mart.campaign_kpis` and `mart.assumptions` to `powerbi/data/*.csv`. Runs before `build_powerbi.py`.
- **`python/build_powerbi.py`**: Generates the PBIP (`criteo_attribution.pbip`), TMDL semantic model, and 3-page PBIR report in `powerbi/`.
- **`python/reconcile.py`**: Verifies that SQL, Excel, and Power BI CSVs have identical campaign counts, spend, and attributed conversions, and prints the 20% reallocation lift.
- **`sql/01_schema.sql`**: Creates `raw`, `staging`, `mart` schemas and `raw.impressions`.
- **`sql/02_data_checks.sql`**: Checks row counts, NULLs, duplicates, shared `conversion_id`s, out-of-window conversions, and time-to-conversion stats.
- **`sql/03_model.sql`**: Builds `staging.touchpoints`, `staging.conversions` (keyed by `uid + conversion_id`), `staging.journeys_7d`, and `staging.journeys_14d`.
- **`sql/04_kpis.sql`**: Computes `mart.assumptions` (order value calibrated for blended `ROAS = 3.0`) and `mart.campaign_kpis` with cost period matched to `[min_ts + 7d, max_ts]`.
- **`sql/05_attribution.sql`**: Computes First-Click, Last-Click, and Linear conversions, CAC proxy, and ROAS for 7d and 14d in `mart.attribution_comparison`.
- **`sql/06_analysis.sql`**: Applies `clicks_7d >= 100` threshold, ranks campaigns, computes rank shifts, and assigns `Scale`, `Hold / Test`, `Cut`, or `Low Volume` in `mart.budget_decisions`.
- **`excel/budget_scenario.xlsx`**: Two-sheet workbook (`Assumptions & Summary` and `Campaign_Data`) with live `SUMIF`/`IF` formulas for `% Spend Moved`, `Order Value`, and `Diminishing Returns`.
- **`powerbi/` (PBIP folder group)**:
  - `criteo_attribution.pbip`: Project entry file opened by Power BI Desktop.
  - `criteo_attribution.SemanticModel/`: TMDL model (`database.tmdl`, `model.tmdl`, 5 `.tmdl` tables including 3 `GENERATESERIES` what-if parameter tables and DAX measures).
  - `criteo_attribution.Report/`: PBIR 3-page report (`Overview`, `AttributionComparison`, `BudgetReallocation`) with cards, bar/column charts, tables, and slicers.
  - `data/`: `campaign_attribution.csv` and `assumptions.csv` exported from PostgreSQL.

---

## 4. Step-by-Step Execution Log

1. **Setup**: Created `marketing-attribution-analytics`, subfolders, `.gitignore`, `requirements.txt`, `AGENTS.md`, `docs/decisions.md`. Verified Python 3.12, Git, PostgreSQL 17, Power BI Desktop `2.160.1233.0`; installed GitHub CLI `2.108.0`; initialized a project-local PostgreSQL 17 cluster on port `5433` with password in `.env`.
2. **Download**: Ran `python/download_data.py`. Verified `291.14 GB` free disk space, `CC-BY-NC-SA-4.0` license, and downloaded `622.76 MB` (`653,015,824` bytes) with valid gzip header and 22 columns.
3. **Sample & Load**: Ran `python/load_sample.py`. Kept `1,649,248 / 16,468,027` rows (`10.01%`) across `613,928` users and `674` campaigns; loaded into `raw.impressions` via `COPY`.
4. **Data Checks**: Ran `sql/02_data_checks.sql`. Found `0` NULLs, `0` duplicate rows, `31` `conversion_id`s shared across users, `43,971` unique `(uid, conversion_id)` pairs (`8,693` after data end, `6,573` inside first 7 days, `28,705` in 7d window, `20,773` in 14d window), median `6.90` days from first click to conversion.
5. **Model**: Ran `sql/03_model.sql`. Built `staging.touchpoints`, `staging.conversions`, `staging.journeys_7d` (`25,041` click-attributed conversions), and `staging.journeys_14d` (`19,612` click-attributed conversions).
6. **KPIs & Attribution**: Ran `sql/04_kpis.sql` and `sql/05_attribution.sql`. Calibrated `assumed_order_value_7d = 0.045128` (`blended ROAS = 3.0`) on `376.6808` spend. Verified `SUM(first_click_7d) = SUM(last_click_7d) = SUM(linear_7d) = 25,041.0000` (and `19,612.0000` in 14d).
7. **Analysis**: Ran `sql/06_analysis.sql`. Out of `537` campaigns with `>= 100` clicks, `44` (`8.2%`) shifted decision between First-Click and Last-Click, and `21` (`3.9%`) shifted between Linear and Last-Click. Linear 7d classified `126` Scale (`75.52` spend), `116` Hold/Test (`60.57` spend), `295` Cut (`233.35` spend), `137` Low Volume (`7.24` spend).
8. **Excel & Power BI**: Built `excel/budget_scenario.xlsx` and `powerbi/criteo_attribution.pbip`. Reconciled all totals via `python/reconcile.py` (`674` campaigns, `376.6808` spend, `25,041.0000` conversions; `+26.88%` projected lift at 20% reallocation and `0.85` diminishing returns).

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
1. **Existing PostgreSQL service on port 5432**: PostgreSQL 17 was already installed with an unknown `postgres` password. **Fix**: Initialized a self-contained PostgreSQL 17 cluster in `data/pgdata` on port `5433` using `initdb` with a generated password stored in `.env`.
2. **Slow join in `02_data_checks.sql`**: Query 6 joined `raw.impressions` on `uid` without an index. **Fix**: Added `CREATE INDEX idx_raw_uid ON raw.impressions (uid)`, reducing query time to a few seconds.
3. **Python f-string brace conflict in `build_powerbi.py`**: Power Query M expressions contain `{...}` braces inside an f-string. **Fix**: Switched to plain strings with `.replace()` placeholders for CSV paths.

---

## 7. Interview Questions & Resume Bullets

### 15 Likely Interview Questions & Answers
1. **Why did you sample by `uid` instead of taking the first 10% of rows?**
   Sampling by row breaks user journeys across impressions and clicks. Hashing `uid` (`md5(uid) % 10 == 0`) keeps every user's complete timeline intact and is 100% reproducible.
2. **Why did you key conversions by `(uid, conversion_id)` instead of `conversion_id` alone?**
   Data checks found `31` `conversion_id`s shared across different users. Keying by `(uid, conversion_id)` ensures each user's conversion is counted once.
3. **Why did you exclude conversions in the first 7 days and after the dataset end?**
   Conversions in the first 7 days lack a full 7-day lookback window (biasing toward short journeys), and `8,693` conversions occurred after impression logging stopped.
4. **Why did you match the cost period to `[min_ts + 7d, max_ts]`?**
   If you divide conversions from a 24-day window by spend from a 31-day window, ROAS is artificially understated.
5. **How did you handle conversions with zero clicks in the 7-day lookback window?**
   Out of `28,705` conversions in the 7-day window, `3,664` had no clicks in the prior 7 days (view-through or older clicks) and were excluded from click attribution so every click model sums to `25,041.0000`.
6. **Why not use Criteo's built-in `attribution` column?**
   Criteo's `attribution` column is a binary flag for Criteo-specific attribution, not First-Click, Last-Click, or Linear across all clicks. Computing them in SQL lets us compare models directly.
7. **Do budget decisions actually change across attribution models?**
   Yes: among `537` volume-eligible campaigns, `44` (`8.2%`) changed their Scale/Hold/Cut decision between First-Click and Last-Click, and `21` (`3.9%`) changed between Linear and Last-Click.
8. **Why apply a minimum volume threshold (`clicks_7d >= 100`)?**
   Low-volume campaigns (`137` campaigns) can show extreme ROAS from 1–2 lucky conversions; excluding them from Scale/Cut prevents noisy budget shifts.
9. **How did you handle missing revenue in the dataset?**
   Criteo provides normalized `cost` but no revenue, so I calibrated an assumed order value (`0.045128` in 7d) so blended ROAS = `3.0`, and labeled it clearly as an assumption.
10. **What does the `0.85` diminishing-returns factor mean in Excel and Power BI?**
    When you add budget to Scale campaigns, marginal efficiency drops. `0.85` applies a 15% efficiency haircut to incremental spend so projected lift isn't overstated.
11. **Why is a `+26.88%` projected lift not a guarantee?**
    Attribution is observational, not causal. Late-funnel clicks may capture users who would have converted anyway. That's why I proposed a 2-week holdout A/B test.
12. **How would you design the holdout test?**
    Randomize users or geos 50/50 into Control (current budget) vs. Treatment (20% Cut-to-Scale shift) across the top 20 Cut and top 20 Scale campaigns, measuring incremental conversions per spend.
13. **Why did you use PBIP (TMDL + PBIR) instead of a single `.pbix` file?**
    PBIP stores semantic models (TMDL) and report visuals (PBIR) as plain-text files, making them Git-friendly and easy to diff and review.
14. **How did you verify that SQL, Excel, and Power BI match?**
    `python/reconcile.py` checks campaign count (`674`), total spend (`376.6808`), and attributed conversions (`25,041.0000`) across all three layers.
15. **What would you try next with more data?**
    Add real revenue/margin per order, test Markov-chain or Shapley attribution, and run the proposed holdout experiment to measure true incremental ROAS.

### 3 Resume Bullets
- Built an end-to-end marketing attribution pipeline in PostgreSQL and Python on a reproducible 10% user-hashed sample (`1.65M` impressions, `613,928` users, `674` campaigns) of Criteo ad traffic, computing First-Click, Last-Click, and Linear attribution across 7-day (`25,041` conversions) and 14-day (`19,612` conversions) lookback windows.
- Quantified attribution sensitivity across `537` volume-eligible campaigns, finding that `8.2%` (`44` campaigns) shift Scale/Hold/Cut decisions between First-Click and Last-Click and `3.9%` (`21` campaigns) shift between Linear and Last-Click.
- Developed a reconciled Excel scenario model and 3-page Power BI PBIP (TMDL/PBIR) dashboard with what-if sliders, projecting a `+26.88%` assumed-revenue lift (ROAS `3.00` to `3.81`) from reallocating `20%` of Cut spend with a `0.85` diminishing-returns factor, paired with a 2-week holdout test design.
