# Level 5, Executive: where should the insurer go in the next five years?

**The problem.** The chief executive of the Level 3 and 4 insurer has eight options: hold steady, grow the best line, close the worst, change the investments, reinsure the past, or combine these. Which one creates the most value without risking the company?

**The answer.** Grow workers' compensation, stop writing product liability and reinsure the old liability claims, *together*. That adds US$3.2m of value over a steady plan, cuts the chance of needing new capital from 0.7% to 0.2%, and stays ahead of the steady plan in all five tests. But **pricing discipline matters far more**: loss ratios five points worse would cost US$20.8m.

Read the one-page [board paper](board-paper.md).

![Five-year value of each strategy against the steady plan](chart.png)

| Strategy | Value against steady, $m | Value in a bad case (1 in 20), $m | Chance of needing capital |
|---|---:|---:|---:|
| A. Steady, 3% growth | 0.0 | 102.7 | 0.7% |
| B. Grow workers' compensation 12% a year | +1.8 | 103.3 | 1.0% |
| C. Stop writing product liability | +0.5 | 104.1 | 0.3% |
| D. B and C | +2.3 | 104.7 | 0.4% |
| E. No equities | -6.0 | 93.6 | 1.5% |
| F. 40% equities | +3.1 | 105.2 | 1.6% |
| G. Reinsure old liability reserves | +0.8 | 106.3 | 0.3% |
| **H. B, C and G** | **+3.2** | **108.9** | **0.2%** |

## How it works

Each of 20,000 futures runs the company for five years: premiums, claims, payments, investments, tax, required capital and dividends. All strategies face the *same* futures, so a difference between them is not luck. The value of a strategy is

$$V = \sum_{t=1}^{5} \frac{D_t}{(1+r)^t} + \frac{K_5}{(1+r)^5}, \qquad r = 3.5\% + 8\%$$

where $D_t$ is the dividend (negative if owners must put money in) and $K_5$ is closing capital. Capital above 150% of the requirement is paid out. Below 100%, owners must top it up.

Required capital is recalculated every year with a square-root formula $\sqrt{w^\top R\, w}$ calibrated to Level 4.

**Market scenarios** are real consecutive five-year stretches of US history, so equities, bonds and inflation keep their true relationships, 1973 and 1974 included. Only returns *above cash* are used. Raw returns would import the double-digit interest rates of that era and flatter every plan.

## Business, accounting and economics

- **Strategy.** Closing product liability alone adds little, because its capital is tied up in old claims (Level 4). Closing it *and* reinsuring the past is what frees the money to grow.
- **Why reinsurance passes here but failed in Level 4.** The premium is paid once and the relief lasts for years. A one-year test misses that. Decisions about multi-year contracts need a multi-year model.
- **Accounting.** [board-model.xlsx](board-model.xlsx) splits profit into insurance service result and investment return, in the style of IFRS 17. It does not discount reserves or show a risk adjustment, so it is not an IFRS 17 statement.
- **Economics.** Value is created only when the return beats the 11.5% that owners could expect elsewhere for similar risk. The steady plan adds US$19.3m over the US$127m invested. Five points on the loss ratio wipes that out.
- **More equities look attractive, with a catch.** Strategy F almost matches H on average, but its chance of a capital call is eight times higher and its gain rests on equities continuing to beat cash as they did from 1969 to 1991.

## Does the ranking survive if we are wrong?

Value against the steady plan, US$ million:

| Strategy | Base | Loss ratios +5 pts | Loss ratios +10 pts | Growth costs double | Business sold at 1.3 times net assets |
|---|---:|---:|---:|---:|---:|
| D. Grow and stop | 2.3 | 1.4 | 0.3 | -0.1 | -0.1 |
| F. 40% equities | 3.1 | 3.3 | 3.6 | 3.1 | 5.4 |
| **H. Grow, stop and reinsure** | **3.2** | **2.2** | **1.1** | **0.9** | **0.2** |

H is never behind steady, but its lead shrinks to almost nothing if the business is valued on size.

## What a reviewer should challenge

- Opening capital (150% of requirement), expenses, tax, investments and the cost of growth are assumptions. The filings do not give them.
- Expected loss ratios are the 1998 to 2007 averages with hindsight. A real 2007 board would have been less sure, and US insurance prices fell after 2007.
- There are 194 overlapping five-year windows, but only about four that do not overlap. Market tails are thin on evidence.
- The gain from the best strategy is about 2% of company value. That is well within what the model could get wrong. The ranking and the direction are more reliable than the number.

**Tools:** Python for the simulation, Excel for the directors' model (yellow cells are levers).

**Subjects:** ASSA A113, A311, N211, F105, F106, F203. IFoA CB1, CB3, CP1, CP3, SP5, SP9, SA3.
