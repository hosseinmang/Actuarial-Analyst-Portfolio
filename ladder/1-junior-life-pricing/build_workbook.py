"""Build pricing.xlsx: the same term assurance as model.py, in live Excel formulas."""
import csv
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

import model

HERE = pathlib.Path(__file__).resolve().parent
INPUT, HEAD = PatternFill("solid", fgColor="FFF2CC"), PatternFill("solid", fgColor="DCE6F1")
BLUE, BOLD = Font(color="0000FF"), Font(bold=True)


def main():
    rows = list(csv.DictReader(open(model.DATA)))
    names = list(dict.fromkeys(r["table"] for r in rows))
    tables = {n: model.Table(n, rows) for n in names}
    wb = Workbook()

    s = wb.active
    s.title = "Pricing"
    s["A1"] = "Term assurance on South African assured-life mortality"
    s["A1"].font = Font(bold=True, size=14)
    s["A2"] = "Yellow cells are inputs. Everything else is a formula. Entry ages 20 to 60, terms 1 to 30."
    inputs = [("Mortality table", "SA85-90", "@"), ("Entry age", 35, "0"), ("Term (years)", model.TERM, "0"),
              ("Sum assured (R)", model.SUM_ASSURED, "#,##0"), ("Interest rate", model.INTEREST, "0.00%"),
              ("Initial expense (R)", model.INITIAL_EXPENSE, "#,##0"),
              ("Initial commission", model.INITIAL_COMMISSION, "0%"),
              ("Renewal expense (R a year)", model.RENEWAL_EXPENSE, "#,##0"),
              ("Renewal commission", model.RENEWAL_COMMISSION, "0%"), ("Mortality multiple", 1, "0%")]
    for i, (label, value, fmt) in enumerate(inputs, 4):
        s.cell(i, 1, label)
        c = s.cell(i, 2, value)
        c.fill, c.font, c.number_format = INPUT, BLUE, fmt
        c.alignment = Alignment(horizontal="right")
    lists = DataValidation(type="list", formula1='"' + ",".join(names) + '"', allow_blank=False)
    ages = DataValidation(type="whole", operator="between", formula1="20", formula2="60")
    terms = DataValidation(type="whole", operator="between", formula1="1", formula2="30")
    for dv, cell in ((lists, "B4"), (ages, "B5"), (terms, "B6")):
        dv.showErrorMessage = True
        s.add_data_validation(dv)
        dv.add(cell)

    outputs = [("EPV of R1 of death cover", "=SUM(H20:H49)", "0.000000"),
               ("EPV of R1 a year in advance", "=SUM(I20:I49)", "0.0000"),
               ("Net annual premium (R)", "=B7*E4/E5", "#,##0.00"),
               ("Gross annual premium (R)", "=(B7*E4+B9+B11*(E5-1))/(E5-B10-B12*(E5-1))", "#,##0.00"),
               ("Highest reserve (R)", "=MAX(J20:J49)", "#,##0.00"),
               ("Reserve at end of term (R)", "=INDEX(J20:J49,B6)", "#,##0.00"),
               ("Check: reserve returns to zero", '=IF(ABS(E9)<0.01,"OK","ERROR")', "@")]
    for i, (label, formula, fmt) in enumerate(outputs, 4):
        s.cell(i, 4, label)
        c = s.cell(i, 5, formula)
        c.number_format, c.font = fmt, BOLD

    heads = ["Policy year", "In force?", "Age at start", "Death rate q", "Alive at start", "Deaths",
             "Discount to year end", "PV of claims", "PV of premium units", "Reserve at year end (R)"]
    for j, h in enumerate(heads, 1):
        c = s.cell(19, j, h)
        c.fill, c.font, c.alignment = HEAD, BOLD, Alignment(wrap_text=True)
    for k in range(30):
        r = 20 + k
        s[f"A{r}"] = k + 1
        s[f"B{r}"] = f"=IF(A{r}<=$B$6,1,0)"
        s[f"C{r}"] = f"=$B$5+A{r}-1"
        # Years 1-3 read the select columns at entry age; later years read the ultimate column at attained age.
        s[f"D{r}"] = (f"=B{r}*$B$13*INDEX(Mortality!$C$2:$F$500,"
                      f"MATCH($B$4&\"|\"&IF(A{r}<=3,$B$5,C{r}),Mortality!$A$2:$A$500,0),MIN(A{r},4))")
        s[f"E{r}"] = "=1" if k == 0 else f"=E{r-1}-F{r-1}"
        s[f"F{r}"] = f"=E{r}*D{r}"
        s[f"G{r}"] = f"=(1+$B$8)^-A{r}"
        s[f"H{r}"] = f"=F{r}*G{r}"
        s[f"I{r}"] = f"=B{r}*E{r}*(1+$B$8)^-(A{r}-1)"
        opening = "0" if k == 0 else f"J{r-1}"
        s[f"J{r}"] = f"=IF(B{r}=1,(({opening}+$E$6)*(1+$B$8)-$B$7*D{r})/(1-D{r}),0)"
        for col, fmt in zip("DEFGHIJ", ["0.00000", "0.00000", "0.00000", "0.0000", "0.000000", "0.0000", "#,##0.00"]):
            s[f"{col}{r}"].number_format = fmt
    for col, w in zip("ABCDEFGHIJ", (28, 14, 12, 32, 16, 12, 14, 14, 14, 16)):
        s.column_dimensions[col].width = w
    s.freeze_panes = "A20"

    m = wb.create_sheet("Mortality")
    m.append(["Key", "Table", "Select year 1", "Select year 2", "Select year 3", "Ultimate", "Age"])
    for n, t in tables.items():
        for age in range(20, 91):
            m.append([f"{n}|{age}", n, *[t.select.get((age, d)) for d in range(3)], t.ultimate[age], age])
    for c in m[1]:
        c.font, c.fill = BOLD, HEAD
    for col, w in zip("ABCDEFG", (20, 16, 14, 14, 14, 12, 8)):
        m.column_dimensions[col].width = w
    m.freeze_panes = "C2"

    n = wb.create_sheet("Notes")
    for line in ["Source: Actuarial Society of South Africa tables, as published in the SOA table library (209, 210, 993-995).",
                 "Death rates are data. Interest, expenses, commission and sum assured are assumptions.",
                 "Reserves are net premium reserves rolled forward year by year.",
                 "Tables are 40 to 70 years old and exclude much of the population. Do not use for a live product."]:
        n.append([line])
    n.column_dimensions["A"].width = 110
    wb.save(HERE / "pricing.xlsx")


if __name__ == "__main__":
    main()
