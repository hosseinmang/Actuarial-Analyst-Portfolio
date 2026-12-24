# The actuarial ladder: junior to executive

Five projects on real data, one for each stage of an actuarial career. Each solves a problem that person would face, explains the maths, statistics, business, accounting and economics in plain words, and says what a reviewer should challenge.

| Level | Question | Answer | Tools |
|---|---|---|---|
| [1. Junior](1-junior-life-pricing) | Which mortality table should price life cover? | The wrong table loses 79% of premium income, and selling more policies does not help. | Python, SQL, Excel, SAS* |
| [2. Intermediate](2-intermediate-motor-pricing) | Who pays what, and who carries the big losses? | Three rating factors beat a 37-parameter model. A thin-tailed fire model misses the worst losses by a factor of 15. | R, SQL, SAS* |
| [3. Manager](3-manager-reserving) | Which reserve estimate deserves trust? | Across 288 real books, a simple average of methods beat the insurers' own reserves. Textbook 90% ranges were right 71% of the time. | Python, SQL, Excel, VBA |
| [4. Head](4-head-capital) | How much capital, and what uses it? | US$85m. Product liability is 3% of premium and 32% of underwriting capital. | R, Python |
| [5. Executive](5-executive-strategy) | Where should the insurer go next? | Grow, stop and reinsure together. But pricing discipline matters six times more. [Board paper](5-executive-strategy/board-paper.md) | Python, Excel |

\* The SAS programs have not been run, because no SAS licence was available. The VBA was run in LibreOffice but not in Microsoft Excel.

Levels 3, 4 and 5 follow one real insurer: the manager's reserving error feeds the head's capital model, which feeds the executive's strategy.

## More

- [PATHWAY.md](PATHWAY.md) maps every ASSA and IFoA subject, Associate to Fellow, to work in this repository and shows the gaps.
- [ROADMAP.md](ROADMAP.md) says what comes next and how the work is improved each month.
- [DATA.md](DATA.md) gives sources, rights and known faults.

## Run it

Needs Python 3.12 or later and R 4.3 or later.

    pip install -r ladder/requirements.txt
    python ladder/run.py --check
    python -m pytest ladder/tests -q

This rebuilds all the results and compares them with the committed files, then runs the tests. It takes under a minute. GitHub repeats it on every change and once a month.

To rebuild the workbooks, run `build_workbook.py` in the level's folder. To rebuild the data, run `python ladder/tools/fetch_data.py`.

Educational work with AI-assisted development. No qualified actuary has reviewed it, and it is not advice.
