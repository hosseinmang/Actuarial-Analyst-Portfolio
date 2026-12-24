"""Level 1. Price and reserve a term assurance on real South African assured-life tables.

    python model.py      (writes results/*.csv)
"""
import csv
import math
import pathlib
import sqlite3

import numpy as np
from scipy.optimize import least_squares

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "sa_mortality.csv"
OUT = HERE / "results"

# Assumptions, not data. Every one is a choice a reviewer should challenge.
SUM_ASSURED = 1_000_000
TERM = 20
INTEREST = 0.07
INITIAL_EXPENSE = 1_500.0        # rand, at issue
INITIAL_COMMISSION = 0.80        # of the first annual premium
RENEWAL_EXPENSE = 300.0          # rand a year from year 2
RENEWAL_COMMISSION = 0.05        # of premiums from year 2


class Table:
    """Select-and-ultimate mortality with a three-year select period."""

    def __init__(self, name, rows):
        self.name = name
        self.select = {(int(r["age"]), int(r["duration"])): float(r["qx"])
                       for r in rows if r["table"] == name and r["basis"] == "select"}
        self.ultimate = {int(r["age"]): float(r["qx"])
                         for r in rows if r["table"] == name and r["basis"] == "ultimate"}
        self.last_age = max(self.ultimate)

    def q(self, entry, t, ultimate_only=False):
        """Probability that a life who entered at `entry` dies in policy year t+1."""
        if not ultimate_only and t < 3:
            return self.select[entry, t]
        return self.ultimate[entry + t]


def values(q, i):
    """EPVs of a term assurance and a temporary annuity-due for mortality vector q.

    Death benefit of 1 at the end of the year of death, annuity of 1 a year in advance.
    """
    q = np.asarray(q)
    alive = np.concatenate([[1.0], np.cumprod(1 - q)[:-1]])
    v = (1 + i) ** -np.arange(len(q) + 1)
    deaths = alive * q
    return float(deaths @ v[1:]), float(alive @ v[:-1])


def premiums(q, i=INTEREST, s=SUM_ASSURED):
    a, ann = values(q, i)
    net = s * a / ann
    # Equivalence principle: G*ann = S*A + expenses, solved for G.
    gross = ((s * a + INITIAL_EXPENSE + RENEWAL_EXPENSE * (ann - 1))
             / (ann - INITIAL_COMMISSION - RENEWAL_COMMISSION * (ann - 1)))
    return net, gross


def reserves(q, premium, i=INTEREST, s=SUM_ASSURED):
    """Net premium reserve at each policy anniversary by the prospective method."""
    return [s * values(q[t:], i)[0] - premium * values(q[t:], i)[1] for t in range(len(q))] + [0.0]


def reserves_recursive(q, premium, i=INTEREST, s=SUM_ASSURED):
    """The same reserves by rolling forward from zero (the discrete Thiele equation)."""
    v = [0.0]
    for x in q:
        v.append(((v[-1] + premium) * (1 + i) - s * x) / (1 - x))
    return v


def makeham(table, lo=30, hi=80):
    """Fit mu(x) = A + B c^x to the ultimate rates; weights give each age equal relative error."""
    ages = np.arange(lo, hi + 1)
    q = np.array([table.ultimate[x] for x in ages])

    def fitted(p):
        a, b, c = p[0], math.exp(p[1]), math.exp(p[2])
        return 1 - np.exp(-(a + b * c ** ages * (c - 1) / math.log(c)))  # exact integral of mu

    r = least_squares(lambda p: np.log(np.maximum(fitted(p), 1e-9) / q), [0.0005, math.log(3e-5), math.log(1.1)],
                      x_scale=[1e-3, 1, 0.1])
    error = fitted(r.x) / q - 1
    return r.x[0], math.exp(r.x[1]), math.exp(r.x[2]), float(np.sqrt(np.mean(error ** 2))), \
        int(ages[np.argmax(abs(error))]), float(error[np.argmax(abs(error))])


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    rows = list(csv.DictReader(open(DATA)))
    tables = {n: Table(n, rows) for n in dict.fromkeys(r["table"] for r in rows)}
    base = tables["SA85-90"]

    db = sqlite3.connect(":memory:")
    db.create_function("LN", 1, math.log)
    db.create_function("EXP", 1, math.exp)
    db.execute("CREATE TABLE q(tbl, basis, age INTEGER, duration, qx REAL)")
    db.executemany("INSERT INTO q VALUES(?,?,?,?,?)",
                   [(r["table"], r["basis"], int(r["age"]), r["duration"], float(r["qx"])) for r in rows])
    cur = db.execute((HERE / "mortality.sql").read_text())
    write("improvement.csv", [c[0] for c in cur.description], cur)

    out = []
    for name, table in tables.items():
        for age in (25, 35, 45, 55):
            q = [table.q(age, t) for t in range(TERM)]
            u = [table.q(age, t, True) for t in range(TERM)]
            net, gross = premiums(q)
            out.append((name, age, round(net, 2), round(gross, 2), round(100 * (premiums(u)[0] / net - 1), 2)))
    write("premiums.csv", ["table", "entry_age", "net_premium", "gross_premium", "ultimate_only_error_pct"], out)

    q35 = [base.q(35, t) for t in range(TERM)]
    net, gross = premiums(q35)
    prospective, recursive = reserves(q35, net), reserves_recursive(q35, net)
    write("reserves.csv", ["policy_year_end", "prospective", "recursive"],
          [(t, round(a, 2), round(b, 2)) for t, (a, b) in enumerate(zip(prospective, recursive))])

    sens = [("Base", net, gross)]
    for label, i, factor in [("Interest 5%", .05, 1), ("Interest 9%", .09, 1),
                             ("Mortality +10%", INTEREST, 1.1), ("Mortality -10%", INTEREST, .9)]:
        sens.append((label, *premiums([x * factor for x in q35], i)))
    write("sensitivities.csv", ["scenario", "net_premium", "gross_premium", "gross_change_pct"],
          [(n, round(a, 2), round(b, 2), round(100 * (b / gross - 1), 2)) for n, a, b in sens])

    # Random risk shrinks with volume. Basis risk (charging on the wrong table) does not.
    risk = []
    heavy = [tables["SA85-90 heavy"].q(35, t) for t in range(TERM)]
    light = [tables["SA85-90 light"].q(35, t) for t in range(TERM)]

    def loss_moments(q, premium):
        a, ann = values(q, INTEREST)
        d = INTEREST / (1 + INTEREST)
        n = len(q)
        v = 1 / (1 + INTEREST)
        mean = SUM_ASSURED * a - premium * ann
        alive = np.concatenate([[1.0], np.cumprod(1 - np.array(q))])
        pv = np.array([SUM_ASSURED * v ** (t + 1) - premium * (1 - v ** (t + 1)) / d for t in range(n)]
                      + [-premium * (1 - v ** n) / d])
        pr = np.append(alive[:-1] * np.array(q), alive[-1])
        return mean, math.sqrt(float(pr @ pv ** 2) - mean ** 2)

    charged = premiums(light)[0]
    income = charged * values(heavy, INTEREST)[1]
    for n in (100, 1_000, 10_000, 100_000):
        _, sd = loss_moments(light, charged)
        basis = loss_moments(heavy, charged)[0]
        risk.append((n, round(1.645 * sd / math.sqrt(n), 2), round(basis, 2),
                     round(100 * basis / income, 1)))
    write("risk.csv", ["policies", "random_risk_95pct_per_policy", "basis_risk_per_policy",
                       "basis_risk_pct_of_premium_income"], risk)

    write("makeham.csv", ["table", "A", "B", "c", "rms_relative_error", "worst_age", "worst_error"],
          [(n, *[f"{x:.6g}" for x in makeham(t)]) for n, t in tables.items()])


if __name__ == "__main__":
    main()
