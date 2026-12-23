# Marketing Attribution & Budget Optimization

I built this project to answer two practical questions using real online ad-impression and conversion logs:
1. **Do budget decisions change depending on the attribution method** (First-Click, Last-Click, or Linear)?
2. **Which campaigns should we scale, cut, or test?**

---

## Key Findings

- **Data & Sample:** From the Criteo Attribution dataset (`16,468,027` rows over `30.92` days), I took a deterministic 10% user-level sample (`1,649,248` rows, `613,928` users, `674` anonymous campaigns). In the 7-day main lookback window, there are `25,041` eligible conversions with at least one click and `376.68` total relative spend.
- **Do budget decisions change?** Yes, for specific campaigns—especially those that introduce users vs. close conversions—even though most campaigns stay put:
  - **629 of 674 campaigns (93.3%)** get the same decision across First-Click, Last-Click, and Linear (`119` Scale, `286` Cut, `87` Hold / Test, `137` Low Volume with fewer than 100 clicks).
  - **45 of 537 eligible campaigns (8.4%)** switch buckets depending on the attribution model. For example, Campaign `19530182` (`3,839` clicks) drops 162 ranks from First-Click ROAS `2.30` (`Hold / Test`) to Last-Click ROAS `1.11` (`Cut`), while Campaign `12491647` (`293` clicks) jumps 140 ranks from First-Click ROAS `1.80` (`Cut`) to Last-Click ROAS `3.60` (`Scale`).
- **Which campaigns to scale, cut, or test?**
  - **Scale (`119` consensus campaigns):** High-spend winners such as `15184511` (spend `12.47`, ROAS `4.04–4.11`), `32368244` (spend `12.06`, ROAS `4.47–4.84`), and `10341182` (spend `11.84`, ROAS `4.61–4.66`).
  - **Cut (`286` consensus campaigns, ~61% of total spend):** Large underperformers such as `15398570` (spend `12.56`, ROAS `1.71–1.73`), `29427842` (spend `11.25`, ROAS `1.32–1.38`), and `30491418` (spend `8.77`, ROAS `0.82–0.92`).
  - **Hold / Test (`87` consensus + `45` model-disagreement campaigns):** Prime candidates for incrementality or holdout testing before shifting budget.
- **Budget Reallocation Scenario (Excel & Power BI):** Moving `20%` of `Cut` spend (`46.67` relative units) into `Scale` campaigns with a `0.85` diminishing-returns factor keeps total spend constant at `376.68` and projects revenue rising from `1,130.04` to `1,433.82` (`+26.88%`, blended ROAS `3.00` to `3.81`).

---

## Assumptions, Limits & Next Steps

- **Assumptions:**
  - `cost` in the Criteo dataset is relative/normalized, not real currency.
  - Because the dataset has no revenue column, I calibrated `assumed_order_value_7d = 0.045128` so blended ROAS across eligible 7-day conversions equals `3.00`. This is an explicit assumption, not observed revenue.
  - Campaigns are anonymous IDs (`674` total); I did not invent channel names.
- **What could not be measured:**
  - **Attribution is not causation:** Click-based attribution cannot separate incremental conversions from conversions that would have happened organically. Projected lift is an illustrative scenario, not a causal guarantee.
  - **Short time span:** The log covers ~30.9 days (`median` time from first click to conversion is `6.90` days, `p90` is `27.05` days), so longer-cycle journeys are truncated.
- **What to try next:**
  - Run geo or user-level holdout experiments on the `45` model-disagreement campaigns to measure true incremental lift.
  - Test time-decay or Markov-chain attribution and compare against the 14-day sensitivity window already included in `mart.attribution_comparison`.

---

## Project Structure

- `sql/` — Plain PostgreSQL pipeline (`01_schema.sql` through `06_analysis.sql`).
- `python/` — Download, 10% `uid`-hash sampler, SQL runner, Excel builder, and Power BI data/report generators.
- `excel/budget_scenario.xlsx` — Interactive what-if reallocation workbook (`Assumptions`, `Campaign_Data`, `Scenario_Summary`).
- `powerbi/criteo_attribution.pbip` — 3-page Power BI Project (`Executive Overview`, `Attribution Comparison`, `Budget Reallocation`).
- `docs/` — Plain-English project guide (`project_guide.md`) and assumption log (`decisions.md`).

---

## How to Reproduce

1. Create `.env` with PostgreSQL credentials (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`).
2. Install dependencies: `pip install -r requirements.txt`
3. Download and load the 10% sample:
   ```powershell
   python python/download_data.py
   python python/load_sample.py
   ```
4. Run the SQL pipeline:
   ```powershell
   python python/run_sql.py 02_data_checks.sql 03_model.sql 04_kpis.sql 05_attribution.sql 06_analysis.sql
   ```
5. Build Excel and Power BI exports:
   ```powershell
   python python/build_excel.py
   python python/export_powerbi_data.py
   ```
6. Open `excel/budget_scenario.xlsx` in Excel and `powerbi/criteo_attribution.pbip` in Power BI Desktop.
