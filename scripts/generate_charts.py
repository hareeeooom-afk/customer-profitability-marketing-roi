"""
Customer Profitability & Marketing ROI Analytics
generate_charts.py : High-DPI visualization PNG for README.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS = ROOT / "assets"

NAVY = "#1E3A5F"
BLUE = "#0EA5E9"
GREEN = "#10B981"
RED = "#EF4444"
AMBER = "#F59E0B"


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    ch = pd.read_csv(DATA_DIR / "channel_unit_economics.csv")
    seg = pd.read_csv(DATA_DIR / "segment_profitability.csv")
    coh = pd.read_csv(DATA_DIR / "cohort_retention_matrix.csv")

    fig, axes = plt.subplots(2, 2, figsize=(14, 9), dpi=160)
    fig.patch.set_facecolor("#F8FAFC")
    fig.suptitle("Customer Profitability, Cohort Retention & Marketing ROI Analytics",
                 fontsize=14.5, fontweight="bold", color=NAVY, y=0.97)

    # Panel 1: LTV:CAC by Channel
    ax = axes[0, 0]
    cols = [GREEN if v >= 3 else (AMBER if v >= 2 else RED) for v in ch["ltv_to_cac_ratio"]]
    ax.barh(ch["channel_name"], ch["ltv_to_cac_ratio"], color=cols)
    ax.axvline(3.0, color=NAVY, linestyle="--", linewidth=1.2, label="3.0x Target Benchmark")
    ax.set_title("LTV : CAC Ratio by Acquisition Channel", fontweight="bold", color=NAVY)
    ax.invert_yaxis()
    ax.legend(frameon=False, fontsize=8.5)
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel 2: Cohort Retention Heatmap (first 12 mature cohorts)
    ax = axes[0, 1]
    piv = coh.pivot(index="cohort_month", columns="month_offset", values="retention_rate").iloc[:12]
    im = ax.imshow(piv.values * 100, cmap="RdYlGn", aspect="auto", vmin=35, vmax=100)
    ax.set_xticks(range(12))
    ax.set_xticklabels([f"M{i}" for i in range(12)], fontsize=8)
    ax.set_yticks(range(len(piv)))
    ax.set_yticklabels(piv.index, fontsize=8)
    ax.set_title("Cohort Logo Retention Heatmap (%)", fontweight="bold", color=NAVY)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    # Panel 3: Net Profit by Segment
    ax = axes[1, 0]
    sc = [GREEN if v >= 0 else RED for v in seg["net_profit_usd"]]
    ax.bar(seg["segment"], seg["net_profit_usd"] / 1e6, color=sc)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.1f}M"))
    ax.set_title("Net Contribution Profit by Customer Segment", fontweight="bold", color=NAVY)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 4: Logo Churn % vs ARPU
    ax = axes[1, 1]
    ax.bar(seg["segment"], seg["logo_churn_pct"] * 100, color=AMBER)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("Customer Logo Churn Rate by Segment", fontweight="bold", color=NAVY)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    out = ASSETS / "customer_roi_dashboard.png"
    plt.savefig(out, dpi=160)
    plt.close()
    print(f"[OK] Generated chart: {out}")


if __name__ == "__main__":
    main()
