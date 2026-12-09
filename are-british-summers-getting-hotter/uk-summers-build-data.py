#!/usr/bin/env python3
"""Are British summers really getting hotter? Data builder (Truth with Data, December 2026).

Downloads the Met Office Hadley Centre Central England Temperature (HadCET) files and turns them into the two
processed tables the analysis runs on.

Usage:
    python uk-summers-build-data.py --fetch raw      # download the HadCET text files into raw/
    python uk-summers-build-data.py raw data        # write data/uk-summers-cet-yearly-1659-2026.csv
                                                    #   and data/uk-summers-cet-monthly-mean-1659-2026.csv

Source: https://www.metoffice.gov.uk/hadobs/hadcet/data/download.html (HadCET v2.1.1.0 + provisional values for the
current year; Open Government Licence v3.0). The files are updated daily, so a later download will add days and may
revise the provisional 2026 values slightly.

Yearly table, one row per year 1659-2026:
    jja_mean, djf_mean, annual_mean   seasonal mean temperature from the Met Office seasonal file (deg C). Summer = June,
                                      July, August. Winter = December of the previous year + January + February, labelled
                                      with the year of the January.
    jja_tmax, jja_tmin                summer mean of daily maximum / minimum temperature (from 1878), from the monthly files
    days_mean_ge_20                   days with a daily MEAN temperature of 20 deg C or more (from 1772)
    days_max_ge_25/28/30              days with a daily MAXIMUM of 25 / 28 / 30 deg C or more (from 1878)
    hottest_day_tmax, _date           the year's highest daily maximum and its date (from 1878)
    warmest_night_tmin                the year's highest daily minimum (from 1878)
    frost_nights_min_lt_0             nights with a daily minimum below 0 deg C (from 1878)
    coldest_night_tmin                the year's lowest daily minimum (from 1878)
    partial_year                      1 if the daily record for the year is incomplete (the current year)
Missing values (-99.9 in the Met Office files) are left empty.
"""
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd

BASE = "https://www.metoffice.gov.uk/hadobs/hadcet/data/"
FILES = ["meantemp_daily_totals", "maxtemp_daily_totals", "mintemp_daily_totals",
         "meantemp_monthly_totals", "maxtemp_monthly_totals", "mintemp_monthly_totals", "meantemp_seasonal_totals"]

if len(sys.argv) >= 3 and sys.argv[1] == "--fetch":
    os.makedirs(sys.argv[2], exist_ok=True)
    for f in FILES:
        url = BASE + f + ".txt"
        print("downloading", url)
        urllib.request.urlretrieve(url, os.path.join(sys.argv[2], f + ".txt"))
    sys.exit(0)

RAW, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def read_monthly(f):
    rows = []
    for line in open(os.path.join(RAW, f + ".txt")):
        p = line.split()
        if len(p) == 14 and re.fullmatch(r"\d{4}", p[0]):
            rows.append([int(p[0])] + [float(x) for x in p[1:]])
    df = pd.DataFrame(rows, columns=["year"] + [f"m{i}" for i in range(1, 13)] + ["annual"])
    return df.replace([-99.9, -99.90], np.nan)


def read_seasonal(f):
    rows = []
    for line in open(os.path.join(RAW, f + ".txt")):
        p = line.split()
        if len(p) == 6 and re.fullmatch(r"\d{4}", p[0]):
            rows.append([int(p[0])] + [float(x) for x in p[1:]])
    return pd.DataFrame(rows, columns=["year", "win", "spr", "sum", "aut", "ann"]).replace(-99.9, np.nan).set_index("year")


def read_daily(f):
    df = pd.read_csv(os.path.join(RAW, f + ".txt"), sep=r"\s+", skiprows=1, names=["date", "v"], dtype={"date": str})
    df = df[df.date.str.match(r"\d{4}-")].copy()
    df["date"] = pd.to_datetime(df.date)
    df["v"] = df.v.astype(float)
    df.loc[df.v <= -99, "v"] = np.nan
    df = df.dropna()
    df["year"] = df.date.dt.year
    return df


mm = read_monthly("meantemp_monthly_totals")
mx = read_monthly("maxtemp_monthly_totals")
mn = read_monthly("mintemp_monthly_totals")
seas = read_seasonal("meantemp_seasonal_totals")
dmax, dmin, dmean = read_daily("maxtemp_daily_totals"), read_daily("mintemp_daily_totals"), read_daily("meantemp_daily_totals")

y = pd.DataFrame({"year": mm.year})
y["jja_mean"] = y.year.map(seas["sum"])
y["jja_tmax"] = y.year.map(mx.set_index("year")[["m6", "m7", "m8"]].mean(axis=1, skipna=False).round(2))
y["jja_tmin"] = y.year.map(mn.set_index("year")[["m6", "m7", "m8"]].mean(axis=1, skipna=False).round(2))
y["djf_mean"] = y.year.map(seas["win"])
y["annual_mean"] = y.year.map(seas["ann"])

gx, gn, gm = dmax.groupby("year"), dmin.groupby("year"), dmean.groupby("year")
agg = pd.DataFrame({
    "days_max_ge_25": gx.v.apply(lambda s: (s >= 25).sum()),
    "days_max_ge_28": gx.v.apply(lambda s: (s >= 28).sum()),
    "days_max_ge_30": gx.v.apply(lambda s: (s >= 30).sum()),
    "hottest_day_tmax": gx.v.max(),
    "hottest_day_date": dmax.loc[gx.v.idxmax(), ["year", "date"]].set_index("year").date.dt.strftime("%Y-%m-%d"),
    "warmest_night_tmin": gn.v.max(),
    "frost_nights_min_lt_0": gn.v.apply(lambda s: (s < 0).sum()),
    "coldest_night_tmin": gn.v.min(),
})
aggm = pd.DataFrame({"days_mean_ge_20": gm.v.apply(lambda s: (s >= 20).sum()), "n_days_mean": gm.v.count()})
y = y.merge(aggm, left_on="year", right_index=True, how="left").merge(agg, left_on="year", right_index=True, how="left")
y["partial_year"] = ((y.n_days_mean.notna()) & (y.n_days_mean < 365)).astype(int)
y = y.drop(columns=["n_days_mean"])
for c in ["days_mean_ge_20", "days_max_ge_25", "days_max_ge_28", "days_max_ge_30", "frost_nights_min_lt_0"]:
    y[c] = y[c].astype("Int64")
cols = ["year", "jja_mean", "jja_tmax", "jja_tmin", "djf_mean", "annual_mean", "days_mean_ge_20", "days_max_ge_25",
        "days_max_ge_28", "days_max_ge_30", "hottest_day_tmax", "hottest_day_date", "warmest_night_tmin",
        "frost_nights_min_lt_0", "coldest_night_tmin", "partial_year"]
y0, y1 = int(y.year.min()), int(y.year.max())
y[cols].to_csv(os.path.join(OUT, f"uk-summers-cet-yearly-{y0}-{y1}.csv"), index=False)
mm.drop(columns=["annual"]).to_csv(os.path.join(OUT, f"uk-summers-cet-monthly-mean-{y0}-{y1}.csv"), index=False)
print("wrote", len(y), "years,", y0, "to", y1, "; last daily value", dmax.date.max().date())
