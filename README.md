# Customer Profitability & Marketing ROI Analytics

An analytics suite built with **SQL**, **Power BI (DAX)**, and **Excel** to analyze **Customer Acquisition Cost (CAC)**, **Lifetime Value (LTV)**, **monthly cohort retention**, and **marketing budget reallocation**.

![Customer Profitability & ROI Dashboard](assets/customer_roi_dashboard.png)

## Key Highlights
- **SQL Unit Economics & Cohort Pipeline (`sql/`)**: Joins integrated marketing spend with monthly customer billing to calculate channel-level `CAC`, `ARPU`, `Gross-Margin LTV`, `LTV:CAC`, `Payback Months`, `Net Contribution`, and `Marketing ROI %`, plus logo and dollar retention (NRR) cohort matrices.
- **Excel Cohort & Budget Optimization Model (`excel/Customer_Profitability_Cohort_Model.xlsx`)**:
  - Live `CAC_LTV_Analysis` table with dynamic ratio formulas
  - Automated **Cohort Retention Heatmap** (`M0`–`M11`) with Red-Yellow-Green conditional formatting
  - **Segment Profitability** identifying high-churn segments (`Startup` & `SMB`)
  - Interactive **Budget Optimization Simulator** quantifying ROI uplift from shifting budget out of low-ROI Paid Social toward Organic/SEO & Referral
- **Power BI Package (`powerbi/`)**: DAX measures library (`dax_measures.dax`), star-schema CSVs (`star_schema/`), and data model documentation (`data_model.md`).
- **Interactive HTML Dashboard (`dashboard/index.html`)**: Browser-based heatmap and channel profitability view.

## Quick Start
```bash
pip install pandas numpy openpyxl matplotlib
python scripts/generate_data.py
python scripts/build_excel.py
python scripts/generate_charts.py
python scripts/build_dashboard.py
```

## Author
**Anadisatyam Hari Om** — [anadisat@gmail.com](mailto:anadisat@gmail.com)
