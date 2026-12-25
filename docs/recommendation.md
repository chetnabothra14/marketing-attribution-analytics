# One-Page Recommendation: Attribution & Budget Reallocation

## Executive Summary
Using a reproducible 10% user-level sample (`1,649,248` impressions, `613,928` users, `674` campaigns) from the 30.92-day Criteo Attribution dataset, I evaluated whether budget decisions change across **First-Click**, **Last-Click**, and **Linear** attribution in a 7-day lookback window (`25,041` eligible click-attributed conversions; `19,612` in the 14-day sensitivity window).

**Key finding:** Budget decisions **do** shift with the attribution method. Among `537` volume-eligible campaigns (`clicks_7d >= 100`), **44 campaigns (8.2%)** change their Scale / Hold / Cut decision between First-Click and Last-Click, and **21 campaigns (3.9%)** change between Linear and Last-Click.

## Campaign Recommendations (7-Day Linear Main Model)
- **Scale (`126` campaigns, `75.52` spend):** Campaigns with `ROAS >= 3.5` under Linear and `>= 3.0` under Last-Click. Increase budget share here first.
- **Hold / Test (`116` campaigns, `60.57` spend):** Borderline campaigns (`ROAS` between `2.0` and `3.5`) or campaigns where First-Click and Last-Click disagree. Keep spend steady until tested.
- **Cut (`295` campaigns, `233.35` spend):** Campaigns with `ROAS < 2.0` under both Linear and Last-Click. Shifting **20%** of Cut spend (`46.67` relative units) into Scale campaigns with a `0.85` diminishing-returns factor projects a blended ROAS increase from **3.00 to 3.81 (+26.88% assumed revenue)** — noting this is a scenario estimate, not a causal guarantee.
- **Low Volume (`137` campaigns, `7.24` spend):** Below `100` clicks in the 7-day window; insufficient data for confident action.

## Proposed Holdout / Geo-Split A/B Test
Because attribution is observational and not causal (campaigns that appear near the end of a user journey may capture users who would have converted anyway), we should validate the reallocation before rolling it out to 100% of spend:
1. **Design:** Run a **2-week randomized holdout (or geo-split) experiment** on the top `20` Cut campaigns and top `20` Scale campaigns.
2. **Treatment vs. Control:**
   - **Control (50%):** Keep current budget weights unchanged.
   - **Treatment (50%):** Reduce Cut campaign bids/budgets by `20%` and reallocate that spend to Scale campaigns.
3. **Primary Metric:** Incremental conversions per unit of total spend (measured at the user/geo level, not by last-click attribution alone).
4. **Success Criteria:** Treatment achieves a statistically significant positive incremental ROAS lift (`>= +10%`) without increasing blended CAC proxy above baseline.
