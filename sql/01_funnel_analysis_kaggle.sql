-- ============================================================
-- 01 User Behavior Funnel Analysis (Kaggle Edition)
-- Table: events (2M rows)
-- Funnel: view → click → add_to_cart → purchase
-- ============================================================

USE ecommerce_analysis;

-- 1.1 Overall Funnel — Daily Conversion Rates
-- 每个步骤的 UV 和转化率
WITH daily_events AS (
    SELECT
        DATE(timestamp) AS dt,
        event_type,
        COUNT(DISTINCT customer_id) AS uv,
        COUNT(1) AS pv
    FROM events
    WHERE DATE(timestamp) BETWEEN '2021-01-01' AND '2021-12-31'
    GROUP BY DATE(timestamp), event_type
),
funnel_pivot AS (
    SELECT
        dt,
        MAX(CASE WHEN event_type = 'view'        THEN uv ELSE 0 END) AS view_uv,
        MAX(CASE WHEN event_type = 'click'       THEN uv ELSE 0 END) AS click_uv,
        MAX(CASE WHEN event_type = 'add_to_cart' THEN uv ELSE 0 END) AS cart_uv,
        MAX(CASE WHEN event_type = 'purchase'    THEN uv ELSE 0 END) AS purchase_uv
    FROM daily_events
    GROUP BY dt
)
SELECT
    dt,
    view_uv,
    click_uv,
    cart_uv,
    purchase_uv,
    -- 逐层转化率
    ROUND(click_uv    * 100.0 / NULLIF(view_uv, 0), 2)    AS view_to_click_pct,
    ROUND(cart_uv     * 100.0 / NULLIF(click_uv, 0), 2)   AS click_to_cart_pct,
    ROUND(purchase_uv * 100.0 / NULLIF(cart_uv, 0), 2)    AS cart_to_purchase_pct,
    -- 整体转化率: view → purchase
    ROUND(purchase_uv * 100.0 / NULLIF(view_uv, 0), 2)    AS overall_cvr_pct
FROM funnel_pivot
ORDER BY dt;


-- 1.2 Category-Level Funnel Comparison
-- 需要 JOIN products 表获取 category
WITH cat_events AS (
    SELECT
        p.category,
        e.event_type,
        COUNT(DISTINCT e.customer_id) AS uv
    FROM events e
    JOIN products p ON e.product_id = p.product_id
    WHERE DATE(e.timestamp) = '2021-06-15'
    GROUP BY p.category, e.event_type
)
SELECT
    category,
    MAX(CASE WHEN event_type = 'view'     THEN uv ELSE 0 END) AS view_uv,
    MAX(CASE WHEN event_type = 'click'    THEN uv ELSE 0 END) AS click_uv,
    MAX(CASE WHEN event_type = 'purchase' THEN uv ELSE 0 END) AS purchase_uv,
    ROUND(
        MAX(CASE WHEN event_type = 'purchase' THEN uv ELSE 0 END) * 100.0
        / NULLIF(MAX(CASE WHEN event_type = 'view' THEN uv ELSE 0 END), 0), 2
    ) AS cvr_pct
FROM cat_events
GROUP BY category
ORDER BY cvr_pct DESC;


-- 1.3 Session-Level Behavior Path (Top 15 paths)
-- 用户在单个 session 里的行为路径
WITH session_paths AS (
    SELECT
        session_id,
        GROUP_CONCAT(DISTINCT event_type ORDER BY timestamp SEPARATOR ' → ') AS behavior_path
    FROM events
    WHERE DATE(timestamp) = '2021-06-15'
    GROUP BY session_id
)
SELECT
    behavior_path,
    COUNT(1) AS session_cnt,
    ROUND(COUNT(1) * 100.0 / SUM(COUNT(1)) OVER(), 2) AS ratio_pct
FROM session_paths
GROUP BY behavior_path
ORDER BY session_cnt DESC
LIMIT 15;


-- 1.4 Bounce Rate Analysis (只浏览一次就离开的用户)
-- 面试高频题：如何定义和计算跳出率
WITH user_sessions AS (
    SELECT
        customer_id,
        session_id,
        COUNT(1) AS events_in_session,
        SUM(CASE WHEN event_type = 'bounce' THEN 1 ELSE 0 END) AS is_bounce
    FROM events
    WHERE DATE(timestamp) = '2021-06-15'
    GROUP BY customer_id, session_id
)
SELECT
    COUNT(DISTINCT session_id) AS total_sessions,
    SUM(CASE WHEN is_bounce > 0 THEN 1 ELSE 0 END) AS bounced_sessions,
    ROUND(
        SUM(CASE WHEN is_bounce > 0 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(DISTINCT session_id), 0), 2
    ) AS bounce_rate_pct
FROM user_sessions;
