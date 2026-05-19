-- ============================================================
-- 04 GMV Decomposition Analysis (Kaggle Edition)
-- Table: transactions (103K rows)
-- GMV = Paying Users × Avg Order Value × Purchase Frequency
-- ============================================================

USE ecommerce_analysis;

-- 4.1 GMV Factor Decomposition (Month-over-Month)
-- GMV 变化拆解为：用户数效应 + AOV 效应 + 频次效应
WITH monthly_metrics AS (
    SELECT
        DATE_FORMAT(timestamp, '%Y-%m') AS month,
        COUNT(DISTINCT customer_id)      AS paying_users,
        COUNT(1)                         AS order_cnt,
        SUM(gross_revenue)               AS gmv,
        ROUND(AVG(gross_revenue), 2)     AS aov,
        ROUND(SUM(gross_revenue * (1 - discount_applied)), 2) AS net_revenue
    FROM transactions
    WHERE refund_flag = 0
      AND timestamp >= '2021-01-01'
    GROUP BY DATE_FORMAT(timestamp, '%Y-%m')
),
monthly_with_prev AS (
    SELECT
        month,
        paying_users,
        order_cnt,
        gmv,
        aov,
        net_revenue,
        LAG(gmv, 1) OVER (ORDER BY month)          AS prev_gmv,
        LAG(paying_users, 1) OVER (ORDER BY month) AS prev_users,
        LAG(aov, 1) OVER (ORDER BY month)          AS prev_aov
    FROM monthly_metrics
)
SELECT
    month,
    paying_users,
    order_cnt,
    ROUND(gmv, 2) AS gmv,
    aov,
    ROUND(gmv - prev_gmv, 2) AS gmv_change,
    ROUND((gmv - prev_gmv) * 100.0 / NULLIF(prev_gmv, 0), 2) AS gmv_growth_pct
FROM monthly_with_prev
ORDER BY month;


-- 4.2 Category Contribution to GMV
-- Which product categories drive the most revenue?
WITH cat_revenue AS (
    SELECT
        p.category,
        DATE_FORMAT(t.timestamp, '%Y-%m') AS month,
        SUM(t.gross_revenue)              AS category_gmv,
        COUNT(DISTINCT t.transaction_id)  AS order_cnt,
        COUNT(DISTINCT t.customer_id)     AS buyers
    FROM transactions t
    JOIN products p ON t.product_id = p.product_id
    WHERE t.refund_flag = 0
      AND t.timestamp >= '2021-01-01'
    GROUP BY p.category, DATE_FORMAT(t.timestamp, '%Y-%m')
),
category_total AS (
    SELECT
        month,
        SUM(category_gmv) AS total_gmv
    FROM cat_revenue
    GROUP BY month
)
SELECT
    cr.month,
    cr.category,
    ROUND(cr.category_gmv, 2) AS gmv,
    cr.order_cnt,
    cr.buyers,
    ROUND(cr.category_gmv * 100.0 / ct.total_gmv, 2) AS gmv_share_pct
FROM cat_revenue cr
JOIN category_total ct ON cr.month = ct.month
ORDER BY cr.month, gmv DESC;


-- 4.3 Discount Effectiveness Analysis
-- 折扣是否真的带来了增量 GMV？
-- 比较"有折扣订单"和"无折扣订单"的用户行为差异
WITH discount_groups AS (
    SELECT
        customer_id,
        transaction_id,
        gross_revenue,
        discount_applied,
        CASE
            WHEN discount_applied > 0 THEN 'with_discount'
            ELSE 'no_discount'
        END AS discount_group
    FROM transactions
    WHERE refund_flag = 0
)
SELECT
    discount_group,
    COUNT(DISTINCT customer_id)        AS unique_customers,
    COUNT(1)                           AS order_cnt,
    ROUND(AVG(gross_revenue), 2)       AS avg_order_value,
    ROUND(AVG(discount_applied), 3)    AS avg_discount_rate,
    ROUND(SUM(gross_revenue), 2)       AS total_gmv
FROM discount_groups
GROUP BY discount_group;


-- 4.4 Refund Rate by Category
-- 哪些品类的退款率最高？产品运营关注点
SELECT
    p.category,
    COUNT(1) AS total_orders,
    SUM(t.refund_flag) AS refunded_orders,
    ROUND(SUM(t.refund_flag) * 100.0 / COUNT(1), 2) AS refund_rate_pct,
    ROUND(AVG(t.gross_revenue), 2) AS avg_order_value
FROM transactions t
JOIN products p ON t.product_id = p.product_id
WHERE t.timestamp >= '2021-01-01'
GROUP BY p.category
ORDER BY refund_rate_pct DESC;


-- 4.5 Campaign ROI Quick View
-- Which campaigns drove the most transactions?
SELECT
    t.campaign_id,
    c.channel,
    c.objective,
    c.expected_uplift,
    COUNT(DISTINCT t.customer_id)    AS attributed_customers,
    COUNT(1)                         AS attributed_orders,
    ROUND(SUM(t.gross_revenue), 2)   AS attributed_gmv,
    ROUND(AVG(t.gross_revenue), 2)   AS avg_order_value
FROM transactions t
JOIN campaigns c ON t.campaign_id = c.campaign_id
WHERE t.refund_flag = 0
GROUP BY t.campaign_id, c.channel, c.objective, c.expected_uplift
ORDER BY attributed_gmv DESC;
