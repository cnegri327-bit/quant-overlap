# Portfolio construction

The code is [`src/portfolio.py`](../src/portfolio.py). For each fund group it builds the portfolio held at the end of one quarter and the weight of each company in it.

## Steps

1. **Filings.** The included CIKs of the group (see [fund selection](fund-selection.md)) are looked up in `SUBMISSION` of the quarter's archive and of every later archive, since amendments can arrive months or years after the original report, keeping only filings whose `PERIODOFREPORT` is the quarter studied. Each archive is matched to the quarter that most of its filings report on (`archive_periods()`). Holdings reports (`13F-HR`) are kept. A notice (`13F-NT`) has no holdings and is skipped, but only if every manager it names in `OTHERMANAGER` as reporting its holdings is an included entity of the same group; otherwise the script stops (see [fund selection](fund-selection.md#rule)). Amendments (`13F-HR/A`) are applied as described in [amendments](#amendments) below. Any other type stops the script.
2. **Holdings.** `INFOTABLE` (up to about 3.8 million rows per archive) is read one row at a time, keeping only the rows of the filings used, so a whole table is never loaded into memory.
3. **Check.** For each filing used, the number of rows must equal `TABLEENTRYTOTAL` in `SUMMARYPAGE`, and the sum of `VALUE` must equal `TABLEVALUETOTAL` within half a unit per row. The check runs before any filter. If it fails, no portfolio is computed. The tolerance comes from rounding: before 2023 values are reported in thousands of dollars, each row is rounded to the nearest thousand, and the declared total is not, so the two can differ by at most 0.5 per row. In the archive for 30 June 2013, 68% of all holdings reports match exactly and 91% match within this limit; the Renaissance Technologies report differs by 13 thousand dollars out of 38.1 billion, against a limit of 1,378 thousand for its 2,756 rows. Over the 54 quarters one filing of the four fund groups differs by more than rounding can explain: the AQR Capital Management report for 31 March 2015 has the declared number of rows but 13,557 thousand dollars less than its declared value of 43.8 billion (0.03%). No duplicate or unusual row explains it. This exact difference is accepted for this filing only, in `KNOWN_DIFFERENCES`; any other difference still stops the script. Five filings of the control groups are accepted in the same way, in `KNOWN_DIFFERENCES` and `KNOWN_ROW_DIFFERENCES`, each with its exact difference (see [fund selection](fund-selection.md#totals-that-do-not-match)). After the check, the rows that an entity shares with a market maker are removed (see [Citadel](fund-selection.md#citadel)).
4. **Filters.** Only shares held directly are kept: `SSHPRNAMTTYPE` equal to `SH`, empty `PUTCALL`, `VALUE` greater than 0 (see pitfalls 2, 3 and 9 in the [data dictionary](data-tables.md)). Exchange-traded funds are dropped (see [ETFs](#etfs) below).
5. **Aggregation.** Rows with the same issuer code (the first 6 characters of the `CUSIP`) are summed, across all the filings of the group, so the share classes of one company count as one holding (see [share classes](#share-classes) below).
6. **Weights.** The weight of a company is its value divided by the total value of the group's portfolio, after the filters. The weights of each group add up to 1.

## Choices

### ETFs

Exchange-traded funds (ETFs) are reported as `SH`, like ordinary shares, but one ETF holds many companies: an S&P 500 ETF is a small piece of the whole index. Keeping them would mix two things: the stocks a fund chooses and its exposure to the market as a whole. The project measures the first, and step 5 deals with the second, so **ETFs are excluded and the weights are computed on the remaining shares**.

The choice matters. In this quarter the largest D. E. Shaw position is an S&P 500 ETF (6.8% of its portfolio) that the other groups hold only in small amounts. Kept as a single security, it would make D. E. Shaw look different from the others, even though the ETF contains the same large companies they hold directly.

Form 13F has no field that marks a security as an ETF, so `is_etf()` recognises them by name:

- the issuer name (`NAMEOFISSUER`) and the class title (`TITLEOFCLASS`) are joined, turned to upper case, and hyphens are replaced by spaces;
- the security is an ETF if the text contains one of the words in `ETF_WORDS` as a **whole word**. They are generic words (`ETF`, `ETN`, `ETFS`, `EXCHANGE TRADED` and its abbreviations) and the names of ETF sponsors and product lines, old ones included: `ISHARES`, `SPDR`, `SELECT SECTOR`, `INVESCO QQQ`, `POWERSHARES` (the name of the Invesco ETFs until 2018), `PROSHARES`, `DIREXION`, `WISDOMTREE`, `VANECK`, `VANGUARD`, `GLOBAL X`, `SCHWAB STRATEGIC`, `FIRST TR`, `FLEXSHARES`, `KRANESHARES`, `GRANITESHARES`, `CURRENCYSHARES`, `PACER FDS`, `LISTED FD`, `TIDAL TR`, `ETFIS`, `SPROTT FDS`, `JANUS DETROIT`, `VOLATILITY SHS`, the exchange-traded notes `IPATH` and `NASSAU BRH`, the bitcoin and ether trusts (`GRAYSCALE`, `WISE ORIGIN`, `FIDELITY ETHEREUM`) and the oil and gas funds `UNITED STATES OIL` and `UNITED STATES NATL GAS`. Whole words matter: `ETF` is inside `NETFLIX`;
- names starting with `CAPITAL GROUP ` are Capital Group ETFs (`ETF_PREFIXES`); the start of the name is used because companies such as Arch Capital Group contain the same two words;
- issuers in `NOT_ETF` are operating companies whose names contain one of those words, and are never treated as ETFs: American Vanguard, Vanguard Health Systems, Vanguard Natural Resources, and WisdomTree itself under its three names.

The rule was checked on every security held by the four fund groups in the 53 quarters up to June 2026: 25,283 combinations of issuer name and class title. All 280 issuer names it matches were read by hand. The 269 unmatched names that contain words of ETF sponsors and products were reviewed from the largest position down; those not read one by one are below 0.005% of a portfolio each. This review added the sponsors from `POWERSHARES` onwards to the list (PowerShares QQQ reached almost 1% of a portfolio before 2018) and the four companies to `NOT_ETF` (Vanguard Health Systems reached 0.14% in 2013). `tests/test_etf.py` keeps examples of both kinds. Commodity and bond ETFs, currency trusts and bitcoin trusts are dropped as well, since they are not company shares. The First Trust names also cover a few closed-end funds of the same sponsor; closed-end funds of other sponsors stay in the portfolios, like the other securities that are not common shares (see [not handled yet](#not-handled-yet)). A name rule can still miss an ETF with an unusual name: new archives must be checked the same way.

The check of the archive for 30 September 2026 found that the reports of Millennium, from 31 December 2018 on, pad the words of the names with extra spaces (`INVESCO  QQQ  TR`). Single words were still found, but names of two words such as `INVESCO QQQ` or `GLOBAL X` were missed, and names in `NOT_ETF` were no longer recognised: in September 2026 about 1.2% of Millennium's portfolio was ETFs kept by mistake. `is_etf()` now reduces every run of spaces to one before the comparison. This changed only the rows of `control_similarity.csv` that include Millennium, by at most 0.029 in a quarter; the results of the four fund groups and of the benchmark did not change. In that archive, the 245 issuer names matched by the rule were read by hand, and the names not matched that contain fund words were reviewed from the largest position down: the largest are companies and real estate trusts.

In this quarter:

| Group | ETFs dropped | Value dropped (billion USD) | Share of portfolio |
|---|---|---|---|
| AQR | 670 | 8.2 | 2.8% |
| D. E. Shaw | 285 | 13.2 | 8.6% |
| Renaissance Technologies | 302 | 2.4 | 3.3% |
| Two Sigma | 291 | 6.0 | 4.7% |

### Amendments

A manager can correct a report by filing an amendment (`13F-HR/A`). Its type is given in `COVERPAGE`: a `RESTATEMENT` is a complete new version of the report, while `NEW HOLDINGS` lists holdings that were left out (pitfall 5 in the [data dictionary](data-tables.md)). For each entity and quarter, the original report and its amendments are taken as successive versions, in the order of their amendment number:

- a `RESTATEMENT` replaces every version before it;
- `NEW HOLDINGS` adds its rows to the version before it.

Versions replaced by a later one are not used, so their rows are neither read nor checked. The script stops if an amendment has no original report, if two versions of an entity have the same number, or if the amendment type is neither of the two above.

Between 30 June 2013 and 30 September 2026 the included entities filed 27 amendments, which concern 13 of the 216 group portfolios:

| Group | Restatements | New holdings | Quarters |
|---|---|---|---|
| Two Sigma | 11 | 10 | June 2014 to June 2015 (filed in February 2016), June 2020 |
| AQR | 3 | 0 | December 2014, March 2016, September 2018 |
| D. E. Shaw | 1 | 2 | September 2013; December 2023 and March 2024 (one row each) |
| Renaissance Technologies | 1 | 0 | June 2018 |

The largest changes are Two Sigma in 2014-2015, where each new-holdings amendment adds 1% to 3.5% of the group's value, and AQR in September 2018, where the restatement raises the value by 5.5%. The original Renaissance Technologies report for June 2018 does not match its own declared totals (3,340 rows read, 3,225 declared); it was replaced on the same day by a restatement that does. Applying the amendments changes the cosine similarity of a pair by at most 0.03 in a quarter.

### Share classes

Some companies issue more than one class of shares. Alphabet, for example, has class A shares, which carry votes, and class C shares, which do not. The two classes are almost the same investment, but they have different CUSIPs. Counted separately, they would hide part of the overlap: in this quarter Two Sigma holds only Alphabet class A, while the other three groups hold both classes, and a fund holding class C would look unrelated to a fund holding class A. **Share classes are therefore merged by company.**

The merge uses the structure of the CUSIP: its first 6 characters identify the issuer, the next 2 the security and the last one is a check digit. All the classes of one company share the first 6 characters.

The choice matters most over time. Alphabet (then Google) had a single class until April 2014, when class C was created and given to every shareholder. With classes counted separately, the similarity between funds could jump in 2014 for a reason unrelated to their choices. Other companies have created or removed share classes during the study period.

| Group | Securities | Companies |
|---|---|---|
| AQR | 3,768 | 3,482 |
| D. E. Shaw | 3,061 | 2,919 |
| Renaissance Technologies | 2,837 | 2,816 |
| Two Sigma | 3,531 | 3,497 |

Merging changes how holdings are grouped, not their value: the total of each group is the same.

## Run

```
python3 src/portfolio.py
```

The script prints whether the check passed and, for each group, the number of companies, the total value and the largest weights.

## Results for 30 June 2026

Archive: filings submitted between 1 June and 31 August 2026. All 6 filings match their declared totals.

| Group | Filings | Companies after filters | Total value (billion USD) |
|---|---|---|---|
| AQR | 2 | 3,482 | 284.5 |
| D. E. Shaw | 1 | 2,919 | 140.9 |
| Renaissance Technologies | 1 | 2,816 | 70.2 |
| Two Sigma | 2 | 3,497 | 122.6 |

The Two Sigma Advisers filing has a single placeholder row with zero value, which is removed by the filters.

Lists of individual holdings are not published in this repository: only aggregated results are. The similarity between the groups is in [similarity between portfolios](similarity.md).

## Not handled yet

- **Securities that are not common shares.** Preferred shares, convertible preferred shares, units and warrants are reported as `SH` and pass the filters, so they are counted with the company that issued them. A rough search by class title puts them at about 1% of each portfolio or less in this quarter. They are not removed because their class titles are written in hundreds of different ways, and a name rule would also catch real shares: `UNIT` is used both for SPAC units and for the units of limited partnerships, which are equity.