"""python -m pytest ladder/tests -q     (rebuild first with: python ladder/run.py)

Published benchmarks, identities that must hold, and agreement between tools.
"""
import csv
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
L1, L2, L3, L4, L5 = (ROOT / d for d in ("1-junior-life-pricing", "2-intermediate-motor-pricing",
                                        "3-manager-reserving", "4-head-capital", "5-executive-strategy"))
for d in (L1, L3, L4, L5):
    sys.path.insert(0, str(d))
import capital                                                    # noqa: E402
import model                                                      # noqa: E402
import reserving as rv                                            # noqa: E402
import strategy                                                   # noqa: E402
import study                                                      # noqa: E402

# Taylor and Ashe (1983), the standard reserving benchmark (incremental payments)
TAYLOR_ASHE = [
    [357848, 766940, 610542, 482940, 527326, 574398, 146342, 139950, 227229, 67948],
    [352118, 884021, 933894, 1183289, 445745, 320996, 527804, 266172, 425046],
    [290507, 1001799, 926219, 1016654, 750816, 146923, 495992, 280405],
    [310608, 1108250, 776189, 1562400, 272482, 352053, 206286],
    [443160, 693190, 991983, 769488, 504851, 470639],
    [396132, 937085, 847498, 805037, 705960],
    [440832, 847631, 1131398, 1063269],
    [359480, 1061648, 1443370],
    [376686, 986608],
    [344014]]


@pytest.fixture(scope="module")
def benchmark():
    t = np.full((10, 10), np.nan)
    for i, row in enumerate(TAYLOR_ASHE):
        t[i, : len(row)] = np.cumsum(row)
    return t


@pytest.fixture(scope="module")
def tables():
    rows = list(csv.DictReader(open(model.DATA)))
    return {n: model.Table(n, rows) for n in dict.fromkeys(r["table"] for r in rows)}


@pytest.fixture(scope="module")
def schedule_p():
    return pd.read_csv(ROOT / "data" / "schedule_p.csv.gz")


# Level 1 ---------------------------------------------------------------
def test_reserves_agree_two_ways_and_end_at_zero(tables):
    for t in tables.values():
        q = [t.q(45, k) for k in range(20)]
        net, _ = model.premiums(q)
        a, b = model.reserves(q, net), model.reserves_recursive(q, net)
        assert np.allclose(a, b, atol=1e-4) and abs(b[-1]) < 1e-4


def test_gross_premium_covers_benefits_and_expenses(tables):
    q = [tables["SA85-90"].q(35, k) for k in range(20)]
    _, g = model.premiums(q)
    a, ann = model.values(q, model.INTEREST)
    outgo = (model.SUM_ASSURED * a + model.INITIAL_EXPENSE + model.RENEWAL_EXPENSE * (ann - 1)
             + model.INITIAL_COMMISSION * g + model.RENEWAL_COMMISSION * g * (ann - 1))
    assert g * ann == pytest.approx(outgo)


def test_annuity_identity():
    q = [0.01] * 10
    a, ann = model.values(q, 0.05)                 # endowment assurance: A = 1 - d * annuity
    assert a + 0.99 ** 10 * 1.05 ** -10 == pytest.approx(1 - 0.05 / 1.05 * ann)


# Level 2 ---------------------------------------------------------------
def test_glm_agrees_with_an_independent_fit():
    d = pd.read_csv(ROOT / "data" / "motor_1973.csv")
    x = [np.ones(len(d))]
    names = []
    for f, base in (("district", 1), ("car_group", "1-1.5l"), ("age_band", ">35")):
        for level in d[f].unique():
            if level != base:
                x.append((d[f] == level).astype(float))
                names.append((f, str(level)))
    x = np.column_stack(x)
    b = np.zeros(x.shape[1])
    b[0] = np.log(d.claims.sum() / d.holders.sum())
    for _ in range(25):                            # iteratively reweighted least squares
        mu = d.holders.to_numpy() * np.exp(x @ b)
        b = b + np.linalg.solve(x.T @ (mu[:, None] * x), x.T @ (d.claims.to_numpy() - mu))
    r = pd.read_csv(L2 / "results" / "motor_relativities.csv").set_index(["factor", "level"]).relativity
    for (f, level), value in zip(names, np.exp(b[1:])):
        assert r[f, level] == pytest.approx(value, abs=6e-4)
    assert mu.sum() == pytest.approx(d.claims.sum())       # a Poisson GLM balances to total claims


def test_burning_cost_is_recomputed_from_raw_losses():
    x = pd.read_csv(ROOT / "data" / "danish_fire.csv").loss_dkk_m
    layers = pd.read_csv(L2 / "results" / "fire_layers.csv")
    for _, l in layers.iterrows():
        assert (x - l.retention).clip(0, l["cover"]).sum() / 11 == pytest.approx(l.burning_cost, abs=1e-3)
        assert l.lower_90 < l.gpd_pure_premium < l.upper_90


# Level 3 ---------------------------------------------------------------
def test_mack_reproduces_published_benchmark(benchmark):
    ult, se = rv.mack(benchmark)
    assert (ult - rv.latest(benchmark)).sum() == pytest.approx(18_680_856, abs=2)
    assert se == pytest.approx(2_447_095, abs=2)


def test_bootstrap_is_close_to_published_benchmark(benchmark):
    # England and Verrall (2002) report a prediction error of about 16% on this triangle.
    s = rv.odp_bootstrap(benchmark, 20_000, np.random.default_rng(1))
    assert s.mean() == pytest.approx(18_680_856, rel=.03)
    assert .14 < s.std() / s.mean() < .18


def test_methods_never_see_the_future(schedule_p):
    line, group, premium, paid, case, incurred = next(study.triangles(schedule_p))
    tri = rv.upper(paid)
    spoiled = np.where(rv.KNOWN, paid, 1e12)
    assert np.isnan(tri[~rv.KNOWN]).all()
    assert np.allclose(rv.chain_ladder(tri), rv.chain_ladder(rv.upper(spoiled)))


def test_premium_fault_is_still_in_the_source():
    c = pd.read_csv(L3 / "results" / "premium_check.csv").iloc[0]
    assert (c.accident_year, c.same_as) == (2001, "othliab") and c.exact_matches == c.insurers == 66


# Level 4 ---------------------------------------------------------------
def test_allocation_adds_up():
    a = pd.read_csv(L4 / "results" / "allocation.csv").set_index("component").allocated_capital
    assert a.iloc[:11].sum() == pytest.approx(a["Required capital (99.5% VaR)"], abs=1)


def test_simulated_margins_match_inputs():
    i = pd.read_csv(L4 / "results" / "inputs.csv")
    for df in (None, 4):                           # the copula must not disturb the margins
        x, _ = capital.simulate(i, capital.correlation(capital.rho_matrix()), np.random.default_rng(3), df)
        assert np.abs(x.mean(axis=0) / i["mean"]).max() < .01
        assert np.allclose(x.std(axis=0) / i["mean"], i.cv, rtol=.04)


# Level 5 ---------------------------------------------------------------
def test_capital_formula_matches_level_4():
    f = strategy.CapitalFormula()
    i, assets = f.inputs, np.array([f.base["Assets held (assumed)"]])
    r = f(i.premium.dropna().to_numpy()[None], i["mean"][5:].to_numpy()[None], assets, .2)[0]
    assert r == pytest.approx(f.base["Required capital, 99.5% VaR"])


def test_recommended_strategy_beats_steady_in_every_test():
    r = pd.read_csv(L5 / "results" / "robustness.csv").set_index("strategy")
    assert (r.loc["H. B, C and G together"] > 0).all()


# Workbooks -------------------------------------------------------------
@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice not installed")
def test_workbooks_recalculate_to_the_python_answers(tmp_path):
    from openpyxl import load_workbook
    books = [L1 / "pricing.xlsx", L3 / "reserving.xlsx", L5 / "board-model.xlsx"]
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp_path, *books],
                   check=True, capture_output=True)
    price, reserve, board = (load_workbook(tmp_path / b.name, data_only=True) for b in books)
    for w in (price, reserve, board):
        for s in w:
            assert not [c.coordinate for row in s for c in row if isinstance(c.value, str) and c.value.startswith("#")]
    p = pd.read_csv(L1 / "results" / "premiums.csv").set_index(["table", "entry_age"]).loc[("SA85-90", 35)]
    assert price["Pricing"]["E6"].value == pytest.approx(p.net_premium, abs=.01)
    assert price["Pricing"]["E7"].value == pytest.approx(p.gross_premium, abs=.01)
    c = pd.read_csv(L3 / "results" / "case_insurer.csv").set_index("line")
    assert reserve["Summary"]["D10"].value == pytest.approx(c.loc["Total (lines independent)"].paid_cl, abs=1)
    plan = pd.read_csv(L5 / "results" / "steady_plan.csv")
    for k, col in enumerate("BCDEF"):              # central case against the mean of 20,000 futures
        assert board["Plan"][f"{col}10"].value == pytest.approx(plan.premium[k], rel=1e-3)
        assert board["Plan"][f"{col}34"].value == pytest.approx(plan.reserves[k], rel=5e-3)
        assert board["Plan"][f"{col}21"].value == pytest.approx(plan.required[k], rel=1e-2)
