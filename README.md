# South African actuarial analyst portfolio

**Hossein Monyemakwele** · Johannesburg · Statistics graduate and IFoA student

[Read the nine-page briefing](brief.pdf) · [Download all seven studies](https://github.com/hosseinmang/Actuarial-Analyst-Portfolio/archive/refs/heads/main.zip) · [Sources and assumptions](sources.md) · [Professional review record](practice.md)

How much can an insurer or pension fund conclude from its published accounts? These studies reproduce reported figures, test alternative assumptions and identify what a decision-maker would still need to know. Extract the ZIP and open **index.html** for interactive controls. The calculations work offline.

## Five projects from junior analyst to executive

[Interactive dashboard](https://hosseinmang.github.io/Actuarial-Analyst-Portfolio/lab/) · [Worked solutions](lab/README.md) · [ASSA and IFoA study map](lab/PATHWAYS.md) · [Excel capital stress test](lab/Capital.xlsx)

| Role | Decision | Evidence |
|---|---|---|
| Junior | Explain who benefited from the earnings change | [IFRS 17 attribution](lab/out/earnings.csv) |
| Intermediate | Decide whether segmentation helps and value contingent benefits | [Poisson and survival models in R](lab/models.R) |
| Manager | Challenge claims estimates against the final diagonal | [SQL](lab/validation.sql) and [SAS](lab/validate.sas) |
| Head of actuarial | Test a funding plan and estimate the cost of a floor | [10,000 paths per spread](lab/out/funding.csv) and [replication](lab/hedge.py) |
| Executive | Set a capital escalation threshold and challenge a bank model | [VBA](lab/CapitalAudit.bas) and [credit backtest](lab/out/credit.csv) |

Run **python lab/rebuild.py** with Python 3.11 and Rscript on PATH. These new studies include simulated scenarios. The roles are educational exercises.

## Seven original decisions

| Study | Finding worth challenging | Evidence |
|---|---|---|
| 01 Mortality surveillance | One weekly alert crossed the threshold after national estimates were revised. | [SAMRC release comparisons](results/vintages.csv) |
| 02 Claims development | In 2021 the gross one-year estimate undershot by R1.51bn while the net estimate overshot by R269m. | [SQL](src/asof.sql) · [Backtest](results/backtest.csv) |
| 03 Funeral pricing | Higher average payments explain around R1.62bn of R2.3bn growth under a volume-first split. Exposure is missing for repricing. | [Excel](pricing.xlsx) · [VBA](src/PricingAudit.bas) |
| 04 Liquidity | Excluding unlisted equity leaves a R2.415bn one-year cushion in a balance-sheet sensitivity. | [Santam company analysis](results/liquidity.csv) |
| 05 IFRS 17 | A R859m post-finance improvement masks opposing changes across shareholder and policyholder interests. | [CSM roll-forward](results/csm.csv) · [SAS](src/controls.sas) |
| 06 Economic capital | Holding the requirement fixed, about 12.82% of available capital separates the group from its lower target. | [Stress grid](results/capital_grid.csv) · [R](src/analysis.R) |
| 07 Pensions | The GEPF’s 119.0% and 81.6% funding ratios use the same assets but different reserve bases. | [Funding](results/funding.csv) · [Contribution illustrations](results/contributions.csv) |

## The actuarial ladder: junior to executive

[Five further projects](ladder/README.md) on real data, one for each career stage: [life pricing](ladder/1-junior-life-pricing), [motor and large-loss pricing](ladder/2-intermediate-motor-pricing), [reserving](ladder/3-manager-reserving), [economic capital](ladder/4-head-capital) and [five-year strategy](ladder/5-executive-strategy). A [pathway map](ladder/PATHWAY.md) links the work to every ASSA and IFoA subject and shows the gaps. Unlike the seven studies, levels 3 to 5 use simulation.

## Explore the tools

- **Python and SQLite** reproduce mortality revisions, claims projections and financing sensitivities. [Model](src/model.py)
- **R** reconciles earnings, contractual service margin, economic capital and pension results. Tested with base R 4.4.1.
- **Excel VBA** runs six pricing ceiling checks and a benefit reconciliation. The [macro-free workbook](pricing.xlsx) works without VBA. The optional [macro-enabled copy](pricing-audit.xlsm) contains [readable code](src/PricingAudit.bas). Run CheckPricing manually in a trusted environment. No automatic macros. The function passed in Excel and flagged a formula replaced by its numeric value.
- **Power BI** has three pages with a chart and detail table on each. Extract the whole repository, open [Portfolio.pbip](PowerBI/Portfolio.pbip) in Power BI Desktop and refresh. Embedded Power Query tables need no credentials or local paths. [Model and DAX measures](PowerBI/Portfolio.SemanticModel/model.bim). Project and report JSON passed Microsoft schema checks. Desktop rendering and DAX execution remain unverified.
- **SAS** provides a separate reconciliation of the IFRS 17 statement. Load [controls.sas](src/controls.sas) and invoke %reconcile with the extracted repository root visible to SAS. Expected group service and net changes are R1,695m and R859m. The SAS code has not run in a SAS environment.

## Reproduce

From the extracted root, with R and Python 3.12 on the executable path, run these commands in order.

    Rscript src/analysis.R
    python src/model.py
    python src/bi.py

Only base R and the Python standard library are required. Keep Python assertions enabled. The first command rebuilds the R tables. The second uses them to rebuild the offline exhibits and analytical outputs. The third regenerates the Power BI source project. The PDF, Excel files and written interpretations are dated release artifacts. Recheck them separately when changing any inputs.

The [data folder](data) contains selected published figures and a SAMRC source manifest. Optional mortality refresh requires openpyxl 3.1.5, internet access and python src/extract.py. The original reports remain with their publishers. Source mappings, historical dates, assumptions, limitations and file checks are documented in [sources.md](sources.md).

Independent educational work with AI-assisted development. No employer or client records were used. Simulation is confined to the new lab. No professional sign-off or independent peer review is claimed.
