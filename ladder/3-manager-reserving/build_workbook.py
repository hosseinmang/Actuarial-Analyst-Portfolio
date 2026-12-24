"""Build reserving.xlsx: paid triangles for the case insurer with a live-formula chain ladder."""
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
import pandas as pd

import reserving as rv
import study

HERE = pathlib.Path(__file__).resolve().parent
HEAD, INPUT, BOLD = PatternFill("solid", fgColor="DCE6F1"), PatternFill("solid", fgColor="FFF2CC"), Font(bold=True)


def main():
    p = pd.read_csv(HERE.parent / "data" / "schedule_p.csv.gz")
    p = p[p.group_code == study.CASE]
    wb = Workbook()
    front = wb.active
    front.title = "Summary"
    front.append(["Paid chain ladder at 31 December 2007, US$ thousands"])
    front["A1"].font = Font(bold=True, size=14)
    front.append(["Yellow tail factors are inputs. The hindsight column is the reserve that turned out to be needed by lag 10."])
    front.append([])
    front.append(["Line", "Paid to date", "Tail factor", "Chain-ladder reserve", "Needed in hindsight", "Error", "Error %"])
    for line, group, premium, paid, case, incurred in study.triangles(p):
        name = study.LINES[line].replace("'", "")
        s = wb.create_sheet(name[:31])
        s["A1"] = f"{study.LINES[line]}: cumulative paid claims, US$ thousands"
        s["A1"].font = Font(bold=True, size=13)
        s["A4"] = "Accident year"
        tri = rv.upper(paid)
        for j in range(10):
            s.cell(4, j + 2, j + 1)
        s["L4"], s["M4"], s["N4"] = "Latest", "Ultimate", "Reserve"
        for i in range(10):
            r = 5 + i
            s.cell(r, 1, 1998 + i)
            for j in range(10 - i):
                s.cell(r, j + 2, tri[i, j]).number_format = "#,##0"
            s[f"L{r}"] = f"={L(11 - i)}{r}"
            s[f"M{r}"] = f"=L{r}*{L(11 - i)}17"
            s[f"N{r}"] = f"=M{r}-L{r}"
        s["A16"], s["A17"], s["A18"] = "Development factor", "Factor to ultimate", "Tail factor"
        for j in range(9):
            a, b = L(j + 2), L(j + 3)
            s[f"{a}16"] = f"=SUM({b}5:{b}{13 - j})/SUM({a}5:{a}{13 - j})"
            s[f"{a}17"] = f"={a}16*{b}17"
        s["K17"] = "=B18"
        now = rv.latest(tri)
        tail = rv.latest(rv.upper(incurred))[0] / now[0]
        s["B18"] = tail if 1 <= tail <= 1.5 else 1
        s["B18"].fill = INPUT
        s["A15"] = "Total"
        for c in "LMN":
            s[f"{c}15"] = f"=SUM({c}5:{c}14)"
        for row in (4, 15):
            for c in s[row]:
                c.font, c.fill = BOLD, HEAD
        for row in s["B16:K18"]:
            for c in row:
                c.number_format = "0.0000"
        for row in s["L5:N15"]:
            for c in row:
                c.number_format = "#,##0"
        s.column_dimensions["A"].width = 20
        for j in range(2, 15):
            s.column_dimensions[L(j)].width = 11
        s.freeze_panes = "B5"
        r = front.max_row + 1
        q = f"'{s.title}'!"
        front.append([study.LINES[line], f"={q}L15", f"={q}B18", f"={q}N15", float((incurred[:, -1] - now).sum()),
                      f"=D{r}-E{r}", f"=F{r}/E{r}"])
    end = front.max_row
    front.append(["Total", *[f"=SUM({c}5:{c}{end})" if c != "C" else None for c in "BCDEF"], f"=F{end+1}/E{end+1}"])
    for row in (4, end + 1):
        for c in front[row]:
            c.font, c.fill = BOLD, HEAD
    for row in front.iter_rows(min_row=5, max_row=end + 1):
        for c, f in zip(row[1:], ["#,##0", "0.0000", "#,##0", "#,##0", "#,##0;[Red]-#,##0", "0.0%"]):
            c.number_format = f
    for col, w in zip("ABCDEFG", (24, 14, 12, 21, 21, 12, 10)):
        front.column_dimensions[col].width = w
    wb.save(HERE / "reserving.xlsx")


if __name__ == "__main__":
    main()
