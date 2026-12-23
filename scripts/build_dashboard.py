"""
Customer Profitability & Marketing ROI Analytics
build_dashboard.py : Interactive HTML dashboard with cohort heatmap & ROI chart.
"""

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_HTML = ROOT / "dashboard" / "index.html"


def main():
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    ch = pd.read_csv(DATA_DIR / "channel_unit_economics.csv")
    seg = pd.read_csv(DATA_DIR / "segment_profitability.csv")
    coh = pd.read_csv(DATA_DIR / "cohort_retention_matrix.csv")
    piv = coh.pivot(index="cohort_month", columns="month_offset", values="retention_rate").iloc[:12]

    payload = {
        "ch": ch.to_dict(orient="records"),
        "seg": seg.to_dict(orient="records"),
        "coh_rows": [
            {"month": cm, "vals": [None if pd.isna(piv.loc[cm, o]) else round(float(piv.loc[cm, o])*100, 1) for o in range(12)]}
            for cm in piv.index
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Customer Profitability & Marketing ROI</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  :root {{ --navy:#1E3A5F; --green:#10B981; --bg:#F1F5F9; }}
  * {{ box-sizing:border-box; margin:0; padding:0; font-family:'Segoe UI',system-ui,sans-serif; }}
  body {{ background:var(--bg); padding:20px; color:#0F172A; }}
  .header {{ background:var(--navy); color:#fff; padding:18px 24px; border-radius:12px; margin-bottom:18px; }}
  .header h1 {{ font-size:20px; }} .header p {{ font-size:12px; opacity:.85; margin-top:3px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(420px,1fr)); gap:16px; margin-bottom:16px; }}
  .card {{ background:#fff; padding:18px; border-radius:10px; box-shadow:0 1px 4px rgba(15,23,42,.06); overflow-x:auto; }}
  .card h3 {{ font-size:14px; color:var(--navy); margin-bottom:12px; }}
  table {{ width:100%; border-collapse:collapse; font-size:12px; text-align:center; }}
  th {{ background:var(--navy); color:#fff; padding:7px; }}
  td {{ padding:6px; border:1px solid #fff; font-weight:600; }}
</style></head>
<body>
<div class="header">
  <h1>Customer Profitability &amp; Marketing ROI Analytics</h1>
  <p>SQL CAC/LTV Pipeline &bull; Automated Cohort Retention Heatmap &bull; Segment Profitability</p>
</div>
<div class="grid">
  <div class="card"><h3>LTV : CAC Ratio by Acquisition Channel</h3><canvas id="ltvChart"></canvas></div>
  <div class="card"><h3>Net Contribution Profit by Segment ($M)</h3><canvas id="segChart"></canvas></div>
</div>
<div class="card">
  <h3>Monthly Cohort Logo Retention Heatmap (2024 Cohorts, M0–M11)</h3>
  <table id="cohTbl"></table>
</div>
<script>
const D = {json.dumps(payload)};
new Chart(document.getElementById("ltvChart"), {{
  type:"bar",
  data:{{ labels:D.ch.map(x=>x.channel_name), datasets:[{{
    label:"LTV:CAC Ratio",
    data:D.ch.map(x=>x.ltv_to_cac_ratio),
    backgroundColor:D.ch.map(x=>x.ltv_to_cac_ratio>=3?"#10B981":(x.ltv_to_cac_ratio>=2?"#F59E0B":"#EF4444"))
  }}]}},
  options:{{indexAxis:"y", plugins:{{legend:{{display:false}}}}}}
}});
new Chart(document.getElementById("segChart"), {{
  type:"bar",
  data:{{ labels:D.seg.map(x=>x.segment), datasets:[{{
    label:"Net Profit ($M)",
    data:D.seg.map(x=>(x.net_profit_usd/1e6).toFixed(2)),
    backgroundColor:"#1E3A5F"
  }}]}},
  options:{{plugins:{{legend:{{display:false}}}}}}
}});
const colorFor = v => v===null?"#F8FAFC":`hsl(${{Math.max(0,Math.min(125,(v-35)*1.9))}},70%,75%)`;
let html = "<thead><tr><th>Cohort</th>" + Array.from({{length:12}},(_,i)=>`<th>M${{i}}</th>`).join("") + "</tr></thead><tbody>";
D.coh_rows.forEach(r => {{
  html += `<tr><th style="background:#334155">${{r.month}}</th>` + r.vals.map(v=>`<td style="background:${{colorFor(v)}}">${{v===null?"":v+"%"}}</td>`).join("") + "</tr>";
}});
document.getElementById("cohTbl").innerHTML = html + "</tbody>";
</script></body></html>"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[OK] Generated interactive dashboard: {OUT_HTML}")


if __name__ == "__main__":
    main()
