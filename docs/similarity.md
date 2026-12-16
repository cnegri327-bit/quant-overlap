# Similarity between portfolios

The measures are in [`src/similarity.py`](../src/similarity.py) and the script that applies them to the fund groups is [`src/compare.py`](../src/compare.py). Each portfolio is built as described in [portfolio construction](portfolio.md): one weight per company, ETFs excluded, weights adding up to 1.

## Measures

A portfolio is a list of weights, one per company. Two portfolios are compared with two measures. Both give 1 for identical portfolios and 0 for portfolios with no company in common, and both give the same result whichever portfolio comes first.

### Cosine similarity

The two portfolios are seen as two arrows, one direction per company. The cosine of the angle between them is

$$\cos(a, b) = \frac{\sum_i a_i \, b_i}{\sqrt{\sum_i a_i^2} \, \sqrt{\sum_i b_i^2}}$$

It is 1 when the two portfolios hold the same companies in the same proportions. Since each weight is multiplied by another weight, large positions count much more than small ones.

### Overlap

The overlap is the sum, over all companies, of the smaller of the two weights:

$$\text{overlap}(a, b) = \sum_i \min(a_i, b_i)$$

It is the share of portfolio that the two groups hold in common: 0.40 means that 40% of each portfolio is invested in the same way. Every percentage point counts the same, whether it belongs to a large position or a small one.

The two measures answer slightly different questions, so the project reports both.

### Partial cosine: the market removed

All the groups hold the largest US companies, so part of their similarity only says that each of them looks like the market. The partial cosine removes that part. Each portfolio is split into the part that points in the direction of the market, the portfolio of Vanguard (see [fund selection](fund-selection.md#market-benchmark)), and what is left; the partial cosine is the cosine between what is left of the two portfolios. Written with the cosines that are already computed, with $m$ the market:

$$\text{partial}(a, b) = \frac{\cos(a, b) - \cos(a, m)\cos(b, m)}{\sqrt{1 - \cos(a, m)^2}\,\sqrt{1 - \cos(b, m)^2}}$$

The product $\cos(a, m)\cos(b, m)$ is the similarity that two portfolios would have if the market were all they had in common; the numerator keeps only what goes beyond it, and the denominator brings the result back between −1 and 1. The formula has the same form as the partial correlation in statistics, with cosines in place of correlations.

Unlike the other two measures, the partial cosine can be negative: once the market is removed, two portfolios can lean in opposite directions. If a portfolio points exactly in the direction of the market, nothing is left to compare and `partial_cosine()` stops with an error. On the real portfolios the formula was checked against the cosine of the remainders computed directly: the largest difference is below $10^{-14}$.

Other ways to remove the market were considered, on the data up to June 2026 available when the method was chosen. Comparing active weights (each weight minus the market's) gives much higher values, 0.37 in the first year and 0.82 in the last, but most of that comes from a gap every group shares: in June 2026 the ten largest companies make up 30.4% of the market and between 6.6% and 15.6% of each group, and without those ten companies the measure falls from 0.80 to 0.40. It would measure market concentration again, from the other side, so it was not used. The overlap has no equivalent of the partial cosine: it is reported as it is, next to the overlap of each group with the market.

## Similarity matrix

`similarity_matrix()` compares every group with every group, itself included. Before saving, `compare.py` checks that every group has a similarity of 1 with itself and that the similarity of A with B equals that of B with A. If either check fails, the script stops and no file is written.

## Tests

The measures and the matrix are tested on small portfolios whose results are known in advance: identical portfolios, portfolios with no company in common, values computed by hand, and portfolios whose weights do not add up to 1, which must stop with an error. The partial cosine is also tested on two portfolios that share only the market (result 0), on portfolios with nothing of the market (result equal to the cosine) and on a portfolio identical to the market, which must stop with an error.

```
python3 -m unittest discover tests -v
```

## Run

```
python3 src/compare.py
```

The script reads the data set in `data/`, builds the portfolio of each group, checks the totals declared in `SUMMARYPAGE` and the two matrices, then writes [`results/similarity_2026Q2.csv`](../results/similarity_2026Q2.csv) and prints it.

The file has one row per pair of groups, with the two names in alphabetical order:

| Column | Content |
|---|---|
| `group_a`, `group_b` | the two groups |
| `cosine` | cosine similarity, rounded to 4 decimals |
| `overlap` | overlap, rounded to 4 decimals |

A group compared with itself is left out, and each pair appears only once.

## Results for 30 June 2026

| Pair | Cosine | Overlap |
|---|---|---|
| AQR – D. E. Shaw | 0.6947 | 0.4670 |
| AQR – Renaissance Technologies | 0.5574 | 0.3726 |
| AQR – Two Sigma | 0.5960 | 0.4381 |
| D. E. Shaw – Renaissance Technologies | 0.6342 | 0.3832 |
| D. E. Shaw – Two Sigma | 0.5945 | 0.4450 |
| Renaissance Technologies – Two Sigma | 0.4619 | 0.3715 |

In this quarter every pair of groups holds between 37% and 47% of its portfolio in common. On both measures the most similar pair is AQR and D. E. Shaw, and the least similar is Renaissance Technologies and Two Sigma.

These values were first checked against a separate calculation on the same data. In step 4 the ETF list was extended (see [portfolio construction](portfolio.md#etfs)): the cosine values did not change at 4 decimals and each overlap changed by at most 0.0001.

## Series from June 2013 to September 2026

```
python3 src/series.py
```

The script repeats the work of `compare.py` for every quarter from 30 June 2013 to the latest archive in `data/`: 54 quarters. The SEC data sets start in mid-2013, and the archive for 31 March 2013 holds no report of the four groups, so the series starts in June 2013. For each quarter it builds the portfolios (applying amendments, see [portfolio construction](portfolio.md#amendments)), checks both matrices and keeps one row per pair. It reads every archive, so it takes a few minutes. It writes two files:

- [`results/similarity_series.csv`](../results/similarity_series.csv): the same columns as the file above, plus `period`, the last day of the quarter (for example `2013-06-30`), and `partial_cosine`, the partial cosine rounded to 4 decimals. 54 quarters × 6 pairs = 324 rows.
- [`results/portfolio_sizes.csv`](../results/portfolio_sizes.csv): the number of companies in each group's portfolio, by quarter.

The rows for June 2026 are the same as in `similarity_2026Q2.csv`.

Average of the first four quarters (June 2013 to March 2014) and of the last four (December 2025 to September 2026):

| Pair | Cosine, first year | Cosine, last year | Overlap, first year | Overlap, last year |
|---|---|---|---|---|
| AQR – D. E. Shaw | 0.508 | 0.710 | 0.393 | 0.470 |
| AQR – Renaissance Technologies | 0.348 | 0.438 | 0.321 | 0.356 |
| AQR – Two Sigma | 0.378 | 0.643 | 0.336 | 0.442 |
| D. E. Shaw – Renaissance Technologies | 0.282 | 0.480 | 0.297 | 0.359 |
| D. E. Shaw – Two Sigma | 0.412 | 0.656 | 0.385 | 0.461 |
| Renaissance Technologies – Two Sigma | 0.336 | 0.445 | 0.336 | 0.371 |

On both measures, all six pairs are more similar in the last year than in the first. Averaged over the six pairs, the cosine rises from 0.377 to 0.562 and the overlap from 0.345 to 0.410. The cosine rises more than the overlap: the cosine gives more weight to large positions, so it is the measure most affected by the growing weight of the largest US companies, which the next step deals with.

### With the market removed

Partial cosine, average of the same first and last four quarters:

| Pair | Partial cosine, first year | Partial cosine, last year |
|---|---|---|
| AQR – D. E. Shaw | 0.113 | 0.245 |
| AQR – Renaissance Technologies | 0.131 | 0.288 |
| AQR – Two Sigma | 0.184 | 0.342 |
| D. E. Shaw – Renaissance Technologies | 0.071 | 0.359 |
| D. E. Shaw – Two Sigma | 0.253 | 0.389 |
| Renaissance Technologies – Two Sigma | 0.234 | 0.325 |

Once the market is removed, every pair is still more similar in the last year than in the first: averaged over the six pairs, the partial cosine doubles, from 0.164 to 0.325. The values are lower than the cosine, since the part due to the market is gone, and the order of the pairs changes: AQR and D. E. Shaw, the most similar pair on the cosine, become the least similar, because much of what they share is the market itself. D. E. Shaw and Renaissance Technologies show the largest rise.

The rise is not steady. The yearly average goes from 0.16 in 2013 to 0.28 in 2019, falls to 0.18 in 2021 and climbs again to 0.36 in 2025 (2026 has three quarters only, at 0.31). Across the 324 rows the lowest value is −0.008: once the market is removed, the groups are almost never opposed.

## Similarity with the market

The same script also compares each group with the market benchmark, Vanguard (see [fund selection](fund-selection.md#market-benchmark)). Vanguard is taken out of the portfolios before the pairs of groups are formed, so it never appears in `similarity_series.csv`. For each quarter, `benchmark_rows()` computes both measures between each group and Vanguard and writes them to [`results/benchmark_similarity.csv`](../results/benchmark_similarity.csv):

| Column | Content |
|---|---|
| `period` | last day of the quarter |
| `group` | the fund group |
| `cosine` | cosine similarity with the benchmark, rounded to 4 decimals |
| `overlap` | overlap with the benchmark, rounded to 4 decimals |

54 quarters × 4 groups = 216 rows. `tests/test_series.py` checks the rows on small portfolios with known results, including one where the two measures differ, so that swapped columns would be caught.

Average of the first four quarters and of the last four, as above:

| Group | Cosine, first year | Cosine, last year | Overlap, first year | Overlap, last year |
|---|---|---|---|---|
| AQR | 0.711 | 0.810 | 0.524 | 0.525 |
| D. E. Shaw | 0.625 | 0.763 | 0.478 | 0.487 |
| Renaissance Technologies | 0.369 | 0.345 | 0.361 | 0.310 |
| Two Sigma | 0.361 | 0.597 | 0.359 | 0.376 |

AQR and D. E. Shaw are the groups closest to the market, and Two Sigma moved much closer to it. Renaissance Technologies did not: its cosine with the market fell slightly, from 0.369 to 0.345, while its cosine with the other groups rose. The overlap with the market stays almost flat for every group, while the overlap between groups rose from 0.345 to 0.410.

## Is it specific to quants?

The same script compares the four groups with the control group of three multi-manager hedge funds that are not quantitative managers: Balyasny, Citadel and Millennium (see [fund selection](fund-selection.md#control-group)). For each quarter, `control_rows()` puts the fund groups and the control groups together, builds the rows with `quarter_rows()`, so the measures, the checks of the matrices and the rounding are the same as above, and keeps every pair that includes a control group. The rows go to [`results/control_similarity.csv`](../results/control_similarity.csv), with the same columns as `similarity_series.csv`: 54 quarters × 15 pairs (12 between a quantitative group and a control group, 3 within the control group) = 810 rows. `tests/test_series.py` checks that a pair gives the same row as in `quarter_rows()`, that no pair of two fund groups is kept, that the fund groups are not changed, and that a name found among both stops the script.

Average by kind of pair, first four and last four quarters as above:

| Pairs | Cosine, first year | Cosine, last year | Partial cosine, first year | Partial cosine, last year |
|---|---|---|---|---|
| Quantitative – quantitative (6) | 0.377 | 0.562 | 0.164 | 0.325 |
| Quantitative – control (12) | 0.283 | 0.531 | 0.140 | 0.237 |
| Control – control (3) | 0.340 | 0.683 | 0.273 | 0.478 |

Three things follow, all on the partial cosine, with the market removed:

- **The quantitative groups are closer to each other than to the control group.** The average of the 6 quantitative pairs is above the average of the 12 mixed pairs in 48 of the 54 quarters.
- **Part of their rise is shared.** The similarity between quantitative groups and the control group rose too, from 0.140 to 0.237: by 0.097, about 60% of the rise of 0.160 between quantitative groups. More than half of the convergence of the quants is not specific to them.
- **The control groups are the most similar of all.** The 3 control pairs are above the 6 quantitative pairs in 53 of the 54 quarters, and rose from 0.273 to 0.478. Large multi-manager funds hold portfolios much closer to each other than quantitative funds do.

By control group, the partial cosine with the four quantitative groups goes from 0.059 to 0.217 for Balyasny, from 0.166 to 0.224 for Citadel and from 0.196 to 0.270 for Millennium. Within the control group, Citadel – Millennium stays at 0.416 – 0.426, while the pairs with Balyasny rise from about 0.2 to 0.48 – 0.53. Across the 810 rows the lowest partial cosine is −0.006.

## Figures

```
python3 src/charts.py
```

The script draws two line charts from the results files, in the style of the heat map of June 2026 (`src/heatmap.py`): dark background, monospaced type, 1080 × 1350 pixels, the portrait format that LinkedIn shows at full width on a phone. The colors, the type and the signature shared by all the figures are in `src/style.py`.

- [`figures/similarity_time_en.svg`](../figures/similarity_time_en.svg): the average of the 6 pairs of fund groups, cosine and partial cosine.
- [`figures/control_time_en.svg`](../figures/control_time_en.svg): the average partial cosine of each kind of pair: quantitative – quantitative, quantitative – control, control – control.

Each point is the moving average of the last 4 quarters, so the first point is March 2014: from one quarter to the next the average of the 6 quantitative pairs moves by 0.024 on average, and the average of the 3 control pairs by up to 0.218, against a rise of 0.16 in thirteen years. The last point of each line is therefore the average of the last four quarters, as in the tables above. Both figures share the same scale, from 0 to 0.7, and each kind of pair keeps its color in both. The colors were checked for contrast on the background and for the three common kinds of color blindness, and every line also has its name next to its last value. `tests/test_charts.py` checks the averages, the moving average and the placement on the axes on small series with known results; a period with a missing or repeated pair stops the script.

The PNG images are rendered from the SVG files with Chrome:

```
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=1080,1350 --screenshot="$PWD/figures/control_time_en.png" "file://$PWD/figures/control_time_en.svg"
```

## What these numbers do not say

- **The market is represented by one manager.** The partial cosine removes the direction of Vanguard's portfolio, which is close to the market but not equal to it (see [fund selection](fund-selection.md#market-benchmark)).
- **A small control group.** Three multi-manager funds stand for all the hedge funds that are not quantitative managers. They also run quantitative teams among many others, and Citadel's rows shared with its market maker are removed in full (see [fund selection](fund-selection.md#limits)). With 3 pairs, the control averages move more from quarter to quarter than the others.
- **The limits of Form 13F apply.** Only long positions in US-listed securities are reported, at quarter end (see the [README](../README.md#known-limitations) and [portfolio construction](portfolio.md#not-handled-yet)).
