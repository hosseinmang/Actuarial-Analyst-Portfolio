# Data

All data is real and published. Nothing in [data](data) is simulated. [tools/fetch_data.py](tools/fetch_data.py) rebuilds every file from pinned, checksummed packages.

| File | What it is | Original source | Taken from |
|---|---|---|---|
| `sa_mortality.csv` | Death rates of South African assured lives: SA56-62, SA72-77 and SA85-90 (all, light, heavy) | Actuarial Society of South Africa | SOA table library, tables 209, 210, 993, 994 and 995, in `pymort` 2.0.1 |
| `motor_1973.csv` | Policyholders and claims of one motor insurer, third quarter of 1973 | Baxter, Coutts and Ross (1980), 21st International Congress of Actuaries | R package MASS, in `rdatasets` 0.2.10 |
| `danish_fire.csv` | 2,167 fire losses above DKK 1m, 1980 to 1990 | Mette Rytgaard, Copenhagen Re | R package evir, in `rdatasets` 0.2.10 |
| `schedule_p.csv.gz` | Premiums and claims of US insurers in six lines, accident years 1998 to 2007 followed to 2016, US$ thousands, net of reinsurance | NAIC Schedule P, compiled by S&P Global Market Intelligence for the [Casualty Actuarial Society](https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p) | `chainladder` 0.10.1 |
| `us_markets.csv` | Monthly US equity returns, interest rates and consumer prices, January 1969 to February 1991 | CRSP; McCulloch and Kwon (1993); Stock and Watson (2007) | R packages Ecdat and AER, in `rdatasets` 0.2.10 |

Rights in the data stay with the publishers.

## Known faults and limits

- **Schedule P, workers' compensation, accident year 2001.** The premium is an exact copy of the other liability premium for all 66 insurers that write both. The file is left as published. Levels 3 to 5 replace that year or leave it out.
- **Schedule P keeps survivors only.** Insurers that stopped filing before 2016 are missing.
- **SA56-62 and SA72-77** cover white men only. SA85-90 covers policies, not people, so someone with three policies counts three times.
- **US and European data at Levels 2 to 5.** No public South African claims data covering many insurers with outcomes ten years later was found. The studies at the top of this repository use South African company accounts instead.
- **Market history ends in 1991**, where the interest rate series stops.
