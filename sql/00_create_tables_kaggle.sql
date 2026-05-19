-- ============================================================
-- 00 Table Creation — Kaggle Marketing & E-Commerce Dataset
-- Run this FIRST in MySQL Workbench
-- ============================================================

CREATE DATABASE IF NOT EXISTS ecommerce_analysis
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE ecommerce_analysis;

-- 1. Customers
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    customer_id        BIGINT PRIMARY KEY,
    signup_date        DATE,
    country            VARCHAR(64),
    age                INT,
    gender             VARCHAR(16),
    loyalty_tier       VARCHAR(16),   -- Bronze / Silver / Gold / Platinum
    acquisition_channel VARCHAR(32)   -- Email / Organic Search / Paid Ads / Social Media
);

-- 2. Products
DROP TABLE IF EXISTS products;
CREATE TABLE products (
    product_id   BIGINT PRIMARY KEY,
    category     VARCHAR(64),
    brand        VARCHAR(64),
    base_price   DECIMAL(10,2),
    launch_date  DATE,
    is_premium   TINYINT        -- 0 or 1
);

-- 3. Campaigns
DROP TABLE IF EXISTS campaigns;
CREATE TABLE campaigns (
    campaign_id     INT PRIMARY KEY,
    channel         VARCHAR(32),     -- Email / Paid Search / Social / Display / Affiliate
    objective       VARCHAR(32),     -- Acquisition / Retention / Cross-sell / Reactivation
    start_date      DATE,
    end_date        DATE,
    target_segment  VARCHAR(32),
    expected_uplift DECIMAL(4,3)     -- e.g. 0.05 = 5% expected uplift
);

-- 4. Events (2M rows — add indexes after import)
DROP TABLE IF EXISTS events;
CREATE TABLE events (
    event_id            BIGINT PRIMARY KEY,
    timestamp           DATETIME,
    customer_id         BIGINT,
    session_id          BIGINT,
    event_type          VARCHAR(16),     -- view / click / add_to_cart / bounce / purchase
    product_id          BIGINT,
    device_type         VARCHAR(16),     -- desktop / mobile / tablet
    traffic_source      VARCHAR(32),
    campaign_id         INT,
    page_category       VARCHAR(16),     -- PLP / PDP / homepage / search
    session_duration_sec DECIMAL(8,1),
    experiment_group    VARCHAR(16)      -- Control / Variant_A / Variant_B

    -- INDEX idx_customer (customer_id),
    -- INDEX idx_timestamp (timestamp),
    -- INDEX idx_event_type (event_type),
    -- INDEX idx_campaign (campaign_id)
);

-- 5. Transactions (103K rows)
DROP TABLE IF EXISTS transactions;
CREATE TABLE transactions (
    transaction_id  BIGINT PRIMARY KEY,
    timestamp       DATETIME,
    customer_id     BIGINT,
    product_id      BIGINT,
    quantity        INT,
    discount_applied DECIMAL(4,3),   -- e.g. 0.15 = 15% discount
    gross_revenue   DECIMAL(10,2),
    campaign_id     INT,
    refund_flag     TINYINT          -- 0 = not refunded, 1 = refunded

    -- INDEX idx_customer (customer_id),
    -- INDEX idx_timestamp (timestamp)
);
