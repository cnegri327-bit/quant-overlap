# Fund selection

The fund table is [`config/funds.csv`](../config/funds.csv). It lists every SEC filer (CIK) found for each group, says whether it is included in the analysis and why.

## Unit of analysis

The project compares **groups**, not single CIK codes. A group such as Two Sigma files through many legal entities, and these entities are created, closed and renamed over time. Comparing one entity per group could create changes in similarity that come only from a change of entity.

## Rule

For each group, the portfolio is the **sum of all holdings reports filed by its investment management entities**.

- **Included:** entities that file a holdings report or a combination report as investment managers.
- **Excluded, notices:** entities that file a `13F NOTICE`. They have no holdings of their own in the data: another entity of the same group reports them, so including them would add nothing.
- **Excluded, market makers:** broker-dealers whose holdings are trading inventory kept to provide liquidity, not investment decisions. When an included entity names a market maker as an other included manager in its report, the rows it shares with the market maker are removed (see [Citadel](#citadel) below).

The rule on notices is applied to each filing, not once per entity, because an entity can file a notice in one quarter and a holdings report in another. AQR Arbitrage (CIK 0001167456, called CNH Partners in 2013) filed a notice for 30 June 2013, with its holdings reported by AQR Capital Management, and its own holdings report for 30 June 2026. It is therefore included, and its notices are skipped. A notice filed by an included entity is skipped only if every manager it names in `OTHERMANAGER` is an included entity of the same group; otherwise the script stops, since the holdings could be missing. Amended notices (`13F-NT/A`) are treated in the same way. Before the comparison every CIK in `OTHERMANAGER` is padded with zeros to 10 digits, because one notice (Vanguard Group, 31 March 2026) writes a CIK with 9.

The rule was fixed before computing any similarity, so that it cannot be chosen to obtain a particular result.

## Groups in the table

The table covers every archive from June 2013 to November 2026. It lists 71 CIKs, 27 of them included: 39 CIKs and 7 included for the four fund groups, 12 and 11 for the market benchmark, 20 and 9 for the control group.

| Group | CIKs | Included | Notes |
|---|---|---|---|
| Renaissance Technologies | 1 | 1 | Single filer |
| Two Sigma | 27 | 3 | Two Sigma Investments and Two Sigma Advisers report the group's holdings, and 23 funds file notices reported by one of them or by Two Sigma Ventures. Two Sigma Ventures filed its own holdings report for four quarters only, from 31 December 2021 to 30 September 2022, with 1 to 3 venture holdings each time. Two Sigma Securities is a market maker. |
| D. E. Shaw | 8 | 1 | 7 entities file notices reported by D. E. Shaw & Co., Inc. |
| AQR | 3 | 2 | AQR Capital Management and AQR Arbitrage each report part of the group's holdings. AQR Arbitrage filed as CNH Partners until 2014, with notices until 31 December 2014. |
| Vanguard (benchmark) | 12 | 11 | Market benchmark, not one of the funds: see [below](#market-benchmark). |
| Balyasny (control) | 2 | 2 | Control group, not one of the funds: see [below](#control-group). |
| Citadel (control) | 5 | 2 | Control group: see [below](#control-group). |
| Millennium (control) | 13 | 5 | Control group: see [below](#control-group). |

Among the fund groups and the benchmark, twelve CIKs appear only in older archives: 11 entities that filed notices, all reported by an included entity of their group, and Two Sigma Ventures. Two Sigma Ventures is included because the rule above includes every entity that files a holdings report as an investment manager; its holdings were worth between 10 and 50 million dollars, against tens of billions for the rest of Two Sigma.

## How the table is checked

```
python3 src/find_funds.py
```

The script searches the manager names of every archive in `data/` for each group (for AQR also the former name CNH Partners, for Vanguard also JustInvest, and for the control groups the entities whose names do not contain the group's name: Ashler Capital, four Millennium entities and Longaeva Partners) and compares the results with the table. It reports a problem when:

- a filer of the group is missing from the table;
- a CIK appears twice;
- a CIK is assigned to the wrong group.

Whether a notice filed by an included entity is covered by another included entity of its group is checked when the portfolio is built, by `check_notices()` in `portfolio.py`. On all 55 archives the check passes.

## Market benchmark

All four groups hold the largest US companies, and the share of those companies in the market grew over the period. Two groups can become more similar only because both follow the market more closely, without making any choice in common. To separate the two effects, each group is compared with a portfolio that stands for the market.

The 13F data sets give no market value of the companies, so the market is represented by a portfolio in the same data, built with the same rules: the holdings of **Vanguard**, one of the two largest index managers. An index fund holds every company of its index in proportion to its market value, so most of Vanguard's portfolio follows the market. It is close to the market, not equal to it: Vanguard also runs some actively managed funds, and Form 13F covers only long positions in US-listed securities.

Vanguard is a fifth group in `funds.csv`, named in `BENCHMARK` in `find_funds.py`. `compare.py` and `series.py` take it out of the portfolios before the similarity matrix is computed, so it is never one of the pairs of funds. Adding it left `similarity_2026Q2.csv`, `similarity_series.csv` and `portfolio_sizes.csv` unchanged.

The group follows the rule above:

- **Until 31 December 2025** Vanguard Group (CIK 0000102909) reports the holdings of the whole group, and the other Vanguard entities file notices reported by it. From 31 December 2021 it files a combination report, because Vanguard Personalized Indexing Management reports its own part.
- **From 31 March 2026** the group is reorganised: Vanguard Group files a notice naming 10 entities, and each of them files its own holdings report. The two new entities, Vanguard Capital Management and Vanguard Portfolio Management, report most of the value.
- **Vanguard Marketing Corporation** reports a single Vanguard ETF in 2026. It is included because the notices of Vanguard Group name it, and its only holding is removed by the ETF rule.
- **Vanguard Personalized Indexing Management** filed as JustInvest LLC until 31 December 2021. Before joining Vanguard, from March 2020 to September 2021, it was an independent manager; the table has no dates, so it is included in those quarters too. In every one of those quarters its holdings were below 0.03% of the value declared by Vanguard Group.
- **Vanguard Capital Wealth Advisors** is excluded: it is an adviser in Denver with about 120 holdings, never named by a Vanguard entity and naming none.

The portfolio is built for all 54 quarters, with the totals checked against `SUMMARYPAGE` and the weights adding up to 1. It holds 3,750 companies in June 2013 and 4,326 in September 2026, and the change of structure leaves no jump: 4,272 companies in December 2025, 4,316 in March 2026, 4,333 in June 2026. Its largest position grows from 2.1% of the portfolio in June 2013 to 6.8% in September 2026: the concentration of the market that the next step has to separate from the similarity between the groups.

## Control group

The similarity between the four quantitative groups rose over the period, also once the market is removed (see [similarity](similarity.md#with-the-market-removed)). That rise could be shared by every large hedge fund, for example because they all crowd into the same companies, and then it would say nothing about quantitative funds. To test this, the four groups are compared with a **control group** of large multi-manager hedge funds that are not quantitative managers: **Balyasny**, **Citadel** and **Millennium**. Each runs many independent investment teams under one firm and reports their holdings together, as the quantitative groups do.

The three groups are named in `CONTROL` in `find_funds.py`. Like Vanguard, they are taken out of the portfolios before the pairs of fund groups are formed, so `similarity_2026Q2.csv`, `similarity_series.csv`, `portfolio_sizes.csv` and `benchmark_similarity.csv` are unchanged. Point72 Asset Management, of the same kind, is left out because it files under its own CIK only from 2014, after the start of the series.

The rule above applies to the three groups as to the others. What is specific to each:

### Balyasny

Balyasny Asset Management (filing as an LLC until 2022) reports the holdings of the group. From 31 March 2025 Longaeva Partners, an entity of the group, reports part of them in its own filing, between 0.7% and 5.4% of the group's value; both are included.

### Citadel

Citadel Advisors reports the holdings of the group, and Citadel Advisors II files notices reported by it. Ashler Capital, an entity of the group, filed its own holdings report from 31 March to 31 December 2018, about 1% of the group's value; it is included. Citadel Securities GP files its own reports as a market maker and is excluded.

From 30 June 2018 Citadel Advisors also names Citadel Securities GP as an other included manager in its report (`OTHERMANAGER2`), and marks each row it shares with it (`OTHERMANAGER` in `INFOTABLE`). These rows are trading inventory of the market maker, so `remove_market_makers()` in `portfolio.py` removes them, after the totals are checked against `SUMMARYPAGE`, since the declared totals include them. The market maker is found by name, `MARKET_MAKERS`, because older rows of `OTHERMANAGER2` have no CIK; its name is written the same way in all 39 rows of `OTHERMANAGER2` that give it, and in Citadel Advisors' reports it is always manager number 1. A row of such a filing that names more than one manager would stop the script; none does. In the quarters checked by hand, the removed rows are 17.3% (June 2018), 20.8% (December 2019), 26.9% (December 2022) and 24.0% (September 2026) of the value of Citadel's shares after the other filters; in September 2026 they take the portfolio from 4,328 to 2,723 companies.

### Millennium

Millennium Management reports the holdings of the group in a combination report. Until 30 September 2015 four entities of the group, Decade, Catapult, Green Arrow and Blue Arrow Capital Management, filed their own holdings reports, together 6% to 9% of the group's value; they are included. Two entities file notices. **WorldQuant Millennium Advisors**, which files its own reports from 2018 with 2% to 9.5% of the group's value, is a joint venture with WorldQuant, a quantitative manager: it is excluded, so that the control group holds no team that is quantitative by design.

### Namesakes

Six filers have the name of a group without being part of it: Citadel Investment Advisory, an adviser in Ohio, and five managers with Millennium in their name. None of them is named by an entity of the group or names one, so they are excluded.

### Totals that do not match

Five filings of the control groups do not match the totals declared in `SUMMARYPAGE` within the rounding tolerance. Each was checked by hand, and only its exact difference is accepted, in `KNOWN_DIFFERENCES` (value) and `KNOWN_ROW_DIFFERENCES` (number of rows) in `portfolio.py`:

| Filing | Difference | Explanation |
|---|---|---|
| Citadel Advisors, 31 December 2013 | 1 row fewer than the 9,585 declared | The value matches exactly; the report says that a confidential holding was omitted |
| Balyasny, 31 December 2014 | value 412 thousand dollars above the declared total (0.004%) | The rows match; slightly above the tolerance of 313 |
| Balyasny, 30 June 2015 | 1 row fewer than the 1,120 declared | The value is within the tolerance |
| Balyasny, 30 June 2016 | 100 rows fewer than the 1,227 declared | The value matches exactly: 1,227 is a typing error for 1,127 |
| Balyasny, 31 December 2020 | 14 rows and 4.3 billion dollars more than declared | The summary page repeats word for word the totals of 30 September 2020 (1,245 rows, 13.6 billion); the 18.0 billion read lies between September 2020 and March 2021 (20.3 billion) |

### Portfolios

The portfolios of the three groups are built for all 54 quarters, with the totals checked and the weights adding up to 1. In June 2013 they hold 379 (Balyasny), 2,614 (Citadel) and 2,393 (Millennium) companies; in September 2026, 1,908, 2,723 and 3,640.

### Limits

- **Not purely discretionary.** Multi-manager funds also run quantitative teams among their many others. The control group is made of firms that are not quantitative managers as a whole, not of funds without any quantitative strategy.
- **Citadel's shared rows.** A row shared with the market maker is removed in full, though part of the position could be a decision of Citadel Advisors' own teams.
- **Three groups only.** The control group gives 3 pairs among its members, against 6 pairs of quantitative groups and 12 mixed pairs, so its averages move more from quarter to quarter.
