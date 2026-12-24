# Roadmap

## How this improves

Once a month:

1. **Check.** GitHub rebuilds every result and runs the tests. Any drift fails the build.
2. **Refresh.** Compare the ASSA and IFoA subject lists with [PATHWAY.md](PATHWAY.md), and look for newer data.
3. **Fix.** Take one point from a "What a reviewer should challenge" list and deal with it.
4. **Extend.** Build the next project below.
5. **Record.** Update the pathway map and the log, and open a pull request for review.

## Next projects

| Order | Project | Closes | Data already located |
|---|---|---|---|
| 1 | Bank lending: credit scoring and expected credit loss under IFRS 9 | F107, SP10, part of F207 and SA10 | 4,454 real loan applications (`modeldata` credit_data) |
| 2 | Options and interest rates: price, hedge and measure hedging error on a real index | SP6, CM2, A214 | Daily DAX, SMI, CAC and FTSE, 1991 to 1998 (R `EuStockMarkets`) |
| 3 | Medical scheme pricing: visits, hospital stays and risk equalisation | F108, SP1, part of F201 and SA1 | 4,406 real patients (`AER` NMES1988) |
| 4 | Pension valuation: projected benefits, funding and liability-driven investment | F204, SP4, SA4 | GEPF valuation report, already used in study 7 |
| 5 | Life office: multiple decrements, profit testing, IFRS 17 and SAM life capital | A213, F102, F202, SA2 | SA85-90 tables, already here |
| 6 | Survival models: Markov and Cox models with time-to-event data | Rest of A212, CS2 | R `survival` package datasets |

## Known weaknesses to fix

- Levels 2 to 5 use US and European data. Replace it if comparable South African data appears.
- The SAS programs need a run in SAS, and the VBA a run in Excel.
- Level 4 has no catastrophe, credit or operational risk.
- Level 5 needs a longer market history than 1969 to 1991.

## Log

| Date | Change |
|---|---|
| December 2026 | First version: five levels, pathway map, tests and monthly rebuild |
