-- ============================================================
-- 02 RFM User Segmentation Model
-- Applicable Track: Data Operations, Platform Strategy
-- RFM = Recency (days since last purchase),
--       Frequency (purchase count),
--       Monetary (total spend)
-- ============================================================

-- Create order table
CREATE TABLE IF NOT EXISTS order_info (
    order_id     VARCHAR(32) PRIMARY KEY,
    user_id      VARCHAR(32),
    order_amount DECIMAL(12, 2),
    order_time   DATETIME,
    order_status VARCHAR(16)  -- 'paid','cancelled','refunded'
);

-- ============================================================
-- 1. Calculate RFM Values per User
-- ============================================================
WITH rfm_raw AS (
    SELECT
        user_id,
        DATEDIFF('2025-05-07', MAX(order_time))              AS recency_days,
        COUNT(DISTINCT order_id)                              AS frequency,
        ROUND(SUM(order_amount), 2)                           AS monetary
    FROM order_info
    WHERE order_status = 'paid'
      AND order_time >= '2025-01-01'
    GROUP BY user_id
),
-- 2. Compute R/F/M Score Using Quintiles (1-5 scale)
rfm_scored AS (
    SELECT
        user_id,
        recency_days,
        frequency,
        monetary,
        -- R score: lower recency = higher score
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- F score: higher frequency = higher score
        NTILE(5) OVER (ORDER BY frequency ASC)     AS f_score,
        -- M score: higher monetary = higher score
        NTILE(5) OVER (ORDER BY monetary ASC)      AS m_score
    FROM rfm_raw
),
-- 3. Combine into RFM Segment
rfm_segment AS (
    SELECT
        user_id,
        recency_days,
        frequency,
        monetary,
        r_score,
        f_score,
        m_score,
        CONCAT(r_score, f_score, m_score) AS rfm_cell,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
                THEN 'High-Value Loyal Users'
            WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 3
                THEN 'Potential Loyal Users'
            WHEN r_score >= 4 AND (f_score <= 2 OR m_score <= 2)
                THEN 'New Users / Low Activity'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4
                THEN 'At-Risk High-Value Users'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2
                THEN 'Lost Users'
            WHEN f_score >= 4 AND m_score >= 3
                THEN 'Loyal Users (Need Reactivation)'
            ELSE 'General Users'
        END AS user_segment
    FROM rfm_scored
)
-- 4. Segment Summary
SELECT
    user_segment,
    COUNT(1)                                        AS user_cnt,
    ROUND(COUNT(1) * 100.0 / SUM(COUNT(1)) OVER(), 2) AS ratio_pct,
    ROUND(AVG(recency_days), 1)                     AS avg_recency,
    ROUND(AVG(frequency), 1)                        AS avg_frequency,
    ROUND(AVG(monetary), 2)                         AS avg_monetary,
    ROUND(SUM(monetary), 2)                         AS total_gmv_contribution
FROM rfm_segment
GROUP BY user_segment
ORDER BY user_cnt DESC;

-- ============================================================
-- 5. Personalized Operational Strategy per Segment
-- ============================================================
SELECT
    user_segment,
    CASE user_segment
        WHEN 'High-Value Loyal Users'
            THEN 'VIP privileges, early access to new products, referral rewards'
        WHEN 'Potential Loyal Users'
            THEN 'Limited-time coupons, membership upgrade prompts, bundling'
        WHEN 'New Users / Low Activity'
            THEN 'New user welcome campaign, first-purchase discount, onboarding guide'
        WHEN 'At-Risk High-Value Users'
            THEN 'High-value coupons, dedicated CS outreach, flash sale invites'
        WHEN 'Lost Users'
            THEN 'Win-back SMS/push, large discount coupons, survey for feedback'
        WHEN 'Loyal Users (Need Reactivation)'
            THEN 'Points expiration reminder, seasonal event push, new arrivals alert'
        ELSE 'Routine promotional push, content marketing'
    END AS suggested_strategy
FROM (
    SELECT DISTINCT user_segment FROM rfm_segment
) t;
