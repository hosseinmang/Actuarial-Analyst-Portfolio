"""Draw one chart per level from the committed results.   python tools/figures.py"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "DejaVu Sans"})


def chart(title, note, size=(8, 4.2)):
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    ax.set_title(f"{title}\n", loc="left", fontweight="bold", fontsize=12)
    ax.text(0, 1.03, note, transform=ax.transAxes, color=MUTED, fontsize=9)
    ax.set_axisbelow(True)
    return fig, ax


def save(fig, level):
    fig.savefig(ROOT / level / "chart.png", dpi=200, facecolor="white")
    plt.close(fig)


def main():
    d = pd.read_csv(ROOT / "1-junior-life-pricing/results/risk.csv")
    fig, ax = chart("Volume cures bad luck, not a wrong table",
                    "Loss per policy, rand. R1m of 20-year cover sold at age 35 on the light table to heavy-table lives")
    ax.plot(d.policies, d.random_risk_95pct_per_policy, color=BLUE, lw=2, marker="o", ms=8)
    ax.plot(d.policies, d.basis_risk_per_policy, color=ORANGE, lw=2, marker="o", ms=8)
    ax.set_xscale("log")
    ax.set_xticks(d.policies, [f"{x:,}" for x in d.policies])
    ax.minorticks_off()
    ax.set_ylim(0, 32000)
    ax.yaxis.set_major_formatter(lambda v, _: f"R{v:,.0f}")
    ax.grid(axis="y", color=GRID)
    ax.set_xlabel("Policies sold")
    ax.annotate("Expected loss from the wrong table", (3200, 28900), ha="center")
    ax.annotate("Random loss with a 1-in-20 chance", (1300, 8200))
    save(fig, "1-junior-life-pricing")

    d = pd.read_csv(ROOT / "2-intermediate-motor-pricing/results/motor_relativities.csv")
    names = {"district": "District", "car_group": "Car", "age_band": "Age"}
    d["label"] = d.factor.map(names) + " " + d.level.astype(str)
    fig, ax = chart("Young drivers and big engines cost the most",
                    "Claim frequency relative to the base level (1.0), with 95% confidence intervals", (8, 4.8))
    y = np.arange(len(d))[::-1]
    ax.hlines(y, d.lower_95, d.upper_95, color=BLUE, lw=2)
    ax.plot(d.relativity, y, "o", color=BLUE, ms=8, mec="white", mew=1.5)
    ax.axvline(1, color=MUTED, lw=1)
    ax.set_yticks(y, d.label)
    ax.grid(axis="x", color=GRID)
    for yy, v, hi in zip(y, d.relativity, d.upper_95):
        ax.text(hi + .02, yy, "base" if v == 1 and hi == 1 else f"{v:.2f}", va="center",
                bbox=dict(fc="white", ec="none", pad=1))
    ax.set_xlim(.7, 2.1)
    save(fig, "2-intermediate-motor-pricing")

    d = pd.read_csv(ROOT / "3-manager-reserving/results/mack_percentiles.csv")
    fig, ax = chart("Real outcomes landed in the tails too often",
                    f"Where actual payments fell in Mack's predicted range, {len(d)} insurer books, 2007 to 2016")
    n, _ = np.histogram(d.percentile, bins=np.linspace(0, 1, 11))
    ax.bar(np.arange(10), n, width=.9, color=BLUE)
    ax.axhline(len(d) / 10, color=INK, lw=1.2, ls="--")
    ax.text(4.5, len(d) / 10 + 1.5, "expected if the range were right", ha="center")
    ax.set_xticks(np.arange(10), [f"{10*i}-{10*i+10}" for i in range(10)])
    ax.set_xlabel("Predicted percentile")
    ax.set_ylabel("Insurer books")
    ax.grid(axis="y", color=GRID)
    save(fig, "3-manager-reserving")

    d = pd.read_csv(ROOT / "4-head-capital/results/line_returns.csv")
    share = pd.DataFrame({"Premium": d.premium / d.premium.sum(), "Capital": d.allocated_capital / d.allocated_capital.sum()}) * 100
    fig, ax = chart("Product liability: 3% of premium, 32% of underwriting capital",
                    "Share of each, by line of business, %")
    y = np.arange(len(d))[::-1]
    for off, col, colour in ((.2, "Premium", BLUE), (-.2, "Capital", ORANGE)):
        ax.barh(y + off, share[col], height=.37, color=colour, label=col)
        for yy, v in zip(y + off, share[col]):
            ax.text(v + .5, yy, f"{v:.0f}%", va="center")
    ax.set_yticks(y, d.line)
    ax.legend(frameon=False, loc="lower right")
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    save(fig, "4-head-capital")
    print(share.round(1))

    d = pd.read_csv(ROOT / "5-executive-strategy/results/strategies.csv").iloc[1:]
    stress = pd.read_csv(ROOT / "5-executive-strategy/results/steady_under_stress.csv").set_index("test").steady_value_added
    worse = stress["Loss ratios 5 points worse"] - stress["Base"]
    full = {"B plus C": "Grow workers' comp, stop product liability",
            "B, C and G together": "Grow, stop and reinsure together (recommended)"}
    labels = [full.get(s.split(". ")[1], s.split(". ")[1]) for s in d.strategy] + ["Steady plan, but loss ratios 5 points worse"]
    v = np.append(d.against_steady, worse) / 1000
    fig, ax = chart("Pricing discipline matters more than any strategy",
                    "Five-year value against the steady plan, US$ millions", (9.6, 4.6))
    y = np.arange(len(v))[::-1]
    ax.barh(y, v, height=.62, color=[BLUE if x > 0 else ORANGE for x in v])
    ax.axvline(0, color=MUTED, lw=1)
    for yy, x in zip(y, v):
        ax.text(x + (.25 if x > 0 else -.25), yy, f"{x:+.1f}", va="center", ha="left" if x > 0 else "right")
    ax.set_yticks(y, labels)
    ax.set_xlim(-24, 6)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    save(fig, "5-executive-strategy")


if __name__ == "__main__":
    main()
