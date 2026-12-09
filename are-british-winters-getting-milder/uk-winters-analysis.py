#!/usr/bin/env python3
"""Are British winters really getting milder? 367 winters of Central England Temperature (Truth with Data, Dec 2026).

Usage: python uk-winters-analysis.py DATA_DIR [JS_OUT]

Reads uk-winters-cet-by-winter-1660-2027.csv (written by uk-winters-build-data.py from the Met Office HadCET series)
and writes:
    uk-winters-ranked-1660-2026.csv       every complete winter (December-February), ranked coldest to mildest, with its
                                          anomaly against 1961-1990 and the 30-year average ending that winter
    uk-winters-by-period.csv              winters by era: mean, spread, cold (< 2 C) and mild (> 6 C) winters, frost
    uk-winters-by-decade.csv              by decade: winter mean, frost nights, ice days, frost dates
    uk-winters-trends.csv                 linear trends with 95% intervals adjusted for lag-1 autocorrelation
    uk-winters-famous-winters.csv         the great cold winters and recent ones on every measure
    uk-winters-summary.json               headline numbers used in the article
    JS_OUT (optional)                     data file for the "How cold was the winter you were born?" tool

Method notes
* A winter is December to February, labelled with the year of its January (winter 1963 = Dec 1962 to Feb 1963).
  Frost counts and frost dates use the July-June season around it.
* Central England Temperature (CET) is the average of a few stations between Lancashire, London and Bristol, adjusted
  for urban warming. It is not a UK average. Monthly values start in 1659 (so winters in 1660), daily means in 1772
  and daily maximum and minimum temperatures in 1878 (so frost counts from winter 1879).
* The winter now under way (2026-27) is incomplete and is left out of every statistic.
* "Cold winter" = December-February mean below 2 C; "mild winter" = above 6 C. "Frost night" = daily minimum below 0 C;
  "ice day" = daily maximum below 0 C. These are round-number choices, not official definitions.
* Trend intervals: ordinary least squares with the standard error inflated for lag-1 autocorrelation of the residuals
  (effective sample size n(1-r)/(1+r)).
"""
import json
import math
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

D = sys.argv[1]
JS = sys.argv[2] if len(sys.argv) > 2 else None
allw = pd.read_csv(os.path.join(D, "uk-winters-cet-by-winter-1660-2027.csv"))
w = allw[allw.complete == 1].copy()
W0, W1 = int(w.winter.min()), int(w.winter.max())
COLD, MILD = 2.0, 6.0
BASE = (1961, 1990)


def between(df, lo, hi):
    return df[(df.winter >= lo) & (df.winter <= hi)]


def doy_to_date(d):
    """Day of the July-June season (1 = 1 July) to a day and month, using a non-leap reference year."""
    if pd.isna(d):
        return None
    return (date(2001, 6, 30) + timedelta(days=int(round(d)))).strftime("%-d %B")


base = between(w, *BASE)
base_mean = base.djf_mean.mean()

# 1. Ranked ---------------------------------------------------------------------------------------------------------
r = w[["winter", "label", "djf_mean", "djf_tmax", "djf_tmin", "frost_nights", "ice_days", "coldest_night"]].copy()
r["anomaly_vs_1961_1990"] = (r.djf_mean - base_mean).round(2)
r["rank_coldest"] = r.djf_mean.rank(ascending=True, method="min").astype(int)
r["rank_mildest"] = r.djf_mean.rank(ascending=False, method="min").astype(int)
r["rolling_30yr_mean"] = r.djf_mean.rolling(30).mean().round(2)
r["decade"] = (r.winter // 10) * 10
r.to_csv(os.path.join(D, "uk-winters-ranked-1660-2026.csv"), index=False)
coldest = r.sort_values(["djf_mean", "winter"]).head(10)
mildest = r.sort_values(["djf_mean", "winter"], ascending=[False, False]).head(10)

# 2. Eras -----------------------------------------------------------------------------------------------------------
ERAS = [(1660, 1699), (1700, 1799), (1800, 1899), (1900, 1949), (1950, 1989), (1990, W1),
        (1879, 1960), (1961, 1990), (1991, 2020), (W1 - 9, W1)]
rows = []
for lo, hi in ERAS:
    e = between(w, lo, hi)
    f = e.dropna(subset=["frost_nights"])
    rows.append({
        "period": f"{lo}-{hi}", "start": lo, "end": hi, "winters": len(e),
        "winter_mean": round(e.djf_mean.mean(), 2), "winter_sd": round(e.djf_mean.std(), 2),
        "coldest": e.djf_mean.min(), "coldest_winter": int(e.loc[e.djf_mean.idxmin(), "winter"]),
        "mildest": e.djf_mean.max(), "mildest_winter": int(e.loc[e.djf_mean.idxmax(), "winter"]),
        "cold_winters_below_2": int((e.djf_mean < COLD).sum()), "share_cold_pct": round(100 * (e.djf_mean < COLD).mean(), 1),
        "mild_winters_above_6": int((e.djf_mean > MILD).sum()), "share_mild_pct": round(100 * (e.djf_mean > MILD).mean(), 1),
        "days_mean_below_0": round(e.days_mean_below_0.mean(), 1) if e.days_mean_below_0.notna().any() else None,
        "frost_winters": len(f),
        "frost_nights": round(f.frost_nights.mean(), 1) if len(f) else None,
        "hard_frost_nights": round(f.hard_frost_nights.mean(), 1) if len(f) else None,
        "ice_days": round(f.ice_days.mean(), 2) if len(f) else None,
        "first_frost_doy": round(f.first_frost_doy.mean(), 1) if len(f) else None,
        "last_frost_doy": round(f.last_frost_doy.mean(), 1) if len(f) else None,
        "frost_season_days": round(f.frost_season_days.mean(), 1) if len(f) else None,
    })
per = pd.DataFrame(rows)
per["first_frost_typical"] = per.first_frost_doy.map(doy_to_date)
per["last_frost_typical"] = per.last_frost_doy.map(doy_to_date)
per.to_csv(os.path.join(D, "uk-winters-by-period.csv"), index=False)

# 3. Decades --------------------------------------------------------------------------------------------------------
w["decade"] = (w.winter // 10) * 10
dec = w.groupby("decade").agg(winters=("winter", "count"), winter_mean=("djf_mean", "mean"), coldest=("djf_mean", "min"),
                              mildest=("djf_mean", "max"), days_mean_below_0=("days_mean_below_0", "mean"),
                              frost_nights=("frost_nights", "mean"), hard_frost_nights=("hard_frost_nights", "mean"),
                              ice_days=("ice_days", "mean"), first_frost_doy=("first_frost_doy", "mean"),
                              last_frost_doy=("last_frost_doy", "mean"), frost_season_days=("frost_season_days", "mean"))
dec["cold_winters_below_2"] = w.groupby("decade").djf_mean.apply(lambda v: int((v < COLD).sum()))
dec = dec.round(2).reset_index()
dec.to_csv(os.path.join(D, "uk-winters-by-decade.csv"), index=False)


# 4. Trends ---------------------------------------------------------------------------------------------------------
def trend(col, lo, hi):
    e = between(w, lo, hi)[["winter", col]].dropna()
    x, v = e.winter.to_numpy(float), e[col].to_numpy(float)
    n = len(x)
    b, a = np.polyfit(x, v, 1)
    res = v - (a + b * x)
    r1 = np.corrcoef(res[:-1], res[1:])[0, 1]
    neff = n * (1 - r1) / (1 + r1) if r1 > 0 else n
    se = math.sqrt(np.sum(res ** 2) / (n - 2) / np.sum((x - x.mean()) ** 2)) * math.sqrt((n - 2) / max(neff - 2, 1))
    return {"series": col, "start": lo, "end": hi, "n": n, "per_decade": round(10 * b, 3),
            "ci_low": round(10 * (b - 1.96 * se), 3), "ci_high": round(10 * (b + 1.96 * se), 3),
            "lag1_autocorrelation": round(r1, 2), "effective_n": round(neff, 1)}


TR = [trend("djf_mean", W0, W1), trend("djf_mean", W0, 1899), trend("djf_mean", 1900, W1), trend("djf_mean", 1961, W1),
      trend("frost_nights", 1879, W1), trend("frost_nights", 1961, W1), trend("ice_days", 1879, W1),
      trend("first_frost_doy", 1879, W1), trend("last_frost_doy", 1879, W1), trend("frost_season_days", 1879, W1),
      trend("days_mean_below_0", 1773, W1)]
tr = pd.DataFrame(TR)
tr.to_csv(os.path.join(D, "uk-winters-trends.csv"), index=False)


# 5. Cold winters before and after 1990 ------------------------------------------------------------------------------
def fisher_less(a, b, c, d):
    """One-sided Fisher exact p for [[a, b], [c, d]]: probability of a or fewer in the top-left cell."""
    n1, n2, k = a + b, c + d, a + c
    tot = math.comb(n1 + n2, k)
    return sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(max(0, k - n2), a + 1)) / tot


pre, post = between(w, W0, 1989).djf_mean, between(w, 1990, W1).djf_mean
c_post, n_post, c_pre, n_pre = int((post < COLD).sum()), int((post >= COLD).sum()), int((pre < COLD).sum()), int((pre >= COLD).sum())
p_cold = fisher_less(c_post, n_post, c_pre, n_pre)
run = 0
for v in reversed(w.djf_mean.tolist()):
    if v < COLD:
        break
    run += 1

# 6. Famous winters --------------------------------------------------------------------------------------------------
FAM = [1684, 1740, 1795, 1814, 1895, 1940, 1947, 1963, 1979, 1982, 1987, 2010, 2011, 2018, 2023, 2026]
fam = w[w.winter.isin(FAM)][["winter", "label", "djf_mean", "djf_tmax", "djf_tmin", "coldest_month", "coldest_month_mean",
                             "days_mean_below_0", "longest_cold_spell", "frost_nights", "hard_frost_nights", "ice_days",
                             "coldest_night", "coldest_night_date"]].copy()
fam = fam.merge(r[["winter", "rank_coldest", "anomaly_vs_1961_1990"]], on="winter")
fam.to_csv(os.path.join(D, "uk-winters-famous-winters.csv"), index=False)

# 7. Summary ---------------------------------------------------------------------------------------------------------
P = per.set_index("period")
L10 = P.loc[f"{W1 - 9}-{W1}"]
fw = w.dropna(subset=["frost_nights"])
cur = allw[allw.complete == 0].iloc[0]


def row(v):
    x = w.set_index("winter").loc[v]
    return {k: (None if pd.isna(z) else (z.item() if hasattr(z, "item") else z)) for k, z in x.items()} | \
        {"rank_coldest": int(r.set_index("winter").loc[v, "rank_coldest"])}


S = {
    "data_through": "2026-12-07", "first_winter": W0, "last_winter": W1, "winters": len(w),
    "baseline_1961_1990": round(base_mean, 2), "baseline_1991_2020": float(P.loc["1991-2020", "winter_mean"]),
    "mean_pre1900": float(P.loc["1800-1899", "winter_mean"]), "mean_1660_1899": round(between(w, W0, 1899).djf_mean.mean(), 2),
    "mean_pre1990": round(pre.mean(), 2), "mean_post1990": round(post.mean(), 2), "mean_last10": float(L10.winter_mean),
    "last10_period": L10.name,
    "coldest10": [{"winter": int(x.winter), "label": x.label, "djf_mean": x.djf_mean} for x in coldest.itertuples()],
    "mildest10": [{"winter": int(x.winter), "label": x.label, "djf_mean": x.djf_mean} for x in mildest.itertuples()],
    "mildest10_since_2000": int((mildest.winter >= 2000).sum()), "mildest10_before_1900": int((mildest.winter < 1900).sum()),
    "coldest10_since_1900": int((coldest.winter >= 1900).sum()),
    "cold_winters": {"threshold": COLD, "pre1990": c_pre, "pre1990_n": c_pre + n_pre, "post1990": c_post,
                     "post1990_n": c_post + n_post, "fisher_one_sided_p": float(f"{p_cold:.2g}"),
                     "pre1900": int((between(w, W0, 1899).djf_mean < COLD).sum()), "pre1900_n": len(between(w, W0, 1899)),
                     "last": int(w[w.djf_mean < COLD].winter.max()), "run_since": run},
    "mild_winters": {"threshold": MILD, "pre1990": int((pre > MILD).sum()), "post1990": int((post > MILD).sum())},
    "sd_pre1990": round(pre.std(), 2), "sd_post1990": round(post.std(), 2),
    "rolling30_min_since_1700": float(between(r, 1730, W1).rolling_30yr_mean.min()),
    "rolling30_latest": float(r.rolling_30yr_mean.iloc[-1]),
    "rolling30_max_before_1990": {"value": float(between(r, W0, 1989).rolling_30yr_mean.max()),
                                  "winter": int(r.loc[between(r, W0, 1989).rolling_30yr_mean.idxmax(), "winter"])},
    "trends": {f"{t['series']}_{t['start']}_{t['end']}": t for t in TR},
    "frost": {p: {k: (None if pd.isna(P.loc[p, k]) else (P.loc[p, k].item() if hasattr(P.loc[p, k], "item") else P.loc[p, k]))
                  for k in ["frost_nights", "hard_frost_nights", "ice_days", "first_frost_typical", "last_frost_typical",
                            "frost_season_days", "days_mean_below_0"]}
              for p in ["1879-1960", "1961-1990", "1991-2020", f"{W1 - 9}-{W1}"]},
    "fewest_frost_nights": fw.sort_values("frost_nights").head(5)[["winter", "frost_nights"]].to_dict("records"),
    "most_frost_nights": fw.sort_values("frost_nights", ascending=False).head(5)[["winter", "frost_nights"]].to_dict("records"),
    "coldest_nights": fw.sort_values("coldest_night").head(5)[["winter", "coldest_night", "coldest_night_date"]].to_dict("records"),
    "longest_cold_spells": w.dropna(subset=["longest_cold_spell"]).sort_values("longest_cold_spell", ascending=False).head(5)[["winter", "longest_cold_spell"]].to_dict("records"),
    "ice_free_share": {"1879-1960": round(100 * (between(fw, 1879, 1960).ice_days == 0).mean(), 1),
                       "1961-1990": round(100 * (between(fw, 1961, 1990).ice_days == 0).mean(), 1),
                       f"{W1 - 9}-{W1}": round(100 * (between(fw, W1 - 9, W1).ice_days == 0).mean(), 1)},
    "last_ice_days_10plus": int(fw[fw.ice_days >= 10].winter.max()),
    "last_frost_nights_70plus": int(fw[fw.frost_nights >= 70].winter.max()),
    "current_winter": {"label": cur.label, "first_frost": cur.first_frost, "frost_nights_so_far": int(cur.frost_nights),
                       "coldest_night_so_far": float(cur.coldest_night)},
}
for k in [1684, 1740, 1895, 1947, 1963, 1979, 1982, 2010, 2011, 2016, 2026]:
    S[f"w{k}"] = row(k)
json.dump(S, open(os.path.join(D, "uk-winters-summary.json"), "w"), indent=1, default=float)

print(f"Winters {W0}-{W1}: 1961-1990 average {base_mean:.2f} C; mean {W0}-1989 {pre.mean():.2f}, 1990-{W1} {post.mean():.2f}, "
      f"last 10 {L10.winter_mean}")
print("Coldest 10:", ", ".join(f"{x['winter']} ({x['djf_mean']})" for x in S["coldest10"]))
print("Mildest 10:", ", ".join(f"{x['winter']} ({x['djf_mean']})" for x in S["mildest10"]))
print(f"Winters < {COLD} C: {c_pre} of {c_pre + n_pre} before 1990, {c_post} of {c_post + n_post} since (one-sided Fisher p = {p_cold:.2g}); "
      f"last {S['cold_winters']['last']}, {run} winters in a row since")
for p in S["frost"]:
    f = S["frost"][p]
    print(f"{p}: frost nights {f['frost_nights']}, ice days {f['ice_days']}, first frost {f['first_frost_typical']}, "
          f"last frost {f['last_frost_typical']}, season {f['frost_season_days']} days")
for t in TR:
    print(f"Trend {t['series']} {t['start']}-{t['end']}: {t['per_decade']:+.3f}/decade (95% CI {t['ci_low']:+.3f} to {t['ci_high']:+.3f})")

# 8. Tool data ------------------------------------------------------------------------------------------------------
if JS:
    def nz(v, f=float):
        return None if pd.isna(v) else f(v)
    rows = [[int(x.winter), nz(x.djf_mean), nz(x.djf_tmin), nz(x.days_mean_below_0, int), nz(x.longest_cold_spell, int),
             nz(x.frost_nights, int), nz(x.ice_days, int), nz(x.hard_frost_nights, int),
             None if pd.isna(x.first_frost) else x.first_frost, None if pd.isna(x.last_frost) else x.last_frost,
             nz(x.coldest_night), None if pd.isna(x.coldest_night_date) else x.coldest_night_date,
             None if pd.isna(x.coldest_month) else x.coldest_month, nz(x.coldest_month_mean)] for x in w.itertuples()]
    out = {"through": S["data_through"], "base": round(base_mean, 2), "lastCold": S["cold_winters"]["last"],
           "fields": ["winter", "djf", "djfMin", "freezingDays", "coldSpell", "frost", "ice", "hardFrost", "firstFrost",
                      "lastFrost", "coldestNight", "coldestNightDate", "coldestMonth", "coldestMonthMean"], "winters": rows}
    js = ("/* How cold was the winter you were born? data, generated by data/uk-winters-analysis.py (Truth with Data, Dec 2026).\n"
          "   Source: Met Office Hadley Centre Central England Temperature (HadCET), Open Government Licence v3.0. */\n"
          "window.CET_WINTERS = " + json.dumps(out, separators=(",", ":")) + ";\n")
    with open(JS, "w") as fh:
        fh.write(js)
    print("wrote", JS, len(js), "bytes")
