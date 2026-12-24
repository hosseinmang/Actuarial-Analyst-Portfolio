# Level 2, Intermediate: who pays what, and who carries the big losses?

**The problem.** An insurer needs two prices. The first is a motor rating table that charges each driver fairly. The second is what to pay a reinsurer to take its largest fire losses.

**The answer.**

1. **Motor.** Three factors, multiplied together, are enough. Under-25s claim 1.71 times as often as over-35s, and cars above two litres 1.50 times as often as 1 to 1.5 litre cars. Districts 1 to 3 are statistically the same, so they could share one rate. District 4 (major cities) needs 26% more.
2. **Fire.** Losses are heavy-tailed. A lognormal model puts the 1-in-200-year loss at DKK 40m. The largest loss *actually seen* in 11 years was DKK 263m. An extreme-value model gives DKK 607m.

![Claim frequency by rating factor](chart.png)

## Data

- **Motor:** 23,359 policyholders and 3,151 claims from one insurer, third quarter of 1973.
- **Fire:** 2,167 Danish fire losses above DKK 1 million, 1980 to 1990.

Both are classic published datasets. See [DATA.md](../DATA.md).

## The maths

**Claim frequency** is a Poisson generalised linear model with exposure as an offset:

$$\log E[N_i] = \log(\text{policyholders}_i) + \beta_0 + \beta_{\text{district}} + \beta_{\text{car}} + \beta_{\text{age}}$$

Each $e^\beta$ is a multiplier in the rating table.

**Large losses** above a high threshold $u$ follow a generalised Pareto distribution (the Pickands-Balkema-de Haan theorem):

$$P(X - u > y \mid X > u) = \left(1 + \frac{\xi y}{\sigma}\right)^{-1/\xi}$$

Here $\xi = 0.50$ (standard error 0.14). At $\xi \ge 0.5$ the variance is infinite, so an average of past losses is a poor guide. The expected cost of a layer $c$ in excess of $r$ is the integral of the survival function from $r$ to $r+c$:

$$\lambda \cdot \frac{\sigma}{1-\xi}\left[g(r)^{1-1/\xi} - g(r+c)^{1-1/\xi}\right], \qquad g(x) = 1 + \xi\,\frac{x-u}{\sigma}$$

## The statistics

| Motor model | Parameters | AIC | Error on unseen cells |
|---|---:|---:|---:|
| Flat rate | 1 | 555.6 | 251.6 |
| **Three main effects** | **10** | **388.7** | **70.0** |
| All two-way interactions | 37 | 418.6 | 202.8 |

- Adding interactions fits the past better and predicts far worse. That is overfitting. The likelihood ratio test agrees (p = 0.62).
- Dispersion is 0.90, so there is no sign of extra-Poisson variation, and a negative binomial model collapses back to Poisson.
- Bühlmann-Straub credibility gives district 4 a weight of 65% and district 1 a weight of 91%. The smaller the district, the more its rate is pulled to the average.

| Fire layer, DKK m | Losses seen | Average past cost a year | Model price a year | 90% range |
|---|---:|---:|---:|---:|
| 20 xs 30 | 15 | 18.5 | 20.9 | 12.1 to 29.8 |
| 50 xs 50 | 7 | 16.3 | 17.0 | 5.6 to 30.4 |
| 150 xs 100 | 3 | 22.5 | 10.8 | 1.2 to 27.8 |
| 250 xs 250 | 1 | 1.2 | 3.7 | 0.1 to 15.1 |

The higher the layer, the less the data can say. At the top, the range matters more than the price.

## Business, accounting and economics

- **Business.** Simple one-way averages give almost the same motor multipliers here, because the factors are spread evenly across the book. That is luck, not a rule. The GLM earns its place by showing which differences are real.
- **Accounting.** Reinsurance premiums reduce insurance profit in most years and recoveries arrive rarely. IFRS 17 shows reinsurance held separately, so a good purchase can look like a steady cost.
- **Economics.** An insurer that charges a flat rate loses its safe drivers to a rival that does not. The rest get dearer to cover, and the flat rate stops being enough.
- **Fairness.** Age predicts claims, but whether it may be used is a legal and social decision. District can stand in for race or income, above all in South Africa.

## What a reviewer should challenge

- The motor data has claim *counts* only. A full premium also needs average claim size.
- The motor data covers one quarter of 1973. It teaches method, not today's rates.
- The fire price has no allowance for expenses, profit, inflation or growth in the number of insured buildings.
- The threshold of DKK 10m is a judgement. Thresholds from 3 to 20 move the 20 xs 30 price between 19.0 and 23.5 ([fire_thresholds.csv](results/fire_thresholds.csv)).

## Tools

- [analysis.R](analysis.R) does all the modelling, in base R and MASS. A test refits the GLM from scratch in Python and gets the same multipliers.
- [motor.sql](motor.sql) gives the one-way view.
- [motor.sas](motor.sas) fits the same GLM. **It has not been run**, because no SAS licence was available.

**Subjects:** ASSA A111, A212, F103. IFoA CS1, CS2, SP8, and part of SP7.
