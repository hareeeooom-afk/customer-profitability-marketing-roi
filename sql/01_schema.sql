-- =============================================================================
-- Customer Profitability & Marketing ROI Analytics
-- 01_schema.sql : Integrated Marketing Spend & Customer Billing Schema
-- =============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_customer_billing;
DROP TABLE IF EXISTS fact_marketing_spend;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_channel;

CREATE TABLE dim_channel (
    channel_id          INTEGER PRIMARY KEY,
    channel_name        TEXT UNIQUE NOT NULL,
    channel_type        TEXT NOT NULL          -- Paid, Organic, Earned, Partner
);

CREATE TABLE dim_customer (
    customer_id         INTEGER PRIMARY KEY,
    signup_date         TEXT NOT NULL,         -- YYYY-MM-01
    cohort_month        TEXT NOT NULL,         -- YYYY-MM
    segment             TEXT NOT NULL,         -- Enterprise, Mid-Market, SMB, Startup
    channel_id          INTEGER NOT NULL REFERENCES dim_channel(channel_id),
    monthly_price_usd   REAL NOT NULL,
    gross_margin_pct    REAL NOT NULL,
    churn_month         TEXT,                  -- YYYY-MM or NULL if still active
    is_active           INTEGER NOT NULL
);

CREATE TABLE fact_marketing_spend (
    spend_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    spend_month         TEXT NOT NULL,         -- YYYY-MM
    channel_id          INTEGER NOT NULL REFERENCES dim_channel(channel_id),
    segment             TEXT NOT NULL,
    spend_usd           REAL NOT NULL,
    impressions         INTEGER NOT NULL,
    clicks              INTEGER NOT NULL,
    leads               INTEGER NOT NULL
);

CREATE TABLE fact_customer_billing (
    billing_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id         INTEGER NOT NULL REFERENCES dim_customer(customer_id),
    billing_month       TEXT NOT NULL,         -- YYYY-MM
    month_offset        INTEGER NOT NULL,      -- 0 = signup month, 1, 2, ...
    revenue_usd         REAL NOT NULL,
    gross_profit_usd    REAL NOT NULL,
    support_cost_usd    REAL NOT NULL
);

CREATE INDEX idx_cust_cohort ON dim_customer(cohort_month);
CREATE INDEX idx_cust_seg ON dim_customer(segment);
CREATE INDEX idx_bill_cust ON fact_customer_billing(customer_id);
CREATE INDEX idx_bill_month ON fact_customer_billing(billing_month);
CREATE INDEX idx_spend_month ON fact_marketing_spend(spend_month);
