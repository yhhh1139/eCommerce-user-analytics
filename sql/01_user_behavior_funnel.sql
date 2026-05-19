-- ============================================================
-- 01 User Behavior Funnel Analysis
-- Applicable Track: Data Operations, Data Analysis
-- Objective: Calculate conversion rates at each stage from
--   impression → click → add-to-cart → order → payment
-- ============================================================

-- Create base user behavior table
CREATE TABLE IF NOT EXISTS user_behavior_log (
    user_id        VARCHAR(32),
    item_id        VARCHAR(32),
    category_id    VARCHAR(32),
    behavior_type  VARCHAR(16),  -- 'impression','click','cart','order','pay'
    behavior_time  DATETIME,
    session_id     VARCHAR(64)
);

-- ============================================================
-- 1. Overall Funnel Conversion Analysis (Daily)
-- ============================================================
WITH daily_behavior AS (
    SELECT
        DATE(behavior_time) AS dt,
        behavior_type,
        COUNT(DISTINCT user_id) AS uv,
        COUNT(1) AS pv
    FROM user_behavior_log
    WHERE DATE(behavior_time) BETWEEN '2025-05-01' AND '2025-05-07'
    GROUP BY DATE(behavior_time), behavior_type
),
funnel_pivot AS (
    SELECT
        dt,
        MAX(CASE WHEN behavior_type = 'impression' THEN uv ELSE 0 END) AS impression_uv,
        MAX(CASE WHEN behavior_type = 'click'      THEN uv ELSE 0 END) AS click_uv,
        MAX(CASE WHEN behavior_type = 'cart'       THEN uv ELSE 0 END) AS cart_uv,
        MAX(CASE WHEN behavior_type = 'order'      THEN uv ELSE 0 END) AS order_uv,
        MAX(CASE WHEN behavior_type = 'pay'        THEN uv ELSE 0 END) AS pay_uv
    FROM daily_behavior
    GROUP BY dt
)
SELECT
    dt,
    impression_uv,
    click_uv,
    cart_uv,
    order_uv,
    pay_uv,
    ROUND(click_uv * 100.0 / NULLIF(impression_uv, 0), 2) AS click_rate_pct,
    ROUND(cart_uv   * 100.0 / NULLIF(click_uv, 0), 2)      AS cart_rate_pct,
    ROUND(order_uv  * 100.0 / NULLIF(cart_uv, 0), 2)       AS order_rate_pct,
    ROUND(pay_uv    * 100.0 / NULLIF(order_uv, 0), 2)      AS pay_rate_pct,
    -- Overall conversion: impression -> payment
    ROUND(pay_uv * 100.0 / NULLIF(impression_uv, 0), 2)    AS overall_cvr_pct
FROM funnel_pivot
ORDER BY dt;

-- ============================================================
-- 2. Category-Level Funnel Comparison
-- ============================================================
WITH cat_behav AS (
    SELECT
        category_id,
        behavior_type,
        COUNT(DISTINCT user_id) AS uv
    FROM user_behavior_log
    WHERE DATE(behavior_time) = '2025-05-07'
    GROUP BY category_id, behavior_type
)
SELECT
    category_id,
    MAX(CASE WHEN behavior_type = 'impression' THEN uv ELSE 0 END) AS imp_uv,
    MAX(CASE WHEN behavior_type = 'click'      THEN uv ELSE 0 END) AS clk_uv,
    MAX(CASE WHEN behavior_type = 'order'      THEN uv ELSE 0 END) AS ord_uv,
    ROUND(MAX(CASE WHEN behavior_type = 'order' THEN uv ELSE 0 END) * 100.0
        / NULLIF(MAX(CASE WHEN behavior_type = 'impression' THEN uv ELSE 0 END), 0), 2) AS cvr_pct
FROM cat_behav
GROUP BY category_id
ORDER BY cvr_pct DESC;

-- ============================================================
-- 3. Session-Level Path Analysis (Top 10 Paths)
-- ============================================================
WITH session_paths AS (
    SELECT
        session_id,
        GROUP_CONCAT(DISTINCT behavior_type ORDER BY behavior_time SEPARATOR '->') AS behavior_path
    FROM user_behavior_log
    WHERE DATE(behavior_time) = '2025-05-07'
    GROUP BY session_id
)
SELECT
    behavior_path,
    COUNT(1) AS session_cnt,
    ROUND(COUNT(1) * 100.0 / SUM(COUNT(1)) OVER(), 2) AS ratio_pct
FROM session_paths
GROUP BY behavior_path
ORDER BY session_cnt DESC
LIMIT 10;
