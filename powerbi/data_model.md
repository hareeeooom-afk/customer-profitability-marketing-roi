# Power BI Data Model — Customer Profitability & Marketing ROI

```mermaid
erDiagram
    dim_channel ||--o{ dim_customer : "channel_id"
    dim_channel ||--o{ fact_marketing_spend : "channel_id"
    dim_customer ||--o{ fact_customer_billing : "customer_id"
```

## Recommended Power BI Report Pages
1. **Unit Economics Overview**: KPI cards (`CAC`, `LTV`, `LTV:CAC`, `Payback Months`, `Marketing ROI %`), Channel LTV vs. CAC scatter chart, Contribution Margin by Channel.
2. **Cohort Retention Heatmap**: Matrix (`cohort_month` rows × `month_offset` columns, values = `Cohort Retention %`) with Red-Yellow-Green conditional background scale.
3. **Segment Profitability & Budget Optimization**: Profit waterfall by segment (`Enterprise`, `Mid-Market`, `SMB`, `Startup`) and What-If parameter slider to simulate shifting Paid Social spend toward Organic/SEO & Referral.
