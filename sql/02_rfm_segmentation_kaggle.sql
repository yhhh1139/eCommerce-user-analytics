-- ============================================================
-- 02 RFM User Segmentation (Kaggle Edition)
-- Table: transactions (103K rows, refund_flag=0 for valid orders)
-- RFM = Recency + Frequency + Monetary
-- ============================================================

USE ecommerce_analysis;

-- Set the reference date (latest date in your data)
-- Run this first to check: SELECT MAX(timestamp) FROM transactions;
-- For this dataset, expecting ~2021-12-31

-- 2.1 Compute R/F/M Raw Values per Customer
WITH rfm_raw AS (
    SELECT
        customer_id,
        DATEDIFF('2021-12-31', MAX(timestamp))              AS recency_days,
        COUNT(DISTINCT transaction_id)                       AS frequency,
        ROUND(SUM(gross_revenue * (1 - discount_applied)), 2) AS monetary,  -- net revenue
        ROUND(AVG(gross_revenue), 2)                         AS avg_order_value
    FROM transactions
    WHERE refund_flag = 0
      AND timestamp >= '2021-01-01'
    GROUP BY customer_id
),
-- 2.2 R/F/M Scoring Using NTILE (1-5 scale)
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        avg_order_value,
        -- R: lower recency = better = higher score
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- F: higher frequency = better = higher score
        NTILE(5) OVER (ORDER BY frequency ASC)     AS f_score,
        -- M: higher monetary = better = higher score
        NTILE(5) OVER (ORDER BY monetary ASC)      AS m_score
    FROM rfm_raw
),
-- 2.3 Segment Labeling
rfm_segment AS (
    SELECT
        *,
        CONCAT(r_score, f_score, m_score) AS rfm_cell,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
                THEN 'High-Value Loyal'
            WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 3
                THEN 'Potential Loyal'
            WHEN r_score >= 4 AND (f_score <= 2 OR m_score <= 2)
                THEN 'New / Low-Activity'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4
                THEN 'At-Risk High-Value'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2
                THEN 'Lost'
            WHEN f_score >= 4 AND m_score >= 3
                THEN 'Loyal (Need Reactivation)'
            ELSE 'General'
        END AS user_segment
    FROM rfm_scored
)
-- 2.4 Segment Summary
SELECT
    user_segment,
    COUNT(1)                                            AS user_cnt,
    ROUND(COUNT(1) * 100.0 / SUM(COUNT(1)) OVER(), 2)  AS ratio_pct,
    ROUND(AVG(recency_days), 1)                         AS avg_recency,
    ROUND(AVG(frequency), 1)                            AS avg_frequency,
    ROUND(AVG(monetary), 2)                             AS avg_monetary,
    ROUND(SUM(monetary), 2)                             AS total_net_revenue
FROM rfm_segment
GROUP BY user_segment
ORDER BY user_cnt DESC;


-- 2.5 Suggested Strategy Per Segment
SELECT
    user_segment,
    CASE user_segment
        WHEN 'High-Value Loyal'
            THEN 'VIP privileges, early access, referral rewards'
        WHEN 'Potential Loyal'
            THEN 'Limited-time coupons, membership upgrade prompts, bundling'
        WHEN 'New / Low-Activity'
            THEN 'New user welcome campaign, first-purchase discount, onboarding'
        WHEN 'At-Risk High-Value'
            THEN 'Dedicated CS outreach, high-value coupons, flash sale invites'
        WHEN 'Lost'
            THEN 'Win-back SMS/push, large discount coupons, exit survey'
        WHEN 'Loyal (Need Reactivation)'
            THEN 'Points expiration reminder, seasonal event push, new arrivals alert'
        ELSE 'Routine promotional push, content marketing'
    END AS suggested_strategy
FROM (
    SELECT DISTINCT user_segment FROM rfm_segment
) t;


-- 2.6 RFM Distribution Visualization Data
-- Combines loyalty tier from customers table with RFM segment
SELECT
    c.loyalty_tier,
    r.user_segment,
    COUNT(1) AS user_cnt
FROM rfm_segment r
JOIN customers c ON r.customer_id = c.customer_id
GROUP BY c.loyalty_tier, r.user_segment
ORDER BY c.loyalty_tier, user_cnt DESC;
