-- ============================================================
-- 03 Cohort Retention Analysis (Kaggle Edition)
-- Tables: events + customers
-- Track week-by-week retention for each acquisition cohort
-- ============================================================

USE ecommerce_analysis;

-- 3.1 Weekly Cohort Retention Matrix
WITH user_first_week AS (
    -- Each user's first active week = their acquisition cohort
    SELECT
        customer_id,
        DATE(DATE_SUB(signup_date, INTERVAL WEEKDAY(signup_date) DAY)) AS cohort_week
    FROM customers
),
weekly_active AS (
    -- Which weeks each user was active (has any event)
    SELECT DISTINCT
        e.customer_id,
        DATE(DATE_SUB(e.timestamp, INTERVAL WEEKDAY(e.timestamp) DAY)) AS active_week
    FROM events e
),
cohort_activity AS (
    SELECT
        ufw.cohort_week,
        ufw.customer_id,
        wa.active_week,
        -- week_number: 0 = acquisition week
        TIMESTAMPDIFF(WEEK, ufw.cohort_week, wa.active_week) AS week_number
    FROM user_first_week ufw
    LEFT JOIN weekly_active wa
        ON ufw.customer_id = wa.customer_id
       AND wa.active_week >= ufw.cohort_week
),
cohort_size AS (
    SELECT cohort_week, COUNT(DISTINCT customer_id) AS total_users
    FROM cohort_activity
    WHERE week_number = 0
    GROUP BY cohort_week
)
SELECT
    ca.cohort_week,
    cs.total_users                                          AS cohort_size,
    ca.week_number,
    COUNT(DISTINCT ca.customer_id)                          AS retained_users,
    ROUND(COUNT(DISTINCT ca.customer_id) * 100.0 / cs.total_users, 2) AS retention_pct
FROM cohort_activity ca
JOIN cohort_size cs ON ca.cohort_week = cs.cohort_week
WHERE ca.week_number <= 12
GROUP BY ca.cohort_week, cs.total_users, ca.week_number
ORDER BY ca.cohort_week, ca.week_number;


-- 3.2 Retention by Acquisition Channel
-- Compare how different channels retain users
WITH user_channel AS (
    SELECT
        customer_id,
        acquisition_channel AS channel,
        DATE(DATE_SUB(signup_date, INTERVAL WEEKDAY(signup_date) DAY)) AS cohort_week
    FROM customers
),
weekly_active AS (
    SELECT DISTINCT
        e.customer_id,
        DATE(DATE_SUB(e.timestamp, INTERVAL WEEKDAY(e.timestamp) DAY)) AS active_week
    FROM events e
),
channel_retention AS (
    SELECT
        uc.channel,
        uc.cohort_week,
        uc.customer_id,
        TIMESTAMPDIFF(WEEK, uc.cohort_week, wa.active_week) AS week_number
    FROM user_channel uc
    LEFT JOIN weekly_active wa ON uc.customer_id = wa.customer_id
        AND wa.active_week >= uc.cohort_week
    WHERE wa.active_week IS NOT NULL
)
SELECT
    channel,
    week_number,
    COUNT(DISTINCT customer_id) AS retained_users,
    -- % of cohort still active
    COUNT(DISTINCT customer_id) * 100.0
        / MAX(COUNT(DISTINCT customer_id)) OVER (
            PARTITION BY channel ORDER BY week_number
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
          ) AS retention_from_peak_pct
FROM channel_retention
WHERE week_number <= 8
GROUP BY channel, week_number
ORDER BY channel, week_number;


-- 3.3 Sticky Engagement — DAU/WAU Ratio by Week
-- Measures how "sticky" the product is
WITH weekly_daily_users AS (
    SELECT
        DATE(DATE_SUB(timestamp, INTERVAL WEEKDAY(timestamp) DAY)) AS week_start,
        DATE(timestamp) AS day,
        COUNT(DISTINCT customer_id) AS dau
    FROM events
    GROUP BY week_start, day
)
SELECT
    week_start,
    ROUND(AVG(dau), 0) AS avg_dau,
    ROUND(SUM(dau), 0) AS wau,  -- sum of DAUs across 7 days ≈ WAU
    ROUND(AVG(dau) / SUM(dau) * 100, 2) AS stickiness_pct  -- higher = more sticky
FROM weekly_daily_users
GROUP BY week_start
ORDER BY week_start;
