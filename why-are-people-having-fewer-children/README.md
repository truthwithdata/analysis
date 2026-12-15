# Why are people having fewer children? Is it really about money?

Article: https://truthwithdata.com/blog/why-are-people-having-fewer-children.html · Tool: https://truthwithdata.com/tools/fertility-explorer.html

Tests four popular explanations for falling birth rates against official data. Using the UN's World Population Prospects 2024 for 236 countries and territories, it dates the year each country fell below the replacement fertility rate of 2.1 (first year below 2.1 after its 1950–2024 peak) and counts how many are below now (129, home to 67% of the world's people). It matches the 2023 fertility rate with World Bank income, women's education and work, urbanisation and infant mortality for 160 countries of 1 million+ people (correlations, income-band slopes with bootstrap intervals, and a standardised regression with HC1 robust errors). For England and Wales it uses ONS birth registrations to 2025 and cohort fertility tables to test whether births are postponed or forgone and whether childlessness is rising. For India it tabulates state fertility across all five National Family Health Surveys. The R script re-implements the headline numbers independently from the input tables and checks them against the Python outputs.

## Source data (download into `raw/`)

`python fertility-build-inputs.py --fetch raw` downloads all of these.

| File | Publisher | Licence |
| --- | --- | --- |
| `wpp_medium.csv.gz` | UN DESA Population Division, [World Population Prospects 2024](https://population.un.org/wpp/downloads), Demographic Indicators, medium variant (`WPP2024_Demographic_Indicators_Medium.csv.gz`, file dated 13 December 2024) | CC BY 3.0 IGO |
| `wdi.json` | World Bank WDI API v2 (database updated 11 November 2026): [GDP per capita, PPP](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD), [female tertiary enrolment](https://data.worldbank.org/indicator/SE.TER.ENRR.FE), [female labour force participation](https://data.worldbank.org/indicator/SL.TLF.CACT.FE.ZS), [urban population](https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS), [infant mortality](https://data.worldbank.org/indicator/SP.DYN.IMRT.IN), country metadata | CC BY 4.0 |
| `ons_births_2025.xlsx` | ONS, [Births in England and Wales: birth registrations, 2025](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsinenglandandwalesbirthregistrations) (released 8 September 2026) | Open Government Licence v3.0 |
| `ons_cohort.xlsx` | ONS, [Fertility for those born in different years, England and Wales: 2024](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/datasets/childbearingforwomenbornindifferentyearsreferencetable) (released 10 June 2026) | Open Government Licence v3.0 |
| `india_tab818.pdf` | Ministry of Finance, [Economic Survey 2023–24, Statistical Appendix Table 8.18](https://indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/tab818.pdf) (NFHS-1 to NFHS-5 by state; source NFHS reports, MoHFW). All-India NFHS-4/5 figures from [PIB, 5 May 2022](https://pib.gov.in/PressReleasePage.aspx?PRID=1823047) | Government of India publication |
| `countries-110m.json` | Natural Earth 1:110m via the npm package [world-atlas 2.0.2](https://www.npmjs.com/package/world-atlas) (for the map only) | Public domain (ISC package) |

Retrieved 15 December 2026.

## Run

```bash
pip install pandas numpy scipy openpyxl requests pdfplumber matplotlib cairosvg pillow
npm pack world-atlas@2.0.2 && tar xzf world-atlas-2.0.2.tgz   # map geometry: package/countries-110m.json
python fertility-build-inputs.py --fetch raw      # download the sources
python fertility-build-inputs.py raw data         # build the nine input tables
python fertility-analysis.py data                 # results tables and summary.json
python fertility-charts.py data charts package/countries-110m.json   # the article's charts and the tool's data
Rscript fertility-analysis.R data                 # independent R cross-check (base R)
```

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `fertility-wpp-tfr-by-country-1950-2100.csv` | Input: UN total fertility rate, 237 countries and territories, 1950–2050 yearly then each decade to 2100 |
| `fertility-wpp-tfr-regions-1950-2100.csv` | Input: the same for the world, UN income groups and SDG regions |
| `fertility-wpp-other-indicators.csv` | Input: mean age at childbearing, population, births and infant mortality in 1950, 1990, 2024, 2050 and 2100 |
| `fertility-wdi-latest-2019-2024.csv` | Input: latest World Bank value (2019–2024) of each correlate, with its year |
| `fertility-wb-countries.csv` | Input: World Bank regions and income groups |
| `fertility-england-wales-annual-1938-2025.csv` | Input: England and Wales age-specific fertility rates, births and mothers' mean age |
| `fertility-england-wales-cohorts-1920-2034.csv` | Input: children by age 25/30/35/40 and completed family size by year of birth (observed to 1979, projected after), and childlessness |
| `fertility-england-wales-regions-2025.csv` | Input: births and fertility rate by region, 2025 |
| `fertility-india-states-nfhs-1992-2021.csv` | Input: fertility by state, NFHS-1 to NFHS-5 |
| `fertility-crossing-year-by-country.csv` | 236 countries: peak, crossing year, 2024 status, projected crossing, map band |
| `fertility-crossings-by-decade.csv` | Countries and population by crossing decade |
| `fertility-selected-countries-1950-2100.csv` | World, UK, India, US, South Korea, Japan, Nigeria and China |
| `fertility-by-income-group-and-region.csv` | UN income groups and sub-Saharan Africa at five dates |
| `fertility-correlates-by-country-2023.csv` | 160 countries (1m+ people): 2023 fertility rate and the five correlates |
| `fertility-correlates-summary-2023.csv` | Spearman and Pearson correlations |
| `fertility-by-income-band-2023.csv` | Median fertility and slope per doubling of income by band, bootstrap 95% CIs |
| `fertility-regression-2023.csv` | Standardised multivariable model with HC1 robust standard errors |
| `fertility-england-wales-postponement-by-cohort.csv` | Each cohort's gap to women born in 1953 at 30 and at completion, and the share made up |
| `fertility-explorer-data.json` | The data behind the Fertility explorer tool |
| `fertility-summary.json` | Every headline number in the article |
