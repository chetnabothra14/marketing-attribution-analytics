-- 04_kpis.sql
-- Computes assumed order value (blended ROAS = 3.0) and campaign KPIs
-- with cost/impression periods matched to the eligible conversion windows.

DROP TABLE IF EXISTS mart.assumptions;
CREATE TABLE mart.assumptions AS
WITH bounds AS (
    SELECT MIN("timestamp") AS min_ts, MAX("timestamp") AS max_ts
    FROM raw.impressions
),
eligible_7d AS (
    SELECT COUNT(DISTINCT (uid, conversion_id)) AS conv_7d
    FROM staging.journeys_7d
),
eligible_14d AS (
    SELECT COUNT(DISTINCT (uid, conversion_id)) AS conv_14d
    FROM staging.journeys_14d
),
spend_7d AS (
    SELECT SUM(i.cost) AS cost_7d
    FROM raw.impressions i
    CROSS JOIN bounds b
    WHERE i."timestamp" >= b.min_ts + 7 * 86400
      AND i."timestamp" <= b.max_ts
),
spend_14d AS (
    SELECT SUM(i.cost) AS cost_14d
    FROM raw.impressions i
    CROSS JOIN bounds b
    WHERE i."timestamp" >= b.min_ts + 14 * 86400
      AND i."timestamp" <= b.max_ts
)
SELECT
    e7.conv_7d AS eligible_conversions_7d,
    s7.cost_7d AS total_spend_7d,
    (3.0 * s7.cost_7d / NULLIF(e7.conv_7d, 0)) AS assumed_order_value_7d,
    e14.conv_14d AS eligible_conversions_14d,
    s14.cost_14d AS total_spend_14d,
    (3.0 * s14.cost_14d / NULLIF(e14.conv_14d, 0)) AS assumed_order_value_14d,
    3.0::DOUBLE PRECISION AS target_blended_roas
FROM eligible_7d e7
CROSS JOIN spend_7d s7
CROSS JOIN eligible_14d e14
CROSS JOIN spend_14d s14;

-- Campaign KPIs (7-day main window, cost period matched to [min_ts + 7d, max_ts])
DROP TABLE IF EXISTS mart.campaign_kpis;
CREATE TABLE mart.campaign_kpis AS
WITH bounds AS (
    SELECT MIN("timestamp") AS min_ts, MAX("timestamp") AS max_ts
    FROM raw.impressions
),
traffic_7d AS (
    SELECT
        i.campaign,
        COUNT(*) AS impressions,
        SUM(i.click) AS clicks,
        SUM(i.cost) AS spend
    FROM raw.impressions i
    CROSS JOIN bounds b
    WHERE i."timestamp" >= b.min_ts + 7 * 86400
      AND i."timestamp" <= b.max_ts
    GROUP BY i.campaign
),
last_click_7d AS (
    SELECT
        campaign,
        COUNT(*) AS conversions
    FROM staging.journeys_7d
    WHERE click_rank_desc = 1
    GROUP BY campaign
)
SELECT
    t.campaign,
    t.impressions,
    t.clicks,
    (t.clicks::DOUBLE PRECISION / NULLIF(t.impressions, 0)) AS ctr,
    t.spend,
    COALESCE(lc.conversions, 0) AS last_click_conversions,
    (COALESCE(lc.conversions, 0)::DOUBLE PRECISION / NULLIF(t.clicks, 0)) AS cvr,
    (t.spend / NULLIF(lc.conversions, 0)) AS cac_proxy,
    (COALESCE(lc.conversions, 0) * a.assumed_order_value_7d) AS assumed_revenue,
    ((COALESCE(lc.conversions, 0) * a.assumed_order_value_7d) / NULLIF(t.spend, 0)) AS roas_last_click
FROM traffic_7d t
LEFT JOIN last_click_7d lc ON lc.campaign = t.campaign
CROSS JOIN mart.assumptions a;
