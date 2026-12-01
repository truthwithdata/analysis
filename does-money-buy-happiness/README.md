# Does money buy happiness?

Article: https://truthwithdata.com/blog/does-money-buy-happiness.html · Lookup tool: https://truthwithdata.com/tools/how-happy-is-a-country-like-yours.html

Matches World Happiness Report 2026 life evaluations (Gallup World Poll, Cantril ladder, three-year averages from 2009–2011 to 2023–2025) with World Bank GDP per person at PPP for 144 countries. It estimates the cross-country income gradient (points per doubling of income) and tests for a plateau among rich countries, ranks countries by how far they sit above or below the income line, checks whether countries that grew faster got happier (long differences and two-way fixed effects), and splits the explained variation between the report's six factors with a Shapley decomposition. The R script re-implements the analysis independently from the input tables and checks it against the Python outputs.

## Source data (download into `raw/`)

`python money-happiness-build-panel.py --fetch raw` downloads all of these.

| File | Publisher | Licence |
| --- | --- | --- |
| `WHR26_Data_Figure_2.1.xlsx` | Helliwell, Layard, Sachs, De Neve, Aknin & Wang (eds.), *World Happiness Report 2026*, Wellbeing Research Centre, University of Oxford: [Data for Figure 2.1 (2011–2025)](https://worldhappiness.report/data-sharing/) (file dated 18 March 2026) | Free to use with attribution to the World Happiness Report |
| `wdi_NY.GDP.PCAP.PP.KD.csv` | World Bank, [GDP per capita, PPP (constant 2021 international $)](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD), WDI API v2, updated 11 November 2026 | CC BY 4.0 |
| `wdi_SP.POP.TOTL.csv` | World Bank, [Population, total](https://data.worldbank.org/indicator/SP.POP.TOTL), WDI API v2, updated 11 November 2026 | CC BY 4.0 |
| `wdi_countries.csv` | World Bank [country metadata](https://api.worldbank.org/v2/country?format=json&per_page=400): region and income group | CC BY 4.0 |

Retrieved 1 December 2026.

## Run

```bash
pip install pandas numpy scipy openpyxl requests matplotlib cairosvg
python money-happiness-build-panel.py --fetch raw     # download the sources
python money-happiness-build-panel.py raw data         # build the three input tables
python money-happiness-analysis.py data                # results tables and summary.json
python money-happiness-charts.py data charts           # the article's charts
Rscript money-happiness-analysis.R data                # independent R cross-check (base R)
```

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `money-happiness-panel-2011-2025.csv` | Input: every country and three-year window: life satisfaction, GDP per person (PPP), population |
| `money-happiness-whr-factors-2025.csv` | Input: the WHR 2026 ranking, 95% intervals and "explained by" factor contributions |
| `money-happiness-countries.csv` | Input: country names, ISO codes, World Bank region and income group |
| `money-happiness-by-country-2025.csv` | 144 countries, 2023–2025: score, interval, GDP, predicted score from income and the gap |
| `money-happiness-change-2011-2025.csv` | 138 countries: change in score and GDP from 2009–2011 to 2023–2025 |
| `money-happiness-change-by-growth-quartile.csv` | Median change in score by quarter of GDP growth |
| `money-happiness-factors-2025.csv` | Shapley shares of the six WHR factors |
| `money-happiness-fit-by-year-2011-2025.csv` | Cross-country slope and R² for every window |
| `money-happiness-slope-by-income-third-2025.csv` | Slope per doubling within each third of countries by income |
| `money-happiness-ladder-by-gdp-band-2025.csv` | Average score by band of GDP per person |
| `money-happiness-by-region-2025.csv` | Median score, income and gap by World Bank region |
| `money-happiness-summary.json` | Every headline number in the article |
