"""Five decisions, separate populations. All institutional balance amounts in Rm."""
import csv
import json
import math
import random
import sqlite3
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
OUT = HERE / "out"


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    rows = list(rows)
    with (OUT / (name+".csv")).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: round(v, 7) if isinstance(v, float) else v for k,v in row.items()})


def earnings(rows):
    for r in rows:
        if r["service"] != r["revenue"]+r["expense"]+r["held"] or (
            r["net"] != r["service"]+r["issued_finance"]+r["held_finance"]):
            raise ValueError("Service reconciliation failed")
    if len(rows)!=6:
        raise ValueError("Expected two years and three scopes")
    records = {(r["scope"],r["year"]):r for r in rows}
    for year in (2023,2024):
        for key in rows[0].keys()-{"year","scope"}:
            if records["Group",year][key]!=sum(records[s,year][key] for s in ("Shareholder","Policyholder")):
                raise ValueError(key)
    for scope in ("Shareholder","Policyholder","Group"):
        a,b = (records[scope,y] for y in (2023,2024))
        scale = (b["revenue"]-a["revenue"])*a["service"]/a["revenue"]
        yield dict(scope=scope,scale=scale,margin=b["service"]-a["service"]-scale,
                   issued=b["issued_finance"]-a["issued_finance"],
                   held=b["held_finance"]-a["held_finance"],delta=b["net"]-a["net"])


def validate(x):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE triangle(basis TEXT,ay INT,age INT,amount REAL CHECK(amount>0),PRIMARY KEY(basis,ay,age))")
    for basis in ("gross","net"):
        if list(map(len,x[basis])) != list(range(9,0,-1)):
            raise ValueError("Unexpected triangle dimensions")
        db.executemany("INSERT INTO triangle VALUES(?,?,?,?)",
                       ((basis,2024-age-j,age,v) for age,row in enumerate(x[basis]) for j,v in enumerate(row)))
    result = [dict(r) for r in db.execute((HERE/"validation.sql").read_text())]
    db.close()
    return result


def scores(rows):
    for basis in ("gross","net"):
        for period in ("development","holdout"):
            sample = [r for r in rows if r["basis"]==basis and (r["cutoff"]==2023)==(period=="holdout")]
            for method in ("unchanged","pooled","equal_weight"):
                errors = [r[method]-r["actual"] for r in sample]
                yield dict(basis=basis,period=period,method=method,n=len(errors),
                           mae=st.mean(map(abs,errors)),bias=st.mean(errors),
                           rmse=math.sqrt(st.mean(e*e for e in errors)))


def contribution(gap, payroll, years, growth, rate):
    # Year-end contribution on that year's indexed payroll.
    return gap/sum(payroll*((1+growth)/(1+rate))**t for t in range(1,years+1))


def pension(p, rates, paths=10000):

    gap = -int(p["after"])
    if gap != int(p["accrued"])+int(p["reserves"])-int(p["assets"]):
        raise ValueError("Funding data")
    for spread in (-.02,0,.02):
        rng = random.Random(2026)
        outcomes = []
        for _ in range(paths):
            balance = gap
            salary = 442430
            for year in range(10):
                inflation = rng.choice(rates)
                salary *= 1+inflation
                balance = balance*(1+inflation+spread+rng.choice((-.08,.08)))-.12*salary
            outcomes.append(balance/salary)
        outcomes.sort()
        i = int(.95*paths)
        yield dict(spread=spread,constant_rate_needed=contribution(gap,442430,10,.05,.05+spread),
                   median_gap_payroll=st.median(outcomes),p95=outcomes[i],worst5_mean=st.mean(outcomes[i:]))


def bank(series):
    npl = series["FB.AST.NPER.ZS"]["values"]
    lending = series["FR.INR.LEND"]["values"]
    for y in sorted(npl):
        prev = str(int(y)-1)
        if prev in npl and prev in lending:
            yield dict(year=y,prior_lending_pct=lending[prev],npl_pct=npl[y],
                       change_pp=npl[y]-npl[prev],loss_proxy_per_100=npl[y]*.45)


def stress(a,r):
    for growth in (0,.05,.10,.15):
        for loss in (0,.05,.10,.15):
            available = a*(1-loss)
            required = r*(1+growth)
            buffer = available-1.45*required
            yield dict(growth=growth,loss=loss,coverage=available/required,buffer=buffer,
                       restore=max(0,-buffer),max_loss=1-1.45*required/a)


def main():
    x = json.loads((DATA/"inputs.json").read_text())
    series = json.loads((HERE/"macro.json").read_text())
    rows = [{k:v if k=="scope" else int(v) for k,v in r.items()} for r in read(DATA/"service.csv")]
    save("earnings", earnings(rows))
    triangle = validate(x)
    save("forecasts",triangle)
    save("scores",scores(triangle))
    inflation = series["FP.CPI.TOTL.ZG"]["values"]
    save("funding",pension(read(DATA/"pensions.csv")[-1],[inflation[y]/100 for y in sorted(inflation)]))
    save("bank",bank(series))
    c = read(DATA/"capital.csv")[-1]
    if c["year"]!="2024":
        raise ValueError("Review target and workbook before rolling period")
    save("capital",stress(int(c["available"]),int(c["required"])))


if __name__=="__main__":
    main()
