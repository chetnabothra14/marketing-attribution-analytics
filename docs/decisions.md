# Project Decisions Log

This file records the default choices made during setup and implementation so every assumption is transparent.

## 1. Environment & Tooling
- **Project directory**: `C:\Users\chetn\.gemini\antigravity\scratch\marketing-attribution-analytics` (created as a clean folder alongside an earlier partial directory).
- **Database**: PostgreSQL with database `criteo_attr` and schemas `raw`, `staging`, `mart`.
- **Python environment**: `.venv` inside the project root, using `psycopg[binary]`, `pandas`, `numpy`, `openpyxl`, `python-dotenv`, and `requests`.

## 2. Sampling & Lookback Windows
- **10% user-level sample**: Deterministic hash on `uid` (`int(hashlib.md5(uid.encode()).hexdigest()[:8], 16) % 10 == 0`) so all events for a sampled user stay together and the sample is 100% reproducible.
- **Lookback windows**: 7 days (main analysis) and 14 days (sensitivity check). Only conversions occurring at least 7 days (or 14 days) after the dataset start timestamp and on or before the dataset end timestamp are kept, ensuring every eligible conversion has a full lookback window.

## 3. Economic Assumptions
- **Currency**: Criteo's `cost` column is relative/normalized, not real dollars.
- **Order Value**: Set dynamically so that blended ROAS = 3.0 across eligible conversions in the 7-day main window (`order_value = 3.0 * total_eligible_cost / total_eligible_conversions`), and clearly labeled as an assumption everywhere.
- **Diminishing Returns (Excel & Power BI)**: Default diminishing-returns factor of `0.85` (15% efficiency haircut on reallocated budget) and default spend reallocation of `20%` from low-ROAS to high-ROAS campaigns.
