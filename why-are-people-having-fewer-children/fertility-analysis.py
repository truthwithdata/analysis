#!/usr/bin/env python3
"""Analysis for 'Why are people having fewer children?' (Truth with Data, Dec 2026).

    python fertility-analysis.py DATA_DIR

Reads the nine input tables written by fertility-build-inputs.py and writes the results tables and
fertility-summary.json (every headline number in the article) into DATA_DIR.

Definitions
* Replacement level: a total fertility rate (TFR) of 2.1 children per woman.
* Crossing year: the first year after a country's 1950-2024 peak in which its TFR was below 2.1. Using the
  peak avoids counting countries such as Austria that were briefly below 2.1 around 1950, before the baby boom.
* "Back above": countries that crossed but were at or above 2.1 again in 2024.
* 2024 values are the UN's World Population Prospects 2024 figures (its estimates run to 2023; 2024 is the
  first projection year). The cross-country correlations use 2023, the last estimated year.
* Correlations use countries with at least 1 million people, so that tiny territories do not dominate.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

D = sys.argv[1]
rd = lambda n: pd.read_csv(os.path.join(D, n))  # noqa: E731
REP = 2.1
tfr = rd("fertility-wpp-tfr-by-country-1950-2100.csv")
tfr = tfr[tfr.iso3 != "VAT"].reset_index(drop=True)           # Holy See: no births
other = rd("fertility-wpp-other-indicators.csv")
wb = rd("fertility-wb-countries.csv")
wdi = rd("fertility-wdi-latest-2019-2024.csv")
regions = pd.read_csv(os.path.join(D, "fertility-wpp-tfr-regions-1950-2100.csv"), index_col=0)
uk = rd("fertility-england-wales-annual-1938-2025.csv")
coh = rd("fertility-england-wales-cohorts-1920-2034.csv")
ukreg = rd("fertility-england-wales-regions-2025.csv")
india = rd("fertility-india-states-nfhs-1992-2021.csv")
S = {}

OBS = [str(y) for y in range(1950, 2025)]
PROJ = [str(y) for y in range(2025, 2051)] + [str(y) for y in range(2060, 2101, 10)]
pop = other.pivot(index="iso3", columns="year", values="population_thousands")
mac = other.pivot(index="iso3", columns="year", values="mean_age_childbearing")


def crossing(row):
    vals = row[OBS].astype(float).values
    peak = int(np.nanargmax(vals))
    for i in range(peak, len(vals)):
        if vals[i] < REP:
            return int(OBS[i]), int(OBS[peak]), float(vals[peak])
    return None, int(OBS[peak]), float(vals[peak])


def projected(row):
    for y in PROJ:
        if row[y] < REP:
            return int(y)
    return None


rows = []
for _, r in tfr.iterrows():
    cy, py, pv = crossing(r)
    below = r["2024"] < REP
    status = "below" if below and cy else ("back above" if cy else "not yet")
    rows.append({"un_code": r.un_code, "iso3": r.iso3, "country": r.country,
                 "population_2024_thousands": pop.get(2024, {}).get(r.iso3, np.nan),
                 "tfr_1950": r["1950"], "peak_year": py, "peak_tfr": pv, "tfr_2024": r["2024"],
                 "tfr_2050": r["2050"], "tfr_2100": r["2100"], "crossing_year": cy, "status_2024": status,
                 "projected_crossing_year": projected(r) if status != "below" else None,
                 "mean_age_childbearing_1990": mac.get(1990, {}).get(r.iso3, np.nan),
                 "mean_age_childbearing_2024": mac.get(2024, {}).get(r.iso3, np.nan)})
cross = pd.DataFrame(rows).merge(wb[["iso3", "wb_region", "wb_income"]], on="iso3", how="left")


def band(r):
    if r.status_2024 == "below":
        y = int(r.crossing_year)
        return "Before 1970" if y < 1970 else ("2020–2024" if y >= 2020 else f"{y // 10 * 10}s")
    if r.status_2024 == "back above":
        return "Crossed, now back above"
    p = r.projected_crossing_year
    return "Not yet: projected by 2050" if p and p <= 2050 else "Not yet: not before 2050"


cross["band"] = cross.apply(band, axis=1)
cross.to_csv(os.path.join(D, "fertility-crossing-year-by-country.csv"), index=False)
ORDER = ["Before 1970", "1970s", "1980s", "1990s", "2000s", "2010s", "2020–2024", "Crossed, now back above",
         "Not yet: projected by 2050", "Not yet: not before 2050"]
bd = cross.groupby("band").agg(countries=("iso3", "size"), population_2024_millions=("population_2024_thousands", "sum"))
bd = bd.reindex(ORDER).fillna(0)
bd["population_2024_millions"] = (bd.population_2024_millions / 1000).round(1)
bd["share_of_world_population"] = (bd.population_2024_millions / bd.population_2024_millions.sum()).round(4)
bd.reset_index().to_csv(os.path.join(D, "fertility-crossings-by-decade.csv"), index=False)

below = cross[cross.status_2024 == "below"]
S["countries_total"] = int(len(cross))
S["countries_below_2024"] = int(len(below))
S["share_pop_below_2024"] = round(float(below.population_2024_thousands.sum() / cross.population_2024_thousands.sum()), 4)
S["countries_back_above"] = cross[cross.status_2024 == "back above"].country.tolist()
S["countries_not_yet"] = int((cross.status_2024 == "not yet").sum())
S["not_yet_cross_by_2050"] = int((cross.band == "Not yet: projected by 2050").sum())
S["countries_below_2050"] = int((cross.tfr_2050 < REP).sum())
S["countries_below_2100"] = int((cross.tfr_2100 < REP).sum())
S["crossed_since_2000"] = int((below.crossing_year >= 2000).sum())
S["crossed_1970s"] = int(((below.crossing_year >= 1970) & (below.crossing_year < 1980)).sum())
S["median_crossing_year"] = int(below.crossing_year.median())
big = cross[cross.population_2024_thousands >= 1000]
bb = big[big.status_2024 == "below"]
S["mean_age_childbearing_below_1990_2024"] = [round(float(bb.mean_age_childbearing_1990.median()), 1), round(float(bb.mean_age_childbearing_2024.median()), 1)]
S["countries_1m_plus"] = int(len(big))
S["countries_1m_plus_below"] = int((big.status_2024 == "below").sum())
S["lowest_2024"] = big.nsmallest(5, "tfr_2024")[["country", "tfr_2024"]].values.tolist()
S["highest_2024"] = big.nlargest(5, "tfr_2024")[["country", "tfr_2024"]].values.tolist()

# World and the article's selected countries
w = regions.loc["World"]
S["world"] = {"tfr_1950": w["1950"], "peak_year": int(w[[str(y) for y in range(1950, 2025)]].astype(float).idxmax()),
              "peak_tfr": float(w[[str(y) for y in range(1950, 2025)]].max()), "tfr_2024": w["2024"], "tfr_2050": w["2050"],
              "tfr_2100": w["2100"], "projected_crossing_year": next((int(y) for y in PROJ if w[y] < REP), None)}
SEL = {"WLD": "World", "GBR": "United Kingdom", "IND": "India", "USA": "United States", "KOR": "South Korea", "JPN": "Japan",
       "NGA": "Nigeria", "CHN": "China"}
long = []
for iso, name in SEL.items():
    r = regions.loc["World"] if iso == "WLD" else tfr[tfr.iso3 == iso].iloc[0]
    for y in OBS + PROJ:
        long.append({"iso3": iso, "name": name, "year": int(y), "tfr": r[y], "kind": "estimate" if int(y) <= 2023 else "projection"})
sel = pd.DataFrame(long)
sel.to_csv(os.path.join(D, "fertility-selected-countries-1950-2100.csv"), index=False)
S["selected"] = {name: {"tfr_1950": float(sel[(sel.name == name) & (sel.year == 1950)].tfr.iloc[0]),
                        "tfr_2024": float(sel[(sel.name == name) & (sel.year == 2024)].tfr.iloc[0]),
                        "tfr_2050": float(sel[(sel.name == name) & (sel.year == 2050)].tfr.iloc[0]),
                        "crossing_year": (int(cross.set_index("iso3").crossing_year.get(iso)) if iso != "WLD" and
                                          pd.notna(cross.set_index("iso3").crossing_year.get(iso)) else None)}
                 for iso, name in SEL.items()}
ip = pop.loc["IND"]
S["india_population_millions"] = {str(y): round(float(ip[y]) / 1000, 0) for y in [1990, 2024, 2050, 2100]}

# Income groups and regions
inc = regions.loc[["High-income countries", "Upper-middle-income countries", "Lower-middle-income countries", "Low-income countries",
                   "Sub-Saharan Africa", "World"], ["1950", "1990", "2024", "2050", "2100"]]
inc.to_csv(os.path.join(D, "fertility-by-income-group-and-region.csv"))

# -------------------------------------------------------------------------------------------------
# Is it about money? Cross-country correlates of TFR in 2023, countries with 1 million+ people
cc = (tfr[["iso3", "country", "2023"]].rename(columns={"2023": "tfr_2023"}).merge(wdi, on="iso3")
      .merge(wb[["iso3", "wb_region", "wb_income"]], on="iso3").merge(cross[["iso3", "population_2024_thousands"]], on="iso3"))
cc = cc[cc.population_2024_thousands >= 1000].copy()
cc["log2_gdp"] = np.log2(cc.gdp_pc_ppp)
cc["log_infant_mortality"] = np.log(cc.infant_mortality_wb)
cc.drop(columns=["log2_gdp", "log_infant_mortality"]).to_csv(os.path.join(D, "fertility-correlates-by-country-2023.csv"), index=False)
VARS = [("log2_gdp", "GDP per person (PPP, log)"), ("female_tertiary_enrol", "Women in higher education (gross enrolment %)"),
        ("urban_share", "Urban population (%)"), ("female_lfp", "Women's labour force participation (%)"),
        ("log_infant_mortality", "Infant mortality (log)")]
cor = []
for v, lab in VARS:
    x = cc[["tfr_2023", v]].dropna()
    rho, p = stats.spearmanr(x.tfr_2023, x[v])
    pr = stats.pearsonr(x.tfr_2023, x[v])[0]
    cor.append({"variable": v, "label": lab, "countries": len(x), "spearman_rho": round(rho, 3), "spearman_p": p,
                "pearson_r": round(pr, 3), "r_squared": round(pr ** 2, 3)})
cor = pd.DataFrame(cor)
cor.to_csv(os.path.join(D, "fertility-correlates-summary-2023.csv"), index=False)
S["correlates"] = {r.variable: {"rho": r.spearman_rho, "r2": r.r_squared, "n": int(r.countries)} for r in cor.itertuples()}

g = cc.dropna(subset=["log2_gdp"])
b = stats.linregress(g.log2_gdp, g.tfr_2023)
S["income_slope_per_doubling"] = round(b.slope, 3)
S["income_slope_ci"] = [round(b.slope - 1.96 * b.stderr, 3), round(b.slope + 1.96 * b.stderr, 3)]
S["income_r2"] = round(b.rvalue ** 2, 3)
S["income_countries"] = int(len(g))
BANDS = [(0, 5000, "Under $5,000"), (5000, 20000, "$5,000–20,000"), (20000, 40000, "$20,000–40,000"), (40000, 1e9, "$40,000 and over")]
rng = np.random.default_rng(2026)
bands = []
for lo, hi, lab in BANDS:
    s = g[(g.gdp_pc_ppp >= lo) & (g.gdp_pc_ppp < hi)]
    lr = stats.linregress(s.log2_gdp, s.tfr_2023)
    boots = []
    for _ in range(2000):
        i = rng.integers(0, len(s), len(s))
        bb = s.iloc[i]
        if bb.log2_gdp.nunique() > 1:
            boots.append(stats.linregress(bb.log2_gdp, bb.tfr_2023).slope)
    bands.append({"band": lab, "countries": len(s), "median_tfr": round(s.tfr_2023.median(), 2),
                  "slope_per_doubling": round(lr.slope, 3), "boot_ci_low": round(np.percentile(boots, 2.5), 3),
                  "boot_ci_high": round(np.percentile(boots, 97.5), 3), "spearman_rho": round(stats.spearmanr(s.log2_gdp, s.tfr_2023)[0], 3),
                  "share_below_2_1": round(float((s.tfr_2023 < REP).mean()), 3)})
bands = pd.DataFrame(bands)
bands.to_csv(os.path.join(D, "fertility-by-income-band-2023.csv"), index=False)
S["income_bands"] = bands.set_index("band").to_dict(orient="index")

# Multivariable model, standardised predictors, HC1 robust standard errors
M = cc.dropna(subset=["log2_gdp", "female_tertiary_enrol", "urban_share", "female_lfp", "log_infant_mortality"])
cols = ["log2_gdp", "female_tertiary_enrol", "urban_share", "female_lfp", "log_infant_mortality"]
Z = (M[cols] - M[cols].mean()) / M[cols].std()
X = np.column_stack([np.ones(len(Z)), Z.values])
y = M.tfr_2023.values
beta = np.linalg.lstsq(X, y, rcond=None)[0]
res = y - X @ beta
n, k = X.shape
XtXi = np.linalg.inv(X.T @ X)
V = XtXi @ (X.T * res ** 2) @ X @ XtXi * n / (n - k)
se = np.sqrt(np.diag(V))
r2 = 1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum()
reg = pd.DataFrame({"term": ["intercept"] + cols, "coef_per_sd": beta.round(4), "se_hc1": se.round(4),
                    "ci_low": (beta - 1.96 * se).round(4), "ci_high": (beta + 1.96 * se).round(4)})
reg.to_csv(os.path.join(D, "fertility-regression-2023.csv"), index=False)
S["regression"] = {"countries": int(n), "r2": round(float(r2), 3),
                   "coef": {c: [round(float(beta[i + 1]), 3), round(float(se[i + 1]), 3)] for i, c in enumerate(cols)}}

# -------------------------------------------------------------------------------------------------
# England and Wales
uk = uk.sort_values("year")
reg25 = ukreg.set_index("area")
S["ew_tfr_2025"] = float(reg25.loc["ENGLAND AND WALES", "tfr_2025"])
S["ew_births_2025"] = int(reg25.loc["ENGLAND AND WALES", "live_births_2025"])
S["ew_regions_2025"] = {a: float(t) for a, t in zip(ukreg.area, ukreg.tfr_2025)}
pk = uk.loc[uk[uk.year >= 1945].tfr_from_5yr_groups.idxmax()]
S["ew_peak"] = {"year": int(pk.year), "tfr": round(float(pk.tfr_from_5yr_groups), 2)}
for yy in [1977, 2001, 2010, 2012, 2019, 2024, 2025]:
    S[f"ew_tfr_{yy}_approx"] = round(float(uk[uk.year == yy].tfr_from_5yr_groups.iloc[0]), 3)
S["ew_lowest_before_2020"] = uk[uk.year < 2020].nsmallest(1, "tfr_from_5yr_groups")[["year", "tfr_from_5yr_groups"]].values.tolist()[0]
for yy in [1975, 2000, 2025]:
    r = uk[uk.year == yy].iloc[0]
    S[f"ew_mean_age_{yy}"] = [float(r.mean_age_mother_all), float(r.mean_age_mother_first)]
a10, a25 = uk[uk.year == 2010].iloc[0], uk[uk.year == 2025].iloc[0]
S["ew_asfr_change_2010_2025"] = {c: [float(a10[c]), float(a25[c])] for c in uk.columns if c.startswith("asfr")}
under30 = lambda r: (r.asfr_under20 + r.asfr_20_24 + r.asfr_25_29) * 5 / 1000  # noqa: E731
over30 = lambda r: (r.asfr_30_34 + r.asfr_35_39 + r.asfr_40plus) * 5 / 1000  # noqa: E731
S["ew_births_per_woman_under30"] = {"2010": round(under30(a10), 3), "2025": round(under30(a25), 3)}
S["ew_births_per_woman_30plus"] = {"2010": round(over30(a10), 3), "2025": round(over30(a25), 3)}

# Postponed or forgone? Compare each cohort with women born in 1953 (the 1979 cohort's mothers' generation)
REF = 1953
ref = coh.set_index("cohort").loc[REF]
pc = coh.copy()
pc["deficit_by_30_vs_1953"] = (ref.children_by_30 - pc.children_by_30).round(3)
pc["deficit_completed_vs_1953"] = (ref.completed_family_size - pc.completed_family_size).round(3)
pc["share_of_gap_at_30_made_up"] = np.where(pc.deficit_by_30_vs_1953 > 0.05,
                                            (1 - pc.deficit_completed_vs_1953 / pc.deficit_by_30_vs_1953).round(3), np.nan)
pc.to_csv(os.path.join(D, "fertility-england-wales-postponement-by-cohort.csv"), index=False)
ci = pc.set_index("cohort")
S["cohort"] = {str(c): {k: (None if pd.isna(v) else (float(v) if not isinstance(v, str) else v))
                        for k, v in ci.loc[c].items()} for c in [1920, 1935, 1945, 1953, 1965, 1979, 1990, 2000, 2008, 2034]}
S["childless_range_1945_1979"] = [float(coh[coh.cohort.between(1945, 1979)].childless_share.min()),
                                  float(coh[coh.cohort.between(1945, 1979)].childless_share.max())]

# India: NFHS
ind = india[india.state != "All India"]
n5 = ind.dropna(subset=["nfhs5_2019_21"])
S["india_states_nfhs5"] = int(len(n5))
S["india_states_below_2_1_nfhs5"] = int((n5.nfhs5_2019_21 < REP).sum())
S["india_states_above_2_1_nfhs5"] = n5[n5.nfhs5_2019_21 >= REP].sort_values("nfhs5_2019_21", ascending=False)[["state", "nfhs5_2019_21"]].values.tolist()
n3 = ind.dropna(subset=["nfhs3_2005_06", "nfhs5_2019_21"])
S["india_states_below_2_1_nfhs3"] = [int((n3.nfhs3_2005_06 < REP).sum()), int(len(n3))]
S["india_lowest_nfhs5"] = n5.nsmallest(3, "nfhs5_2019_21")[["state", "nfhs5_2019_21"]].values.tolist()
iv = ind.set_index("state")
S["india_examples"] = {s: iv.loc[s, ["nfhs1_1992_93", "nfhs3_2005_06", "nfhs5_2019_21"]].tolist()
                       for s in ["Bihar", "Uttar Pradesh", "Kerala", "Tamil Nadu", "Sikkim", "Maharashtra", "West Bengal"]}


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if np.isnan(o) else round(float(o), 4)
    return o


json.dump(clean(S), open(os.path.join(D, "fertility-summary.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(clean(S), indent=1, ensure_ascii=False)[:6000])
