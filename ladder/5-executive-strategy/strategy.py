"""Level 5. Five-year strategy for the insurer in Levels 3 and 4: grow, shrink, exit or de-risk?

    python strategy.py      (writes results/*.csv; needs the Level 3 and 4 results)

Amounts in US$ thousands. Every strategy faces the same 20,000 futures, so differences are not luck.
"""
import pathlib
import sys

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
for level in ("3-manager-reserving", "4-head-capital"):
    sys.path.insert(0, str(HERE.parent / level))
import capital as cap                                            # noqa: E402
import reserving as rv                                           # noqa: E402
import study                                                     # noqa: E402

OUT = HERE / "results"
LINES, SIMS, YEARS = cap.LINES, 20_000, 5

# Assumptions, not data
TAX = 0.35
TARGET_COVER = 1.5               # dividends pay out anything above this multiple of required capital
FLOOR_COVER = 1.0                # below this, owners must put money in
GROWTH_STRAIN = 0.25             # loss-ratio points added per point of growth above 5% a year
INFLATION_PASS_THROUGH = 0.5     # share of surprise CPI inflation that reaches unpaid claims
RISK_FREE = 0.035                # level of short rates at the start; history supplies returns above it
ADC_LOADING = 0.25               # adverse development cover price: expected recovery + this times its sd

STRATEGIES = {
    "A. Steady: 3% growth everywhere": dict(),
    "B. Grow workers' compensation 12% a year": dict(growth={"wkcomp": .12}),
    "C. Stop writing product liability": dict(growth={"prodliab": -1.0}),
    "D. B plus C": dict(growth={"wkcomp": .12, "prodliab": -1.0}),
    "E. Steady, no equities": dict(equity=0.0),
    "F. Steady, 40% equities": dict(equity=0.4),
    "G. Steady, reinsure old liability reserves": dict(adc=True),
    "H. B, C and G together": dict(growth={"wkcomp": .12, "prodliab": -1.0}, adc=True),
}


def payment_patterns(p):
    """Share of ultimate claims paid in each development year, from the insurer's own paid triangles."""
    out = {}
    for line, _, _, paid, _, incurred in study.triangles(p[p.group_code == study.CASE]):
        f = rv.link_ratios(rv.upper(paid))
        tail = max(1.0, rv.latest(rv.upper(incurred))[0] / rv.latest(rv.upper(paid))[0])
        cumulative = 1 / rv.to_ultimate(f, tail)[::-1]
        out[line] = (np.diff(np.append(cumulative, 1.0), prepend=0), rv.latest(rv.upper(paid)))
    return out


def scenarios(rng):
    """Five consecutive years of real US history per simulation: equity, bond, inflation surprise.

    Returns are history's margins over cash, added to RISK_FREE. Using the raw returns would import the
    double-digit interest rates of the 1970s and 1980s and flatter every strategy.
    """
    m = pd.read_csv(HERE.parent / "data" / "us_markets.csv")
    y = m.r60.to_numpy() / 100
    monthly = np.column_stack([m.equity_return.to_numpy()[1:],
                               y[:-1] / 12 - 4.2 * np.diff(y) + 10 * np.diff(y) ** 2,
                               m.r1.to_numpy()[:-1] / 1200])
    cpi = m.cpi.to_numpy()
    n = len(monthly)
    starts = np.arange(12, n - 12 * YEARS + 1)
    paths = np.empty((len(starts), YEARS, 3))
    for a, s in enumerate(starts):
        for t in range(YEARS):
            b = s + 12 * t
            equity, bond, cash = (1 + monthly[b:b + 12]).prod(axis=0)
            paths[a, t, 0] = (1 + RISK_FREE) * equity / cash - 1
            paths[a, t, 1] = (1 + RISK_FREE) * bond / cash - 1
            paths[a, t, 2] = cpi[b + 12] / cpi[b] - cpi[b] / cpi[b - 12]
    return paths[rng.integers(0, len(starts), SIMS)], len(starts)


class CapitalFormula:
    """Level 4 compressed into a square-root formula so it can be re-run every year of every simulation."""

    def __init__(self):
        a = pd.read_csv(cap.OUT / "allocation.csv").set_index("component")
        s = pd.read_csv(cap.OUT / "summary.csv").set_index("item").value
        i = pd.read_csv(cap.OUT / "inputs.csv")
        self.inputs = i
        volume = np.append(np.where(i.risk == "Premium", i.premium, i["mean"]), s["Assets held (assumed)"])
        self.factor = a.standalone_var995.iloc[:11].to_numpy() / volume
        self.corr = np.eye(11)
        self.corr[:10, :10] = cap.correlation(cap.rho_matrix())
        self.scale = 1.0
        self.scale = s["Required capital, 99.5% VaR"] / self(volume[None, :5], volume[None, 5:10], volume[None, 10], .2)[0]
        self.base = s

    def __call__(self, premium, reserves, assets, equity):
        # Market risk per unit of assets, relative to the 20% equity mix it was measured at.
        mix = {0.0: self.market(0.0), 0.2: 1.0, 0.4: self.market(0.4)}[equity]
        w = np.column_stack([premium, reserves, np.maximum(assets, 0) * mix]) * self.factor
        return self.scale * np.sqrt(np.einsum("ij,jk,ik->i", w, self.corr, w))

    def market(self, equity, cache={}):
        if equity not in cache:
            r = cap.annual_market(np.random.default_rng(1), 100_000)
            cache[equity] = cap.var(cap.market_loss(r, 1.0, equity)) / cap.var(cap.market_loss(r, 1.0, 0.2))
        return cache[equity]


def run(formula, patterns, world, growth=None, equity=0.2, adc=False, loss_ratio_shift=0.0, terminal=1.0,
        strain=GROWTH_STRAIN, trace=False):
    econ, z_new, z_old = world
    i = formula.inputs
    new, old = i[i.risk == "Premium"], i[i.risk == "Reserve"]
    g = np.array([(growth or {}).get(l, .03) for l in LINES])
    premium = new.premium.to_numpy().copy()
    base_lr = new.loss_ratio.to_numpy() + loss_ratio_shift
    s_new, s_old = (np.sqrt(np.log(1 + x.cv.to_numpy() ** 2)) for x in (new, old))
    pay = np.array([patterns[l][0] for l in LINES])
    unpaid_share = 1 - np.cumsum(pay, axis=1)                         # by line, after each development year

    # Opening reserves by line and accident-year age, scaled to the Level 3 best estimate.
    old_by_age = np.array([[patterns[l][1][9 - a] * unpaid_share[k, a] / (1 - unpaid_share[k, a]) for a in range(10)]
                           for k, l in enumerate(LINES)])
    old_by_age *= (old["mean"].to_numpy() / old_by_age.sum(axis=1))[:, None]
    old_path = np.array([[sum(old_by_age[k, a] * unpaid_share[k, min(a + t, 10)] / unpaid_share[k, a]
                              for a in range(10) if unpaid_share[k, a] > 0) for t in range(YEARS + 1)]
                         for k in range(5)])                          # expected old reserves at each year end
    error = old["mean"].to_numpy() * (np.exp(z_old * s_old - s_old ** 2 / 2) - 1)      # total misstatement
    recovery = np.zeros(SIMS)
    relief = pd.read_csv(cap.OUT / "reinsurance.csv").capital_released.iloc[-1]
    adc_premium, adc_lines = 0.0, [LINES.index("prodliab"), LINES.index("othliab")]
    if adc:
        best = old["mean"].to_numpy()[adc_lines].sum()
        recovery = np.clip(error[:, adc_lines].sum(axis=1), 0, best)
        adc_premium = recovery.mean() + ADC_LOADING * recovery.std()

    reserves = np.tile(old_path[:, 0], (SIMS, 1))
    assets = np.full(SIMS, float(formula.base["Assets held (assumed)"]))
    capital = assets - reserves.sum(axis=1)
    discount, value = 1.0, np.zeros(SIMS)
    low_cover, injected, dividends = np.zeros(SIMS, bool), np.zeros(SIMS), np.zeros(SIMS)
    trace_rows, new_ultimates = [], []
    for t in range(YEARS):
        premium = premium * np.maximum(1 + g, 0)
        lr = (base_lr + strain * np.maximum(g - .05, 0)) * np.exp(z_new[:, t] * s_new - s_new ** 2 / 2)
        claims = premium * lr
        new_ultimates.append(claims)
        surprise = econ[:, t, 2] * INFLATION_PASS_THROUGH
        # Old-reserve errors surface evenly over the first three years.
        emerged = min(t + 1, 3) / 3
        previous = reserves
        reserves = old_path[:, t + 1] + error * emerged * np.divide(old_path[:, t + 1], old_path[:, 0])
        for age, u in enumerate(reversed(new_ultimates)):
            reserves = reserves + u * unpaid_share[:, age]
        # Paid = opening reserve + new claims + reserve strengthening - closing reserve
        strengthening = error / 3 if t < 3 else np.zeros_like(error)
        inflation_cost = surprise * previous.sum(axis=1)
        paid = previous.sum(axis=1) + claims.sum(axis=1) + strengthening.sum(axis=1) - reserves.sum(axis=1)
        earned = equity * econ[:, t, 0] + (1 - equity) * econ[:, t, 1]
        underwriting = (premium * (1 - cap.EXPENSE_RATIO)).sum() - claims.sum(axis=1)
        reinsurance = (recovery / 3 if t < 3 else 0.0) - (adc_premium if t == 0 else 0.0)
        investment = assets * earned
        profit = underwriting - strengthening.sum(axis=1) - inflation_cost + reinsurance + investment
        tax = TAX * profit                                            # losses earn relief at the same rate
        assets = assets + (premium * (1 - cap.EXPENSE_RATIO)).sum() - paid - inflation_cost + reinsurance + investment - tax
        capital = assets - reserves.sum(axis=1)
        required = formula(np.tile(premium, (SIMS, 1)), np.maximum(reserves, 0), assets, equity)
        if adc:                                                       # relief from Level 4, fading as reserves run off
            required = required - relief * old_path[adc_lines, t + 1].sum() / old_path[adc_lines, 0].sum()
        cover = capital / required
        low_cover |= cover < FLOOR_COVER
        payout = np.where(cover > TARGET_COVER, capital - TARGET_COVER * required,
                          np.where(cover < FLOOR_COVER, capital - FLOOR_COVER * required, 0.0))
        assets, capital = assets - payout, capital - payout
        discount = discount / (1 + RISK_FREE + cap.COST_OF_CAPITAL)
        value += payout * discount
        injected += np.maximum(-payout, 0)
        dividends += np.maximum(payout, 0)
        if trace:
            trace_rows.append(dict(year=2008 + t, premium=premium.sum(), underwriting=underwriting.mean(),
                                   investment=investment.mean(), profit_after_tax=(profit - tax).mean(),
                                   dividend=payout.mean(), reserves=reserves.sum(axis=1).mean(),
                                   capital=capital.mean(), required=required.mean(),
                                   cover_p5=np.quantile(cover, .05), cover_median=np.median(cover)))
    value += terminal * capital * discount
    return dict(value=value, low=low_cover, injected=injected, dividends=dividends, trace=trace_rows,
                closing_required=required, premium=premium.sum())


def main():
    OUT.mkdir(exist_ok=True)
    save = lambda d, n: d.to_csv(OUT / n, index=False, lineterminator="\n")
    p = pd.read_csv(HERE.parent / "data" / "schedule_p.csv.gz")
    patterns, formula = payment_patterns(p), CapitalFormula()
    rng = np.random.default_rng(2026)
    econ, windows = scenarios(rng)
    chol = np.linalg.cholesky(cap.correlation(cap.rho_matrix())[:5, :5]).T
    world = econ, rng.standard_normal((SIMS, YEARS, 5)) @ chol, rng.standard_normal((SIMS, 5)) @ chol
    opening = cap.CAPITAL_COVER * formula.base["Required capital, 99.5% VaR"]

    def table(**kw):
        base, rows = None, []
        for name, s in STRATEGIES.items():
            r = run(formula, patterns, world, **s, **kw)
            base = r["value"] if base is None else base
            d = r["value"] - base
            rows.append(dict(strategy=name, value=r["value"].mean(), value_added=r["value"].mean() - opening,
                             against_steady=d.mean(), std_error=d.std() / SIMS ** .5,
                             bad_case_value_p5=np.quantile(r["value"], .05),
                             chance_of_capital_call_pct=100 * r["low"].mean(),
                             average_call_if_needed=r["injected"][r["low"]].mean() if r["low"].any() else 0.0,
                             premium_2012=r["premium"], required_capital_2012=r["closing_required"].mean()))
        return pd.DataFrame(rows)

    main_table = table()
    save(main_table.round(1), "strategies.csv")

    # Does the ranking survive if we are wrong?
    tests = {"Base": {}, "Loss ratios 5 points worse": dict(loss_ratio_shift=.05),
             "Loss ratios 10 points worse": dict(loss_ratio_shift=.10),
             "Growth costs twice as much": dict(strain=2 * GROWTH_STRAIN),
             "Business sold for 1.3 times net assets": dict(terminal=1.3)}
    robust = pd.DataFrame({k: table(**v).set_index("strategy").against_steady for k, v in tests.items()})
    save(robust.round(0).reset_index(), "robustness.csv")
    save(pd.DataFrame([(k, table(**v).value_added.iloc[0]) for k, v in tests.items()],
                      columns=["test", "steady_value_added"]).round(0), "steady_under_stress.csv")
    save(pd.DataFrame(run(formula, patterns, world, trace=True)["trace"]).round(2), "steady_plan.csv")
    print("historical windows:", windows, "opening capital:", round(opening))


if __name__ == "__main__":
    main()
