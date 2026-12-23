-- 05_attribution.sql
-- Computes First-Click, Last-Click, and Linear attribution from click history
-- for both 7-day (main) and 14-day (sensitivity) lookback windows.

DROP TABLE IF EXISTS mart.attribution_comparison;
CREATE TABLE mart.attribution_comparison AS
WITH bounds AS (
    SELECT MIN("timestamp") AS min_ts, MAX("timestamp") AS max_ts
    FROM raw.impressions
),
traffic_7d AS (
    SELECT
        i.campaign,
        COUNT(*) AS impressions_7d,
        SUM(i.click) AS clicks_7d,
        SUM(i.cost) AS spend_7d
    FROM raw.impressions i
    CROSS JOIN bounds b
    WHERE i."timestamp" >= b.min_ts + 7 * 86400
      AND i."timestamp" <= b.max_ts
    GROUP BY i.campaign
),
traffic_14d AS (
    SELECT
        i.campaign,
        COUNT(*) AS impressions_14d,
        SUM(i.click) AS clicks_14d,
        SUM(i.cost) AS spend_14d
    FROM raw.impressions i
    CROSS JOIN bounds b
    WHERE i."timestamp" >= b.min_ts + 14 * 86400
      AND i."timestamp" <= b.max_ts
    GROUP BY i.campaign
),
attr_7d AS (
    SELECT
        campaign,
        SUM(CASE WHEN click_rank_asc = 1 THEN 1.0 ELSE 0.0 END) AS first_click_7d,
        SUM(CASE WHEN click_rank_desc = 1 THEN 1.0 ELSE 0.0 END) AS last_click_7d,
        SUM(1.0 / total_clicks) AS linear_7d
    FROM staging.journeys_7d
    GROUP BY campaign
),
attr_14d AS (
    SELECT
        campaign,
        SUM(CASE WHEN click_rank_asc = 1 THEN 1.0 ELSE 0.0 END) AS first_click_14d,
        SUM(CASE WHEN click_rank_desc = 1 THEN 1.0 ELSE 0.0 END) AS last_click_14d,
        SUM(1.0 / total_clicks) AS linear_14d
    FROM staging.journeys_14d
    GROUP BY campaign
),
all_campaigns AS (
    SELECT campaign FROM traffic_7d
    UNION
    SELECT campaign FROM attr_7d
    UNION
    SELECT campaign FROM attr_14d
)
SELECT
    c.campaign,
    COALESCE(t7.impressions_7d, 0) AS impressions_7d,
    COALESCE(t7.clicks_7d, 0) AS clicks_7d,
    COALESCE(t7.spend_7d, 0.0) AS spend_7d,
    COALESCE(a7.first_click_7d, 0.0) AS first_click_7d,
    COALESCE(a7.last_click_7d, 0.0) AS last_click_7d,
    COALESCE(a7.linear_7d, 0.0) AS linear_7d,
    (COALESCE(a7.first_click_7d, 0.0) * asm.assumed_order_value_7d / NULLIF(t7.spend_7d, 0)) AS roas_first_click_7d,
    (COALESCE(a7.last_click_7d, 0.0)  * asm.assumed_order_value_7d / NULLIF(t7.spend_7d, 0)) AS roas_last_click_7d,
    (COALESCE(a7.linear_7d, 0.0)      * asm.assumed_order_value_7d / NULLIF(t7.spend_7d, 0)) AS roas_linear_7d,
    (t7.spend_7d / NULLIF(a7.first_click_7d, 0)) AS cac_first_click_7d,
    (t7.spend_7d / NULLIF(a7.last_click_7d, 0))  AS cac_last_click_7d,
    (t7.spend_7d / NULLIF(a7.linear_7d, 0))      AS cac_linear_7d,
    COALESCE(t14.spend_14d, 0.0) AS spend_14d,
    COALESCE(a14.first_click_14d, 0.0) AS first_click_14d,
    COALESCE(a14.last_click_14d, 0.0) AS last_click_14d,
    COALESCE(a14.linear_14d, 0.0) AS linear_14d,
    (COALESCE(a14.first_click_14d, 0.0) * asm.assumed_order_value_14d / NULLIF(t14.spend_14d, 0)) AS roas_first_click_14d,
    (COALESCE(a14.last_click_14d, 0.0)  * asm.assumed_order_value_14d / NULLIF(t14.spend_14d, 0)) AS roas_last_click_14d,
    (COALESCE(a14.linear_14d, 0.0)      * asm.assumed_order_value_14d / NULLIF(t14.spend_14d, 0)) AS roas_linear_14d
FROM all_campaigns c
LEFT JOIN traffic_7d t7 ON t7.campaign = c.campaign
LEFT JOIN traffic_14d t14 ON t14.campaign = c.campaign
LEFT JOIN attr_7d a7 ON a7.campaign = c.campaign
LEFT JOIN attr_14d a14 ON a14.campaign = c.campaign
CROSS JOIN mart.assumptions asm;
