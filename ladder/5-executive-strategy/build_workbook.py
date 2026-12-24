"""Build board-model.xlsx: the central five-year plan in live formulas, so directors can move the levers."""
import pathlib

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L

import strategy as st
from strategy import cap, study

HERE = pathlib.Path(__file__).resolve().parent
HEAD, INPUT, BOLD = PatternFill("solid", fgColor="DCE6F1"), PatternFill("solid", fgColor="FFF2CC"), Font(bold=True)


def title(s, text, note):
    s["A1"], s["A2"] = text, note
    s["A1"].font = Font(bold=True, size=14)


def header(s, row, values):
    for j, v in enumerate(values, 1):
        c = s.cell(row, j, v)
        c.font, c.fill = BOLD, HEAD


def main():
    p = pd.read_csv(HERE.parent / "data" / "schedule_p.csv.gz")
    patterns, formula = st.payment_patterns(p), st.CapitalFormula()
    econ, _ = st.scenarios(np.random.default_rng(2026))
    i = formula.inputs
    new, old = i[i.risk == "Premium"].reset_index(), i[i.risk == "Reserve"].reset_index()
    wb = Workbook()

    s = wb.active
    s.title = "Levers"
    title(s, "Five-year plan: levers", "Yellow cells are inputs. US$ thousands. Central case only: the risk results come from strategy.py.")
    header(s, 4, ["Line", "Premium 2007", "Loss ratio", "Growth a year", "Reserves at end 2007"])
    for k, line in enumerate(st.LINES):
        r = 5 + k
        for j, v in enumerate([study.LINES[line], float(new.premium[k]), float(new.loss_ratio[k]), .03, float(old["mean"][k])], 1):
            s.cell(r, j, v)
        s[f"D{r}"].fill = s[f"C{r}"].fill = INPUT
        s[f"B{r}"].number_format = s[f"E{r}"].number_format = "#,##0"
        s[f"C{r}"].number_format = s[f"D{r}"].number_format = "0.0%"
    mean = econ.mean(axis=(0, 1))
    ret = float(cap.EQUITY_SHARE * mean[0] + (1 - cap.EQUITY_SHARE) * mean[1])
    for r, (label, v, f) in enumerate([
            ("Loss ratio stress (points)", 0.0, "0.0%"), ("Expense ratio", cap.EXPENSE_RATIO, "0.0%"),
            ("Investment return", ret, "0.00%"), ("Tax rate", st.TAX, "0%"), ("Target capital cover", st.TARGET_COVER, "0%"),
            ("Assets at end 2007", float(formula.base["Assets held (assumed)"]), "#,##0"),
            ("Discount rate", st.RISK_FREE + cap.COST_OF_CAPITAL, "0.0%")], 12):
        s.cell(r, 1, label)
        c = s.cell(r, 2, v)
        c.fill, c.number_format = INPUT, f
    s["A20"] = "To stop writing a line, set its growth to -100%. Extra claims from growing fast are not in this sheet."

    b = wb.create_sheet("Runoff")
    title(b, "Reserves still unpaid", "Share of each year's claims unpaid at the end of development years 1 to 5, and the 2007 reserve run-off.")
    header(b, 4, ["Line", *[f"Year {t}" for t in range(1, 6)], None, *[str(2007 + t) for t in range(6)]])
    for k, line in enumerate(st.LINES):
        share, latest = patterns[line]
        unpaid = 1 - np.cumsum(share)
        by_age = np.array([latest[9 - a] * unpaid[a] / (1 - unpaid[a]) for a in range(10)])
        path = [sum(by_age[a] * unpaid[min(a + t, 10)] / unpaid[a] for a in range(10) if unpaid[a] > 0) for t in range(6)]
        b.cell(5 + k, 1, study.LINES[line])
        for t in range(5):
            b.cell(5 + k, 2 + t, float(unpaid[t])).number_format = "0.0%"
        for t in range(6):
            b.cell(5 + k, 8 + t, float(path[t] / path[0])).number_format = "0.0%"

    c = wb.create_sheet("Capital")
    title(c, "Required capital (square-root formula calibrated in Level 4)", "Volume x factor for each risk, combined through the correlation matrix.")
    header(c, 4, ["Risk", "Factor", *range(2008, 2013), None, "Correlations"])
    names = [f"{study.LINES[l]}: {r.lower()}" for l, r in zip(i.line, i.risk)] + ["Market"]
    for k, n in enumerate(names):
        r = 5 + k
        c.cell(r, 1, n)
        c.cell(r, 2, float(formula.factor[k] * formula.scale)).number_format = "0.000"
        for t in range(5):
            col = L(3 + t)
            src = (f"Plan!{L(2+t)}{5+k}" if k < 5 else f"Plan!{L(2+t)}{29+k-5}" if k < 10 else f"Plan!{L(2+t)}20")
            c[f"{col}{r}"] = f"=$B{r}*{src}"
            c[f"{col}{r}"].number_format = "#,##0"
        for j in range(11):
            c.cell(r, 9 + j, float(formula.corr[k, j])).number_format = "0.00"
    c["A17"] = "Required capital"
    for t in range(5):
        col = L(3 + t)
        c[f"{col}17"] = f"=SQRT(SUMPRODUCT(MMULT($I$5:$S$15,{col}5:{col}15),{col}5:{col}15))"
        c[f"{col}17"].number_format = "#,##0"

    s = wb.create_sheet("Plan", 1)
    title(s, "Five-year plan: results", "Central case, undiscounted reserves. Labels follow the IFRS 17 split of service and finance results.")
    header(s, 4, ["Insurance revenue", *range(2008, 2013)])
    for t in range(5):
        col, prev = L(2 + t), L(1 + t)
        for k in range(5):
            s[f"A{5+k}"] = study.LINES[st.LINES[k]]
            s[f"{col}{5+k}"] = f"=Levers!$B{5+k}*(1+Levers!$D{5+k})" if t == 0 else f"={prev}{5+k}*(1+Levers!$D{5+k})"
            # Reserve = 2007 run-off plus the unpaid part of each new year's claims
            cohorts = "+".join(f"{L(2+h)}{5+k}*Runoff!${L(2+t-h)}${5+k}" for h in range(t + 1))
            s[f"A{29+k}"] = study.LINES[st.LINES[k]]
            s[f"{col}{29+k}"] = (f"=Levers!$E{5+k}*Runoff!{L(9+t)}{5+k}"
                                 f"+(Levers!$C{5+k}+Levers!$B$12)*({cohorts})")
        s[f"{col}10"] = f"=SUM({col}5:{col}9)"
        s[f"{col}11"] = f"=-SUMPRODUCT({col}5:{col}9,Levers!$C$5:$C$9+Levers!$B$12)"
        s[f"{col}12"] = f"=-{col}10*Levers!$B$13"
        s[f"{col}13"] = f"=SUM({col}10:{col}12)"
        s[f"{col}14"] = f"={'Levers!$B$17' if t == 0 else prev + '23'}*Levers!$B$14"
        s[f"{col}15"] = f"=-({col}13+{col}14)*Levers!$B$15"
        s[f"{col}16"] = f"=SUM({col}13:{col}15)"
        opening = "Levers!$B$17-SUM(Levers!$E$5:$E$9)" if t == 0 else f"{prev}24"
        s[f"{col}19"] = f"={opening}"
        s[f"{col}20"] = f"={col}19+{col}16+{col}34"
        s[f"{col}21"] = f"=Capital!{L(3+t)}17"
        s[f"{col}22"] = f"=MAX(0,{col}19+{col}16-Levers!$B$16*{col}21)"
        s[f"{col}23"] = f"={col}20-{col}22"
        s[f"{col}24"] = f"={col}23-{col}34"
        s[f"{col}25"] = f"={col}24/{col}21"
        s[f"{col}34"] = f"=SUM({col}29:{col}33)"
    labels = {10: "Total revenue", 11: "Claims", 12: "Expenses", 13: "Insurance service result", 14: "Investment return",
              15: "Tax", 16: "Profit after tax", 19: "Opening capital", 20: "Assets before dividend", 21: "Required capital",
              22: "Dividend", 23: "Closing assets", 24: "Closing capital", 25: "Capital cover", 34: "Total reserves",
              36: "Value of dividends and closing capital", 37: "Value added over opening capital"}
    for r, v in labels.items():
        s[f"A{r}"] = v
    header(s, 18, ["Balance sheet and capital", *range(2008, 2013)])
    header(s, 28, ["Reserves", *range(2008, 2013)])
    s["B36"] = "=NPV(Levers!$B$18,B22:F22)+F24/(1+Levers!$B$18)^5"
    s["B37"] = "=B36-B19"
    for row in s.iter_rows(min_row=5, max_row=37, min_col=2, max_col=6):
        for x in row:
            if x.row not in (18, 28):
                x.number_format = "0%" if x.row == 25 else "#,##0;[Red]-#,##0"
    for r in (10, 13, 16, 24, 25, 34, 36, 37):
        for x in s[r]:
            x.font = BOLD
    for sheet in wb:
        sheet.column_dimensions["A"].width = 38
        for j in range(2, 20):
            sheet.column_dimensions[L(j)].width = 14
        sheet.freeze_panes = "B5"
    wb.save(HERE / "board-model.xlsx")


if __name__ == "__main__":
    main()
