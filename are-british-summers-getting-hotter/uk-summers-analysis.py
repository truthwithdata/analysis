#!/usr/bin/env python3
"""Are British summers really getting hotter? 368 summers of Central England Temperature (Truth with Data, Dec 2026).

Usage: python uk-summers-analysis.py DATA_DIR [JS_OUT]

Reads the two tables written by uk-summers-build-data.py (Met Office HadCET, 1659 to 7 December 2026) and writes:
    uk-summers-ranked-1659-2026.csv      every summer (June-August mean), ranked, with its anomaly against 1961-1990
                                         and the 30-year average ending that year
    uk-summers-by-period.csv             summers and winters by era: mean, spread, how many summers reached 17 C
    uk-summers-by-decade.csv             by decade: summer and winter means, hot days, frost nights
    uk-summers-trends.csv                linear trends with 95% intervals adjusted for year-to-year autocorrelation
    uk-summers-famous-summers.csv        1976 and the other contenders compared on every measure
    uk-summers-summary.json              headline numbers used in the article
    JS_OUT (optional)                    data file for the "How hot was your birth year?" tool

Method notes
* Summer = June, July, August (meteorological summer); winter = December-February, labelled with the January's year.
* Central England Temperature (CET) is the average of a few stations in a triangle between Lancashire, London and
  Bristol, adjusted for urban warming. It is not a UK average: the Met Office's UK series (HadUK-Grid) starts in 1884.
* 2026 values are provisional and the 2026 annual mean, December and frost counts are incomplete (data to 7 Dec).
* Monthly values before about 1722 were reconstructed by Manley and are rounded to whole or half degrees; treat the
  ranking of individual early summers with caution. Daily mean temperatures start in 1772 and daily max/min in 1878.
* Trend intervals: ordinary least squares, with the standard error inflated for lag-1 autocorrelation of the
  residuals (effective sample size n(1-r)/(1+r)). A simple, conservative adjustment, not a full time-series model.
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

D = sys.argv[1]
JS = sys.argv[2] if len(sys.argv) > 2 else None
y = pd.read_csv(os.path.join(D, "uk-summers-cet-yearly-1659-2026.csv"))
mon = pd.read_csv(os.path.join(D, "uk-summers-cet-monthly-mean-1659-2026.csv"))
Y0, Y1 = int(y.year.min()), int(y.year.max())
HOT = 17.0                                   # "very hot summer" threshold, deg C (June-August mean)
BASE = (1961, 1990)                          # WMO standard reference period used by the Met Office for CET anomalies


def between(df, lo, hi):
    return df[(df.year >= lo) & (df.year <= hi)]


base_mean = between(y, *BASE).jja_mean.mean()
base_djf = between(y, *BASE).djf_mean.mean()

# 1. Every summer ranked ------------------------------------------------------------------------------------------
s = y[["year", "jja_mean", "jja_tmax", "jja_tmin", "days_max_ge_28", "days_max_ge_30"]].copy()
s["anomaly_vs_1961_1990"] = (s.jja_mean - base_mean).round(2)
s["rank_warmest"] = s.jja_mean.rank(ascending=False, method="min").astype(int)
s["rank_coolest"] = s.jja_mean.rank(ascending=True, method="min").astype(int)
s["rolling_30yr_mean"] = s.jja_mean.rolling(30).mean().round(2)
s["decade"] = (s.year // 10) * 10
s["provisional"] = (s.year == Y1).astype(int)
s.to_csv(os.path.join(D, "uk-summers-ranked-1659-2026.csv"), index=False)
top = s.sort_values(["jja_mean", "year"], ascending=[False, False])
top10 = top.head(10)

# 2. Eras ---------------------------------------------------------------------------------------------------------
ERAS = [(1659, 1699), (1700, 1799), (1800, 1899), (1900, 1949), (1950, 1989), (1990, Y1),
        (1961, 1990), (1991, 2020), (Y1 - 10, Y1 - 1), (Y1 - 9, Y1)]
rows = []
for lo, hi in ERAS:
    e = between(y, lo, hi)
    js = e.jja_mean.dropna()
    dj = e.djf_mean.dropna()
    rows.append({
        "period": f"{lo}-{hi}", "start": lo, "end": hi, "summers": len(js),
        "summer_mean": round(js.mean(), 2), "summer_sd": round(js.std(), 2),
        "summer_warmest": round(js.max(), 2), "summer_warmest_year": int(e.loc[js.idxmax(), "year"]),
        "summers_ge_17": int((js >= HOT).sum()), "share_summers_ge_17_pct": round(100 * (js >= HOT).mean(), 1),
        "summers_below_14_5": int((js < 14.5).sum()),
        "winters": len(dj), "winter_mean": round(dj.mean(), 2),
        "winters_below_2": int((dj < 2).sum()), "winters_above_6": int((dj > 6).sum()),
    })
per = pd.DataFrame(rows)
per.to_csv(os.path.join(D, "uk-summers-by-period.csv"), index=False)

# 3. Decades ------------------------------------------------------------------------------------------------------
y["decade"] = (y.year // 10) * 10
full = y[y.partial_year == 0]
dec = y.groupby("decade").agg(years=("year", "count"), summer_mean=("jja_mean", "mean"), summer_max=("jja_mean", "max"),
                              winter_mean=("djf_mean", "mean"), days_mean_ge_20=("days_mean_ge_20", "mean"),
                              days_max_ge_25=("days_max_ge_25", "mean"), days_max_ge_28=("days_max_ge_28", "mean"),
                              days_max_ge_30=("days_max_ge_30", "mean"), hottest_day=("hottest_day_tmax", "max"))
dec["summers_ge_17"] = y.groupby("decade").jja_mean.apply(lambda v: int((v >= HOT).sum()))
dec["frost_nights"] = full.groupby("decade").frost_nights_min_lt_0.mean()   # complete years only
dec = dec.round(2).reset_index()
dec.to_csv(os.path.join(D, "uk-summers-by-decade.csv"), index=False)


# 4. Trends -------------------------------------------------------------------------------------------------------
def trend(col, lo, hi):
    e = between(y, lo, hi)[["year", col]].dropna()
    x, v = e.year.to_numpy(float), e[col].to_numpy(float)
    n = len(x)
    b, a = np.polyfit(x, v, 1)
    res = v - (a + b * x)
    r1 = np.corrcoef(res[:-1], res[1:])[0, 1]
    neff = n * (1 - r1) / (1 + r1) if r1 > 0 else n
    se = math.sqrt(np.sum(res ** 2) / (n - 2) / np.sum((x - x.mean()) ** 2)) * math.sqrt((n - 2) / max(neff - 2, 1))
    return {"series": col, "start": lo, "end": hi, "n": n, "per_decade": round(10 * b, 3),
            "ci_low": round(10 * (b - 1.96 * se), 3), "ci_high": round(10 * (b + 1.96 * se), 3),
            "lag1_autocorrelation": round(r1, 2), "effective_n": round(neff, 1)}


TR = [trend("jja_mean", Y0, Y1), trend("jja_mean", Y0, 1899), trend("jja_mean", 1900, Y1), trend("jja_mean", 1961, Y1),
      trend("djf_mean", 1660, Y1), trend("djf_mean", 1961, Y1),
      trend("days_max_ge_28", 1878, Y1), trend("days_max_ge_28", 1961, Y1),
      trend("frost_nights_min_lt_0", 1878, Y1 - 1), trend("frost_nights_min_lt_0", 1961, Y1 - 1)]
tr = pd.DataFrame(TR)
tr.to_csv(os.path.join(D, "uk-summers-trends.csv"), index=False)


# 5. Hot summers before and after 1990: a simple test --------------------------------------------------------------
def fisher_greater(a, b, c, d):
    """One-sided Fisher exact p for [[a, b], [c, d]]: probability of a or more in the top-left cell."""
    n1, n2, k = a + b, c + d, a + c
    tot = math.comb(n1 + n2, k)
    return sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / tot


pre, post = between(y, Y0, 1989).jja_mean, between(y, 1990, Y1).jja_mean
h_post, n_post, h_pre, n_pre = int((post >= HOT).sum()), int((post < HOT).sum()), int((pre >= HOT).sum()), int((pre < HOT).sum())
p_hot = fisher_greater(h_post, n_post, h_pre, n_pre)

# 6. Famous summers ------------------------------------------------------------------------------------------------
FAM = [1826, 1846, 1911, 1947, 1976, 1995, 2003, 2006, 2018, 2022, 2025, 2026]
fam = y[y.year.isin(FAM)][["year", "jja_mean", "jja_tmax", "jja_tmin", "days_mean_ge_20", "days_max_ge_25", "days_max_ge_28",
                         "days_max_ge_30", "hottest_day_tmax", "hottest_day_date", "warmest_night_tmin"]].copy()
fam = fam.merge(s[["year", "rank_warmest", "anomaly_vs_1961_1990"]], on="year")
for col in ["jja_tmax", "jja_tmin", "days_max_ge_28", "days_max_ge_30", "hottest_day_tmax", "warmest_night_tmin", "days_mean_ge_20"]:
    fam[f"rank_{col}"] = fam[col].map(lambda v, c=col: int((y[c] > v).sum() + 1) if pd.notna(v) else None).astype("Int64")
fam.to_csv(os.path.join(D, "uk-summers-famous-summers.csv"), index=False)

# 7. Summary --------------------------------------------------------------------------------------------------------
P = per.set_index("period")
last10 = P.loc[f"{Y1 - 9}-{Y1}"]
since2000 = int((top10.year >= 2000).sum())
r1990 = between(s, 1990, Y1)
dd = dec.set_index("decade")
ffull = full.set_index("year")


def yr(v):
    r = y.set_index("year").loc[v]
    return {k: (None if pd.isna(x) else (x.item() if hasattr(x, "item") else x)) for k, x in r.items()}


S = {
    "data_through": "2026-12-07", "first_year": Y0, "last_year": Y1, "summers": int(y.jja_mean.notna().sum()),
    "baseline_1961_1990_summer": round(base_mean, 2), "baseline_1991_2020_summer": round(P.loc["1991-2020", "summer_mean"], 2),
    "baseline_1961_1990_winter": round(base_djf, 2),
    "top10": [{"year": int(r.year), "jja_mean": r.jja_mean, "rank": int(r.rank_warmest)} for r in top10.itertuples()],
    "top10_since_2000": since2000, "top20_since_1990": int((top.head(20).year >= 1990).sum()),
    "coolest5": [{"year": int(r.year), "jja_mean": r.jja_mean} for r in s.sort_values("jja_mean").head(5).itertuples()],
    "record_2026": {"jja_mean": yr(Y1)["jja_mean"], "margin_over_previous_record": round(yr(Y1)["jja_mean"] - top.iloc[1].jja_mean, 2),
                    "anomaly": round(yr(Y1)["jja_mean"] - base_mean, 2)},
    "pre1900_mean": round(between(y, Y0, 1899).jja_mean.mean(), 2), "pre1990_mean": round(pre.mean(), 2),
    "post1990_mean": round(post.mean(), 2), "last10_mean": float(last10.summer_mean), "last10_period": last10.name,
    "hot_summers": {"threshold": HOT, "pre1990": h_pre, "pre1990_n": h_pre + n_pre, "post1990": h_post, "post1990_n": h_post + n_post,
                    "fisher_one_sided_p": float(f"{p_hot:.2g}")},
    "rolling30_max_before_1990": {"value": float(between(s, Y0, 1989).rolling_30yr_mean.max()),
                                  "year": int(s.loc[between(s, Y0, 1989).rolling_30yr_mean.idxmax(), "year"])},
    "rolling30_latest": float(s.rolling_30yr_mean.iloc[-1]),
    "summers_since_1990_above_1961_1990_avg_pct": round(100 * (r1990.anomaly_vs_1961_1990 > 0).mean(), 1),
    "summers_since_1990_below_1961_1990_avg": int((r1990.anomaly_vs_1961_1990 < 0).sum()),
    "trends": {f"{t['series']}_{t['start']}_{t['end']}": t for t in TR},
    "hot_days_28": {"avg_1961_1990": round(between(y, 1961, 1990).days_max_ge_28.mean(), 1),
                    "avg_1878_1960": round(between(y, 1878, 1960).days_max_ge_28.mean(), 1),
                    "avg_last10": round(between(y, Y1 - 9, Y1).days_max_ge_28.mean(), 1),
                    "years_ge_15_days": y[y.days_max_ge_28 >= 15].year.astype(int).tolist()},
    "days_30": {"years_with_any_1878_1989": int((between(y, 1878, 1989).days_max_ge_30 > 0).sum()), "n_1878_1989": 1989 - 1878 + 1,
                "years_with_any_1990_on": int((between(y, 1990, Y1).days_max_ge_30 > 0).sum()), "n_1990_on": Y1 - 1990 + 1},
    "hottest_days": y.sort_values("hottest_day_tmax", ascending=False).head(5)[["year", "hottest_day_tmax", "hottest_day_date"]].to_dict("records"),
    "winters": {"mean_pre1900": round(between(y, 1660, 1899).djf_mean.mean(), 2), "mean_1961_1990": round(base_djf, 2),
                "mean_last10": float(last10.winter_mean),
                "coldest5": [{"year": int(r.year), "djf_mean": r.djf_mean} for r in y.dropna(subset=["djf_mean"]).sort_values("djf_mean").head(5).itertuples()],
                "below2_pre1900": int((between(y, 1660, 1899).djf_mean < 2).sum()), "n_pre1900": int(between(y, 1660, 1899).djf_mean.notna().sum()),
                "below2_since_1990": int((between(y, 1990, Y1).djf_mean < 2).sum()), "n_since_1990": int(between(y, 1990, Y1).djf_mean.notna().sum()),
                "last_below2": int(y[y.djf_mean < 2].year.max()),
                "frost_nights_1961_1990": round(ffull.loc[1961:1990].frost_nights_min_lt_0.mean(), 1),
                "frost_nights_1878_1960": round(ffull.loc[1878:1960].frost_nights_min_lt_0.mean(), 1),
                "frost_nights_last10_complete": round(ffull.loc[Y1 - 10:Y1 - 1].frost_nights_min_lt_0.mean(), 1)},
    "decades_hot_days_28": {str(k): v for k, v in dd.days_max_ge_28.dropna().items()},
}
for k in ["1976", "2025", "2026", "2018", "2022", "1826", "1995", "2003"]:
    S[f"y{k}"] = yr(int(k)) | {"rank": int(s.set_index("year").loc[int(k), "rank_warmest"])}
json.dump(S, open(os.path.join(D, "uk-summers-summary.json"), "w"), indent=1, default=float)

print(f"Summers {Y0}-{Y1}: 1961-1990 average {base_mean:.2f} C; record {Y1} {S['record_2026']['jja_mean']} C "
      f"(+{S['record_2026']['margin_over_previous_record']} on the previous record)")
print("Top 10:", ", ".join(f"{t['year']} ({t['jja_mean']})" for t in S["top10"]), f"| since 2000: {since2000}")
print(f"Summers >= {HOT} C: {h_pre} of {h_pre + n_pre} before 1990, {h_post} of {h_post + n_post} since (one-sided Fisher p = {p_hot:.2g})")
print(f"Mean summer: {Y0}-1989 {pre.mean():.2f} C, 1990-{Y1} {post.mean():.2f} C, last 10 {last10.summer_mean} C")
for t in TR:
    print(f"Trend {t['series']} {t['start']}-{t['end']}: {t['per_decade']:+.3f}/decade (95% CI {t['ci_low']:+.3f} to {t['ci_high']:+.3f}, r1 {t['lag1_autocorrelation']})")

# 8. Tool data -------------------------------------------------------------------------------------------------------
if JS:
    yrs = []
    for r in y.itertuples():
        mrow = mon[mon.year == r.year].iloc[0]
        yrs.append([int(r.year),
                    None if pd.isna(r.jja_mean) else r.jja_mean,
                    None if pd.isna(r.djf_mean) else r.djf_mean,
                    None if pd.isna(r.days_max_ge_28) else int(r.days_max_ge_28),
                    None if pd.isna(r.days_max_ge_30) else int(r.days_max_ge_30),
                    None if pd.isna(r.hottest_day_tmax) else r.hottest_day_tmax,
                    None if pd.isna(r.hottest_day_date) else r.hottest_day_date,
                    None if pd.isna(r.frost_nights_min_lt_0) or r.partial_year else int(r.frost_nights_min_lt_0),
                    [None if pd.isna(mrow[f"m{k}"]) else float(mrow[f"m{k}"]) for k in range(1, 13)]])
    out = {"through": S["data_through"], "base": round(base_mean, 2), "baseDjf": round(base_djf, 2),
           "fields": ["year", "jja", "djf", "d28", "d30", "hottest", "hottestDate", "frost", "months"], "years": yrs}
    js = ("/* How hot was your birth year? data, generated by data/uk-summers-analysis.py (Truth with Data, Dec 2026).\n"
          "   Source: Met Office Hadley Centre Central England Temperature (HadCET), Open Government Licence v3.0. 2026 provisional. */\n"
          "window.CET_DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
    with open(JS, "w") as f:
        f.write(js)
    print("wrote", JS, len(js), "bytes")
