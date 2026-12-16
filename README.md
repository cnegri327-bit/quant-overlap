# Quant Overlap

Have the largest quantitative hedge funds become more similar to each other since 2013?

**Short answer:** yes. Renaissance Technologies, Two Sigma, D. E. Shaw and AQR hold more similar portfolios in 2026 than in 2013, even after removing the effect of the growing concentration of the US stock market. More than half of that rise, however, is shared with large multi-manager hedge funds that are not quantitative managers.

## Research question

Have large quantitative investment managers become more similar to each other between 2013 and 2026, even after accounting for the growing concentration of the US stock market? Is the convergence specific to quants?

Why it matters: in August 2007 several quant funds suffered heavy losses at the same time, and a leading explanation is that they held similar positions ([Khandani and Lo](https://web.mit.edu/~alo/www/Papers/august07.html)). Measuring how much their portfolios overlap is a simple way to study this "crowding" using only public data.

## Results

The data cover 54 quarters, from 30 June 2013 to 30 September 2026. Below, "first year" is the average of the four quarters from June 2013 to March 2014, and "last year" the average of the four quarters from December 2025 to September 2026.

![Similarity between the four quant groups over time](figures/similarity_time_en.png)

- **The quant groups converged.** Averaged over the six pairs of groups, the cosine similarity of their portfolios rose from 0.377 to 0.562. Every pair is more similar in the last year than in the first.
- **Not only because of the market.** Part of that rise only says that each fund looks more like the market, which is increasingly concentrated in a few large companies. With the market removed (partial cosine, see [Method](#method)), the similarity still doubled, from 0.164 to 0.325. The rise was not steady: the yearly average went from 0.16 in 2013 to 0.28 in 2019, fell to 0.18 in 2021 and climbed again to 0.36 in 2025.
- **Partly specific to quants.** The quant groups are closer to each other than to the control group (Balyasny, Citadel, Millennium) in 48 of the 54 quarters. But the similarity between quant groups and the control group rose too, from 0.140 to 0.237: about 60% of the rise between quant groups.
- **Multi-manager funds are even more similar.** The three control groups are more similar to each other than the quant groups are in 53 of the 54 quarters, and their partial cosine rose from 0.273 to 0.478.

![Partial cosine by kind of pair over time](figures/control_time_en.png)

| Pairs | Cosine, first year | Cosine, last year | Partial cosine, first year | Partial cosine, last year |
|---|---|---|---|---|
| Quant – quant (6) | 0.377 | 0.562 | 0.164 | 0.325 |
| Quant – control (12) | 0.283 | 0.531 | 0.140 | 0.237 |
| Control – control (3) | 0.340 | 0.683 | 0.273 | 0.478 |

Each point of the charts is the moving average of the last four quarters. The results for every pair and every quarter are in [`results/`](results/), and the full discussion is in [docs/similarity.md](docs/similarity.md).

## Data

- **Source:** [SEC Form 13F Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets), public and free.
- **What they contain:** the quarterly holdings reported by institutional investment managers with at least $100 million in qualifying securities.
- **Period:** June 2013 to September 2026, 55 archives.
- Raw data are **not** stored in this repository. They are downloaded locally into a `data/` folder, which is excluded from Git. The repository holds only code, documentation and aggregated results.

## Method

1. **Groups, not filers.** Each manager files through several legal entities (CIK codes), created, closed and renamed over time. The [fund table](config/funds.csv) lists every entity found for each group, whether it is included and why: 71 CIKs, 27 included. The rule was fixed before computing any similarity. See [docs/fund-selection.md](docs/fund-selection.md).
2. **Portfolios.** For each group and quarter, the reports of its entities are summed, amendments applied, only shares held directly kept (no options, bonds or ETFs), share classes of the same company merged, and the weights computed. The totals of every report are checked against the summary page filed with it, and the weights add up to 1. See [docs/portfolio.md](docs/portfolio.md).
3. **Similarity.** Every pair of groups is compared with two measures: **cosine similarity**, which gives more weight to large positions, and **overlap**, the sum of the minimum weights, which is the share of portfolio held in common.
4. **The market removed.** The portfolio of Vanguard, the largest index manager, stands for the market. The **partial cosine** removes from each portfolio its component along the market and compares what is left. It has the same form as the partial correlation in statistics.
5. **A control group.** Three large multi-manager hedge funds that are not quantitative managers, Balyasny, Citadel and Millennium, are compared with the quant groups in the same way, to check whether the convergence is specific to quants. The rows that Citadel shares with its market maker are removed, since they are trading inventory rather than investment decisions.

The measures and the matrices are explained in [docs/similarity.md](docs/similarity.md), and the SEC tables in [docs/data-tables.md](docs/data-tables.md).

## What the results do not say

- Form 13F reports only **long positions** in US-listed securities: short positions and non-US holdings are not included. This project also keeps shares only, without options and bonds.
- Holdings are a snapshot at **quarter end**, filed up to **45 days later**. They say nothing about trading during the quarter and do not reveal the funds' strategies.
- The market is represented by **one manager**, Vanguard, whose portfolio is close to the market but not equal to it.
- The control group is **small**: three funds stand for all the hedge funds that are not quantitative managers, and they also run quantitative teams among many others.
- Similar holdings are a measure of crowding, not proof that the funds would suffer losses together.

## Reproduce the analysis

Requirements: Python 3.9 or later, standard library only, and about 12 GB of disk space for the raw data.

```
export SEC_USER_AGENT="Name Surname name@example.com"
python3 src/download.py          # download the SEC archives into data/
python3 src/find_funds.py        # check the fund table against every archive
python3 src/series.py            # every quarter -> results/ (a few minutes)
python3 src/charts.py            # line charts -> figures/
python3 -m unittest discover tests
```

Other scripts: `src/compare.py` (similarity matrix for June 2026), `src/heatmap.py` (heat map of that matrix), `src/portfolio.py` (portfolios of June 2026 with their largest positions), `src/filings_map.py` (reports, notices and amendments by quarter).

Automated downloads follow the SEC [fair access policy](https://www.sec.gov/os/accessing-edgar-data): every request declares who is making it in the `User-Agent` header, read from the `SEC_USER_AGENT` environment variable, and no more than 10 requests per second are made. Whenever a case is not handled, for example totals that do not match or an unknown entity of a group, the scripts stop with an error instead of guessing.

## Repository

| Folder | Content |
|---|---|
| `src/` | the scripts |
| `tests/` | 67 tests on small examples with known results |
| `config/` | the fund table |
| `results/` | aggregated results: similarity by pair and quarter, portfolio sizes |
| `figures/` | the charts, in SVG and PNG |
| `docs/` | how each step works and why |

## Related work

- [FinObservatory](https://finobservatory.org/holdings) publishes the portfolio similarity among the 50 largest managers. This project focuses on named quant funds, removes the effect of market concentration, adds a control group and is fully open source.
- Khandani and Lo, [What Happened to the Quants in August 2007?](https://web.mit.edu/~alo/www/Papers/august07.html)

## Disclaimer

Personal project based only on public data. It is not investment advice and expresses no judgement on any firm.

## License

Code released under the [MIT License](LICENSE).
