# Why is food still so expensive when inflation has fallen?

Article: https://truthwithdata.com/blog/why-is-food-still-so-expensive.html · Calculator: https://truthwithdata.com/tools/shopping-basket-price-checker.html

UK food prices from January 2021 to November 2026: the inflation rate vs the price level, 49 food and soft drink items in the CPI (change since 2021, peak and fall from the peak), food prices vs average weekly pay, food producer input and factory-gate prices vs shop prices, and the UK vs the EU27 and the US. The method is described at the top of `food-prices-analysis.py`; the R script recomputes every headline number from the processed tables, starting from the index levels, and checks it against the Python summary.

## Source data (downloaded into `raw/` by `--fetch`)

| File | Publisher | Licence |
| --- | --- | --- |
| `mm23.csv` | ONS, [Consumer price inflation time series (MM23)](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/consumerpriceindices): CPI indices D7BT, D7BU, food classes and 49 item indices, annual rates D7G7/D7G8, CPI weights. Release of 16 December 2026 (data to November 2026) | Open Government Licence v3.0 |
| `ppi.csv` | ONS, [Producer price index statistical bulletin dataset](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/producerpriceindexstatisticalbulletindataset): GHHV (inputs into food, drink and tobacco manufacturing), G6SI (food products, domestic output). Release of 16 December 2026 | Open Government Licence v3.0 |
| `kab9.csv` | ONS, [Average weekly earnings, whole economy, total pay, SA (KAB9)](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kab9/lms). Release of 15 December 2026 (data to October 2026) | Open Government Licence v3.0 |
| `eurostat-hicp-cp01.json` | Eurostat, [HICP monthly index prc_hicp_minr](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table), CP01 food and non-alcoholic beverages, EU27, 2025 = 100. Updated 17 December 2026 | Eurostat reuse policy (CC BY 4.0) |
| `bls-cpi-food-at-home.csv` | US Bureau of Labor Statistics, [CPI-U food at home, CUUR0000SAF11](https://data.bls.gov/timeseries/CUUR0000SAF11), via the public API v1 | US public domain |

Raw files are not redistributed here: `--fetch` downloads the current releases from the publishers.

## Run

```bash
pip install pandas requests matplotlib cairosvg pillow
python food-prices-analysis.py --fetch raw        # download the source files
python food-prices-analysis.py raw data            # build the CSVs, summary and calculator data in data/
python food-prices-charts.py data charts [TWD_Logo.png]   # the article's charts, signature visual, poster and share image
Rscript food-prices-analysis.R data                # independent R cross-check (base R only)
```

Later releases will add months and can revise recent ones, so a fresh `--fetch` may give slightly different numbers from those published on 22 December 2026.

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `food-prices-items-2021-2026.csv` | 49 items and 11 classes: CPI weights (2021 and latest), the index in January of each year 2019–2026 and in November 2025 and 2026, change since January 2021 and over 12 months, peak since 2021 and change from the peak |
| `food-prices-uk-monthly-2019-2026.csv` | Monthly, January 2019 to November 2026: CPI food and all items (levels and annual rates), average weekly earnings, food producer input and factory-gate prices, EU27 HICP food, US CPI food at home, each also indexed to January 2021 = 100 |
| `food-prices-summary.json` | Every headline number in the article, with the release dates of the sources |
| `food-prices-basket-tool.json` | The data behind the shopping basket calculator (January index of each year and the latest month for every item, CPI weights, pay) |
