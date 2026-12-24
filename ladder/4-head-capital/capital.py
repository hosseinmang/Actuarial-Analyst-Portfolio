"""Level 4. Economic capital, allocation and reinsurance for a real five-line insurer at year-end 2007.

    Rscript dependence.R && python capital.py      (writes results/*.csv)

Amounts in US$ thousands. Horizon: 2008 underwriting plus the run-off of 2007 reserves, both to ultimate,
and one year of investment return.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "3-manager-reserving"))
import study                                                     # noqa: E402

OUT = HERE / "results"
LINES = ["comauto", "othliab", "ppauto", "prodliab", "wkcomp"]
SIMS = 200_000

# Assumptions, not data
EXPENSE_RATIO = 0.35             # of premium, including costs outside Schedule P losses
PREMIUM_RESERVE_CORR = 0.5       # new business against old reserves in the same line
UNDERWRITING_MARKET_CORR = 0.0   # tested at 0.25 below
EQUITY_SHARE = 0.20              # of invested assets; the rest in five-year government bonds
CAPITAL_COVER = 1.5              # assets held = reserves + this multiple of required capital
COST_OF_CAPITAL = 0.08           # above the risk-free rate


def loss_ratio_volatility(p):
    """Loss-ratio variance by line: a curve for the market, then an empirical Bayes blend with own history.

    Market curve: prior variance = a + b / premium, where a is risk that size cannot diversify.
    Blend: (d0 * prior + d * own) / (d0 + d), where d = years - 1 and d0 measures how alike insurers are.
    """
    d = p[(p.lag == 10) & (p.premium > study.MIN_PREMIUM)].copy()
    d = d[~((d.line == "wkcomp") & (d.accident_year == 2001))]
    d["lr"] = d.incurred / d.premium
    g = d.groupby(["line", "group_code"]).agg(n=("lr", "size"), mean=("lr", "mean"), var=("lr", "var"),
                                              premium=("premium", "mean")).query("n >= 8").reset_index()
    fits = {}
    for line in LINES:
        s = g[g.line == line]
        half = (s.n.to_numpy() - 1) / 2
        # log(s^2) is biased low for log(variance) in small samples; correct before fitting.
        y = np.log(s["var"].to_numpy()) - special.digamma(half) + np.log(half)
        curve = lambda q: np.log(np.exp(q[0]) + np.exp(q[1]) / s.premium.to_numpy())
        q = optimize.minimize(lambda q: ((y - curve(q)) ** 2).sum(), [np.log(.005), np.log(50)],
                              method="Nelder-Mead", options=dict(maxiter=5000, xatol=1e-8, fatol=1e-8)).x
        excess = max(1e-3, (y - curve(q)).var(ddof=2) - special.polygamma(1, half).mean())
        h0 = optimize.brentq(lambda h: special.polygamma(1, h) - excess, 1e-2, 1e4)      # h0 = d0 / 2
        shift = np.exp(np.log(h0) - special.digamma(h0))                                 # log-mean to scale
        a, b = np.exp(q)
        fits[line] = (a / shift, b / shift, 2 * h0)
    return g, fits


def mack_inflation():
    """How much wider Mack's error must be to have contained 90% of real outcomes (Level 3)."""
    q = pd.read_csv(HERE.parent / "3-manager-reserving" / "results" / "mack_percentiles.csv")
    z = np.abs(stats.norm.ppf(q.percentile.clip(1e-6, 1 - 1e-6)))
    return float(np.quantile(z, .90) / stats.norm.ppf(.95))


def annual_market(rng, sims):
    """One-year returns from consecutive 12-month stretches of real US history, 1969 to 1991."""
    m = pd.read_csv(HERE.parent / "data" / "us_markets.csv")
    y = m.r60.to_numpy() / 100
    equity = m.equity_return.to_numpy()[1:]
    bond = y[:-1] / 12 - 4.2 * np.diff(y) + 0.5 * 20 * np.diff(y) ** 2      # 5-year par bond: duration 4.2
    excess = np.column_stack([equity, bond]) - (m.r1.to_numpy()[:-1] / 1200)[:, None]
    windows = np.array([(1 + excess[i:i + 12]).prod(axis=0) - 1 for i in range(len(excess) - 11)])
    return windows[rng.integers(0, len(windows), sims)]


def correlation(rho_lines):
    r = np.kron(np.array([[1, PREMIUM_RESERVE_CORR], [PREMIUM_RESERVE_CORR, 1]]), rho_lines)
    w, v = np.linalg.eigh(r)
    if w.min() < 1e-8:                              # nearest usable matrix if pairwise estimates disagree
        r = v @ np.diag(np.maximum(w, 1e-8)) @ v.T
        s = np.sqrt(np.diag(r))
        r = r / np.outer(s, s)
    return r


def simulate(inputs, corr, rng, df=None, market_corr=UNDERWRITING_MARKET_CORR, sims=SIMS):
    """Losses against plan. Columns: premium risk by line, then reserve risk by line, then market."""
    k = len(LINES)
    z = rng.standard_normal((sims, 2 * k)) @ np.linalg.cholesky(corr).T
    if df:                                          # Student-t copula: shared shocks make extremes coincide
        t = z / np.sqrt(rng.chisquare(df, sims) / df)[:, None]
        z = stats.norm.ppf(stats.t.cdf(t, df).clip(1e-12, 1 - 1e-12))
    s = np.sqrt(np.log(1 + inputs.cv ** 2)).to_numpy()
    ratio = np.exp(z * s - s ** 2 / 2)
    x = inputs["mean"].to_numpy() * (ratio - 1)
    returns = annual_market(rng, sims)
    return x, returns


def market_loss(returns, assets, equity_share=EQUITY_SHARE):
    r = equity_share * returns[:, 0] + (1 - equity_share) * returns[:, 1]
    return -assets * (r - r.mean())


def reorder(x_total, loss, corr, rng):
    """Give the market loss a rank correlation with underwriting while keeping both distributions."""
    if corr == 0:
        return loss
    u = stats.norm.ppf((stats.rankdata(x_total) - .5) / len(loss))
    score = corr * u + np.sqrt(1 - corr ** 2) * rng.standard_normal(len(loss))
    return np.sort(loss)[np.argsort(np.argsort(score))]


def var(x, q=.995):
    return float(np.quantile(x, q))


def tvar(x, q=.99):
    return float(x[x >= np.quantile(x, q)].mean())


def build_inputs(p):
    g, fits = loss_ratio_volatility(p)
    res = pd.read_csv(HERE.parent / "3-manager-reserving" / "results" / "case_insurer.csv").set_index("line")
    k = mack_inflation()
    rows = []
    for line in LINES:
        own = g[(g.line == line) & (g.group_code == study.CASE)].iloc[0]
        premium = p[(p.group_code == study.CASE) & (p.line == line) & (p.accident_year == 2007)].premium.iloc[0]
        a, b, d0 = fits[line]
        prior, d = a + b / premium, own["n"] - 1
        weight = d / (d + d0)                       # credibility given to the insurer's own ten years
        sd = np.sqrt(weight * own["var"] + (1 - weight) * prior)
        rows.append(dict(line=line, risk="Premium", premium=premium, mean=premium * own["mean"], loss_ratio=own["mean"],
                         cv=sd / own["mean"], own_sd=np.sqrt(own["var"]), market_sd=np.sqrt(prior),
                         own_weight=weight, used_sd=sd))
    for line in LINES:
        r = res.loc[study.LINES[line]]
        rows.append(dict(line=line, risk="Reserve", mean=r.average, cv=k * r.mack_se / r.average))
    return pd.DataFrame(rows), k


def rho_matrix():
    d = pd.read_csv(OUT / "dependence.csv")
    r = np.eye(len(LINES))
    # Product liability has too few insurer-years to stand alone, so it takes the average of the others.
    solid = d[d.insurer_years >= 100].gaussian_rho.mean()
    for _, x in d.iterrows():
        i, j = LINES.index(x.line_a), LINES.index(x.line_b)
        r[i, j] = r[j, i] = x.gaussian_rho if x.insurer_years >= 100 else solid
    return r


def main():
    OUT.mkdir(exist_ok=True)
    save = lambda d, n: d.to_csv(OUT / n, index=False, lineterminator="\n")
    p = pd.read_csv(HERE.parent / "data" / "schedule_p.csv.gz")
    inputs, k = build_inputs(p)
    save(inputs.round(4), "inputs.csv")
    premium, reserves = inputs.premium.sum(), inputs[inputs.risk == "Reserve"]["mean"].sum()

    rng = np.random.default_rng(2026)
    rho = rho_matrix()
    x, returns = simulate(inputs, correlation(rho), rng)
    u = x.sum(axis=1)
    # Assets depend on capital and capital on assets. Iterate to the fixed point.
    capital = var(u)
    for _ in range(50):
        assets = reserves + CAPITAL_COVER * capital
        m = market_loss(returns, assets)
        new = var(u + m)
        if abs(new - capital) < 0.5:
            break
        capital = new
    total = u + m
    capital = var(total)

    parts = [(f"{study.LINES[l]}: {r.lower()} risk", x[:, i]) for i, (l, r) in enumerate(zip(inputs.line, inputs.risk))]
    parts.append(("Market risk", m))
    tail = total >= np.quantile(total, .99)
    alloc = pd.DataFrame([dict(component=n, standalone_var995=var(v), tail_share_pct=100 * v[tail].mean() / total[tail].mean(),
                               allocated_capital=capital * v[tail].mean() / total[tail].mean()) for n, v in parts])
    alloc.loc[len(alloc)] = ["Sum of standalone", alloc.standalone_var995.sum(), np.nan, np.nan]
    alloc.loc[len(alloc)] = ["Diversification benefit", capital - alloc.standalone_var995.iloc[-1], np.nan, np.nan]
    alloc.loc[len(alloc)] = ["Required capital (99.5% VaR)", capital, 100, capital]
    save(alloc.round(1), "allocation.csv")

    # Return on allocated capital by line, before tax and investment income
    ror = []
    for i, line in enumerate(LINES):
        c = sum(alloc.allocated_capital.iloc[j] for j in (i, i + 5))
        prem, lr = inputs.premium[i], inputs.loss_ratio[i]
        profit = prem * (1 - lr - EXPENSE_RATIO)
        ror.append((study.LINES[line], prem, 100 * lr, profit, c, 100 * profit / c, profit - COST_OF_CAPITAL * c))
    save(pd.DataFrame(ror, columns=["line", "premium", "mean_loss_ratio_pct", "expected_profit", "allocated_capital",
                                    "return_on_capital_pct", "economic_profit"]).round(1), "line_returns.csv")

    # How much do the judgement calls matter?
    def run(name, corr=None, df=None, mc=0.0, scale=1.0, equity=EQUITY_SHARE, own=True):
        r = np.random.default_rng(2026)
        i2 = inputs.assign(cv=inputs.cv.where(inputs.risk == "Premium", inputs.cv * scale))
        if not own:
            i2["cv"] = (inputs.market_sd / inputs.loss_ratio).where(inputs.risk == "Premium", inputs.cv)
        y, ret = simulate(i2, correlation(rho if corr is None else corr), r, df)
        uw = y.sum(axis=1)
        t = uw + reorder(uw, market_loss(ret, assets, equity), mc, r)
        return dict(scenario=name, var995=var(t), tvar99=tvar(t), change_pct=100 * (var(t) / capital - 1))
    flat = lambda c: np.full((5, 5), c) + (1 - c) * np.eye(5)
    save(pd.DataFrame([
        run("Base: correlations from data, Gaussian copula"),
        run("Lines independent", flat(0.0)),
        run("All line correlations 0.5", flat(0.5)),
        run("Student-t copula, 4 df (rejected by the data)", df=4),
        run("Underwriting and market losses 0.25 correlated", mc=0.25),
        run("Reserve risk at Mack's stated error (no uplift)", scale=1 / k),
        run("Premium risk from the market curve only", own=False),
        run("No equities", equity=0.0),
        run("Equities 40%", equity=0.4)]).round(1), "sensitivities.csv")

    # Reinsurance on the 2008 underwriting result
    loss = x[:, :5]                                # deviation from expected claims, by line
    prem = inputs.premium[:5].to_numpy()
    expected = inputs["mean"][:5].to_numpy()
    claims = expected + loss
    options = []

    def option(name, net_benefit, margin):
        after = total - net_benefit + net_benefit.mean()
        saved = capital - var(after)
        options.append(dict(option=name, required_capital=var(after), capital_released=saved,
                            annual_cost=margin, value_of_capital_released=COST_OF_CAPITAL * saved,
                            net_value=COST_OF_CAPITAL * saved - margin,
                            break_even_cost_of_capital_pct=100 * margin / saved if saved > 0 else np.nan))
    option("No reinsurance", np.zeros(SIMS), 0.0)
    ceded = 0.25
    # Quota share: cede 25% of premium and claims, receive a 32% ceding commission.
    option("25% quota share, all lines", ceded * claims.sum(axis=1),
           ceded * (prem.sum() * (1 - .32) - expected.sum()))
    j = LINES.index("othliab")
    option("25% quota share, other liability only", ceded * claims[:, j], ceded * (prem[j] * (1 - .32) - expected[j]))
    for lo, hi in ((.65, .85), (.70, .90)):
        recovery = np.clip(claims.sum(axis=1) - lo * prem.sum(), 0, (hi - lo) * prem.sum())
        # Reinsurer charges expected recoveries plus 25% of their standard deviation.
        option(f"Stop loss: {hi - lo:.0%} of premium above a {lo:.0%} loss ratio", recovery, .25 * recovery.std())
    # Adverse development cover: the reinsurer takes old reserves' overrun between 100% and 200% of best estimate.
    # Its premium is paid once but its capital relief lasts for years, so this one-year test is harsh on it.
    # Level 5 repeats the comparison over five years.
    for name, cols in (("product liability", ["prodliab"]), ("product and other liability", ["prodliab", "othliab"])):
        idx = [5 + LINES.index(c) for c in cols]
        best = inputs["mean"].iloc[idx].sum()
        recovery = np.clip(x[:, idx].sum(axis=1), 0, best)
        option(f"Adverse development cover: {name} reserves", recovery, .25 * recovery.std())
    save(pd.DataFrame(options).round(1), "reinsurance.csv")

    # Reverse stress: what does a year that consumes exactly the required capital look like?
    near = np.argsort(np.abs(total - capital))[:2000]
    save(pd.DataFrame([(n, v[near].mean(), 100 * v[near].mean() / total[near].mean()) for n, v in parts],
                      columns=["component", "average_loss", "share_pct"]).round(1), "reverse_stress.csv")
    save(pd.DataFrame([("Earned premium 2007", premium), ("Best-estimate reserves", reserves),
                       ("Assets held (assumed)", assets), ("Required capital, 99.5% VaR", capital),
                       ("Capital held (assumed)", CAPITAL_COVER * capital), ("99% TVaR", tvar(total)),
                       ("Mack error uplift", k), ("Capital / premium", capital / premium)],
                      columns=["item", "value"]).round(3), "summary.csv")


if __name__ == "__main__":
    main()
