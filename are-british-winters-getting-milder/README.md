# Are British winters really getting milder?

Article: https://truthwithdata.com/blog/are-british-winters-getting-milder.html · Lookup tool: https://truthwithdata.com/tools/how-cold-was-your-birth-winter.html

Ranks every winter (December–February) in the Met Office's Central England Temperature series from 1659–60 to 2025–26 and tests whether winters have got milder. It covers averages by period and decade, and how often a winter averaged below 2 °C or above 6 °C before and after 1990, with a Fisher exact test. It fits linear trends with autocorrelation-adjusted 95% intervals and compares the great freezes (1683–84, 1739–40, 1813–14, 1946–47, 1962–63) with recent winters. From 1878–79 it also covers frost nights, hard frosts, ice days and the dates of the first and last air frost each season. The method is described at the top of `uk-winters-analysis.py`. The R script re-implements the headline numbers independently from the processed table as a cross-check.

Companion to [`are-british-summers-getting-hotter/`](../are-british-summers-getting-hotter), which uses the same record.

## Source data (downloaded into `raw/` by `uk-winters-build-data.py --fetch`)

| File | Publisher | Licence |
| --- | --- | --- |
| `meantemp_monthly_totals.txt`, `maxtemp_monthly_totals.txt`, `mintemp_monthly_totals.txt` | Met Office Hadley Centre, [HadCET](https://www.metoffice.gov.uk/hadobs/hadcet/data/download.html) monthly mean (from 1659), maximum and minimum (from 1878) Central England temperature | Open Government Licence v3.0 |
| `meantemp_daily_totals.txt`, `maxtemp_daily_totals.txt`, `mintemp_daily_totals.txt` | Met Office Hadley Centre, HadCET daily mean (from 1772), maximum and minimum (from 1878) | Open Government Licence v3.0 |
| `meantemp_seasonal_totals.txt` | Met Office Hadley Centre, HadCET seasonal means (winter = DJF labelled with the January's year) | Open Government Licence v3.0 |

Version: HadCET v2.1.1.0 plus provisional values, downloaded on 9 December 2026 (data to 7 December 2026). The Met Office updates these files daily, so a fresh download will add days to the winter now under way. Raw files are not redistributed here.

Limitations:
- CET is the average of a few stations in central England (Lancashire–London–Bristol), not a UK average.
- Monthly values before about 1722 were reconstructed by Manley and are rounded to the nearest half or whole degree.
- Frost counts use the daily minimum air temperature (air frost, not ground frost), which starts in 1878.
- CET has no snow data.
- The 2026–27 winter is incomplete. It is in the input table (`complete` = 0) but left out of every statistic.

## Run

```bash
pip install pandas numpy matplotlib playwright
python uk-winters-build-data.py --fetch raw          # download the seven HadCET files
python uk-winters-build-data.py raw data             # build data/uk-winters-cet-by-winter-1660-2027.csv
python uk-winters-analysis.py data [tool-data.js]    # writes the CSVs and summary JSON in data/ (and optionally the lookup tool's data file)
python uk-winters-charts.py data charts              # the article's charts (the poster and share image are SVGs rendered to PNG with Playwright)
Rscript uk-winters-analysis.R data                   # independent R cross-check (base R)
```

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `uk-winters-cet-by-winter-1660-2027.csv` | Input table, one row per winter (labelled by its January's year): December–February mean, max and min; coldest month; days with a daily mean below 0 °C and the longest such run (from 1773); frost nights, hard frosts (≤ −5 °C), ice days, first and last air frost dates, frost nights by month and the coldest night (from 1879) |
| `uk-winters-ranked-1660-2026.csv` | Every complete winter ranked coldest to mildest, with its anomaly against 1961–1990 and the 30-year average ending that winter |
| `uk-winters-by-period.csv` | Winters by period (1660–1699 … 1990–2026, 1879–1960, 1961–1990, 1991–2020, last ten): means, spread, cold and mild winters, frost nights, ice days, average frost dates |
| `uk-winters-by-decade.csv` | By decade: winter mean, cold winters, frost nights, ice days, frost dates |
| `uk-winters-trends.csv` | Linear trends per decade with 95% intervals adjusted for lag-1 autocorrelation |
| `uk-winters-famous-winters.csv` | The great freezes and recent cold winters on every measure, with ranks |
| `uk-winters-summary.json` | Headline numbers used in the article |

Code: MIT. Processed data and charts: CC BY 4.0, credit "Truth with Data (truthwithdata.com)" and the Met Office Hadley Centre (contains public sector information licensed under the Open Government Licence v3.0).
