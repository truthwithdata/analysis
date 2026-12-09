#!/usr/bin/env python3
"""Are British winters really getting milder? Data builder (Truth with Data, December 2026).

Downloads the Met Office Hadley Centre Central England Temperature (HadCET) files and builds one row per winter.

Usage:
    python uk-winters-build-data.py --fetch raw      # download the HadCET text files into raw/
    python uk-winters-build-data.py raw data        # write data/uk-winters-cet-by-winter-1660-2027.csv

Source: https://www.metoffice.gov.uk/hadobs/hadcet/data/download.html (HadCET v2.1.1.0 + provisional values for the
current year; Open Government Licence v3.0). The files are updated daily.

A winter is labelled with the year of its January: winter 1963 = December 1962 to February 1963.
Columns (deg C; blank where the record does not reach back far enough):
    djf_mean                      December-February mean, Met Office seasonal file (from 1660)
    djf_tmax, djf_tmin            December-February mean of daily maximum / minimum, from the monthly files (from 1879)
    coldest_month, coldest_month_mean   the coldest of December, January and February
    days_mean_below_0             days in December-February with a daily MEAN below 0 (from 1773)
    longest_cold_spell            longest run of consecutive days with a daily mean below 0, July-June season (from 1773)
    coldest_day_mean, _date       lowest daily mean in the July-June season (from 1773)
    frost_nights                  nights with a daily MINIMUM below 0, July-June season (from 1879)
    hard_frost_nights             nights with a minimum of -5 or lower (from 1879)
    ice_days                      days with a daily MAXIMUM below 0 (from 1879)
    first_frost, last_frost       dates of the first autumn and last spring air frost (minimum below 0) (from 1879)
    first_frost_doy, last_frost_doy   the same as days after 30 June (1 = 1 July), for averaging
    frost_season_days             last minus first frost, plus 1
    frost_sep ... frost_jun       frost nights in each month of the season
    coldest_night, _date          lowest daily minimum in the season (from 1879)
    complete                      0 for the winter now under way (its values are partial)
"""
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd

BASE = "https://www.metoffice.gov.uk/hadobs/hadcet/data/"
FILES = ["meantemp_daily_totals", "maxtemp_daily_totals", "mintemp_daily_totals",
         "maxtemp_monthly_totals", "mintemp_monthly_totals", "meantemp_monthly_totals", "meantemp_seasonal_totals"]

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
    return df.replace([-99.9, -99.90], np.nan).set_index("year")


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
    df = df.dropna().reset_index(drop=True)
    df["season"] = df.date.dt.year + (df.date.dt.month >= 7)          # July-June season, labelled by its January's year
    df["doy"] = (df.date - pd.to_datetime((df.season - 1).astype(str) + "-06-30")).dt.days
    return df


mm, mx, mn = read_monthly("meantemp_monthly_totals"), read_monthly("maxtemp_monthly_totals"), read_monthly("mintemp_monthly_totals")
seas = read_seasonal("meantemp_seasonal_totals")
dmean, dmax, dmin = read_daily("meantemp_daily_totals"), read_daily("maxtemp_daily_totals"), read_daily("mintemp_daily_totals")
LAST = dmin.date.max()
CURRENT = int(LAST.year + (LAST.month >= 7))                         # the season now under way


def djf(m, w):
    """Mean of Dec (w-1), Jan (w) and Feb (w) from a monthly table, NaN if any month is missing."""
    try:
        v = [m.loc[w - 1, "m12"], m.loc[w, "m1"], m.loc[w, "m2"]]
    except KeyError:
        return np.nan
    return round(float(np.mean(v)), 2) if not any(pd.isna(v)) else np.nan


def longest_run(mask):
    best = cur = 0
    for b in mask:
        cur = cur + 1 if b else 0
        best = max(best, cur)
    return best


rows = []
for w in range(int(mm.index.min()) + 1, CURRENT + 1):
    r = {"winter": w, "label": f"{w - 1}-{str(w)[2:]}", "djf_mean": seas["win"].get(w, np.nan),
         "djf_tmax": djf(mx, w), "djf_tmin": djf(mn, w)}
    months = {}
    for (yy, col, name) in [(w - 1, "m12", "Dec"), (w, "m1", "Jan"), (w, "m2", "Feb")]:
        if yy in mm.index and not pd.isna(mm.loc[yy, col]):
            months[name] = mm.loc[yy, col]
    if len(months) == 3:
        r["coldest_month"] = min(months, key=months.get)
        r["coldest_month_mean"] = months[r["coldest_month"]]
    m = dmean[dmean.season == w]
    if len(m) >= 365 or (w == CURRENT and len(m)):
        djfm = m[m.date.dt.month.isin([12, 1, 2])]
        r["days_mean_below_0"] = int((djfm.v < 0).sum())
        r["longest_cold_spell"] = longest_run((m.v < 0).tolist())
        i = m.v.idxmin()
        r["coldest_day_mean"], r["coldest_day_mean_date"] = m.v[i], m.date[i].strftime("%Y-%m-%d")
    n, x = dmin[dmin.season == w], dmax[dmax.season == w]
    if len(n) >= 365 or (w == CURRENT and len(n)):
        fr = n[n.v < 0]
        r["frost_nights"] = int(len(fr))
        r["hard_frost_nights"] = int((n.v <= -5).sum())
        r["ice_days"] = int((x.v < 0).sum())
        if len(fr):
            r["first_frost"], r["last_frost"] = fr.date.iloc[0].strftime("%Y-%m-%d"), fr.date.iloc[-1].strftime("%Y-%m-%d")
            r["first_frost_doy"], r["last_frost_doy"] = int(fr.doy.iloc[0]), int(fr.doy.iloc[-1])
            r["frost_season_days"] = int(fr.doy.iloc[-1] - fr.doy.iloc[0] + 1)
        for k, mo in zip(["sep", "oct", "nov", "dec", "jan", "feb", "mar", "apr", "may", "jun"], [9, 10, 11, 12, 1, 2, 3, 4, 5, 6]):
            r[f"frost_{k}"] = int((fr.date.dt.month == mo).sum())
        i = n.v.idxmin()
        r["coldest_night"], r["coldest_night_date"] = n.v[i], n.date[i].strftime("%Y-%m-%d")
    r["complete"] = int(w < CURRENT)
    rows.append(r)

cols = ["winter", "label", "djf_mean", "djf_tmax", "djf_tmin", "coldest_month", "coldest_month_mean", "days_mean_below_0",
        "longest_cold_spell", "coldest_day_mean", "coldest_day_mean_date", "frost_nights", "hard_frost_nights", "ice_days",
        "first_frost", "last_frost", "first_frost_doy", "last_frost_doy", "frost_season_days"] + \
       [f"frost_{k}" for k in ["sep", "oct", "nov", "dec", "jan", "feb", "mar", "apr", "may", "jun"]] + \
       ["coldest_night", "coldest_night_date", "complete"]
df = pd.DataFrame(rows).reindex(columns=cols)
for c in ["days_mean_below_0", "longest_cold_spell", "frost_nights", "hard_frost_nights", "ice_days", "first_frost_doy",
          "last_frost_doy", "frost_season_days"] + [c for c in cols if c.startswith("frost_") and len(c) == 9]:
    df[c] = df[c].astype("Int64")
name = f"uk-winters-cet-by-winter-{df.winter.min()}-{df.winter.max()}.csv"
df.to_csv(os.path.join(OUT, name), index=False)
print("wrote", name, len(df), "winters; daily data to", LAST.date(), "; current season", CURRENT, "(partial)")
