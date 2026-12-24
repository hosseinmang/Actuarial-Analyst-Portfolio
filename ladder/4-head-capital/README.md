# Level 4, Head: how much capital, and what is using it?

**The problem.** The head of actuarial at the Level 3 insurer must answer three questions for the risk committee. How much capital makes failure a 1-in-200 event? Which business uses it? Is reinsurance worth its price?

**The answer.**

1. **US$85 million**, about half of annual premium.
2. **Old claims use it, not new business.** Product liability brings in 3% of premium but uses 32% of underwriting capital, almost all of it for claims that have already happened.
3. **Do not buy a quota share.** It costs US$4.7m a year to release US$3.0m of capital. If the group buys anything, it should be cover on old liability reserves, which releases US$16.9m for US$2.2m.

![Product liability uses far more capital than its share of premium](chart.png)

| Line | Premium, $m | Allocated capital, $m | Return on capital |
|---|---:|---:|---:|
| Workers' compensation | 41.8 | 7.2 | 82% |
| Private motor | 59.0 | 10.3 | 26% |
| Other liability | 44.3 | 17.6 | 19% |
| Commercial motor | 16.8 | 7.6 | 18% |
| Product liability | 5.4 | 20.0 | **3%** |

Returns are before tax and investment income. The remaining US$22m of capital covers market risk.

## Data and assumptions

Volatility and correlation come from real insurer loss ratios, 1998 to 2007 ([DATA.md](../DATA.md)). Reserve uncertainty comes from Level 3. Market returns are real US history from 1969 to 1991. The filings do not give the insurer's own capital, investments or expenses, so these are **assumptions**, listed at the top of [capital.py](capital.py): 35% expenses, 20% equities, 0.5 correlation between new and old business in a line, and an 8% cost of capital.

## The maths

Required capital is the 99.5% value at risk of the loss $L = \sum_j X_j$ against plan. A **copula** joins the separate risks:

$$F(x_1,\dots,x_n) = C_R\big(F_1(x_1),\dots,F_n(x_n)\big)$$

Capital is shared out by the **Euler** rule. Each risk is charged for its average loss in the worst 1% of years:

$$\text{share}_j = \frac{E[X_j \mid L \ge \text{VaR}_{99\%}]}{E[L \mid L \ge \text{VaR}_{99\%}]}$$

The shares add up exactly. Risks that offset others are charged less.

**Volatility** for each line blends two sources. A market curve $a + b/\text{premium}$ says how loss-ratio variance falls with size, down to a floor $a$ that size cannot remove. The insurer's own ten years are then weighted in by empirical Bayes:

$$\tilde s^2 = \frac{d_0\, s^2_{\text{market}} + d\, s^2_{\text{own}}}{d_0 + d}$$

Its own history gets 70% to 79% of the weight.

## The statistics

Do lines of business go wrong together? [dependence.R](dependence.R) checks real insurer-years.

- Links are real but weak. Correlations run from 0.10 to 0.32 where there is enough data.
- A Gaussian copula fits better than any Student-t copula tried, so ten ordinary years show no extra clustering of disasters. They also contain no mega-catastrophe, so this is weak comfort.

| If we are wrong about... | Required capital changes by |
|---|---:|
| Line correlations: all 0.5 instead of 0.1 to 0.3 | +26% |
| Reserve error: Mack's own figure, without the Level 3 uplift | -25% |
| Independence of underwriting and markets: 0.25 correlation | +12% |
| Tail clustering: Student-t copula with 4 df | +10% |
| Own loss history: ignore it and use the market curve | +8% |

The second row is the important one. A team that took the textbook reserve error at face value would hold a quarter less capital.

## Business, accounting and economics

- **Business.** Closing product liability to new customers would *not* release its capital soon. The capital backs old claims. This drives the Level 5 strategy.
- **Accounting.** Economic capital is not shareholders' equity in the accounts. Equity depends on how reserves and assets are measured, while this asks how much could be lost.
- **Economics.** Reinsurance is worth buying when the capital it releases, times the cost of capital, exceeds the profit given away. On this one-year test nothing passes at 8%. The cover on old reserves is nearest, breaking even at 12.8%. Its premium is paid once while its benefit lasts for years, so Level 5 tests it again over five years, and the answer changes.

## What a reviewer should challenge

- Risks run to final settlement, not over one year as in Solvency II or South Africa's SAM. The figure is not a regulatory capital requirement.
- There is no catastrophe, credit, operational or inflation risk module here.
- Reinsurance prices are a formula (expected recovery plus 25% of its standard deviation), not quotes.
- Loss-ratio volatility uses hindsight that was not available in 2007.
- Allocating old-reserve capital to a line's *current* profit is a harsh view of product liability. It is useful for asking the question, not for judging today's underwriters.

**Tools:** R for the copulas, Python for the simulation (200,000 years).

**Subjects:** ASSA A311, F106, F203. IFoA CS2, CP1, SP7, SP9, SA3.
