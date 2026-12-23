-- 06_analysis.sql
-- Evaluates campaign ROAS rank shifts and Scale / Hold-Test / Cut decisions
-- across attribution models, applying a minimum volume threshold (clicks_7d >= 100).

DROP TABLE IF EXISTS mart.budget_decisions;
CREATE TABLE mart.budget_decisions AS
WITH eligible AS (
    SELECT
        *,
        (clicks_7d >= 100 AND spend_7d > 0) AS meets_volume_threshold
    FROM mart.attribution_comparison
),
ranked AS (
    SELECT
        *,
        CASE WHEN meets_volume_threshold THEN
            RANK() OVER (PARTITION BY meets_volume_threshold ORDER BY COALESCE(roas_first_click_7d, 0) DESC)
        END AS rank_first_click_7d,
        CASE WHEN meets_volume_threshold THEN
            RANK() OVER (PARTITION BY meets_volume_threshold ORDER BY COALESCE(roas_last_click_7d, 0) DESC)
        END AS rank_last_click_7d,
        CASE WHEN meets_volume_threshold THEN
            RANK() OVER (PARTITION BY meets_volume_threshold ORDER BY COALESCE(roas_linear_7d, 0) DESC)
        END AS rank_linear_7d
    FROM eligible
)
SELECT
    campaign,
    impressions_7d,
    clicks_7d,
    spend_7d,
    meets_volume_threshold,
    first_click_7d,
    last_click_7d,
    linear_7d,
    roas_first_click_7d,
    roas_last_click_7d,
    roas_linear_7d,
    roas_first_click_14d,
    roas_last_click_14d,
    roas_linear_14d,
    rank_first_click_7d,
    rank_last_click_7d,
    rank_linear_7d,
    (rank_last_click_7d - rank_first_click_7d) AS rank_shift_fc_vs_lc,
    CASE
        WHEN NOT meets_volume_threshold THEN 'Low Volume'
        WHEN COALESCE(roas_linear_7d, 0) >= 3.5 AND COALESCE(roas_last_click_7d, 0) >= 3.0 THEN 'Scale'
        WHEN COALESCE(roas_linear_7d, 0) < 2.0 AND COALESCE(roas_last_click_7d, 0) < 2.0 THEN 'Cut'
        ELSE 'Hold / Test'
    END AS decision_linear_7d,
    CASE
        WHEN NOT meets_volume_threshold THEN 'Low Volume'
        WHEN COALESCE(roas_last_click_7d, 0) >= 3.5 THEN 'Scale'
        WHEN COALESCE(roas_last_click_7d, 0) < 2.0 THEN 'Cut'
        ELSE 'Hold / Test'
    END AS decision_last_click_7d,
    CASE
        WHEN NOT meets_volume_threshold THEN 'Low Volume'
        WHEN COALESCE(roas_first_click_7d, 0) >= 3.5 THEN 'Scale'
        WHEN COALESCE(roas_first_click_7d, 0) < 2.0 THEN 'Cut'
        ELSE 'Hold / Test'
    END AS decision_first_click_7d
FROM ranked;
