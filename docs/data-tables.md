# SEC Form 13F data tables

**Source:** [SEC Form 13F Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets). Each quarterly archive contains seven tab-separated (`.tsv`) tables plus the SEC readme (`FORM13F_readme.htm`).

**Period covered by this archive:** filings submitted between 1 June 2026 and 31 August 2026. Archives are organized by **filing date**, not by reporting period (see *Known pitfalls*).

All counts below refer to this archive and exclude header rows.

## How the tables connect

Every filing has a unique `ACCESSION_NUMBER`. It is the **primary key** of `SUBMISSION` (one row per filing) and a **foreign key** in every other table, which links each row to its filing.

```
SUBMISSION ──┬── COVERPAGE    (1 row per filing)
             ├── SUMMARYPAGE  (1 row per filing, holdings reports only)
             └── INFOTABLE    (1 row per holding, many per filing)
```

## SUBMISSION

One row per filing (11,852 rows). Columns used:

- `ACCESSION_NUMBER`: filing identifier.
- `CIK`: SEC identifier of the manager. A group may file under more than one CIK.
- `SUBMISSIONTYPE`: `13F-HR` (holdings report), `13F-NT` (notice), plus `/A` for amendments.
- `FILING_DATE`: date the filing was submitted (`DD-MON-YYYY`).
- `PERIODOFREPORT`: quarter-end date the holdings refer to (`DD-MON-YYYY`).

## COVERPAGE

One row per filing (11,852 rows). Columns used:

- `FILINGMANAGER_NAME`: name of the manager.
- `REPORTTYPE`: `13F HOLDINGS REPORT`, `13F NOTICE` or `13F COMBINATION REPORT`.
- `ISAMENDMENT`, `AMENDMENTTYPE`: whether the filing is an amendment and of which kind (`RESTATEMENT` or `NEW HOLDINGS`).

## SUMMARYPAGE

One row per filing that reports holdings (10,036 rows). Used only for **validation**:

- `TABLEENTRYTOTAL`: number of rows the manager declares in its holdings table.
- `TABLEVALUETOTAL`: total value the manager declares.

The rows and the sum of `VALUE` in `INFOTABLE` for each filing should match these totals.

## INFOTABLE

One row per holding (3,830,274 rows). This is the core table of the project. Columns used:

- `NAMEOFISSUER`: company name, for readability only.
- `CUSIP`: 9-character identifier of the security. Used to match the same stock across funds.
- `VALUE`: market value at quarter end, in **US dollars**.
- `SSHPRNAMT`, `SSHPRNAMTTYPE`: amount held, as number of shares (`SH`) or principal amount (`PRN`).
- `PUTCALL`: empty for securities held directly, `Put` or `Call` for options.

## Tables not used

- `OTHERMANAGER`, `OTHERMANAGER2`: other managers included in a filing.
- `SIGNATURE`: name and title of the person who signed the filing.

## Known pitfalls

1. **Units of `VALUE`.** Since 3 January 2023 values are in dollars; earlier filings report thousands of dollars. Older archives must be multiplied by 1,000 before comparing values across years.
2. **Shares vs principal.** `SH` counts shares, `PRN` is the face value of bonds and convertibles (16,553 rows). The two cannot be added together; only `SH` rows are kept.
3. **Options.** Rows with `PUTCALL` filled are options, not direct holdings (64,778 `Call`, 58,305 `Put`). A put gains when the price falls, so treating it as a holding would reverse its meaning. Only rows with empty `PUTCALL` are kept.
4. **Notices have no holdings.** `13F NOTICE` filings (1,952) have zero rows in `INFOTABLE`: their holdings are reported by another manager. `13F COMBINATION REPORT` filings (504) list only part of the portfolio and are flagged as partial.
5. **Amendments.** A `RESTATEMENT` (262) replaces the original filing, which must be dropped to avoid double counting. `NEW HOLDINGS` (144) adds rows to the original, so both are kept.
6. **Empty `ISAMENDMENT`.** The field is empty in 6,072 filings instead of `N`. A filter such as `ISAMENDMENT == "N"` would silently drop about half of the data.
7. **Filing date vs reporting period.** The archive contains every filing submitted in the window, whatever quarter it refers to. Here 10,940 filings (92%) refer to 30 June 2026; the rest are late filings or amendments for earlier quarters. Each filing is assigned to its `PERIODOFREPORT`.
8. **Repeated securities.** The same `CUSIP` can appear on several rows of one filing, for example when holdings are split by investment discretion or by other managers (1,304,211 non-option rows are in repeated filing–CUSIP pairs). These rows are summed before computing portfolio weights.
9. **Zero-value rows.** 10,239 rows have `VALUE` equal to 0, including placeholder rows such as `No Issuer` filed by managers with nothing to report. They carry no weight and are dropped.
