#!/usr/bin/env python3
"""Why is food still so expensive when inflation has fallen? Analysis (Truth with Data, Dec 2026).

    python food-prices-analysis.py --fetch RAW_DIR      # download the source files (ONS, Eurostat, US BLS)
    python food-prices-analysis.py RAW_DIR DATA_DIR      # build the tables and the summary

Sources (all monthly, downloaded as published):
  * ONS Consumer price inflation dataset (MM23, mm23.csv): CPI indices (2015=100) for all items (D7BT), food and
    non-alcoholic beverages (D7BU), the 11 food and drink classes and 50 item subclasses (COICOP 5-digit,
    e.g. L79C butter, L79E olive oil), annual rates (D7G7, D7G8) and the CPI weights (parts per 1,000).
  * ONS Producer price index dataset (ppi.csv): inputs bought by food, drink and tobacco manufacturers (GHHV) and
    food manufacturers' domestic output prices, i.e. factory-gate prices (G6SI), 2015=100.
  * ONS Labour market statistics: average weekly earnings, whole economy, total pay, seasonally adjusted (KAB9, GBP).
  * Eurostat HICP (prc_hicp_minr, 2025=100): food and non-alcoholic beverages (CP01), EU27.
  * US Bureau of Labor Statistics CPI-U: food at home, US city average, not seasonally adjusted (CUUR0000SAF11).

Everything is measured from January 2021, before UK food inflation took off. A CPI index is an average for
everything in its basket: "butter +X%" is the average price change of the butter ONS collectors price each month,
not any one pack. Needs pandas and requests (for --fetch).
"""
import json
import os
import sys

import pandas as pd

BASE = "2021-01"          # starting point for every "since" comparison
EARLY_YEARS = list(range(2019, 2027))   # January index of each year, kept for the basket tool

ONS = "https://www.ons.gov.uk"
URLS = {
    "mm23.csv": ONS + "/file?uri=/economy/inflationandpriceindices/datasets/consumerpriceindices/current/mm23.csv",
    "ppi.csv": ONS + "/file?uri=/economy/inflationandpriceindices/datasets/producerpriceindexstatisticalbulletindataset/current/ppi.csv",
    "kab9.csv": ONS + "/generator?format=csv&uri=/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kab9/lms",
    "eurostat-hicp-cp01.json": ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
                                "?format=JSON&lang=en&unit=I25&coicop18=CP01&geo=EU27_2020&sinceTimePeriod=2019-01"),
}
BLS_SERIES = "CUUR0000SAF11"

# Plain-English names for the item subclasses (ONS titles shortened); group = the COICOP class
GROUPS = {"01.1.1": "Bread & cereals", "01.1.2": "Meat", "01.1.3": "Fish", "01.1.4": "Milk, cheese & eggs",
          "01.1.5": "Oils & fats", "01.1.6": "Fruit", "01.1.7": "Vegetables", "01.1.8": "Sugar, jam & confectionery",
          "01.1.9": "Other food (sauces, ready meals)", "01.2.1": "Coffee, tea & cocoa", "01.2.2": "Water, soft drinks & juice"}
NAMES = {"01.1.1.1": "Rice", "01.1.1.2": "Flour & other cereals", "01.1.1.3": "Bread", "01.1.1.4": "Cakes, biscuits & pastries",
         "01.1.1.5": "Pizza & quiche", "01.1.1.6": "Pasta & couscous", "01.1.1.7/8": "Breakfast cereals",
         "01.1.2.1": "Beef & veal", "01.1.2.2": "Pork", "01.1.2.3": "Lamb", "01.1.2.4": "Poultry", "01.1.2.6": "Offal",
         "01.1.2.7": "Bacon, ham & cured meat", "01.1.2.8": "Sausages & other meat products", "01.1.3.1": "Fresh fish",
         "01.1.3.4": "Frozen seafood", "01.1.3.6": "Tinned & processed fish", "01.1.4.1": "Whole milk",
         "01.1.4.2": "Semi-skimmed & skimmed milk", "01.1.4.4": "Yoghurt", "01.1.4.5": "Cheese", "01.1.4.6": "Cream & other milk products",
         "01.1.4.7": "Eggs", "01.1.5.1": "Butter", "01.1.5.2": "Margarine & spreads", "01.1.5.3": "Olive oil",
         "01.1.6.1": "Fresh fruit", "01.1.6.3": "Dried fruit & nuts", "01.1.6.4": "Tinned & preserved fruit",
         "01.1.7.1": "Fresh vegetables", "01.1.7.2": "Frozen vegetables", "01.1.7.3": "Tinned & dried vegetables",
         "01.1.7.4": "Potatoes", "01.1.7.5": "Crisps", "01.1.7.6": "Chips & other potato products", "01.1.8.1": "Sugar",
         "01.1.8.2": "Jam, marmalade & honey", "01.1.8.3": "Chocolate", "01.1.8.4": "Sweets", "01.1.8.5": "Ice cream",
         "01.1.9.1/2": "Sauces, condiments & spices", "01.1.9.4": "Ready meals", "01.1.9.9": "Other foods",
         "01.2.1.1": "Coffee", "01.2.1.2": "Tea", "01.2.1.3": "Cocoa & drinking chocolate", "01.2.2.1": "Bottled water",
         "01.2.2.2": "Soft drinks", "01.2.2.3": "Fruit & vegetable juice"}


def fetch(raw):
    import requests
    os.makedirs(raw, exist_ok=True)
    h = {"User-Agent": "Mozilla/5.0 (research; truthwithdata.com)"}
    for name, url in URLS.items():
        r = requests.get(url, headers=h, timeout=180)
        r.raise_for_status()
        open(os.path.join(raw, name), "wb").write(r.content)
        print(f"{name}: {len(r.content):,} bytes")
    r = requests.post("https://api.bls.gov/publicAPI/v1/timeseries/data/", timeout=120,
                      json={"seriesid": [BLS_SERIES], "startyear": "2019", "endyear": "2026"})
    rows = [{"date": f"{d['year']}-{d['period'][1:]}", "value": float(d["value"])}
            for d in r.json()["Results"]["series"][0]["data"]
            if d["period"].startswith("M") and d["period"] != "M13" and d["value"].replace(".", "").isdigit()]  # "-" = not published
    pd.DataFrame(rows).sort_values("date").to_csv(os.path.join(raw, "bls-cpi-food-at-home.csv"), index=False)
    print(f"bls-cpi-food-at-home.csv: {len(rows)} months")


def ons_dataset(path):
    """Read an ONS time-series dataset CSV (series in columns, 7 metadata rows) -> (meta, monthly, annual)."""
    raw = pd.read_csv(path, header=None, low_memory=False, dtype=str)
    meta = raw.iloc[:7].set_index(0).T
    meta.columns = [c.strip() for c in meta.columns]
    body = raw.iloc[7:]
    cdid = meta["CDID"].tolist()
    mon = body[body[0].str.match(r"^\d{4} [A-Z]{3}$", na=False)].copy()
    mon.index = pd.to_datetime(mon[0], format="%Y %b").dt.strftime("%Y-%m")
    mon = mon.drop(columns=0)
    mon.columns = cdid
    ann = body[body[0].str.match(r"^\d{4}$", na=False)].copy()
    ann.index = ann[0].astype(int)
    ann = ann.drop(columns=0)
    ann.columns = cdid
    return meta, mon.apply(pd.to_numeric, errors="coerce"), ann.apply(pd.to_numeric, errors="coerce")


def ons_timeseries(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    rows = [ln.replace('"', "").split(",") for ln in lines]
    release = next(r[1] for r in rows if r[0] == "Release date")
    mon = {pd.to_datetime(r[0], format="%Y %b").strftime("%Y-%m"): float(r[1]) for r in rows
           if len(r) == 2 and len(r[0]) == 8 and r[0][:4].isdigit() and r[0][5:].isalpha()}
    return pd.Series(mon).sort_index(), release


def eurostat(path):
    j = json.load(open(path))
    tidx = j["dimension"]["time"]["category"]["index"]
    inv = {v: k for k, v in tidx.items()}
    vals = {inv[int(k)]: v for k, v in j["value"].items()}
    return pd.Series(vals).sort_index(), j.get("updated", "")


def pct(a, b):
    return round((a / b - 1) * 100, 1)


def build(raw, out):
    os.makedirs(out, exist_ok=True)
    meta, mon, ann = ons_dataset(os.path.join(raw, "mm23.csv"))
    cpi_release = meta["Release Date"].iloc[0]
    titles = dict(zip(meta["CDID"], meta["Title"]))
    latest = mon["D7BU"].dropna().index.max()

    # ---- 1. Item and class table -------------------------------------------------------------------------
    wt = {}
    for cd, t in titles.items():
        if isinstance(t, str) and t.startswith("CPI WEIGHTS 0"):
            code = t.split()[2].rstrip(":")
            wt[code] = (ann.loc[2021, cd], ann.loc[ann.index.max(), cd])
    rows = []
    for cd, t in titles.items():
        if not (isinstance(t, str) and t.startswith("CPI INDEX 01")):
            continue
        code = t.replace("CPI INDEX ", "").split()[0].rstrip(":")
        level = "class" if code in GROUPS else ("item" if code in NAMES else None)
        if level is None:
            continue
        s = mon[cd].dropna()
        s = s[s.index >= "2019-01"]
        since = s[s.index >= BASE]
        peak_m = since.idxmax()
        r = {"code": code, "cdid": cd, "level": level,
             "name": GROUPS.get(code) or NAMES[code],
             "group": GROUPS[code if level == "class" else ".".join(code.split(".")[:3])],
             "weight_2021": wt.get(code, (None, None))[0], "weight_latest": wt.get(code, (None, None))[1]}
        for y in EARLY_YEARS:
            r[f"jan_{y}"] = s.get(f"{y}-01")
        prev = f"{int(latest[:4]) - 1}{latest[4:]}"
        r["index_year_ago"], r["index_latest"] = s.get(prev), s[latest]
        r["change_since_jan_2021_pct"] = pct(s[latest], s[BASE])
        r["change_12m_pct"] = pct(s[latest], s[prev])
        r["peak_month"], r["peak_index"] = peak_m, since.max()
        r["change_from_peak_pct"] = pct(s[latest], since.max())
        r["below_jan_2021"] = bool(s[latest] < s[BASE])
        rows.append(r)
    items = pd.DataFrame(rows).sort_values(["level", "change_since_jan_2021_pct"], ascending=[True, False])
    items.to_csv(os.path.join(out, "food-prices-items-2021-2026.csv"), index=False)
    it = items[items.level == "item"]

    # ---- 2. Monthly aggregates: CPI, pay, producer prices, EU and US --------------------------------------
    pmeta, pmon, _ = ons_dataset(os.path.join(raw, "ppi.csv"))
    ppi_release = pmeta["Release Date"].iloc[0]
    awe, awe_release = ons_timeseries(os.path.join(raw, "kab9.csv"))
    eu, eu_updated = eurostat(os.path.join(raw, "eurostat-hicp-cp01.json"))
    us = pd.read_csv(os.path.join(raw, "bls-cpi-food-at-home.csv")).set_index("date")["value"]
    idx = [m for m in mon.index if "2019-01" <= m <= latest]
    m = pd.DataFrame(index=pd.Index(idx, name="month"))
    m["cpi_all_items"] = mon["D7BT"]
    m["cpi_food"] = mon["D7BU"]
    m["cpi_all_items_annual_rate"] = mon["D7G7"]
    m["cpi_food_annual_rate"] = mon["D7G8"]
    m["awe_weekly_gbp"] = awe
    m["ppi_food_manufacturing_inputs"] = pmon["GHHV"]
    m["ppi_food_factory_gate"] = pmon["G6SI"]
    m["eu27_hicp_food"] = eu
    m["us_cpi_food_at_home"] = us
    for c in ["cpi_all_items", "cpi_food", "awe_weekly_gbp", "ppi_food_manufacturing_inputs", "ppi_food_factory_gate",
              "eu27_hicp_food", "us_cpi_food_at_home"]:
        m[c + "_jan2021_100"] = (m[c] / m.loc[BASE, c] * 100).round(2)
    m.round(3).to_csv(os.path.join(out, "food-prices-uk-monthly-2019-2026.csv"))

    # ---- 3. Headline numbers ----------------------------------------------------------------------------
    f, a = m["cpi_food"], m["cpi_all_items"]
    rate = m["cpi_food_annual_rate"]
    peak_rate_m = rate[rate.index >= BASE].idxmax()
    awe_last = awe.dropna().index.max()
    awe_last = min(awe_last, latest)
    falls = (f.diff() < 0) & (f.index > BASE)
    since_peak_rate = f[f.index >= peak_rate_m]
    sc = m[["ppi_food_manufacturing_inputs", "ppi_food_factory_gate", "cpi_food"]].dropna()
    sc_last = sc.index.max()

    def chg(col, end=None):
        s = m[col].dropna()
        e = end or s.index.max()
        return pct(s[e], s[BASE]), e

    S = {
        "cpi_release": cpi_release, "ppi_release": ppi_release, "awe_release": awe_release, "eurostat_updated": eu_updated,
        "latest_month": latest, "base_month": BASE,
        "food_index_latest": f[latest], "food_index_base": f[BASE],
        "food_change_since_base_pct": pct(f[latest], f[BASE]),
        "all_items_change_since_base_pct": pct(a[latest], a[BASE]),
        "food_annual_rate_latest": rate[latest], "all_items_annual_rate_latest": m.loc[latest, "cpi_all_items_annual_rate"],
        "food_annual_rate_peak": rate[peak_rate_m], "food_annual_rate_peak_month": peak_rate_m,
        "food_change_since_rate_peak_pct": pct(f[latest], f[peak_rate_m]),
        "food_change_2019_to_base_pct": pct(f[BASE], f["2019-01"]),
        "months_since_base": len(f[f.index > BASE]),
        "months_food_prices_fell": int(falls.sum()),
        "food_index_ever_below_previous_peak": bool((f[f.index > BASE] < f[f.index > BASE].cummax()).any()),
        "food_index_at_record_latest": bool(f[latest] >= f[f.index >= BASE].max()),
        "awe_month": awe_last, "awe_base": awe[BASE], "awe_latest": awe[awe_last],
        "pay_change_since_base_pct": pct(awe[awe_last], awe[BASE]),
        "food_change_to_awe_month_pct": pct(f[awe_last], f[BASE]),
        "pay_in_food_terms_change_pct": round(((awe[awe_last] / awe[BASE]) / (f[awe_last] / f[BASE]) - 1) * 100, 1),
        "pay_in_all_items_terms_change_pct": round(((awe[awe_last] / awe[BASE]) / (a[awe_last] / a[BASE]) - 1) * 100, 1),
        "items_total": int(len(it)),
        "items_up_more_than_food_avg": int((it.change_since_jan_2021_pct > pct(f[latest], f[BASE])).sum()),
        "items_up_more_than_pay": int((it.change_since_jan_2021_pct > pct(awe[awe_last], awe[BASE])).sum()),
        "items_below_jan_2021": int(it.below_jan_2021.sum()),
        "items_below_jan_2021_names": it[it.below_jan_2021].name.tolist(),
        "items_down_5pct_or_more_from_peak": int((it.change_from_peak_pct <= -5).sum()),
        "items_at_peak_latest": int((it.peak_month == latest).sum()),
        "items_fell_last_12m": int((it.change_12m_pct < 0).sum()),
        "top5": it.head(5)[["name", "change_since_jan_2021_pct"]].values.tolist(),
        "bottom5": it.tail(5)[["name", "change_since_jan_2021_pct"]].values.tolist(),
        "inputs_change_pct": chg("ppi_food_manufacturing_inputs", sc_last)[0],
        "factory_gate_change_pct": chg("ppi_food_factory_gate", sc_last)[0],
        "food_change_to_ppi_month_pct": pct(f[sc_last], f[BASE]), "ppi_month": sc_last,
        "inputs_peak_month": m["ppi_food_manufacturing_inputs"][m.index >= BASE].idxmax(),
        "factory_gate_peak_month": m["ppi_food_factory_gate"][m.index >= BASE].idxmax(),
        "inputs_change_from_peak_pct": pct(m.loc[sc_last, "ppi_food_manufacturing_inputs"],
                                           m["ppi_food_manufacturing_inputs"][m.index >= BASE].max()),
        "eu27_change_pct": chg("eu27_hicp_food")[0], "eu27_month": chg("eu27_hicp_food")[1],
        "us_change_pct": chg("us_cpi_food_at_home")[0], "us_month": chg("us_cpi_food_at_home")[1],
    }
    # Weekly shop: what a GBP 100 food shop in January 2021 costs now; extra cost a year for a GBP 100/week household
    S["shop_100_now"] = round(100 * f[latest] / f[BASE], 2)
    S["extra_per_year_on_100_week"] = round((S["shop_100_now"] - 100) * 52)
    for k, v in list(S.items()):
        if hasattr(v, "item"):
            S[k] = v.item()
    json.dump(S, open(os.path.join(out, "food-prices-summary.json"), "w"), indent=1)

    # ---- 4. Data for the free basket tool: January index of each year and the latest month, per item -------
    tool = {"latest": latest, "years": EARLY_YEARS, "food": [m.loc[f"{y}-01", "cpi_food"] for y in EARLY_YEARS] + [f[latest]],
            "pay": {"jan": [awe.get(f"{y}-01") for y in EARLY_YEARS], "latest": awe[awe_last], "month": awe_last},
            "items": [{"code": r.code, "name": r.name, "group": r.group, "w": r.weight_latest,
                       "idx": [getattr(r, f"jan_{y}") for y in EARLY_YEARS] + [r.index_latest]} for r in it.itertuples()]}
    json.dump(tool, open(os.path.join(out, "food-prices-basket-tool.json"), "w"), separators=(",", ":"))
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "--fetch":
        fetch(sys.argv[2])
    else:
        build(sys.argv[1], sys.argv[2])
