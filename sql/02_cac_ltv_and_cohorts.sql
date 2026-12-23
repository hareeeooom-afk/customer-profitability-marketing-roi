-- =============================================================================
-- Customer Profitability & Marketing ROI Analytics
-- 02_cac_ltv_and_cohorts.sql : CAC, LTV, Payback, Cohort Retention & ROI Views
-- =============================================================================

DROP VIEW IF EXISTS vw_channel_unit_economics;
DROP VIEW IF EXISTS vw_segment_profitability;
DROP VIEW IF EXISTS vw_cohort_retention_matrix;
DROP VIEW IF EXISTS vw_cohort_revenue_nrr;

-- 1. Channel-Level CAC, LTV, LTV:CAC, Payback Period & Marketing ROI
CREATE VIEW vw_channel_unit_economics AS
WITH spend_agg AS (
    SELECT channel_id, SUM(spend_usd) AS total_spend, SUM(leads) AS total_leads
    FROM fact_marketing_spend
    GROUP BY channel_id
),
cust_agg AS (
    SELECT
        channel_id,
        COUNT(*) AS customers_acquired,
        SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) AS churned_customers,
        AVG(monthly_price_usd) AS avg_arpu,
        AVG(gross_margin_pct) AS avg_gm_pct
    FROM dim_customer
    GROUP BY channel_id
),
bill_agg AS (
    SELECT
        c.channel_id,
        SUM(b.revenue_usd) AS total_revenue,
        SUM(b.gross_profit_usd) AS total_gross_profit,
        SUM(b.support_cost_usd) AS total_support_cost,
        COUNT(*) AS billed_customer_months
    FROM fact_customer_billing b
    INNER JOIN dim_customer c ON b.customer_id = c.customer_id
    GROUP BY c.channel_id
)
SELECT
    ch.channel_name,
    ch.channel_type,
    ca.customers_acquired,
    ROUND(sa.total_spend, 2) AS total_marketing_spend,
    ROUND(sa.total_spend / NULLIF(ca.customers_acquired, 0), 2) AS cac_usd,
    ROUND(ca.avg_arpu, 2) AS arpu_usd,
    ROUND(ca.avg_gm_pct, 4) AS gross_margin_pct,
    ROUND(CAST(ca.churned_customers AS REAL) / NULLIF(ba.billed_customer_months, 0), 4) AS monthly_churn_rate,
    -- Classic SaaS Gross-Margin LTV = (ARPU * GM%) / Monthly Churn Rate
    ROUND(
        (ca.avg_arpu * ca.avg_gm_pct) /
        NULLIF(MAX(CAST(ca.churned_customers AS REAL) / NULLIF(ba.billed_customer_months, 0), 0.008), 0),
        2
    ) AS ltv_usd,
    ROUND(
        ((ca.avg_arpu * ca.avg_gm_pct) /
         NULLIF(MAX(CAST(ca.churned_customers AS REAL) / NULLIF(ba.billed_customer_months, 0), 0.008), 0))
        / NULLIF(sa.total_spend / NULLIF(ca.customers_acquired, 0), 0),
        2
    ) AS ltv_to_cac_ratio,
    ROUND(
        (sa.total_spend / NULLIF(ca.customers_acquired, 0))
        / NULLIF(ca.avg_arpu * ca.avg_gm_pct, 0),
        1
    ) AS cac_payback_months,
    ROUND(ba.total_revenue, 2) AS realized_revenue,
    ROUND(ba.total_gross_profit - ba.total_support_cost - sa.total_spend, 2) AS net_contribution_usd,
    ROUND((ba.total_gross_profit - ba.total_support_cost - sa.total_spend) / NULLIF(sa.total_spend, 0), 4) AS marketing_roi_pct
FROM dim_channel ch
INNER JOIN spend_agg sa ON ch.channel_id = sa.channel_id
INNER JOIN cust_agg ca ON ch.channel_id = ca.channel_id
INNER JOIN bill_agg ba ON ch.channel_id = ba.channel_id
ORDER BY ltv_to_cac_ratio DESC;

-- 2. Segment Profitability & Churn Profiling
CREATE VIEW vw_segment_profitability AS
WITH spend_seg AS (
    SELECT segment, SUM(spend_usd) AS total_spend
    FROM fact_marketing_spend
    GROUP BY segment
),
cust_seg AS (
    SELECT
        segment,
        COUNT(*) AS total_customers,
        SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) AS churned_customers,
        AVG(monthly_price_usd) AS avg_arpu,
        AVG(gross_margin_pct) AS avg_gm
    FROM dim_customer
    GROUP BY segment
),
bill_seg AS (
    SELECT
        c.segment,
        SUM(b.revenue_usd) AS total_revenue,
        SUM(b.gross_profit_usd) AS total_gross_profit,
        SUM(b.support_cost_usd) AS total_support_cost,
        COUNT(*) AS customer_months
    FROM fact_customer_billing b
    INNER JOIN dim_customer c ON b.customer_id = c.customer_id
    GROUP BY c.segment
)
SELECT
    cs.segment,
    cs.total_customers,
    cs.churned_customers,
    ROUND(CAST(cs.churned_customers AS REAL) / NULLIF(cs.total_customers, 0), 4) AS logo_churn_pct,
    ROUND(CAST(cs.churned_customers AS REAL) / NULLIF(bs.customer_months, 0), 4) AS monthly_churn_rate,
    ROUND(ss.total_spend / NULLIF(cs.total_customers, 0), 2) AS cac_usd,
    ROUND(cs.avg_arpu, 2) AS avg_arpu_usd,
    ROUND(bs.total_revenue, 2) AS realized_revenue,
    ROUND(bs.total_gross_profit - bs.total_support_cost - ss.total_spend, 2) AS net_profit_usd,
    ROUND((bs.total_gross_profit - bs.total_support_cost - ss.total_spend) / NULLIF(bs.total_revenue, 0), 4) AS net_profit_margin_pct
FROM cust_seg cs
INNER JOIN spend_seg ss ON cs.segment = ss.segment
INNER JOIN bill_seg bs ON cs.segment = bs.segment
ORDER BY net_profit_usd DESC;

-- 3. Monthly Cohort Logo Retention Matrix
CREATE VIEW vw_cohort_retention_matrix AS
WITH cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM dim_customer
    GROUP BY cohort_month
),
active_counts AS (
    SELECT
        c.cohort_month,
        b.month_offset,
        COUNT(DISTINCT b.customer_id) AS active_customers,
        ROUND(SUM(b.revenue_usd), 2) AS cohort_revenue
    FROM fact_customer_billing b
    INNER JOIN dim_customer c ON b.customer_id = c.customer_id
    WHERE b.month_offset <= 11
    GROUP BY c.cohort_month, b.month_offset
)
SELECT
    a.cohort_month,
    cs.cohort_size,
    a.month_offset,
    a.active_customers,
    ROUND(CAST(a.active_customers AS REAL) / NULLIF(cs.cohort_size, 0), 4) AS retention_rate,
    a.cohort_revenue
FROM active_counts a
INNER JOIN cohort_sizes cs ON a.cohort_month = cs.cohort_month
ORDER BY a.cohort_month, a.month_offset;

-- 4. Cohort Revenue Retention (Dollar Retention vs Month 0)
CREATE VIEW vw_cohort_revenue_nrr AS
WITH m0_rev AS (
    SELECT cohort_month, cohort_revenue AS base_m0_rev
    FROM vw_cohort_retention_matrix
    WHERE month_offset = 0
)
SELECT
    r.cohort_month,
    r.month_offset,
    r.cohort_revenue,
    m.base_m0_rev,
    ROUND(r.cohort_revenue / NULLIF(m.base_m0_rev, 0), 4) AS nrr_pct
FROM vw_cohort_retention_matrix r
INNER JOIN m0_rev m ON r.cohort_month = m.cohort_month
ORDER BY r.cohort_month, r.month_offset;
