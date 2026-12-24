# Level 3, Manager: which reserve estimate deserves trust?

**The problem.** At year-end 2007 a reserving manager must tell the board how much to hold for claims not yet paid. Several methods disagree, and each gives a range that looks scientific. Which one should the board believe?

This is testable. The data shows what US insurers knew in 2007 *and* what the claims cost by 2016. Every method here sees only the 2007 information and is then marked against the outcome.

**The answer.**

1. **Average several methods.** A simple average of three methods had a typical error of 16.7%, against 24.4% for the insurers' own booked reserves.
2. **Booked reserves leaned high.** Four out of five books held more than they turned out to need. In total they were 8% too high.
3. **Do not trust the textbook range.** Mack's 90% range held the real outcome only 71% of the time.

![Real outcomes fell in the tails of the predicted range too often](chart.png)

| 288 insurer books | Total error | Typical (median) error | Share too low |
|---|---:|---:|---:|
| Booked by the insurer | +8.1% | 24.4% | 22% |
| Paid chain ladder | -2.3% | 21.7% | 49% |
| Case-incurred chain ladder | -7.4% | 17.0% | 51% |
| Cape Cod | +4.2% | 19.5% | 39% |
| **Average of the three methods** | **-1.8%** | **16.7%** | **42%** |

### One insurer, up close

Levels 3 to 5 follow one real mid-sized group with five lines of business (code 5185 in the data).

| US$ million | Booked | Average of methods | Needed in hindsight |
|---|---:|---:|---:|
| Commercial motor | 18.8 | 13.7 | 15.2 |
| Other liability | 41.5 | 39.6 | 36.3 |
| Private motor | 54.2 | 47.9 | 43.2 |
| Product liability | 10.5 | 12.4 | 8.8 |
| Workers' compensation | 39.7 | 31.3 | 29.4 |
| **Total** | **164.6** | **144.8** | **132.9** |

## Data

Regulatory filings (NAIC Schedule P) for accident years 1998 to 2007, followed to 2016, published by the Casualty Actuarial Society. See [DATA.md](../DATA.md).

**A fault found in the source.** For accident year 2001, the workers' compensation premium of all 66 insurers that write both lines is an exact copy of their other liability premium. [premium_check.sql](premium_check.sql) finds it. This work replaces that year with the average of 2000 and 2002.

## The maths

With $C_{i,k}$ the claims paid for accident year $i$ after $k$ years, the **chain ladder** assumes that every year develops alike:

$$\hat f_k = \frac{\sum_i C_{i,k+1}}{\sum_i C_{i,k}} \qquad \hat C_{i,\text{ult}} = C_{i,\text{latest}} \prod_k \hat f_k$$

It is fragile for recent years, where a small payment is multiplied by a large factor. **Cape Cod** steadies it by using an expected loss ratio for the part not yet developed:

$$\hat C_{i,\text{ult}} = C_{i,\text{latest}} + \text{ELR} \cdot \text{premium}_i \cdot \left(1 - \frac{1}{F_i}\right), \qquad \text{ELR} = \frac{\sum_i C_{i,\text{latest}}}{\sum_i \text{premium}_i / F_i}$$

**Mack (1993)** adds a standard error with two parts, the randomness of future payments and the uncertainty in $\hat f_k$, without assuming a distribution. The **bootstrap** (England and Verrall, 2002) resamples residuals to give the whole distribution of the reserve.

## The statistics

If a model's ranges are right, outcomes fall evenly across its predicted percentiles. Here they pile up at both ends (Kolmogorov-Smirnov p < 0.0001). The model knows only the randomness inside the triangle. It cannot see changes in claims handling, law, inflation or business mix. Level 4 uses this result: it widens Mack's error by 1.84 times, the factor that would have captured 90% of outcomes.

## Business, accounting and economics

- **Business.** The case insurer held US$31.7m more than it needed. That is safe, but it is also capital that could not be used or paid out.
- **Accounting.** Cautious reserves lower profit now and raise it later when they are released. IFRS 17 asks for an unbiased estimate plus a *separate, disclosed* risk adjustment, so hidden caution belongs in neither. These US figures are undiscounted. IFRS 17 would discount them.
- **Economics.** Claims for 1998 to 2007 developed through the 2008 recession and a decade of low inflation. Low inflation is one plausible reason why reserves ran off well. It is not a promise that they will again.

## What a reviewer should challenge

- **Survivors only.** The data keeps insurers that filed every year to 2016. Those that failed, often because reserves were too low, are missing. The finding that booked reserves were too high is therefore flattering.
- "Hindsight" is the insurer's own estimate after ten years. It still includes a small provision.
- Totals are dominated by a few very large insurers. The median columns are not.
- Books in the same line share the same economy, so 287 results are not 287 independent tests.

## Tools

- [diagonal.sql](diagonal.sql) rebuilds what was visible in 2007. [reserving.py](reserving.py) holds the methods and [study.py](study.py) runs the test.
- [reserving.xlsx](reserving.xlsx) has the case insurer's triangles with live chain-ladder formulas.
- [ChainLadder.bas](ChainLadder.bas) adds two VBA functions, `CL_Reserve` and `Mack_SE`. Import it with Alt+F11, then File, Import. It was run in LibreOffice, where it matches Python on all five lines. **It has not been run in Microsoft Excel.**
- Tests reproduce the published Taylor-Ashe benchmark: a reserve of 18,680,856 and a standard error of 2,447,095.

**Subjects:** ASSA A212, F103, F203. IFoA CS2, CP2, SP7, SA3.
