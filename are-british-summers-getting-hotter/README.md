# Are British summers really getting hotter?

Article: https://truthwithdata.com/blog/are-british-summers-getting-hotter.html · Lookup tool: https://truthwithdata.com/tools/how-hot-was-your-birth-year.html

Ranks every summer (June–August) in the Met Office's Central England Temperature series from 1659 to 2026, and tests whether summers have got hotter: averages by period and decade, how often a summer reached 17 °C before and after 1990 (with a Fisher exact test), linear trends with autocorrelation-adjusted 95% intervals, how 1976 compares with 2018, 2022, 2025 and 2026, hot days (daily maximum of 28 °C and 30 °C or more, from 1878), and winters and frost nights. The method is described at the top of `uk-summers-analysis.py`; the R script re-implements the headline numbers independently from the processed table as a cross-check.

## Source data (downloaded into `raw/` by `uk-summers-build-data.py --fetch`)

| File | Publisher | Licence |
| --- | --- | --- |
| `meantemp_monthly_totals.txt`, `maxtemp_monthly_totals.txt`, `mintemp_monthly_totals.txt` | Met Office Hadley Centre, [HadCET](https://www.metoffice.gov.uk/hadobs/hadcet/data/download.html) monthly mean (from 1659), maximum and minimum (from 1878) Central England temperature | Open Government Licence v3.0 |
| `meantemp_daily_totals.txt`, `maxtemp_daily_totals.txt`, `mintemp_daily_totals.txt` | Met Office Hadley Centre, HadCET daily mean (from 1772), maximum and minimum (from 1878) | Open Government Licence v3.0 |
| `meantemp_seasonal_totals.txt` | Met Office Hadley Centre, HadCET seasonal means (winter = DJF labelled with the January's year) | Open Government Licence v3.0 |

Version: HadCET v2.1.1.0 plus provisional values for 2026, downloaded on 8 December 2026 (data to 7 December 2026). The Met Office updates these files daily, so a fresh download will add days and may revise the provisional 2026 values slightly. Raw files are not redistributed here.

Limitations: CET is the average of a few stations in central England (Lancashire–London–Bristol), not a UK average. Monthly values before about 1722 were reconstructed by Manley and are rounded to the nearest half or whole degree. Daily maximum and minimum temperatures, and so the hot-day and frost-night counts, start in 1878. 2026 is provisional and its frost-night count incomplete.

## Run

```bash
pip install pandas numpy matplotlib playwright
python uk-summers-build-data.py --fetch raw          # download the seven HadCET files
python uk-summers-build-data.py raw data             # build data/uk-summers-cet-yearly-1659-2026.csv and the monthly table
python uk-summers-analysis.py data [tool-data.js]    # writes the CSVs and summary JSON in data/ (and optionally the lookup tool's data file)
python uk-summers-charts.py data charts              # the article's charts (the poster and share image are SVGs rendered to PNG with Playwright)
Rscript uk-summers-analysis.R data                   # independent R cross-check (base R)
```

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `uk-summers-cet-yearly-1659-2026.csv` | Input table, one row per year: summer, winter and annual means; summer mean max and min; days with daily mean ≥ 20 °C (from 1772) and daily max ≥ 25/28/30 °C (from 1878); hottest day and date; warmest and coldest night; frost nights |
| `uk-summers-cet-monthly-mean-1659-2026.csv` | Monthly mean temperature, January 1659 to November 2026 |
| `uk-summers-ranked-1659-2026.csv` | Every summer ranked, with its anomaly against 1961–1990 and the 30-year average ending that year |
| `uk-summers-by-period.csv` | Summers and winters by period (1659–1699 … 1990–2026, 1961–1990, 1991–2020, last ten): means, spread, 17 °C summers, winters below 2 °C |
| `uk-summers-by-decade.csv` | By decade: summer and winter means, hot days, frost nights |
| `uk-summers-trends.csv` | Linear trends per decade with 95% intervals adjusted for lag-1 autocorrelation |
| `uk-summers-famous-summers.csv` | 1826, 1846, 1911, 1947, 1976, 1995, 2003, 2006, 2018, 2022, 2025 and 2026 on every measure, with ranks |
| `uk-summers-summary.json` | Headline numbers used in the article |

Code: MIT. Processed data and charts: CC BY 4.0, credit "Truth with Data (truthwithdata.com)" and the Met Office Hadley Centre (contains public sector information licensed under the Open Government Licence v3.0).
