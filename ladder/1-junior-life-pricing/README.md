# Level 1, Junior: which mortality table should price life cover?

**The problem.** A life office sells 20-year term cover of R1 million. It must pick a mortality table. How much does that choice matter, and does selling more policies make a bad choice safer?

**The answer.** The table is the biggest decision in the price. A 35-year-old's gross premium is R4,127 a year on the SA85-90 light table and R7,046 on the heavy table. If cover priced on the light table is sold to people with heavy-table mortality, the office loses R27,941 a policy in present value, 79% of its premium income. That loss is the same with 100 policies or 100,000.

![Random loss falls with volume but the loss from the wrong table does not](chart.png)

| Entry age 35, 20 years, R1m | Net premium | Gross premium |
|---|---:|---:|
| SA56-62 | R3,937 | R4,925 |
| SA72-77 | R3,925 | R4,911 |
| SA85-90 light | R3,234 | R4,127 |
| SA85-90 (all assured lives) | R3,552 | R4,488 |
| SA85-90 heavy | R5,798 | R7,046 |

## Data

Five select-and-ultimate tables of real assured-life experience, published by the Actuarial Society of South Africa. See [DATA.md](../DATA.md). Interest (7%), expenses and commission are assumptions, set at the top of [model.py](model.py).

## The maths

With $q_{[x]+t}$ the chance that someone who bought at age $x$ dies in policy year $t+1$, and $v = 1/(1+i)$:

$$A = \sum_{t=0}^{n-1} v^{t+1}\, {}_tp_{[x]}\, q_{[x]+t} \qquad \ddot a = \sum_{t=0}^{n-1} v^{t}\, {}_tp_{[x]} \qquad P = S\,\frac{A}{\ddot a}$$

$A$ is the expected cost today of R1 of cover, and $\ddot a$ is the value of R1 a year while the policy lasts. The first three years use *select* rates, because people who have just passed underwriting are healthier. The gross premium $G$ also pays for expenses. It solves

$$G\ddot a = S A + E_1 + E_r(\ddot a - 1) + c_1 G + c_r G(\ddot a - 1)$$

The reserve rolls forward one year at a time (the discrete form of Thiele's equation):

$$V_{t+1} = \frac{(V_t + P)(1+i) - S\,q_{[x]+t}}{1 - q_{[x]+t}}$$

It must start and end at zero. The code also computes it a second way, looking forward, and a test checks that the two agree.

## The statistics

- **Risk pooling.** Average random loss per policy shrinks with $1/\sqrt n$. The loss from using the wrong table is a bias, so it does not shrink. This is the difference between random risk and parameter risk.
- **Graduation.** Makeham's law $\mu_x = A + Bc^x$ fits SA72-77 to within 0.7% on average, close enough to suggest that the table was itself smoothed with a Makeham-type formula. It fits the 1985-90 tables less well (about 4%).
- **Selection.** Ignoring the select rates changes the SA85-90 premium by nothing at 35 and 3% at 55.

## Business, accounting and economics

- **Business.** A cheap price attracts exactly the customers it is wrong for. That is adverse selection, and it makes the 79% loss a realistic danger and not a corner case.
- **Accounting.** The policy earns more than it costs early on, because premiums are level and mortality rises. The excess is a liability, not profit. The reserve peaks at R15,848 a policy after 13 years. IFRS 17 would measure current cash flows, a risk adjustment and a contractual service margin instead of this net premium reserve.
- **Economics.** A fall in interest from 7% to 5% adds 4.6% to the gross premium. A 10% rise in mortality adds 8.9%. For term cover, mortality matters more than interest.

## What a reviewer should challenge

- Mortality at ages 20 to 39 *rose* between SA72-77 and SA85-90, while it fell by 14% to 19% at ages 40 to 79 ([improvement.csv](results/improvement.csv)). The groups are not like for like: the two earlier tables cover white men only, so this is partly a change in who was insured. It is not a clean improvement rate.
- The light and heavy tables split lives by market in a segregated society. They show how strongly mortality followed inequality. They are not a basis for treating customers differently today.
- The newest table ends in 1990, before the worst of the HIV epidemic. None of these is fit for a live product.

## Tools

- [model.py](model.py) and [mortality.sql](mortality.sql) produce everything in [results](results).
- [pricing.xlsx](pricing.xlsx) is the same model in live formulas. Change the yellow cells. It matches Python to the cent.
- [pricing.sas](pricing.sas) prices the base case in SAS. **It has not been run**, because no SAS licence was available.

**Subjects:** ASSA A111, A211, A213, F102. IFoA CS1, CS2, CM1, SP2.
