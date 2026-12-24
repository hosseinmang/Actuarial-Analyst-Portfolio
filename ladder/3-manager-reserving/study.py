"""Level 3. Which reserving method deserved to be trusted at year-end 2007?

    python study.py     (writes results/*.csv)

Every method sees only what was known at 31 December 2007. Its answer is then marked against
development through 2016.
"""
import pathlib
import sqlite3

import numpy as np
import pandas as pd
from scipy import stats

import reserving as rv

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "results"
CASE = 5185                 # the case-study insurer: five complete lines of business
MIN_PREMIUM = 1_000         # $000 a year on average; smaller books are mostly noise
SIMS = 10_000
LINES = {"ppauto": "Private motor", "comauto": "Commercial motor", "wkcomp": "Workers' compensation",
         "othliab": "Other liability", "prodliab": "Product liability", "medmal": "Medical malpractice"}


def load():
    p = pd.read_csv(HERE.parent / "data" / "schedule_p.csv.gz")
    db = sqlite3.connect(":memory:")
    p.to_sql("p", db, index=False)
    check = pd.read_sql((HERE / "premium_check.sql").read_text(), db)
    diagonal = pd.read_sql((HERE / "diagonal.sql").read_text(), db)
    return p, diagonal, check


def triangles(p):
    """Yield (line, group, premium, paid 10x10, case incurred 10x10, incurred 10x10) for usable books."""
    for (line, group), g in p.groupby(["line", "group_code"]):
        g = g.sort_values(["accident_year", "lag"])
        if len(g) != 100:           # some insurers lack whole accident years
            continue
        shape = lambda c: g[c].to_numpy(float).reshape(10, 10)
        premium = shape("premium")[:, 0].copy()
        if line == "wkcomp":        # 2001 premium in the source is a copy of other liability: see DATA.md
            premium[3] = (premium[2] + premium[4]) / 2
        if premium.min() <= 0 or premium.mean() < MIN_PREMIUM:
            continue
        paid, incurred = shape("paid"), shape("incurred")
        yield line, group, premium, paid, incurred - shape("ibnr"), incurred


def main():
    OUT.mkdir(exist_ok=True)
    p, diagonal, check = load()
    save = lambda d, n: d.to_csv(OUT / n, index=False, lineterminator="\n")
    save(check, "premium_check.csv")

    rows, pit = [], []
    for line, group, premium, paid, case, incurred in triangles(p):
        tri, ctri = rv.upper(paid), rv.upper(case)
        now = rv.latest(tri)
        booked = rv.latest(rv.upper(incurred))
        # Tail beyond lag 10 from the oldest year, using the insurer's own 2007 view of it.
        tail = booked[0] / now[0] if now[0] > 0 else 1.0
        if not 1 <= tail <= 1.5:
            tail = 1.0
        cl, icl, cc = rv.chain_ladder(tri, tail), rv.chain_ladder(ctri), rv.cape_cod(tri, premium, tail)
        m = rv.mack(tri)
        if any(x is None for x in (cl, icl, cc, m)) or incurred[:, -1].sum() - now.sum() <= 0:
            continue
        rows.append(dict(line=line, group_code=group, premium=premium.sum(), paid=now.sum(),
                         actual=(incurred[:, -1] - now).sum(), booked=(booked - now).sum(),
                         paid_cl=(cl - now).sum(), case_cl=(icl - now).sum(), cape_cod=(cc - now).sum(),
                         average=np.mean([(x - now).sum() for x in (cl, icl, cc)])))
        # Mack is judged on what it predicts: payments up to lag 10, with no tail.
        reserve, se = (m[0] - now).sum(), m[1]
        paid_out = (paid[:, -1] - now).sum()
        total, seen = m[0].sum(), paid[:, -1].sum()
        if se > 0 and total > 0 and seen > 0:
            s = np.sqrt(np.log(1 + (se / total) ** 2))
            pit.append((line, group, premium.mean(), reserve, se, paid_out,
                        stats.norm.cdf((np.log(seen / total) + s ** 2 / 2) / s)))
    r = pd.DataFrame(rows)
    methods = ["booked", "paid_cl", "case_cl", "cape_cod", "average"]

    def score(d, label):
        out = []
        for m in methods:
            e = d[m] - d.actual
            out.append(dict(line=label, books=len(d), method=m, total_error_pct=100 * e.sum() / d.actual.sum(),
                            median_abs_error_pct=100 * (e.abs() / d.actual).median(),
                            mean_abs_error_pct_of_premium=100 * (e.abs() / d.premium).mean(),
                            share_too_low_pct=100 * (e < 0).mean()))
        return out

    acc = pd.DataFrame(sum([score(r[r.line == k], v) for k, v in LINES.items()], score(r, "All lines")))
    save(acc.round(1), "accuracy.csv")

    q = pd.DataFrame(pit, columns=["line", "group_code", "mean_premium", "reserve", "se", "paid_out", "percentile"])
    save(q.round(4), "mack_percentiles.csv")
    cov = []
    for k, v in {**LINES, None: "All lines"}.items():
        d = q if k is None else q[q.line == k]
        below, above = (d.percentile < .05).mean(), (d.percentile > .95).mean()
        cov.append((v, len(d), 100 * (1 - below - above), 100 * below, 100 * above,
                    stats.kstest(d.percentile, "uniform").pvalue))
    save(pd.DataFrame(cov, columns=["line", "books", "inside_90pct_range", "below_range", "above_range",
                                    "uniformity_p_value"]).round(4), "mack_coverage.csv")

    # The case insurer: what the manager would have put in front of the reserving committee.
    rng = np.random.default_rng(2026)
    case_rows, sims = [], {}
    for line, group, premium, paid, case, incurred in triangles(p[p.group_code == CASE]):
        row = r[(r.group_code == CASE) & (r.line == line)].iloc[0]
        ult, se = rv.mack(rv.upper(paid))
        boot = rv.odp_bootstrap(rv.upper(paid), SIMS, rng)
        centre = row.paid_cl / boot.mean()          # carry the tail factor into the distribution
        sims[line] = boot * centre
        case_rows.append(dict(line=LINES[line], booked=row.booked, paid_cl=row.paid_cl, case_cl=row.case_cl,
                              cape_cod=row.cape_cod, average=row.average, mack_se=se,
                              bootstrap_se=sims[line].std(), p75=np.quantile(sims[line], .75),
                              p995=np.quantile(sims[line], .995), actual=row.actual))
    c = pd.DataFrame(case_rows)
    total = c.drop(columns="line").sum()
    s = sum(sims.values())                          # lines independent: a lower bound on total risk
    total["mack_se"], total["bootstrap_se"] = np.sqrt((c.mack_se ** 2).sum()), s.std()
    total["p75"], total["p995"] = np.quantile(s, [.75, .995])
    save(pd.concat([c, pd.DataFrame([{"line": "Total (lines independent)", **total}])]).round(0), "case_insurer.csv")
    save(diagonal[diagonal.group_code == CASE], "case_diagonal.csv")


if __name__ == "__main__":
    main()
