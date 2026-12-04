"""Does money buy happiness? Build the country-year panel (Truth with Data, Dec 2026).

Downloads the World Happiness Report 2026 "Data for Figure 2.1" file and three World Bank
World Development Indicators series, matches countries, and writes the input table used by
money-happiness-analysis.py and money-happiness-analysis.R.

    python money-happiness-build-panel.py --fetch RAW_DIR      # download the source files
    python money-happiness-build-panel.py RAW_DIR DATA_DIR     # build the panel

Each WHR "year" is a three-year average of the Gallup World Poll life evaluation (the Cantril
ladder, 0-10): year 2025 = surveys from 2023-2025. We match it with the mean of log GDP per
capita (PPP, constant 2021 international $) over the same three years, and the population in
the last of them.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

WHR_URL = "https://files.worldhappiness.report/WHR26_Data_Figure_2.1.xlsx"
WB = "https://api.worldbank.org/v2"
SERIES = {"NY.GDP.PCAP.PP.KD": "gdp_pc_ppp", "SP.POP.TOTL": "population"}

# WHR country names that differ from the World Bank's. None = no World Bank data.
NAME_FIX = {
    "Congo": "COG", "Côte d’Ivoire": "CIV", "DR Congo": "COD", "Egypt": "EGY", "Gambia": "GMB",
    "Hong Kong SAR of China": "HKG", "Iran": "IRN", "Kyrgyzstan": "KGZ", "North Cyprus": None,
    "Puerto Rico": "PRI", "Republic of Korea": "KOR", "Republic of Moldova": "MDA", "Slovakia": "SVK",
    "Somalia": "SOM", "Somaliland Region": None, "State of Palestine": "PSE", "Swaziland": "SWZ",
    "Syria": "SYR", "Taiwan Province of China": "TWN", "Türkiye": "TUR", "Venezuela": "VEN", "Yemen": "YEM",
}


def fetch(raw):
    import requests
    os.makedirs(raw, exist_ok=True)
    h = {"User-Agent": "Mozilla/5.0 (Truth with Data research)"}
    open(os.path.join(raw, "WHR26_Data_Figure_2.1.xlsx"), "wb").write(requests.get(WHR_URL, headers=h, timeout=120).content)
    meta = {}
    for ind in SERIES:
        r = requests.get(f"{WB}/country/all/indicator/{ind}?format=json&per_page=20000&date=2005:2025", headers=h, timeout=180).json()
        meta[ind] = r[0].get("lastupdated")
        pd.DataFrame([{"iso3": x["countryiso3code"], "year": int(x["date"]), "value": x["value"]} for x in r[1]]
                     ).to_csv(os.path.join(raw, f"wdi_{ind}.csv"), index=False)
    c = requests.get(f"{WB}/country?format=json&per_page=400", headers=h, timeout=120).json()[1]
    pd.DataFrame([{"iso3": x["id"], "wb_name": x["name"], "region": x["region"]["value"],
                   "income_group": x["incomeLevel"]["value"]} for x in c if x["region"]["value"] != "Aggregates"]
                 ).to_csv(os.path.join(raw, "wdi_countries.csv"), index=False)
    json.dump(meta, open(os.path.join(raw, "wdi_lastupdated.json"), "w"))
    print("Downloaded to", raw, meta)


def build(raw, out):
    w = pd.read_excel(os.path.join(raw, "WHR26_Data_Figure_2.1.xlsx"))
    w.columns = ["year", "rank", "country", "ladder", "ladder_lo95", "ladder_hi95", "x_gdp", "x_social",
                 "x_health", "x_freedom", "x_generosity", "x_corruption", "dystopia_resid"]
    meta = pd.read_csv(os.path.join(raw, "wdi_countries.csv"))
    for col in ["wb_name", "region", "income_group"]:
        meta[col] = meta[col].str.strip()     # the API pads some region names with a trailing space
    by_name = dict(zip(meta.wb_name, meta.iso3))
    w["iso3"] = [NAME_FIX[n] if n in NAME_FIX else by_name.get(n) for n in w.country]
    assert w.loc[~w.country.isin(NAME_FIX), "iso3"].notna().all(), "unmatched WHR country names"

    wdi = {}
    for ind, col in SERIES.items():
        d = pd.read_csv(os.path.join(raw, f"wdi_{ind}.csv")).dropna(subset=["value", "iso3"])
        d = d[d.iso3.isin(meta.iso3)]    # drop regional aggregates (they have no ISO code)
        wdi[col] = d.pivot(index="iso3", columns="year", values="value")

    gdp, popn = [], []
    for iso, yr in zip(w.iso3, w.year):
        yrs = [yr - 2, yr - 1, yr]
        g = wdi["gdp_pc_ppp"].reindex(index=[iso], columns=yrs).iloc[0] if iso in wdi["gdp_pc_ppp"].index else pd.Series(dtype=float)
        g = g.dropna()
        gdp.append(float(np.exp(np.log(g).mean())) if len(g) else np.nan)   # geometric mean over the window
        p = wdi["population"].reindex(index=[iso], columns=yrs).iloc[0].dropna() if iso in wdi["population"].index else pd.Series(dtype=float)
        popn.append(float(p.iloc[-1]) if len(p) else np.nan)
    w["gdp_pc_ppp"] = gdp
    w["population"] = popn
    w = w.sort_values(["country", "year"])
    w["gdp_pc_ppp"] = w.gdp_pc_ppp.round(0).astype("Int64")
    w["population"] = w.population.round(0).astype("Int64")
    os.makedirs(out, exist_ok=True)

    # 1. The panel: one row per country and three-year window.
    panel = w[["year", "country", "ladder", "gdp_pc_ppp", "population"]]
    panel.to_csv(os.path.join(out, "money-happiness-panel-2011-2025.csv"), index=False)
    # 2. WHR's own breakdown of the latest ranking (2023-2025): 95% interval and what each factor "explains".
    fac = w.loc[w.year == w.year.max(), ["country", "rank", "ladder", "ladder_lo95", "ladder_hi95", "x_gdp", "x_social",
                                         "x_health", "x_freedom", "x_generosity", "x_corruption", "dystopia_resid"]]
    fac.sort_values("rank").to_csv(os.path.join(out, "money-happiness-whr-factors-2025.csv"), index=False)
    # 3. Countries: ISO code, World Bank region and income group.
    cty = w.groupby("country", as_index=False).iso3.first().merge(meta[["iso3", "region", "income_group"]], on="iso3", how="left")
    cty.to_csv(os.path.join(out, "money-happiness-countries.csv"), index=False)

    miss = w[w.gdp_pc_ppp.isna()].groupby("country").year.count()
    print(f"{len(w)} rows, {w.country.nunique()} countries; rows without World Bank GDP: {miss.to_dict()}")
    print("Wrote", len(panel), "panel rows,", len(fac), "factor rows,", len(cty), "countries to", out)


if __name__ == "__main__":
    if sys.argv[1] == "--fetch":
        fetch(sys.argv[2])
    else:
        build(sys.argv[1], sys.argv[2])
