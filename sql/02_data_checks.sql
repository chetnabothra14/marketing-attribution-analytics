-- 02_data_checks.sql
-- Exploratory data quality checks on raw.impressions (10% uid-hash sample).

-- 1. Basic row count, unique users, campaigns, and timestamp range
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT uid) AS unique_users,
    COUNT(DISTINCT campaign) AS unique_campaigns,
    MIN("timestamp") AS min_ts,
    MAX("timestamp") AS max_ts,
    ROUND((MAX("timestamp") - MIN("timestamp")) / 86400.0, 2) AS span_days
FROM raw.impressions;

-- 2. NULL check across core columns
SELECT
    COUNT(*) FILTER (WHERE "timestamp" IS NULL) AS null_ts,
    COUNT(*) FILTER (WHERE uid IS NULL) AS null_uid,
    COUNT(*) FILTER (WHERE campaign IS NULL) AS null_campaign,
    COUNT(*) FILTER (WHERE conversion IS NULL) AS null_conversion,
    COUNT(*) FILTER (WHERE conversion_id IS NULL) AS null_conv_id,
    COUNT(*) FILTER (WHERE click IS NULL) AS null_click,
    COUNT(*) FILTER (WHERE cost IS NULL) AS null_cost
FROM raw.impressions;

-- 3. Exact duplicate rows on key event attributes
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT ("timestamp", uid, campaign, click, conversion, conversion_id, cost)) AS distinct_events,
    COUNT(*) - COUNT(DISTINCT ("timestamp", uid, campaign, click, conversion, conversion_id, cost)) AS duplicate_rows
FROM raw.impressions;

-- 4. Check if conversion_id is ever shared across multiple users
SELECT COUNT(*) AS shared_conversion_ids
FROM (
    SELECT conversion_id
    FROM raw.impressions
    WHERE conversion = 1 AND conversion_id <> -1
    GROUP BY conversion_id
    HAVING COUNT(DISTINCT uid) > 1
) t;

-- 5. Conversions occurring after dataset max_timestamp
WITH bounds AS (
    SELECT MIN("timestamp") AS min_ts, MAX("timestamp") AS max_ts
    FROM raw.impressions
),
conv_events AS (
    SELECT DISTINCT uid, conversion_id, conversion_timestamp
    FROM raw.impressions
    WHERE conversion = 1 AND conversion_id <> -1
)
SELECT
    COUNT(*) AS total_unique_conversions,
    COUNT(*) FILTER (WHERE c.conversion_timestamp > b.max_ts) AS after_data_end,
    COUNT(*) FILTER (WHERE c.conversion_timestamp < b.min_ts + 7 * 86400) AS inside_first_7d,
    COUNT(*) FILTER (WHERE c.conversion_timestamp >= b.min_ts + 7 * 86400 AND c.conversion_timestamp <= b.max_ts) AS full_7d_lookback,
    COUNT(*) FILTER (WHERE c.conversion_timestamp >= b.min_ts + 14 * 86400 AND c.conversion_timestamp <= b.max_ts) AS full_14d_lookback
FROM conv_events c
CROSS JOIN bounds b;

-- 6. Days from first click to conversion (for conversions with >= 1 click)
WITH conv AS (
    SELECT uid, conversion_id, MIN(conversion_timestamp) AS conv_ts
    FROM raw.impressions
    WHERE conversion = 1 AND conversion_id <> -1
    GROUP BY uid, conversion_id
),
first_click AS (
    SELECT
        c.uid,
        c.conversion_id,
        c.conv_ts,
        MIN(i."timestamp") AS first_click_ts
    FROM conv c
    JOIN raw.impressions i
      ON i.uid = c.uid
     AND i.click = 1
     AND i."timestamp" <= c.conv_ts
    GROUP BY c.uid, c.conversion_id, c.conv_ts
)
SELECT
    COUNT(*) AS conversions_with_click,
    ROUND(AVG((conv_ts - first_click_ts) / 86400.0), 2) AS avg_days_to_conv,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (conv_ts - first_click_ts) / 86400.0)::NUMERIC, 2) AS median_days_to_conv,
    ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY (conv_ts - first_click_ts) / 86400.0)::NUMERIC, 2) AS p90_days_to_conv,
    ROUND(MAX((conv_ts - first_click_ts) / 86400.0), 2) AS max_days_to_conv
FROM first_click;
