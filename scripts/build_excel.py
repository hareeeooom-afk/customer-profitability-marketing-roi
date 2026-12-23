"""
Customer Profitability & Marketing ROI Analytics
build_excel.py : Builds executive workbook with CAC/LTV analysis, automated
Cohort Retention Heatmap Matrix, Segment Profitability, and Budget Reallocation
ROI Optimization simulator.
"""

from pathlib import Path
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.chart import BarChart, Reference

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_XLSX = ROOT / "excel" / "Customer_Profitability_Cohort_Model.xlsx"

NAVY = "1E3A5F"
BLUE = "0EA5E9"
GREEN = "10B981"
SLATE = "334155"
WHITE = "FFFFFF"
BORDER_C = "CBD5E1"
LIGHT = "F1F5F9"
INPUT_FILL = PatternFill("solid", fgColor="FEF9C3")

THIN = Border(
    left=Side(style="thin", color=BORDER_C), right=Side(style="thin", color=BORDER_C),
    top=Side(style="thin", color=BORDER_C), bottom=Side(style="thin", color=BORDER_C),
)
HDR_FILL = PatternFill("solid", fgColor=NAVY)
CARD_FILL = PatternFill("solid", fgColor="EFF6FF")

CURR = '$#,##0;($#,##0);"-"'
PCT = '0.0%'
RATIO = '0.00"x"'


def hdr(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row, c)
        cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
        cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN
    ws.row_dimensions[row].height = 26


def title_bar(ws, t, s, max_col=10):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    ws.cell(1, 1, t).font = Font(name="Calibri", size=16, bold=True, color=NAVY)
    ws.cell(2, 1, s).font = Font(name="Calibri", size=10, italic=True, color=SLATE)
    ws.row_dimensions[1].height = 28


def auto_fit(ws, min_w=10, max_w=28):
    for col in ws.columns:
        cl = get_column_letter(col[0].column)
        best = min_w
        for cell in col:
            if cell.value is None or (isinstance(cell.value, str) and cell.value.startswith("=")):
                continue
            best = max(best, len(str(cell.value)) + 3)
        ws.column_dimensions[cl].width = min(best, max_w)


def main():
    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    ch_df = pd.read_csv(DATA_DIR / "channel_unit_economics.csv")
    seg_df = pd.read_csv(DATA_DIR / "segment_profitability.csv")
    coh_df = pd.read_csv(DATA_DIR / "cohort_retention_matrix.csv")

    wb = openpyxl.Workbook()

    # 1. Executive_Summary
    ws_e = wb.active
    ws_e.title = "Executive_Summary"
    ws_e.views.sheetView[0].showGridLines = False
    title_bar(ws_e, "Customer Profitability & Marketing ROI Analytics",
              "CAC / LTV Unit Economics, Cohort Retention Heatmap & Budget Reallocation Model", max_col=10)

    kpis = [
        ("TOTAL CUSTOMERS", "=SUM(CAC_LTV_Analysis!C6:C11)", '#,##0', 1),
        ("BLENDED CAC", "=SUM(CAC_LTV_Analysis!D6:D11)/SUM(CAC_LTV_Analysis!C6:C11)", CURR, 3),
        ("AVG LTV : CAC", "=AVERAGE(CAC_LTV_Analysis!I6:I11)", RATIO, 5),
        ("TOTAL MKT SPEND", "=SUM(CAC_LTV_Analysis!D6:D11)", '$#,##0.0,,"M"', 7),
        ("PROJ. ROI UPLIFT", "=Budget_Optimization!F13-Budget_Optimization!E13", '+0.0%;-0.0%;0.0%', 9),
    ]
    for lbl, fm, fmt, cs in kpis:
        ws_e.merge_cells(start_row=4, start_column=cs, end_row=4, end_column=cs + 1)
        ws_e.merge_cells(start_row=5, start_column=cs, end_row=5, end_column=cs + 1)
        lc = ws_e.cell(4, cs, lbl)
        lc.font = Font(size=9, bold=True, color=SLATE)
        lc.fill = CARD_FILL
        lc.alignment = Alignment(horizontal="center", vertical="center")
        vc = ws_e.cell(5, cs, fm)
        vc.font = Font(size=18, bold=True, color=NAVY)
        vc.fill = CARD_FILL
        vc.number_format = fmt
        vc.alignment = Alignment(horizontal="center", vertical="center")
        for cc in (cs, cs + 1):
            ws_e.cell(4, cc).border = Border(top=Side(style="medium", color=NAVY), left=Side(style="thin", color=BORDER_C), right=Side(style="thin", color=BORDER_C))
            ws_e.cell(5, cc).border = Border(bottom=Side(style="thin", color=BORDER_C), left=Side(style="thin", color=BORDER_C), right=Side(style="thin", color=BORDER_C))
    ws_e.row_dimensions[5].height = 34

    # 2. CAC_LTV_Analysis
    ws_c = wb.create_sheet("CAC_LTV_Analysis")
    title_bar(ws_c, "Acquisition Channel Unit Economics (CAC vs. LTV)", "Integrated marketing spend & billing metrics via SQL", max_col=12)
    ch_hdrs = ["Channel", "Type", "Customers", "Mkt Spend", "CAC ($)", "ARPU ($)", "GM %", "LTV ($)", "LTV:CAC", "Payback (Mo)", "Net Contrib.", "ROI %"]
    for c, h in enumerate(ch_hdrs, 1):
        ws_c.cell(5, c, h)
    hdr(ws_c, 5, len(ch_hdrs))

    for i, r in ch_df.iterrows():
        rr = 6 + i
        ws_c.cell(rr, 1, r["channel_name"])
        ws_c.cell(rr, 2, r["channel_type"]).alignment = Alignment(horizontal="center")
        ws_c.cell(rr, 3, int(r["customers_acquired"])).number_format = '#,##0'
        ws_c.cell(rr, 4, float(r["total_marketing_spend"])).number_format = CURR
        ws_c.cell(rr, 5, f"=IFERROR(D{rr}/C{rr},0)").number_format = CURR
        ws_c.cell(rr, 6, float(r["arpu_usd"])).number_format = CURR
        ws_c.cell(rr, 7, float(r["gross_margin_pct"])).number_format = PCT
        ws_c.cell(rr, 8, float(r["ltv_usd"])).number_format = CURR
        ws_c.cell(rr, 9, f"=IFERROR(H{rr}/E{rr},0)").number_format = RATIO
        ws_c.cell(rr, 10, f"=IFERROR(E{rr}/(F{rr}*G{rr}),0)").number_format = '0.0'
        ws_c.cell(rr, 11, float(r["net_contribution_usd"])).number_format = CURR
        ws_c.cell(rr, 12, f"=IFERROR(K{rr}/D{rr},0)").number_format = PCT
        for cc in range(1, 13):
            ws_c.cell(rr, cc).border = THIN

    # Chart on Executive_Summary: LTV:CAC by Channel
    chart = BarChart()
    chart.type = "col"
    chart.title = "LTV : CAC Ratio by Acquisition Channel"
    chart.style = 10
    chart.add_data(Reference(ws_c, min_col=9, max_col=9, min_row=5, max_row=11), titles_from_data=True)
    chart.set_categories(Reference(ws_c, min_col=1, min_row=6, max_row=11))
    chart.series[0].graphicalProperties.solidFill = NAVY
    chart.width = 18
    chart.height = 10
    ws_e.add_chart(chart, "A8")

    # 3. Cohort_Retention_Matrix (Automated Heatmap)
    ws_coh = wb.create_sheet("Cohort_Retention_Matrix")
    title_bar(ws_coh, "Monthly Customer Cohort Retention Matrix", "Logo retention rates (Month 0 to Month 11) with conditional formatting heatmap", max_col=14)
    piv = coh_df.pivot(index="cohort_month", columns="month_offset", values="retention_rate")
    sizes = coh_df.groupby("cohort_month")["cohort_size"].first()
    ws_coh.cell(5, 1, "Cohort Month")
    ws_coh.cell(5, 2, "Cohort Size")
    for off in range(12):
        ws_coh.cell(5, 3 + off, f"M{off}")
    hdr(ws_coh, 5, 14)

    for i, cm in enumerate(piv.index):
        rr = 6 + i
        ws_coh.cell(rr, 1, cm).alignment = Alignment(horizontal="center")
        ws_coh.cell(rr, 2, int(sizes[cm])).number_format = '#,##0'
        for off in range(12):
            val = piv.loc[cm, off] if off in piv.columns else None
            cell = ws_coh.cell(rr, 3 + off)
            if pd.notna(val):
                cell.value = float(val)
                cell.number_format = PCT
                cell.alignment = Alignment(horizontal="center")
            cell.border = THIN
        ws_coh.cell(rr, 1).border = THIN
        ws_coh.cell(rr, 2).border = THIN

    # Heatmap conditional formatting (Red -> Yellow -> Green)
    ws_coh.conditional_formatting.add(
        f"D6:N{5 + len(piv)}",
        ColorScaleRule(start_type="num", start_value=0.35, start_color="F87171",
                       mid_type="num", mid_value=0.70, mid_color="FDE047",
                       end_type="num", end_value=1.00, end_color="4ADE80")
    )

    # 4. Segment_Profitability
    ws_seg = wb.create_sheet("Segment_Profitability")
    title_bar(ws_seg, "Customer Segment Profitability & Churn Analysis", "Identifying high-churn segments to drive targeted retention", max_col=9)
    seg_hdrs = ["Segment", "Customers", "Churned", "Logo Churn %", "Mo. Churn %", "CAC ($)", "Avg ARPU", "Realized Rev", "Net Profit"]
    for c, h in enumerate(seg_hdrs, 1):
        ws_seg.cell(5, c, h)
    hdr(ws_seg, 5, 9)
    for i, r in seg_df.iterrows():
        rr = 6 + i
        ws_seg.cell(rr, 1, r["segment"])
        ws_seg.cell(rr, 2, int(r["total_customers"])).number_format = '#,##0'
        ws_seg.cell(rr, 3, int(r["churned_customers"])).number_format = '#,##0'
        ws_seg.cell(rr, 4, f"=IFERROR(C{rr}/B{rr},0)").number_format = PCT
        ws_seg.cell(rr, 5, float(r["monthly_churn_rate"])).number_format = PCT
        ws_seg.cell(rr, 6, float(r["cac_usd"])).number_format = CURR
        ws_seg.cell(rr, 7, float(r["avg_arpu_usd"])).number_format = CURR
        ws_seg.cell(rr, 8, float(r["realized_revenue"])).number_format = CURR
        ws_seg.cell(rr, 9, float(r["net_profit_usd"])).number_format = CURR
        for cc in range(1, 10):
            ws_seg.cell(rr, cc).border = THIN

    # Segment chart on Executive_Summary
    ch2 = BarChart()
    ch2.title = "Net Profit by Customer Segment ($)"
    ch2.style = 10
    ch2.add_data(Reference(ws_seg, min_col=9, max_col=9, min_row=5, max_row=9), titles_from_data=True)
    ch2.set_categories(Reference(ws_seg, min_col=1, min_row=6, max_row=9))
    ch2.series[0].graphicalProperties.solidFill = GREEN
    ch2.width = 14
    ch2.height = 10
    ws_e.add_chart(ch2, "G8")

    # 5. Budget_Optimization (Shift spend from low-ROI Paid Social to high-ROI Organic/Referral)
    ws_opt = wb.create_sheet("Budget_Optimization")
    title_bar(ws_opt, "Marketing Budget Reallocation Simulator", "Shift spend from high-CAC/high-churn channels to top LTV:CAC channels", max_col=7)
    opt_hdrs = ["Channel", "Current Spend", "Recommended Share", "Optimized Spend", "Current ROI %", "Optimized Contrib.", "Uplift ($)"]
    for c, h in enumerate(opt_hdrs, 1):
        ws_opt.cell(5, c, h)
    hdr(ws_opt, 5, 7)

    # Recommended weights shifting away from Paid Social toward top ROI channels
    rec_weights = {
        "Organic / SEO": 0.24,
        "Referral Program": 0.20,
        "Email Nurture": 0.16,
        "Partner Network": 0.15,
        "Paid Search (SEM)": 0.18,
        "Paid Social": 0.07,
    }
    for i, r in ch_df.iterrows():
        rr = 6 + i
        name = r["channel_name"]
        ws_opt.cell(rr, 1, name)
        ws_opt.cell(rr, 2, float(r["total_marketing_spend"])).number_format = CURR
        wc = ws_opt.cell(rr, 3, rec_weights.get(name, 1 / len(ch_df)))
        wc.number_format = PCT
        wc.fill = INPUT_FILL
        wc.font = Font(bold=True, color="0000FF")
        ws_opt.cell(rr, 4, f"=SUM($B$6:$B$11)*C{rr}").number_format = CURR
        ws_opt.cell(rr, 5, float(r["marketing_roi_pct"])).number_format = PCT
        ws_opt.cell(rr, 6, f"=D{rr}*E{rr}").number_format = CURR
        ws_opt.cell(rr, 7, f"=F{rr}-(B{rr}*E{rr})").number_format = CURR
        for cc in range(1, 8):
            ws_opt.cell(rr, cc).border = THIN

    # Totals row
    ws_opt.cell(13, 1, "TOTAL / BLENDED").font = Font(bold=True)
    ws_opt.cell(13, 2, "=SUM(B6:B11)").number_format = CURR
    ws_opt.cell(13, 3, "=SUM(C6:C11)").number_format = PCT
    ws_opt.cell(13, 4, "=SUM(D6:D11)").number_format = CURR
    ws_opt.cell(13, 5, "=SUMPRODUCT(B6:B11,E6:E11)/B13").number_format = PCT
    ws_opt.cell(13, 6, "=SUM(F6:F11)/D13").number_format = PCT
    ws_opt.cell(13, 7, "=SUM(G6:G11)").number_format = CURR
    for cc in range(1, 8):
        ws_opt.cell(13, cc).fill = PatternFill("solid", fgColor=LIGHT)
        ws_opt.cell(13, cc).font = Font(bold=True)
        ws_opt.cell(13, cc).border = THIN

    for ws in wb.worksheets:
        auto_fit(ws)
    for cc in range(1, 11):
        ws_e.column_dimensions[get_column_letter(cc)].width = 16

    wb.save(OUT_XLSX)
    print(f"[OK] Saved Excel cohort & ROI model: {OUT_XLSX}")


if __name__ == "__main__":
    main()
