#!/usr/bin/env python3
"""Does money buy happiness? Analysis (Truth with Data, Dec 2026).

    python money-happiness-analysis.py DATA_DIR

Reads the three input tables written by money-happiness-build-panel.py and writes the result tables
(money-happiness-*.csv), a summary (money-happiness-summary.json) and the lookup data for the free tool.

Life satisfaction is the Gallup World Poll "Cantril ladder" (0 = worst possible life, 10 = best), averaged
over three years of surveys (about 1,000 people per country a year) as published in the World Happiness
Report 2026. Income is GDP per person at purchasing power parity (constant 2021 international $), World Bank.
Every regression uses log2(GDP per person), so a slope is "ladder points per doubling of income".
numpy, pandas and scipy (for t quantiles).
"""
import itertools
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as t_dist

D = sys.argv[1] if len(sys.argv) > 1 else "."
panel = pd.read_csv(os.path.join(D, "money-happiness-panel-2011-2025.csv"))
cty = pd.read_csv(os.path.join(D, "money-happiness-countries.csv"))
fac = pd.read_csv(os.path.join(D, "money-happiness-whr-factors-2025.csv"))
panel = panel.merge(cty, on="country", how="left")
panel["lg"] = np.log2(panel.gdp_pc_ppp)
LATEST = int(panel.year.max())
FIRST = int(panel.year.min())


def ols(x, y):
    """Simple OLS with classical standard errors. Returns slope, intercept, se, r2, n, residual sd."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = e @ e / (n - 2)
    cov = s2 * np.linalg.inv(X.T @ X)
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    se = float(np.sqrt(cov[1, 1]))
    tq = t_dist.ppf(0.975, n - 2)
    return dict(slope=b[1], intercept=b[0], se=se, r2=float(r2), n=n, resid_sd=float(np.sqrt(s2)),
                lo=b[1] - tq * se, hi=b[1] + tq * se)


def r2_multi(X, y):
    X = np.column_stack([np.ones(len(y)), X])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    return 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))


# ---------------------------------------------------------------------------------------------------------
# 1. The cross-section, latest window (2023-2025)
cs = panel[(panel.year == LATEST) & panel.gdp_pc_ppp.notna()].copy()
fit = ols(cs.lg, cs.ladder)
lin = ols(cs.gdp_pc_ppp / 10000, cs.ladder)                     # straight line in dollars, for comparison
cs["predicted"] = fit["intercept"] + fit["slope"] * cs.lg
cs["residual"] = cs.ladder - cs.predicted
cs = cs.merge(fac[["country", "rank", "ladder_lo95", "ladder_hi95"]], on="country", how="left")
# Is the residual bigger than the survey uncertainty? (half-width of WHR's 95% interval)
cs["half_ci"] = (cs.ladder_hi95 - cs.ladder_lo95) / 2
cs["beyond_ci"] = cs.residual.abs() > cs.half_ci

# Does the slope flatten among rich countries? Slopes by income third, and a log-quadratic test.
cs["income_third"] = pd.qcut(cs.gdp_pc_ppp, 3, labels=["poorest third", "middle third", "richest third"])
thirds = []
for k, g in cs.groupby("income_third", observed=True):
    f = ols(g.lg, g.ladder)
    thirds.append(dict(group=str(k), countries=f["n"], gdp_min=g.gdp_pc_ppp.min(), gdp_max=g.gdp_pc_ppp.max(),
                       median_ladder=g.ladder.median(), slope_per_doubling=f["slope"], se=f["se"],
                       ci_low=f["lo"], ci_high=f["hi"], r2=f["r2"]))
thirds = pd.DataFrame(thirds)
Xq = np.column_stack([np.ones(len(cs)), cs.lg - cs.lg.mean(), (cs.lg - cs.lg.mean()) ** 2])
bq, *_ = np.linalg.lstsq(Xq, cs.ladder.values, rcond=None)
eq = cs.ladder.values - Xq @ bq
covq = (eq @ eq / (len(cs) - 3)) * np.linalg.inv(Xq.T @ Xq)
quad_t = bq[2] / np.sqrt(covq[2, 2])
rich_cut = 50000
rich = cs[cs.gdp_pc_ppp >= rich_cut]
rich_fit = ols(rich.lg, rich.ladder)

# Ladder by GDP band (for the chart and the "plateau" check)
bands = [0, 2500, 5000, 10000, 20000, 40000, 80000, 1e9]
labels = ["under $2.5k", "$2.5k-5k", "$5k-10k", "$10k-20k", "$20k-40k", "$40k-80k", "over $80k"]
cs["gdp_band"] = pd.cut(cs.gdp_pc_ppp, bands, labels=labels, right=False)
band_tab = cs.groupby("gdp_band", observed=True).agg(countries=("country", "size"), median_gdp=("gdp_pc_ppp", "median"),
                                                     mean_ladder=("ladder", "mean"), min_ladder=("ladder", "min"),
                                                     max_ladder=("ladder", "max")).reset_index()

# ---------------------------------------------------------------------------------------------------------
# 2. Is the link stable over time? The cross-country fit for every window
by_year = []
for yr, g in panel[panel.gdp_pc_ppp.notna()].groupby("year"):
    f = ols(g.lg, g.ladder)
    by_year.append(dict(year=int(yr), window=f"{yr - 2}-{yr}", countries=f["n"], slope_per_doubling=f["slope"],
                        se=f["se"], r2=f["r2"], mean_ladder=g.ladder.mean()))
by_year = pd.DataFrame(by_year)

# ---------------------------------------------------------------------------------------------------------
# 3. Within countries: did getting richer make countries happier? (Easterlin paradox)
w0 = panel[(panel.year == FIRST)].set_index("country")
w1 = panel[(panel.year == LATEST)].set_index("country")
ch = w0[["ladder", "gdp_pc_ppp", "lg", "population"]].join(w1[["ladder", "gdp_pc_ppp", "lg", "population", "region"]],
                                                           lsuffix="_start", rsuffix="_end", how="inner").dropna()
ch["d_ladder"] = ch.ladder_end - ch.ladder_start
ch["gdp_growth_pct"] = (ch.gdp_pc_ppp_end / ch.gdp_pc_ppp_start - 1) * 100
ch["d_lg"] = ch.lg_end - ch.lg_start
ch_fit = ols(ch.d_lg, ch.d_ladder)
ch_corr = float(np.corrcoef(ch.d_lg, ch.d_ladder)[0, 1])
ch_spearman = float(ch.d_lg.rank().corr(ch.d_ladder.rank()))
ch_no_fall = ols(ch[ch.gdp_growth_pct > 0].d_lg, ch[ch.gdp_growth_pct > 0].d_ladder)   # robustness: only countries that grew
ch = ch.reset_index().rename(columns={"index": "country"})
ch["growth_quartile"] = pd.qcut(ch.gdp_growth_pct, 4, labels=["slowest quarter", "second", "third", "fastest quarter"])
quart = ch.groupby("growth_quartile", observed=True).agg(
    countries=("country", "size"), min_growth_pct=("gdp_growth_pct", "min"), max_growth_pct=("gdp_growth_pct", "max"),
    median_growth_pct=("gdp_growth_pct", "median"), median_d_ladder=("d_ladder", "median"),
    share_happier=("d_ladder", lambda s: (s > 0).mean())).reset_index()

# Fixed-effects panel: ladder on log2 GDP, demeaned within country and with year effects; SEs clustered by country.
fe = panel[panel.gdp_pc_ppp.notna()].copy()
fe = fe[fe.groupby("country").year.transform("size") >= 5]
for col in ["ladder", "lg"]:                      # two-way demeaning by alternating projections (unbalanced panel)
    v = fe[col] - fe[col].mean()
    for _ in range(500):
        v_new = v - v.groupby(fe.country).transform("mean")
        v_new = v_new - v_new.groupby(fe.year).transform("mean")
        if np.abs(v_new - v).max() < 1e-12:
            break
        v = v_new
    fe[col + "_w"] = v_new
xw, yw = fe.lg_w.values, fe.ladder_w.values
b_fe = (xw @ yw) / (xw @ xw)
u = yw - b_fe * xw
meat = sum((xw[idx] @ u[idx]) ** 2 for idx in fe.groupby("country").indices.values())
G, N = fe.country.nunique(), len(fe)
se_fe = float(np.sqrt(meat / (xw @ xw) ** 2 * G / (G - 1) * (N - 1) / (N - 1 - G - fe.year.nunique())))
# Long differences with country-level bootstrap for the change regression
rng = np.random.default_rng(2026)
boot = []
for _ in range(4000):
    s = ch.sample(len(ch), replace=True, random_state=rng.integers(1e9))
    boot.append(ols(s.d_lg, s.d_ladder)["slope"])
boot_ci = np.percentile(boot, [2.5, 97.5])

# ---------------------------------------------------------------------------------------------------------
# 4. What income doesn't explain: WHR's six factors, latest window
F = ["x_gdp", "x_social", "x_health", "x_freedom", "x_generosity", "x_corruption"]
NAMES = {"x_gdp": "GDP per person", "x_social": "Social support", "x_health": "Healthy life expectancy",
         "x_freedom": "Freedom to make life choices", "x_generosity": "Generosity", "x_corruption": "Perceived corruption"}
ff = fac.dropna(subset=F + ["ladder"]).copy()
y = ff.ladder.values
full_r2 = r2_multi(ff[F].values, y)
shap = {}
for f in F:
    others = [g for g in F if g != f]
    tot = 0.0
    for k in range(len(others) + 1):
        for S in itertools.combinations(others, k):
            wgt = math.factorial(k) * math.factorial(len(F) - k - 1) / math.factorial(len(F))
            r_with = r2_multi(ff[list(S) + [f]].values, y)
            r_without = r2_multi(ff[list(S)].values, y) if S else 0.0
            tot += wgt * (r_with - r_without)
    shap[f] = tot
factors = pd.DataFrame([dict(factor=NAMES[f], mean_contribution=ff[f].mean(), r2_alone=r2_multi(ff[[f]].values, y),
                             shapley_r2=shap[f], share_of_explained=shap[f] / full_r2,
                             corr_with_gdp=float(np.corrcoef(ff[f], ff.x_gdp)[0, 1])) for f in F])
factors = factors.sort_values("shapley_r2", ascending=False)
gdp_only_r2 = r2_multi(ff[["x_gdp"]].values, y)

# Among countries at similar income: how far apart are their scores? (rich countries, >= $50k)
rich_spread = dict(countries=len(rich), min=rich.ladder.min(), max=rich.ladder.max(),
                   lowest=rich.nsmallest(1, "ladder").country.iloc[0], highest=rich.nlargest(1, "ladder").country.iloc[0])

# ---------------------------------------------------------------------------------------------------------
# 5. Regions
reg = cs.groupby("region").agg(countries=("country", "size"), median_gdp=("gdp_pc_ppp", "median"),
                               median_ladder=("ladder", "median"), mean_residual=("residual", "mean")).reset_index()
reg = reg.sort_values("median_ladder", ascending=False)

# ---------------------------------------------------------------------------------------------------------
# Outputs
cs_out = cs[["country", "iso3", "region", "income_group", "rank", "ladder", "ladder_lo95", "ladder_hi95", "gdp_pc_ppp",
             "population", "predicted", "residual", "beyond_ci"]].sort_values("residual", ascending=False)
cs_out.round(4).to_csv(os.path.join(D, "money-happiness-by-country-2025.csv"), index=False)
thirds.round(4).to_csv(os.path.join(D, "money-happiness-slope-by-income-third-2025.csv"), index=False)
band_tab.round(3).to_csv(os.path.join(D, "money-happiness-ladder-by-gdp-band-2025.csv"), index=False)
by_year.round(4).to_csv(os.path.join(D, "money-happiness-fit-by-year-2011-2025.csv"), index=False)
ch[["country", "region", "ladder_start", "ladder_end", "d_ladder", "gdp_pc_ppp_start", "gdp_pc_ppp_end", "gdp_growth_pct",
    "population_end"]].sort_values("d_ladder").round(3).to_csv(os.path.join(D, "money-happiness-change-2011-2025.csv"), index=False)
factors.round(4).to_csv(os.path.join(D, "money-happiness-factors-2025.csv"), index=False)
quart.round(4).to_csv(os.path.join(D, "money-happiness-change-by-growth-quartile.csv"), index=False)
reg.round(3).to_csv(os.path.join(D, "money-happiness-by-region-2025.csv"), index=False)

top = cs_out.head(10)
bot = cs_out.tail(10).iloc[::-1]
summ = {
    "latest_window": f"{LATEST - 2}-{LATEST}", "first_window": f"{FIRST - 2}-{FIRST}",
    "countries_latest": int(fit["n"]), "countries_whr_latest": int((panel.year == LATEST).sum()),
    "slope_per_doubling": fit["slope"], "slope_ci": [fit["lo"], fit["hi"]],
    "r2_log": fit["r2"], "r2_linear_dollars": lin["r2"], "resid_sd": fit["resid_sd"], "intercept": fit["intercept"],
    "corr_log": float(np.corrcoef(cs.lg, cs.ladder)[0, 1]),
    "quad_coef": float(bq[2]), "quad_t": float(quad_t),
    "rich_cut": rich_cut, "rich_slope": rich_fit["slope"], "rich_slope_ci": [rich_fit["lo"], rich_fit["hi"]],
    "rich_n": rich_fit["n"], "rich_spread": rich_spread,
    "overperformers": top[["country", "residual", "ladder", "gdp_pc_ppp"]].round(3).to_dict("records"),
    "underperformers": bot[["country", "residual", "ladder", "gdp_pc_ppp"]].round(3).to_dict("records"),
    "beyond_ci_share": float(cs.beyond_ci.mean()),
    "change_countries": len(ch), "change_slope": ch_fit["slope"], "change_slope_boot_ci": boot_ci.tolist(),
    "change_r2": ch_fit["r2"], "change_corr": ch_corr, "change_spearman": ch_spearman,
    "change_slope_growers_only": ch_no_fall["slope"], "change_growers_n": ch_no_fall["n"],
    "quartiles": quart.round(3).to_dict("records"),
    "change_share_richer": float((ch.gdp_growth_pct > 0).mean()), "change_share_happier": float((ch.d_ladder > 0).mean()),
    "change_richer_but_less_happy": int(((ch.gdp_growth_pct > 0) & (ch.d_ladder < 0)).sum()),
    "change_median_gdp_growth": float(ch.gdp_growth_pct.median()), "change_median_d_ladder": float(ch.d_ladder.median()),
    "fe_slope": float(b_fe), "fe_se": se_fe, "fe_countries": int(G), "fe_obs": int(N),
    "six_factor_r2": float(full_r2), "gdp_factor_r2": float(gdp_only_r2), "factor_countries": int(len(ff)),
    "factors": factors.round(4).to_dict("records"),
    "slope_first_year": float(by_year.slope_per_doubling.iloc[0]), "slope_latest_year": float(by_year.slope_per_doubling.iloc[-1]),
    "r2_range": [float(by_year.r2.min()), float(by_year.r2.max())],
}
for iso in ["IND", "USA", "GBR", "CHN", "CRI", "FIN", "DNK", "ARE", "SAU", "JPN", "MEX", "BRA", "NGA", "PAK", "HKG", "BWA", "IRL", "LUX", "SGP", "QAT"]:
    r = cs[cs.iso3 == iso]
    if len(r):
        r = r.iloc[0]
        summ.setdefault("cases", {})[iso] = dict(country=r.country, ladder=r.ladder, gdp=float(r.gdp_pc_ppp),
                                                 predicted=round(float(r.predicted), 3), residual=round(float(r.residual), 3),
                                                 rank=None if pd.isna(r["rank"]) else int(r["rank"]))
json.dump(summ, open(os.path.join(D, "money-happiness-summary.json"), "w"), indent=1, default=float)

# Lookup data for the tool: latest values, WHR factor contributions and the country's history
hist = panel.pivot_table(index="country", columns="year", values="ladder")
tool = []
for _, r in cs_out.sort_values("country").iterrows():
    f = fac[fac.country == r.country]
    rec = dict(c=r.country, r=r.region, l=round(r.ladder, 3), g=int(r.gdp_pc_ppp), p=round(float(r.predicted), 3),
               k=None if pd.isna(r["rank"]) else int(r["rank"]),
               lo=None if pd.isna(r.ladder_lo95) else round(float(r.ladder_lo95), 3),
               hi=None if pd.isna(r.ladder_hi95) else round(float(r.ladder_hi95), 3),
               h={str(int(y)): round(float(v), 2) for y, v in hist.loc[r.country].dropna().items()})
    if len(f) and f[F].notna().all(axis=1).iloc[0]:
        rec["f"] = [round(float(f[c].iloc[0]), 3) for c in F]
    tool.append(rec)
json.dump({"intercept": round(fit["intercept"], 5), "slope": round(fit["slope"], 5), "resid_sd": round(fit["resid_sd"], 4),
           "window": summ["latest_window"], "factor_means": [round(float(ff[c].mean()), 3) for c in F], "countries": tool},
          open(os.path.join(D, "money-happiness-tool-data.json"), "w"), separators=(",", ":"))
if len(sys.argv) > 2:   # optional: the same data as a script for the browser tool (js/money-happiness-data.js)
    with open(sys.argv[2], "w") as fh:
        fh.write("/* Lookup data for 'How happy is a country like yours?', generated by data/money-happiness-analysis.py (Truth with Data, Dec 2026).\n"
                 "   c = country; r = World Bank region; l = life satisfaction (Cantril ladder, 0-10), WHR 2026, 3-year average " + summ["latest_window"] + ";\n"
                 "   lo/hi = WHR 95% interval; g = GDP per person, PPP, constant 2021 international $ (World Bank WDI, 3-year geometric mean);\n"
                 "   p = ladder predicted from GDP (ladder = intercept + slope * log2 GDP); k = WHR 2026 rank; h = ladder by window end year;\n"
                 "   f = WHR 'explained by' contributions: GDP, social support, healthy life expectancy, freedom, generosity, perceived corruption. */\n")
        fh.write("var MH_DATA = " + open(os.path.join(D, "money-happiness-tool-data.json")).read() + ";\n")

# ---------------------------------------------------------------------------------------------------------
print(f"Cross-section {summ['latest_window']}: {fit['n']} countries; slope {fit['slope']:.3f} per doubling "
      f"(95% CI {summ['slope_ci'][0]:.3f} to {summ['slope_ci'][1]:.3f}); R2 log {fit['r2']:.3f} vs linear $ {lin['r2']:.3f}; "
      f"corr {summ['corr_log']:.3f}; residual sd {fit['resid_sd']:.3f}")
print(f"Log-quadratic term {bq[2]:.4f} (t = {quad_t:.2f}); slope among countries >= ${rich_cut:,}: {rich_fit['slope']:.3f} "
      f"(n = {rich_fit['n']}, CI {summ['rich_slope_ci'][0]:.3f} to {summ['rich_slope_ci'][1]:.3f})")
print(thirds.round(3).to_string(index=False))
print(band_tab.round(2).to_string(index=False))
print("Over:", "; ".join(f"{r['country']} {r['residual']:+.2f}" for r in summ["overperformers"]))
print("Under:", "; ".join(f"{r['country']} {r['residual']:+.2f}" for r in summ["underperformers"]))
print(f"Residual beyond the survey 95% interval: {summ['beyond_ci_share']:.0%}")
print(by_year[["window", "countries", "slope_per_doubling", "r2"]].round(3).to_string(index=False))
print(f"Change {summ['first_window']} to {summ['latest_window']}: {len(ch)} countries; slope {ch_fit['slope']:.3f} per doubling "
      f"(bootstrap CI {boot_ci[0]:.3f} to {boot_ci[1]:.3f}); R2 {ch_fit['r2']:.3f}; richer {summ['change_share_richer']:.0%}, "
      f"happier {summ['change_share_happier']:.0%}, richer but less happy {summ['change_richer_but_less_happy']}; "
      f"median GDP growth {summ['change_median_gdp_growth']:.1f}%, median ladder change {summ['change_median_d_ladder']:+.3f}")
print(f"Spearman {ch_spearman:.3f}; countries that grew only: {ch_no_fall['slope']:.3f} (n = {ch_no_fall['n']})")
print(quart.round(3).to_string(index=False))
print(f"Fixed effects: {b_fe:.3f} per doubling (cluster SE {se_fe:.3f}), {G} countries, {N} country-windows")
print(f"Six WHR factors R2 {full_r2:.3f} vs GDP factor alone {gdp_only_r2:.3f} ({len(ff)} countries)")
print(factors.round(3).to_string(index=False))
print(reg.round(2).to_string(index=False))
print("Rich spread:", rich_spread)
for k, v in summ["cases"].items():
    print(k, v)
