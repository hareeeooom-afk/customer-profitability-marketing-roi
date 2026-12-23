"""
Customer Profitability & Marketing ROI Analytics
generate_data.py : Generates realistic integrated marketing spend & customer
billing data (2024-2025 cohorts), populates SQLite DB, executes CAC/LTV and
cohort retention views, and exports Power BI star-schema CSVs.
"""

from pathlib import Path
import json
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
PBI_DIR = ROOT / "powerbi" / "star_schema"
DB_PATH = DATA_DIR / "customer_marketing.db"

SEED = 108
rng = np.random.default_rng(SEED)

CHANNELS = [
    (1, "Organic / SEO", "Organic", 0.22, 180.0, 0.022),
    (2, "Referral Program", "Earned", 0.14, 240.0, 0.019),
    (3, "Email Nurture", "Owned", 0.14, 190.0, 0.028),
    (4, "Partner Network", "Partner", 0.12, 520.0, 0.024),
    (5, "Paid Search (SEM)", "Paid", 0.22, 640.0, 0.036),
    (6, "Paid Social", "Paid", 0.16, 780.0, 0.068),
]

SEGMENTS = {
    "Enterprise": {"prob": 0.10, "arpu": (1400, 2200), "gm": 0.80, "churn_mult": 0.45, "support": 120.0},
    "Mid-Market": {"prob": 0.24, "arpu": (520, 880),   "gm": 0.76, "churn_mult": 0.75, "support": 65.0},
    "SMB":        {"prob": 0.42, "arpu": (180, 320),   "gm": 0.71, "churn_mult": 1.35, "support": 38.0},
    "Startup":    {"prob": 0.24, "arpu": (95, 165),    "gm": 0.68, "churn_mult": 1.75, "support": 28.0},
}


def add_months(ym: str, offset: int) -> str:
    y, m = map(int, ym.split("-"))
    total = (y * 12 + (m - 1)) + offset
    return f"{total // 12:04d}-{(total % 12) + 1:02d}"


def build_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PBI_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript((SQL_DIR / "01_schema.sql").read_text(encoding="utf-8"))
    conn.executemany(
        "INSERT INTO dim_channel VALUES (?,?,?)",
        [(c[0], c[1], c[2]) for c in CHANNELS],
    )

    cohorts = [f"{y}-{m:02d}" for y in (2024, 2025) for m in range(1, 13)]
    end_month = "2025-12"
    seg_names = list(SEGMENTS.keys())
    seg_probs = [SEGMENTS[s]["prob"] for s in seg_names]
    ch_probs = [c[3] for c in CHANNELS]

    cust_rows = []
    spend_rows = []
    bill_rows = []
    cid = 1

    for c_idx, cohort in enumerate(cohorts):
        # Gradually growing cohort acquisition (160 -> 260 customers/month)
        n_acq = int(160 + c_idx * 4.2 + rng.integers(-12, 15))
        cohort_ch_counts = {(ch[0], seg): 0 for ch in CHANNELS for seg in seg_names}

        for _ in range(n_acq):
            ch_i = int(rng.choice(len(CHANNELS), p=ch_probs))
            ch_id, ch_name, _, _, target_cac, base_churn = CHANNELS[ch_i]
            seg = seg_names[int(rng.choice(len(seg_names), p=seg_probs))]
            sp = SEGMENTS[seg]
            cohort_ch_counts[(ch_id, seg)] += 1

            arpu = round(float(rng.uniform(*sp["arpu"])), 2)
            gm = round(sp["gm"] + float(rng.normal(0, 0.02)), 4)
            monthly_p_churn = min(0.18, max(0.008, base_churn * sp["churn_mult"]))

            max_offset = 23 - c_idx
            churn_month = None
            is_active = 1
            active_until = max_offset

            for off in range(1, max_offset + 1):
                if rng.random() < monthly_p_churn:
                    churn_month = add_months(cohort, off)
                    is_active = 0
                    active_until = off - 1
                    break

            cust_rows.append((
                cid, f"{cohort}-01", cohort, seg, ch_id, arpu, gm, churn_month, is_active
            ))

            for off in range(0, active_until + 1):
                b_month = add_months(cohort, off)
                if b_month > end_month:
                    break
                # Slight expansion for Enterprise/Mid-Market over tenure
                exp_mult = 1.0 + (0.012 * off if seg in ("Enterprise", "Mid-Market") else 0.0)
                rev = round(arpu * exp_mult, 2)
                gp = round(rev * gm, 2)
                supp = round(sp["support"] * float(rng.uniform(0.8, 1.2)), 2)
                bill_rows.append((cid, b_month, off, rev, gp, supp))

            cid += 1

        # Marketing spend matched to channel CAC profile + realistic variance
        for ch_id, _, _, _, target_cac, _ in CHANNELS:
            for seg in seg_names:
                cnt = cohort_ch_counts[(ch_id, seg)]
                if cnt == 0:
                    continue
                seg_cac_mult = {"Enterprise": 2.4, "Mid-Market": 1.4, "SMB": 0.85, "Startup": 0.65}[seg]
                spend = round(cnt * target_cac * seg_cac_mult * float(rng.uniform(0.90, 1.12)), 2)
                leads = int(cnt * rng.uniform(5.5, 9.0))
                clicks = int(leads * rng.uniform(6.0, 12.0))
                imps = int(clicks * rng.uniform(18.0, 35.0))
                spend_rows.append((cohort, ch_id, seg, spend, imps, clicks, leads))

    conn.executemany("INSERT INTO dim_customer VALUES (?,?,?,?,?,?,?,?,?)", cust_rows)
    conn.executemany(
        "INSERT INTO fact_marketing_spend (spend_month, channel_id, segment, spend_usd, impressions, clicks, leads) VALUES (?,?,?,?,?,?,?)",
        spend_rows,
    )
    conn.executemany(
        "INSERT INTO fact_customer_billing (customer_id, billing_month, month_offset, revenue_usd, gross_profit_usd, support_cost_usd) VALUES (?,?,?,?,?,?)",
        bill_rows,
    )
    conn.executescript((SQL_DIR / "02_cac_ltv_and_cohorts.sql").read_text(encoding="utf-8"))
    conn.commit()

    # Export CSVs for Power BI & Excel
    for tbl in ("dim_channel", "dim_customer", "fact_marketing_spend", "fact_customer_billing"):
        pd.read_sql_query(f"SELECT * FROM {tbl}", conn).to_csv(PBI_DIR / f"{tbl}.csv", index=False)

    ch_df = pd.read_sql_query("SELECT * FROM vw_channel_unit_economics", conn)
    seg_df = pd.read_sql_query("SELECT * FROM vw_segment_profitability", conn)
    coh_df = pd.read_sql_query("SELECT * FROM vw_cohort_retention_matrix", conn)
    nrr_df = pd.read_sql_query("SELECT * FROM vw_cohort_revenue_nrr", conn)

    ch_df.to_csv(DATA_DIR / "channel_unit_economics.csv", index=False)
    seg_df.to_csv(DATA_DIR / "segment_profitability.csv", index=False)
    coh_df.to_csv(DATA_DIR / "cohort_retention_matrix.csv", index=False)
    nrr_df.to_csv(DATA_DIR / "cohort_revenue_nrr.csv", index=False)

    summary = {
        "customers_total": len(cust_rows),
        "billing_rows": len(bill_rows),
        "spend_rows": len(spend_rows),
        "best_channel": ch_df.iloc[0]["channel_name"],
        "best_ltv_cac": float(ch_df.iloc[0]["ltv_to_cac_ratio"]),
        "highest_churn_segment": seg_df.sort_values("logo_churn_pct", ascending=False).iloc[0]["segment"],
    }
    (DATA_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    conn.close()
    print(f"[OK] Built {DB_PATH} ({len(cust_rows):,} customers | {len(bill_rows):,} billing rows)")
    print("\n--- Channel Unit Economics (CAC / LTV / ROI) ---")
    print(ch_df[["channel_name", "cac_usd", "ltv_usd", "ltv_to_cac_ratio", "cac_payback_months", "marketing_roi_pct"]].to_string(index=False))
    print("\n--- Segment Profitability ---")
    print(seg_df[["segment", "total_customers", "logo_churn_pct", "avg_arpu_usd", "net_profit_usd", "net_profit_margin_pct"]].to_string(index=False))


if __name__ == "__main__":
    build_db()
