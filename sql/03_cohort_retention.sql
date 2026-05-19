-- ============================================================
-- 03 Cohort Retention Analysis
-- Applicable Track: Data Analysis, Product Operations
-- Objective: Track retention of users acquired in each weekly
--   cohort across subsequent weeks
-- ============================================================

CREATE TABLE IF NOT EXISTS user_active_log (
    user_id    VARCHAR(32),
    active_date DATE,
    PRIMARY KEY (user_id, active_date)
);

-- ============================================================
-- 1. Weekly Cohort Retention Matrix
-- ============================================================
WITH user_first_week AS (
    -- Identify each user's first active week (acquisition cohort)
    SELECT
        user_id,
        DATE_TRUNC('week', MIN(active_date)) AS cohort_week
    FROM user_active_log
    GROUP BY user_id
),
weekly_active AS (
    -- Record which weeks each user was active
    SELECT DISTINCT
        ual.user_id,
        DATE_TRUNC('week', ual.active_date) AS active_week
    FROM user_active_log ual
),
cohort_activity AS (
    SELECT
        ufw.cohort_week,
        ufw.user_id,
        wa.active_week,
        DATEDIFF('week', ufw.cohort_week, wa.active_week) AS week_number
    FROM user_first_week ufw
    LEFT JOIN weekly_active wa
        ON ufw.user_id = wa.user_id
       AND wa.active_week >= ufw.cohort_week
),
cohort_size AS (
    SELECT cohort_week, COUNT(DISTINCT user_id) AS total_users
    FROM cohort_activity
    WHERE week_number = 0
    GROUP BY cohort_week
)
SELECT
    ca.cohort_week,
    cs.total_users                                          AS cohort_size,
    ca.week_number,
    COUNT(DISTINCT ca.user_id)                              AS retained_users,
    ROUND(COUNT(DISTINCT ca.user_id) * 100.0 / cs.total_users, 2) AS retention_pct
FROM cohort_activity ca
JOIN cohort_size cs ON ca.cohort_week = cs.cohort_week
WHERE ca.week_number <= 12  -- Track up to 12 weeks
GROUP BY ca.cohort_week, cs.total_users, ca.week_number
ORDER BY ca.cohort_week, ca.week_number;

-- ============================================================
-- 2. Retention Curves Comparison (by User Source)
-- ============================================================
WITH user_source AS (
    SELECT
        user_id,
        CASE
            WHEN user_id LIKE 'AD_%' THEN 'Paid Ads'
            WHEN user_id LIKE 'ORG_%' THEN 'Organic Search'
            WHEN user_id LIKE 'SOC_%' THEN 'Social Media'
            ELSE 'Other'
        END AS source_channel
    FROM user_active_log
    GROUP BY user_id
),
-- ... (same retention logic joined with user_source)
-- This pattern is commonly used for channel ROI analysis
SELECT
    us.source_channel,
    COUNT(DISTINCT ual.user_id) AS total_acquisition,
    ROUND(AVG(retention_week4), 2) AS avg_week4_retention_pct
FROM user_active_log ual
JOIN user_source us ON ual.user_id = us.user_id
-- (simplified for readability; extend with full retention calc)
GROUP BY us.source_channel
ORDER BY avg_week4_retention_pct DESC;
