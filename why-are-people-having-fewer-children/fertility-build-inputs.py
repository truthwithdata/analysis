#!/usr/bin/env python3
"""Build the input tables for 'Why are people having fewer children?' (Truth with Data, Dec 2026).

    python fertility-build-inputs.py --fetch RAW_DIR      # download the official files into RAW_DIR
    python fertility-build-inputs.py RAW_DIR OUT_DIR       # write the nine input CSVs into OUT_DIR

Sources (all retrieved 15 December 2026):
  * UN DESA Population Division, World Population Prospects 2024, Demographic Indicators, Medium variant
    (WPP2024_Demographic_Indicators_Medium.csv.gz, file dated 13 Dec 2024). Estimates 1950-2023, projections 2024-2100.
  * World Bank WDI API v2 (database updated 11 Nov 2026): NY.GDP.PCAP.PP.KD, SL.TLF.CACT.FE.ZS, SE.TER.ENRR.FE,
    SP.URB.TOTL.IN.ZS, SP.DYN.IMRT.IN and country metadata (region, income group).
  * ONS, Births in England and Wales: birth registrations, 2025 edition (2025birthregistrations.xlsx, released 8 Sep 2026).
  * ONS, Fertility for those born in different years, England and Wales: 2024 (finalisingcohorttables2024finalforupload.xlsx,
    released 10 Jun 2026).
  * Economic Survey 2023-24, Statistical Appendix Table 8.18: Total Fertility Rate across states and UTs of India
    (NFHS-1 to NFHS-5), tab818.pdf. The All-India NFHS-4 and NFHS-5 figures (2.2, 2.0) are from the Ministry of
    Health and Family Welfare press release of 5 May 2022 (PIB PRID 1823047).
"""
import json
import os
import re
import sys

import pandas as pd

UA = {"User-Agent": "Mozilla/5.0 (truthwithdata.com research)"}
WPP = ("https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/"
       "WPP2024_Demographic_Indicators_Medium.csv.gz")
ONS_BIRTHS = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/"
              "birthsinenglandandwalesbirthregistrations/2025/2025birthregistrations.xlsx")
ONS_COHORT = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/birthsdeathsandmarriages/conceptionandfertilityrates/"
              "datasets/childbearingforwomenbornindifferentyearsreferencetable/current/finalisingcohorttables2024finalforupload.xlsx")
INDIA = "https://indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/tab818.pdf"
WDI = {"NY.GDP.PCAP.PP.KD": "gdp_pc_ppp", "SL.TLF.CACT.FE.ZS": "female_lfp", "SE.TER.ENRR.FE": "female_tertiary_enrol",
       "SP.URB.TOTL.IN.ZS": "urban_share", "SP.DYN.IMRT.IN": "infant_mortality_wb"}


def fetch(raw):
    import requests
    os.makedirs(raw, exist_ok=True)
    for url, name in [(WPP, "wpp_medium.csv.gz"), (ONS_BIRTHS, "ons_births_2025.xlsx"), (ONS_COHORT, "ons_cohort.xlsx"),
                      (INDIA, "india_tab818.pdf")]:
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        open(os.path.join(raw, name), "wb").write(r.content)
        print(name, len(r.content))
    ind = {}
    for code in WDI:
        rows, page = [], 1
        while True:
            j = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000"
                             f"&date=2000:2025&page={page}", timeout=120).json()
            rows += [(d["countryiso3code"], int(d["date"]), d["value"]) for d in (j[1] or []) if d["value"] is not None]
            if page >= j[0]["pages"]:
                break
            page += 1
        ind[code] = rows
    meta = requests.get("https://api.worldbank.org/v2/country?format=json&per_page=400", timeout=60).json()[1]
    countries = [(c["id"], c["name"], c["region"]["value"], c["incomeLevel"]["value"]) for c in meta]
    json.dump({"ind": ind, "countries": countries}, open(os.path.join(raw, "wdi.json"), "w"))


def build(raw, out):
    os.makedirs(out, exist_ok=True)
    # 1. UN WPP 2024: total fertility rate by country, every year to 2050 then each decade to 2100
    w = pd.read_csv(os.path.join(raw, "wpp_medium.csv.gz"), low_memory=False)
    c = w[(w.LocTypeName == "Country/Area") & (w.Time <= 2100)]
    tfr = c.pivot_table(index=["LocID", "ISO3_code", "Location"], columns="Time", values="TFR").reset_index()
    tfr.columns = ["un_code", "iso3", "country"] + [str(x) for x in tfr.columns[3:]]
    keep = [str(y) for y in range(1950, 2051)] + [str(y) for y in range(2060, 2101, 10)]
    tfr = tfr[["un_code", "iso3", "country"] + keep]
    tfr[keep] = tfr[keep].round(2)
    tfr.to_csv(os.path.join(out, "fertility-wpp-tfr-by-country-1950-2100.csv"), index=False)
    agg = w[(w.Location.isin(["World", "High-income countries", "Upper-middle-income countries", "Lower-middle-income countries",
                              "Low-income countries"])) | (w.LocTypeName == "SDG region")]
    agg = agg[agg.Time <= 2100].pivot_table(index="Location", columns="Time", values="TFR")
    agg = agg[[int(y) for y in keep]].round(2)
    agg.to_csv(os.path.join(out, "fertility-wpp-tfr-regions-1950-2100.csv"))
    k = c[c.Time.isin([1950, 1990, 2024, 2050, 2100])][["ISO3_code", "Time", "MAC", "TPopulation1July", "Births", "IMR"]]
    k.columns = ["iso3", "year", "mean_age_childbearing", "population_thousands", "births_thousands", "infant_mortality"]
    k = k.assign(mean_age_childbearing=k.mean_age_childbearing.round(1), population_thousands=k.population_thousands.round(0),
                 births_thousands=k.births_thousands.round(1), infant_mortality=k.infant_mortality.round(1))
    k.to_csv(os.path.join(out, "fertility-wpp-other-indicators.csv"), index=False)

    # 2. World Bank: latest value of each correlate in 2019-2024, and country metadata
    d = json.load(open(os.path.join(raw, "wdi.json")))
    frames = []
    for code, rows in d["ind"].items():
        f = pd.DataFrame(rows, columns=["iso3", "year", WDI[code]])
        frames.append(f[f.iso3.str.len() == 3].drop_duplicates(["iso3", "year"]).set_index(["iso3", "year"]))
    wd = pd.concat(frames, axis=1).reset_index()
    cc = pd.DataFrame(d["countries"], columns=["iso3", "wb_name", "wb_region", "wb_income"])
    cc = cc[cc.wb_region != "Aggregates"]
    wd = wd[wd.iso3.isin(cc.iso3) & wd.year.between(2019, 2024)]
    rows = []
    for iso, g in wd.groupby("iso3"):
        r = {"iso3": iso}
        for col in WDI.values():
            gg = g[g[col].notna()].sort_values("year")
            if len(gg):
                r[col] = round(gg[col].iloc[-1], 0 if col == "gdp_pc_ppp" else 1)
                r[col + "_year"] = int(gg.year.iloc[-1])
        rows.append(r)
    pd.DataFrame(rows).to_csv(os.path.join(out, "fertility-wdi-latest-2019-2024.csv"), index=False)
    cc.to_csv(os.path.join(out, "fertility-wb-countries.csv"), index=False)

    # 3. ONS births 2025: age-specific rates since 1938 (Table 10), mean ages (Table 11), regional TFR (Table 1)
    xb = os.path.join(raw, "ons_births_2025.xlsx")
    t10 = pd.read_excel(xb, sheet_name="Table_10", header=5)
    t10.columns = ["Year", "Country", "Parent", "Age", "Births", "ASFR"]
    groups = ["Under 20", "20 to 24", "25 to 29", "30 to 34", "35 to 39", "40 and over"]
    m = t10[(t10.Parent == "Mother") & (t10.Country == "England, Wales and Elsewhere") & t10.Age.isin(groups)]
    asfr = m.pivot(index="Year", columns="Age", values="ASFR")[groups]
    asfr.columns = ["asfr_under20", "asfr_20_24", "asfr_25_29", "asfr_30_34", "asfr_35_39", "asfr_40plus"]
    asfr["tfr_from_5yr_groups"] = (asfr.sum(axis=1) * 5 / 1000).round(3)
    asfr["live_births"] = m.groupby("Year").Births.sum()
    t11 = pd.read_excel(xb, sheet_name="Table_11", header=5)
    t11 = t11[t11.iloc[:, 2] == "England, Wales and Elsewhere"].iloc[:, [0, 3, 4]]
    t11.columns = ["Year", "mean_age_mother_all", "mean_age_mother_first"]
    uk = asfr.reset_index().merge(t11, on="Year", how="left").rename(columns={"Year": "year"})
    uk.to_csv(os.path.join(out, "fertility-england-wales-annual-1938-2025.csv"), index=False)
    t1 = pd.read_excel(xb, sheet_name="Table_1", header=None)
    hdr = t1[t1.apply(lambda r: r.astype(str).str.contains("Code").any(), axis=1)].index[0]
    t1 = pd.read_excel(xb, sheet_name="Table_1", header=hdr)
    t1.columns = [re.sub(r"\s+", " ", str(x)) for x in t1.columns]
    reg = t1[t1["Area of usual residence Geography"].isin(["Region", "Country"]) & (t1.Sex == "All births")
             & (t1["Registration type"] == "All registration types")]
    reg = reg[["Area of usual residence Code", "Area of usual residence Name", "Number of live births",
               "Total Fertility Rate (TFR) Ages 15 to 49"]]
    reg.columns = ["code", "area", "live_births_2025", "tfr_2025"]
    reg.to_csv(os.path.join(out, "fertility-england-wales-regions-2025.csv"), index=False)

    # 4. ONS cohort fertility: children by age 25/30/35/40 and completed family size (Table 1b, observed to the
    #    1979 cohort, projected after), and the share of women childless at 45 (Table 2, observed cohorts only)
    xc = os.path.join(raw, "ons_cohort.xlsx")

    def ctab(sheet):
        raw_ = pd.read_excel(xc, sheet_name=sheet, header=None)
        i = raw_[raw_[0].astype(str).str.contains("Year of birth")].index[0]
        t = pd.read_excel(xc, sheet_name=sheet, header=i)
        t = t.rename(columns={t.columns[0]: "cohort"})
        t = t[pd.to_numeric(t.cohort, errors="coerce").notna()]
        t.columns = [str(x).split("\n")[0].strip() if not str(x).startswith("Proportion") else "childless" for x in t.columns]
        return t.assign(cohort=t.cohort.astype(int))

    b = ctab("Table 1b")
    coh = pd.DataFrame({"cohort": b.cohort.values})
    for age in ["25", "30", "35", "40"]:
        coh["children_by_" + age] = pd.to_numeric(b[age], errors="coerce").values
    coh["completed_family_size"] = pd.to_numeric(b[[c for c in b.columns if c.startswith("Final")][0]], errors="coerce").values
    coh["status"] = ["observed" if x <= 1979 else "projected" for x in coh.cohort]
    t2 = ctab("Table 2")[["cohort", "childless"]].rename(columns={"childless": "childless_share"})
    t2["childless_share"] = pd.to_numeric(t2.childless_share, errors="coerce")
    coh = coh.merge(t2, on="cohort", how="left")
    coh.loc[coh.cohort > 1979, "childless_share"] = None
    coh.to_csv(os.path.join(out, "fertility-england-wales-cohorts-1920-2034.csv"), index=False)

    # 5. India: NFHS rounds by state, read by column position from the Economic Survey table
    import pdfplumber
    cols = {227: "nfhs1_1992_93", 301: "nfhs2_1998_99", 374: "nfhs3_2005_06", 448: "nfhs4_2015_16", 522: "nfhs5_2019_21"}
    with pdfplumber.open(os.path.join(raw, "india_tab818.pdf")) as pdf:
        lines = {}
        for wd_ in pdf.pages[0].extract_words():
            lines.setdefault(round(wd_["top"]), []).append((round(wd_["x0"]), wd_["text"]))
    recs = []
    for top in sorted(lines):
        if top < 140 or top > 700:
            continue
        parts = sorted(lines[top])
        name = " ".join(t for x, t in parts if x < 200)
        vals = {cols[min(cols, key=lambda c: abs(c - x))]: float(t) for x, t in parts if x >= 200}
        if not vals and "Daman" in name:          # second line of "Dadra and Nagar Haveli & Daman Diu (UT)"
            recs[-1]["state"] = "Dadra and Nagar Haveli and Daman and Diu (UT)"
            continue
        recs.append({"state": name, **vals})
    ind = pd.concat([pd.DataFrame([{"state": "All India", "nfhs4_2015_16": 2.2, "nfhs5_2019_21": 2.0}]), pd.DataFrame(recs)])
    ind.to_csv(os.path.join(out, "fertility-india-states-nfhs-1992-2021.csv"), index=False)
    print("Inputs written to", out)


if __name__ == "__main__":
    if sys.argv[1] == "--fetch":
        fetch(sys.argv[2])
    else:
        build(sys.argv[1], sys.argv[2])
