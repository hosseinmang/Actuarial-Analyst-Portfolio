# Five actuarial decisions

[Open the interactive cases](https://hosseinmang.github.io/Actuarial-Analyst-Portfolio/lab/) · [Study pathways](PATHWAYS.md) · [Download the repository](https://github.com/hosseinmang/Actuarial-Analyst-Portfolio/archive/refs/heads/main.zip)

For offline use extract the ZIP and open lab/index.html. The roles describe the level of judgement expected in each exercise. All decisions below are teaching examples. The insurer, national, clinical, motor and pension populations remain separate. Amounts in the institutional case studies are millions of South African rand unless stated otherwise. See [source tables and disclosure references](../sources.md).

## 01 Junior analyst | Explain the earnings change

**Question from finance** — Can we describe the R859m improvement in Santam Group’s 2024 net insurance service result as an improvement for both interests?

[Signed amounts](../data/service.csv) · [Python reconciliation](run.py) · [Attribution](out/earnings.csv) · [SAS cross-check](../src/controls.sas)

Start with group revenue of 52,317, subtract service expenses of 39,980 and net reinsurance expense of 7,825 to get 4,512. The finance charges of 2,647 and 235 take that to 1,630. The comparative was 771. This measure excludes other components of group profit. Reinsurance held and issued finance are separate lines because asset and liability exposures can move differently.

For revenue R and service margin m, the exact change in service result is (R₁ − R₀)m₀ + R₁(m₁ − m₀). At group level this assigns R326.57m to scale and R1,368.43m to the margin change. Using final revenue for margin assigns the interaction to that term. Mix means these components need not add across interests. The net changes must add.

**Close note** — The shareholder result rose R2,022m. Policyholder and cellholder interests fell R1,163m, including a R1,333m adverse issued finance change. Retain both lines in the committee pack. Ask finance for the underlying rate and exposure bridge before attributing causality. Stop the close if either signed reconciliation or the group aggregation fails. Trace any difference to [the original service and contract movement study](../sources.md).

## 02 Intermediate analyst | Challenge a flat motor rate

[Model](models.R) · [Diagnostics](out/pricing.csv) · [Out-of-fold calibration](out/calibration.csv) · [MASS Insurance source](https://stat.ethz.ch/R-manual/R-devel/library/MASS/html/Insurance.html)

The third quarter of 1973 produced 3,151 motor claims across 23,359 policyholders in 64 grouped cells. A single rate of 13.49 claims per 100 holders conceals substantial variation. A count can exceed one per holder. Treat the common quarter as the exposure window and fit a Poisson model with log mean equal to log holders plus district, engine group and age effects. The offset fixes the exposure coefficient at one. A difference of b in linear predictors multiplies the rate by exp(b). Ordered factor contrasts in R must be combined to recover a particular category comparison.

Hold out one quarter of cells at a time by rotating the levels across four folds. Fit both models afresh each time. Poisson deviance sums 2[y log(y/μ) − y + μ], taking the logarithmic term as zero for zero claims. It falls from 238.94 to 76.22. The full fit’s Pearson statistic divided by residual degrees of freedom is 0.90. It gives little evidence of severe overdispersion here. The under-25 band produced 229 claims against 153.16 flat and 228.63 segmented. For ages 30–35 the segmented fit still misses by 3.23 claims.

**Pricing decision** — Retain segmentation for a time-based validation trial. Small cells, absent claim costs and a single historical quarter rule out a production tariff. Ask for earned vehicle-years, claim severity, expense allocation, current mix and a review of permissible rating factors. Check the impact on customers before any deployment.

### Separate health and life exercise

Use the [NCCTG lung cancer study](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/lung.html) in R survival. The [monthly schedule](out/health.csv) exports aggregates only. At each event time multiply prior survival by 1 − deaths / number at risk. Right-censored patients leave subsequent risk sets. Independent censoring is an assumption. At day 365 estimated survival is 40.9% with a pointwise log-log 95% interval of 33.9% to 47.8%. Only 65 remain at risk just before the endpoint.

For month t use the nearest day to 365t/12. Discount by 1.05 raised to −t/12. A monthly living benefit of 1,000 units in arrears costs 8,145.20 in expected present value. A separate 10,000-unit death payment at month-end costs 5,747.20 using the monthly drop in survival. Both benefits and the annual effective rate are illustrative. A clinical cohort cannot price a general population funeral plan. Compare the [Excel premium ceiling](../pricing.xlsx) and [VBA check](../src/PricingAudit.bas) to understand why a price also needs collections, exposure and expenses.

## 03 Manager | Select a claims development method

[SQL](validation.sql) · [Thirty dated forecasts](out/forecasts.csv) · [Scorecard](out/scores.csv) · [SAS validation](validate.sas)

For each development age and basis match two consecutive estimates for the same accident year. Require three prior pairs known by the forecast origin. The pooled factor is Σ later / Σ earlier. Equal weighting takes the average of individual ratios, giving small years more influence. Multiply the current estimate by the chosen factor. Unchanged carries the latest value forward. The error sign is forecast less observed.

| Basis | Development choice by lowest MAE | 2024 MAE of that choice | Other factor MAE | Unchanged MAE |
|---|---|---:|---:|---:|
| Gross | Pooled | 224.10 | 198.21 | 1,347.40 |
| Net | Equal weight | 81.44 | 77.28 | 861.20 |

Both rankings reverse on the last diagonal. The largest net pooled miss there comes from accident year 2023, roughly R324m low. Five observations per basis share calendar effects and cannot establish superiority. Preserve the development choice for monitoring, report the alternative and investigate the latest cohort with claims and reinsurance teams. The two tests use ten earlier observations each. One published triangle can contain retrospective revisions. These are one-year estimates of changing claims estimates. Booking an ultimate liability would require tail development, payment timing, discounting and the accounting bridge.

To repeat the independent score calculation in SAS, load validate.sas and run %audit(/path/to/repository). Review the four rows against the scorecard. The SAS code awaits execution in SAS.

## 04 Head of actuarial | Challenge a ten-year recovery plan

[Funding paths summary](out/funding.csv) · [GEPF inputs](../data/pensions.csv) · [Hedge model](hedge.py) · [Convergence](out/hedge.csv)

The 2024 accrued liability plus contingency reserves less assets is 1,969,521 + 903,051 − 2,343,754 = 528,818. A full-reserve target creates a shortfall even though assets cover accrued liabilities. The starting annual payroll is 442,430. At equal payroll growth and discount rates each year-end payment has the same present value. Ten payments require 528,818 / (10 × 442,430) = 11.95% of payroll in addition to ordinary contributions. With 5% salary growth and a 7% discount rate the percentage rises to 13.24% because later payments are worth less today.

**Path test** — Resample annual South African CPI from 2000–2025 independently as salary growth. Starting at the shortfall, carry the signed balance forward each year at inflation plus a selected spread and an independent equally likely ±8 percentage point shock. Subtract 12% of that year’s indexed payroll. Use the same 10,000 random paths per spread with seed 2026. This simplified financing account allows surpluses to accumulate under the same rule. It does not revalue plan assets and member liabilities separately.

At zero mean spread the median closes with a surplus of 2.76% of final payroll. The mean residual gap in the worst 5% is 43.58% of payroll. The latter averages the largest 500 outcomes, whereas the 95th percentile locates their boundary. The shock size is assumed. Require separate asset, liability, inflation and demographic projections before proposing contributions. Test serial dependence and membership changes next.

**Investment alternative** — Treat the assets as a hypothetical tradable portfolio. A European put pays max(accrued liability − assets at year one, 0). The accrued strike excludes contingency reserves. At each of n steps set u = exp(σ/√n), d = 1/u and q = [(1.05)^(1/n) − d]/(u − d). Discount the q-weighted continuation values backwards. Delta is the difference in next-step option values divided by the difference in underlying values. At 20% assumed volatility the 400-step cost is 1.19% of assets, rising to 3.54% at 30%. A static strike, frictionless replication and no income make this a teaching benchmark. Seek investable proxies and quantify basis risk before considering a hedge. Its price cannot simply be deducted from the funding simulation.

## 05 Executive | Decide when to escalate

[Capital workbook](Capital.xlsx) · [Optional VBA](CapitalAudit.bas) · [Sixteen stresses](out/capital.csv) · [Banking challenge](out/credit.csv)

**Board paper** — Require a recovery plan before considering distributions under the joint downside. Starting available capital of R15,800m exceeds 145% of the R9,500m requirement by R2,025m. With 5% requirement growth, the maximum loss consistent with that floor is 1 − 1.45 × 9,975 / 15,800 = 8.46%. A 10% loss takes coverage to 142.56%. Restoring the target takes R243.75m of additional eligible capital or about R168.10m of requirement reduction if the numerator is unchanged. These alternatives ignore execution costs and interactions.

Ask treasury to verify capital eligibility and liquidity. Ask risk to rerun the requirement after any action. Reopen the decision only with unrounded capital, a refreshed joint stress, legal review and independent sign-off. The floor is a historical internal economic target. No inference about regulatory solvency follows.

Change C13 and C14 in the workbook. C21 is the signed buffer. For an optional check import CapitalAudit.bas into a trusted macro-enabled copy and run ReviewCapital manually. The workbook itself contains no macros. The module has not been executed here.

**Separate bank risk committee** — Would a higher lending rate alone justify a larger portfolio provision? [Annual WDI observations](out/bank.csv) show the South African nonperforming loan share falling from 4.72% in 2023 to 4.54% in 2024. Multiplying by a hypothetical 45% loss fraction gives R2.04 per R100 of loans in 2024. A stock of troubled loans cannot establish origination default probability or expected credit loss.

[Fit a regression](credit.py) of annual change in the NPL share on last year's lending rate with an intercept. Start with six years, expand by one and forecast each of 2015–2024. Mean absolute error is 0.561 percentage points against 0.455 for zero change. Reject a rate-only overlay. The data are revised annual series with publication lags. Request loan-level transitions, recoveries, exposures, collateral and forward scenarios before assessing impairment.

## Reproduce and update

Run from the repository root using Python 3.11 and R with MASS and survival. Put Rscript on PATH or set RSCRIPT to its executable. No Python package install is needed.

    python lab/rebuild.py

This recreates the new analytical tables and offline page, then runs the tests. Excel and VBA are reviewed separately. The seven original studies have [their own rebuild](../README.md). The preceding report is a dated interpretation of the committed inputs.

For a reviewed data update run these commands on a separate branch.

    python lab/refresh.py
    python lab/rebuild.py
    git diff -- lab

The [WDI snapshot](macro.json) records exact API URLs and provider update dates for [inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=ZA), [lending](https://data.worldbank.org/indicator/FR.INR.LEND?locations=ZA) and [bank NPLs](https://data.worldbank.org/indicator/FB.AST.NPER.ZS?locations=ZA). Missing years stay missing. A refresh that loses a previously observed year stops before replacement. Review historical revisions, update the written decisions and retain prior versions in Git. Recheck the audited institutional inputs against their annual reports before changing years. R package datasets remain fixed historical exercises.

Review [practice obligations](../practice.md) before reuse. No external peer review is recorded. AI-assisted educational work.
