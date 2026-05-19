-- ============================================================
-- 04 GMV Decomposition Analysis (Factor Decomposition)
-- Applicable Track: Data Analysis, Platform Strategy
-- GMV = Traffic × Conversion Rate × Average Order Value (AOV)
-- Decompose GMV change into: traffic effect + CVR effect + AOV effect
-- ============================================================

-- ============================================================
-- 1. GMV Factor Decomposition (Period-over-Period)
-- ============================================================
WITH period_metrics AS (
    SELECT
        CASE
            WHEN DATE(order_time) BETWEEN '2025-04-30' AND '2025-05-06'
                THEN 'current_period'
            WHEN DATE(order_time) BETWEEN '2025-04-23' AND '2025-04-29'
                THEN 'previous_period'
        END AS period,
        COUNT(DISTINCT user_id)                        AS paying_users,
        COUNT(1)                                       AS order_cnt,
        SUM(order_amount)                              AS gmv,
        ROUND(SUM(order_amount) * 1.0 / COUNT(1), 2)  AS aov,
        -- Traffic proxy: distinct users who visited
        (SELECT COUNT(DISTINCT user_id)
         FROM user_behavior_log
         WHERE behavior_type = 'impression'
           AND DATE(behavior_time) BETWEEN '2025-04-30' AND '2025-05-06'
        )                                              AS traffic_current,
        (SELECT COUNT(DISTINCT user_id)
         FROM user_behavior_log
         WHERE behavior_type = 'impression'
           AND DATE(behavior_time) BETWEEN '2025-04-23' AND '2025-04-29'
        )                                              AS traffic_previous
    FROM order_info
    WHERE order_status = 'paid'
    GROUP BY
        CASE
            WHEN DATE(order_time) BETWEEN '2025-04-30' AND '2025-05-06'
                THEN 'current_period'
            WHEN DATE(order_time) BETWEEN '2025-04-23' AND '2025-04-29'
                THEN 'previous_period'
        END
)
SELECT
    MAX(CASE WHEN period = 'current_period'  THEN gmv END) -
    MAX(CASE WHEN period = 'previous_period' THEN gmv END) AS gmv_change,
    MAX(CASE WHEN period = 'current_period'  THEN gmv END) AS current_gmv,
    MAX(CASE WHEN period = 'previous_period' THEN gmv END) AS previous_gmv,
    ROUND(
        (MAX(CASE WHEN period = 'current_period'  THEN gmv END) -
         MAX(CASE WHEN period = 'previous_period' THEN gmv END)) * 100.0
        / NULLIF(MAX(CASE WHEN period = 'previous_period' THEN gmv END), 0), 2
    ) AS gmv_growth_pct
FROM period_metrics;

-- ============================================================
-- 2. Category Contribution to GMV Growth (Drill-Down)
-- ============================================================
WITH cat_gmv AS (
    SELECT
        category_id,
        SUM(CASE WHEN DATE(order_time) BETWEEN '2025-04-30' AND '2025-05-06'
            THEN order_amount ELSE 0 END) AS current_gmv,
        SUM(CASE WHEN DATE(order_time) BETWEEN '2025-04-23' AND '2025-04-29'
            THEN order_amount ELSE 0 END) AS previous_gmv
    FROM order_info
    WHERE order_status = 'paid'
    GROUP BY category_id
)
SELECT
    category_id,
    current_gmv,
    previous_gmv,
    current_gmv - previous_gmv                            AS gmv_change,
    ROUND((current_gmv - previous_gmv) * 100.0
        / NULLIF(previous_gmv, 0), 2)                    AS growth_pct,
    ROUND((current_gmv - previous_gmv) * 100.0
        / NULLIF((SELECT SUM(current_gmv - previous_gmv)
                  FROM cat_gmv WHERE current_gmv > previous_gmv), 0), 2
    ) AS contribution_to_growth_pct
FROM cat_gmv
ORDER BY gmv_change DESC;

-- ============================================================
-- 3. Daily GMV Trend with 7-Day Moving Average
-- ============================================================
SELECT
    DATE(order_time)    AS dt,
    SUM(order_amount)   AS daily_gmv,
    COUNT(1)            AS order_cnt,
    COUNT(DISTINCT user_id) AS paying_users,
    ROUND(AVG(SUM(order_amount)) OVER (
        ORDER BY DATE(order_time)
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2)               AS gmv_7d_ma,      -- 7-day moving average
    ROUND(AVG(SUM(order_amount)) OVER (
        ORDER BY DATE(order_time)
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ), 2)               AS gmv_30d_ma      -- 30-day moving average
FROM order_info
WHERE order_status = 'paid'
  AND order_time >= '2025-01-01'
GROUP BY DATE(order_time)
ORDER BY dt;
