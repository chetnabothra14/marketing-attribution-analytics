-- 03_model.sql
-- Builds staging tables: touchpoints (clicks), conversions (unique uid + conversion_id),
-- and journeys for 7-day (main) and 14-day (sensitivity) lookback windows.

-- 1. Click touchpoints
DROP TABLE IF EXISTS staging.touchpoints;
CREATE TABLE staging.touchpoints AS
SELECT
    uid,
    campaign,
    "timestamp" AS click_ts,
    cost
FROM raw.impressions
WHERE click = 1;

CREATE INDEX idx_touchpoints_uid_ts ON staging.touchpoints (uid, click_ts);

-- 2. Unique conversions keyed by (uid, conversion_id)
DROP TABLE IF EXISTS staging.conversions;
CREATE TABLE staging.conversions AS
WITH bounds AS (
    SELECT MIN("timestamp") AS min_ts, MAX("timestamp") AS max_ts
    FROM raw.impressions
),
dedup AS (
    SELECT
        uid,
        conversion_id,
        MIN(conversion_timestamp) AS conversion_ts
    FROM raw.impressions
    WHERE conversion = 1 AND conversion_id <> -1
    GROUP BY uid, conversion_id
)
SELECT
    d.uid,
    d.conversion_id,
    d.conversion_ts,
    (d.conversion_ts >= b.min_ts + 7 * 86400 AND d.conversion_ts <= b.max_ts) AS in_7d_window,
    (d.conversion_ts >= b.min_ts + 14 * 86400 AND d.conversion_ts <= b.max_ts) AS in_14d_window
FROM dedup d
CROSS JOIN bounds b;

CREATE INDEX idx_conversions_uid_ts ON staging.conversions (uid, conversion_ts);

-- 3. 7-day journeys (only conversions with >= 1 click in the 7-day lookback window)
DROP TABLE IF EXISTS staging.journeys_7d;
CREATE TABLE staging.journeys_7d AS
SELECT
    c.uid,
    c.conversion_id,
    c.conversion_ts,
    t.campaign,
    t.click_ts,
    ROW_NUMBER() OVER (
        PARTITION BY c.uid, c.conversion_id
        ORDER BY t.click_ts ASC, t.campaign ASC
    ) AS click_rank_asc,
    ROW_NUMBER() OVER (
        PARTITION BY c.uid, c.conversion_id
        ORDER BY t.click_ts DESC, t.campaign DESC
    ) AS click_rank_desc,
    COUNT(*) OVER (
        PARTITION BY c.uid, c.conversion_id
    ) AS total_clicks
FROM staging.conversions c
JOIN staging.touchpoints t
  ON t.uid = c.uid
 AND t.click_ts <= c.conversion_ts
 AND t.click_ts >= c.conversion_ts - (7 * 86400)
WHERE c.in_7d_window = TRUE;

-- 4. 14-day journeys (sensitivity window)
DROP TABLE IF EXISTS staging.journeys_14d;
CREATE TABLE staging.journeys_14d AS
SELECT
    c.uid,
    c.conversion_id,
    c.conversion_ts,
    t.campaign,
    t.click_ts,
    ROW_NUMBER() OVER (
        PARTITION BY c.uid, c.conversion_id
        ORDER BY t.click_ts ASC, t.campaign ASC
    ) AS click_rank_asc,
    ROW_NUMBER() OVER (
        PARTITION BY c.uid, c.conversion_id
        ORDER BY t.click_ts DESC, t.campaign DESC
    ) AS click_rank_desc,
    COUNT(*) OVER (
        PARTITION BY c.uid, c.conversion_id
    ) AS total_clicks
FROM staging.conversions c
JOIN staging.touchpoints t
  ON t.uid = c.uid
 AND t.click_ts <= c.conversion_ts
 AND t.click_ts >= c.conversion_ts - (14 * 86400)
WHERE c.in_14d_window = TRUE;
