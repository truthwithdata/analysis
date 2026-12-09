#!/usr/bin/env python3
"""Charts for 'Are British summers really getting hotter?' (Truth with Data, Dec 2026).
Usage: python uk-summers-charts.py DATA_DIR CHART_DIR [RENDER_DIR]
Reads the CSVs written by uk-summers-analysis.py. Writes:
  * uk-summers-368-summers-heat-calendar.svg (+ -mobile)  signature visual: every summer since 1659, one row per decade,
                                                          with a strip of hot days (CET max >= 28 C) since 1878
  * uk-summers-poster-1080x1350.svg / uk-summers-og-1200x630.svg   poster and share-image sources
    (rendered to PNG with Playwright/headless Chromium; RENDER_DIR defaults to CHART_DIR)
  * four supporting matplotlib charts in the site's house style (Inter, #0f172a ink, #2563eb blue).
Colour scale: summer (June-August) mean temperature minus the 1961-1990 average, blue = cooler, red = warmer,
grey = within half a degree."""
import json
import os
import sys
from html import escape

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

D, CH = sys.argv[1], sys.argv[2]
RD = sys.argv[3] if len(sys.argv) > 3 else CH
os.makedirs(CH, exist_ok=True)
os.makedirs(RD, exist_ok=True)
INK, MUTED, GRID, BLUE, GREY, RED = "#0f172a", "#64748b", "#e2e8f0", "#2563eb", "#94a3b8", "#b91c1c"
S = json.load(open(os.path.join(D, "uk-summers-summary.json")))
y = pd.read_csv(os.path.join(D, "uk-summers-cet-yearly-1659-2026.csv"))
rk = pd.read_csv(os.path.join(D, "uk-summers-ranked-1659-2026.csv"))
per = pd.read_csv(os.path.join(D, "uk-summers-by-period.csv"))
dec = pd.read_csv(os.path.join(D, "uk-summers-by-decade.csv"))
Y0, Y1 = int(y.year.min()), int(y.year.max())
BASE = S["baseline_1961_1990_summer"]
JJA = dict(zip(y.year, y.jja_mean))
D28 = {int(r.year): int(r.days_max_ge_28) for r in y.dropna(subset=["days_max_ge_28"]).itertuples()}
RANK = dict(zip(rk.year, rk.rank_warmest))
N = len(JJA)
SRC = ("Source: Met Office Hadley Centre, Central England Temperature (HadCET v2.1.1.0; 2026 provisional, data to 7 Dec 2026), "
       "Open Government Licence. Analysis: truthwithdata.com")

# Diverging bins on the anomaly vs 1961-1990 (deg C): 3 blue, grey, 5 red
EDGES = [-1.5, -1.0, -0.5, 0.5, 1.0, 1.5, 2.0, 2.5]
COLS = ["#1d4f91", "#4f86c6", "#a9c8ea", "#e8eaee", "#f8d3bd", "#f2a27a", "#e0633a", "#b4321d", "#6b0f0f"]
LABS = ["< −1.5", "−1.5 to −1", "−1 to −0.5", "±0.5", "0.5 to 1", "1 to 1.5", "1.5 to 2", "2 to 2.5", "> 2.5"]
DARKTEXT = {0, 1, 6, 7, 8}


def bin_of(t):
    return int(np.searchsorted(EDGES, t - BASE, side="right"))


def col(t):
    return COLS[bin_of(t)]


def svg_open(w, h, title, desc, idp):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-labelledby="{idp}-t {idp}-d" font-family="Inter, \'Segoe UI\', Arial, sans-serif">\n'
            f'<title id="{idp}-t">{escape(title)}</title>\n<desc id="{idp}-d">{escape(desc)}</desc>\n'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>\n')


DECS = list(range(1650, (Y1 // 10) * 10 + 1, 10))
top10 = [t["year"] for t in S["top10"]]
TOP = ", ".join(f"{t['year']} ({t['jja_mean']:.2f}°C)" for t in S["top10"])
HS = S["hot_summers"]
DESC = (f"Grid of every summer in Central England from {Y0} to {Y1}, one row per decade and one cell per year, coloured by the "
        f"June-August mean temperature compared with the 1961-1990 average of {BASE:.1f}°C. Rows before 1990 are mostly grey and "
        f"pale blue with scattered warm cells; rows since 1990 are almost all orange and red. The ten warmest summers: {TOP}. "
        f"{S['top10_since_2000']} of the ten came after 2000. Summers averaging 17°C or more: {HS['pre1990']} of {HS['pre1990_n']} "
        f"before 1990, {HS['post1990']} of {HS['post1990_n']} since. Strip below: days each year with a Central England maximum "
        f"of 28°C or more, 1878-{Y1}: {S['hot_days_28']['avg_1961_1990']} a year on average in 1961-1990 and "
        f"{S['hot_days_28']['avg_last10']} in the last ten years; most were 1976 (17), 1995 (17) and 2026 (18).")


def cells(x0, y0, cw, rh, gap=1.5, titles=True, transpose=False):
    out = []
    for yr, t in JJA.items():
        if pd.isna(t):
            continue
        di, k = (yr // 10 * 10 - 1650) // 10, yr % 10
        x, yy = (x0 + di * cw, y0 + k * rh) if transpose else (x0 + k * cw, y0 + di * rh)
        tt = (f"<title>Summer {yr}: {t:.2f}°C, {t - BASE:+.1f}°C vs 1961-1990, rank {RANK[yr]} of {N}"
              f"{' (provisional)' if yr == Y1 else ''}</title>") if titles else ""
        out.append(f'<rect x="{x:.2f}" y="{yy:.2f}" width="{cw - gap:.2f}" height="{rh - gap:.2f}" rx="1.5" fill="{col(t)}">{tt}</rect>')
    return "\n".join(out)


def legend(x, y0, sw, h, fs, label=True):
    o = []
    if label:
        o.append(f'<text x="{x}" y="{y0 - 7}" font-size="{fs}" fill="{MUTED}">Summer (Jun–Aug) mean vs 1961–1990 average ({BASE:.1f}°C)</text>')
    for k, c in enumerate(COLS):
        o.append(f'<rect x="{x + k * sw:.1f}" y="{y0}" width="{sw - 2:.1f}" height="{h}" rx="1.5" fill="{c}"/>')
    o.append(f'<text x="{x}" y="{y0 + h + fs + 3}" font-size="{fs}" fill="{MUTED}">−1.5°C cooler</text>')
    o.append(f'<text x="{x + 3.5 * sw:.1f}" y="{y0 + h + fs + 3}" font-size="{fs}" fill="{MUTED}" text-anchor="middle">±0.5</text>')
    o.append(f'<text x="{x + 9 * sw - 2:.1f}" y="{y0 + h + fs + 3}" font-size="{fs}" fill="{MUTED}" text-anchor="end">+2.5°C warmer</text>')
    return "\n".join(o)


def strip(x0, x1, ybase, hmax, fs, labels=True, titles=True, color=RED, lab_years=(1976, 1995, 2026)):
    yrs = list(range(1878, Y1 + 1))
    w = (x1 - x0) / len(yrs)
    mx = max(D28.values())
    o = [f'<line x1="{x0}" x2="{x1}" y1="{ybase}" y2="{ybase}" stroke="{GREY}" stroke-width="1"/>']
    for i, yr in enumerate(yrs):
        v = D28.get(yr, 0)
        if v == 0:
            continue
        hh = v / mx * hmax
        t = f"<title>{yr}: {v} day{'s' if v != 1 else ''} at 28°C or more</title>" if titles else ""
        o.append(f'<rect x="{x0 + i * w:.2f}" y="{ybase - hh:.2f}" width="{max(w - 0.6, 0.8):.2f}" height="{hh:.2f}" fill="{color}">{t}</rect>')
    if labels:
        for yr in lab_years:
            i = yr - 1878
            v = D28[yr]
            o.append(f'<text x="{x0 + (i + 0.5) * w + (2 if yr == Y1 else 0):.1f}" y="{ybase - v / mx * hmax - 4:.1f}" font-size="{fs}" font-weight="700" '
                     f'fill="{INK}" text-anchor="{"end" if yr == Y1 else "middle"}">{yr}: {v}</text>')
        for yr in (1880, 1920, 1960, 2000):
            o.append(f'<text x="{x0 + (yr - 1878 + 0.5) * w:.1f}" y="{ybase + fs + 3}" font-size="{fs}" fill="{MUTED}" text-anchor="middle">{yr}</text>')
    return "\n".join(o)


ANN = [(1826, f"1826: {JJA[1826]:.2f}°C", "hottest before 1976", 17.5),
       (1976, f"1976: {JJA[1976]:.2f}°C", "joint 2nd hottest", 29.4),
       (2018, f"2018: {JJA[2018]:.2f}°C", "5th hottest", 31.6),
       (2022, "2022: 37.3°C", "hottest single day", 33.8),
       (2025, f"2025: {JJA[2025]:.2f}°C", "joint 2nd hottest", 36.0),
       (Y1, f"{Y1}: {JJA[Y1]:.1f}°C", "record (provisional)", 38.2)]


def grid_block(o, x0, gy0, cw, rh, fs, ann_x, ann_fs, dec_fs, titles=True, ann=True, dec_mean_x=None, boxes=()):
    for k in range(10):
        o.append(f'<text x="{x0 + k * cw + (cw - 1.5) / 2:.1f}" y="{gy0 - 7}" font-size="{fs}" fill="{MUTED}" text-anchor="middle">{k}</text>')
    for di, dc in enumerate(DECS):
        if dc % 50 == 0 or dc in (1650, 1990, 2010, DECS[-1]):
            o.append(f'<text x="{x0 - 7}" y="{gy0 + di * rh + rh / 2 + fs * 0.35:.1f}" font-size="{fs}" fill="{MUTED if dc < 1990 else INK}" '
                     f'font-weight="{700 if dc >= 1990 else 400}" text-anchor="end">{dc}s</text>')
    o.append(cells(x0, gy0, cw, rh, titles=titles))
    if dec_mean_x is not None:
        o.append(f'<text x="{dec_mean_x}" y="{gy0 - 7}" font-size="{fs * 0.9:.1f}" fill="{MUTED}" text-anchor="end">avg</text>')
        for di, r in enumerate(dec.itertuples()):
            if r.decade < 1660:
                continue
            o.append(f'<text x="{dec_mean_x}" y="{gy0 + di * rh + rh / 2 + dec_fs * 0.35:.1f}" font-size="{dec_fs}" '
                     f'fill="{INK if r.decade >= 1990 else MUTED}" font-weight="{700 if r.decade >= 1990 else 400}" text-anchor="end">{r.summer_mean:.1f}</text>')
    yy = gy0 + (1990 - 1650) // 10 * rh - 0.75
    o.append(f'<line x1="{x0 - 4}" x2="{x0 + 10 * cw + 2}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="3 3"/>')
    for yr in (boxes or ([a[0] for a in ANN] if ann else [])):
        di, k = (yr // 10 * 10 - 1650) // 10, yr % 10
        o.append(f'<rect x="{x0 + k * cw - 1.2:.1f}" y="{gy0 + di * rh - 1.2:.1f}" width="{cw + 0.9:.1f}" height="{rh + 0.9:.1f}" rx="2" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    if not ann:
        return
    for yr, l1, l2, slot in ANN:
        di, k = (yr // 10 * 10 - 1650) // 10, yr % 10
        cy = gy0 + di * rh + (rh - 1.5) / 2
        ty = gy0 + slot * rh - rh / 2
        xa = x0 + 10 * cw + 1
        xb = (dec_mean_x or xa) + 4
        if k < 9:
            o.append(f'<line x1="{x0 + k * cw + cw - 1:.1f}" x2="{xa:.1f}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="{INK}" stroke-width="0.9"/>')
        o.append(f'<polyline points="{xb:.1f},{cy:.1f} {ann_x - 6:.1f},{ty - ann_fs * 0.35:.1f}" fill="none" stroke="{INK}" stroke-width="0.9" stroke-dasharray="2 2"/>')
        o.append(f'<text x="{ann_x}" y="{ty:.1f}" font-size="{ann_fs}" font-weight="700" fill="{INK}">{l1}</text>')
        o.append(f'<text x="{ann_x}" y="{ty + ann_fs + 1.5:.1f}" font-size="{ann_fs * 0.92:.1f}" fill="{MUTED}">{l2}</text>')


# 1. Signature visual, article: desktop 560 wide, mobile 400 wide ---------------------------------------------------
def signature(mobile=False):
    if mobile:
        W, x0, cw, rh, fs, hf = 400, 46, 29, 17, 12, 21
    else:
        W, x0, cw, rh, fs, hf = 560, 54, 30, 18, 11.5, 24
    top = 120 if not mobile else 128
    gy0 = top + 22
    gh = len(DECS) * rh
    leg_y = gy0 + gh + (52 if not mobile else 70)
    hstrip = leg_y + 112
    Hh = hstrip + 110
    o = [svg_open(W, Hh, f"{N} summers in Central England, {Y0}-{Y1}", DESC, "uks" + ("m" if mobile else ""))]
    o.append(f'<rect width="{W}" height="6" fill="{RED}"/>')
    o.append(f'<text x="16" y="40" font-size="{hf}" font-weight="800" fill="{INK}">{S["top10_since_2000"]} of the 10 hottest summers</text>')
    o.append(f'<text x="16" y="{40 + hf * 1.2:.0f}" font-size="{hf}" font-weight="800" fill="{INK}">since {Y0} came after 2000</text>')
    if mobile:
        lines = ["Every summer in Central England, one row per", "decade. Colour: June–August mean vs the",
                 f"1961–1990 average of {BASE:.1f}°C."]
    else:
        lines = ["Every summer in Central England, one row per decade. Colour:",
                 f"June–August mean vs the 1961–1990 average of {BASE:.1f}°C."]
    for i, t in enumerate(lines):
        o.append(f'<text x="16" y="{40 + hf * 2.2 + 16 * i:.0f}" font-size="{12.5 if not mobile else 13}" fill="{MUTED}">{t}</text>')
    if mobile:
        grid_block(o, x0, gy0, cw, rh, 11.5, 0, 0, 11, ann=False, dec_mean_x=W - 14, boxes=(1976, Y1))
        o.append(f'<text x="16" y="{gy0 + gh + 22}" font-size="12.5" fill="{INK}"><tspan font-weight="700">Outlined:</tspan> 1976 ({JJA[1976]:.2f}°C, joint 2nd) and</text>')
        o.append(f'<text x="16" y="{gy0 + gh + 39}" font-size="12.5" fill="{INK}"><tspan font-weight="700">{Y1} ({JJA[Y1]:.1f}°C, record, provisional).</tspan> "avg" = decade °C.</text>')
    else:
        grid_block(o, x0, gy0, cw, rh, 11, x0 + 10 * cw + 58, 11.5, 10.5, dec_mean_x=x0 + 10 * cw + 36)
    o.append(legend(16, leg_y, 30 if not mobile else 38, 10, 10.5 if not mobile else 11.5))
    o.append(f'<text x="16" y="{hstrip - 52}" font-size="15" font-weight="800" fill="{INK}">Hot days are now common</text>')
    o.append(f'<text x="16" y="{hstrip - 35}" font-size="{12 if not mobile else 11.5}" fill="{MUTED}">Days a year with a Central England maximum of 28°C+, 1878–{Y1}</text>')
    o.append(strip(16, W - 16, hstrip + 52, 56, 11, lab_years=(1976, 1995, Y1) if not mobile else (1976, Y1)))
    o.append(f'<text x="16" y="{Hh - 26}" font-size="10" fill="{MUTED}">Data: Met Office HadCET (2026 provisional). Early values are reconstructions.</text>')
    o.append(f'<text x="16" y="{Hh - 12}" font-size="10" fill="{MUTED}">Dashed line: 1990.{"" if mobile else " avg = decade average °C."}</text>')
    o.append(f'<text x="{W - 16}" y="{Hh - 12}" font-size="11" font-weight="800" fill="{BLUE}" text-anchor="end" letter-spacing="0.8">TRUTH WITH DATA</text>')
    o.append("</svg>\n")
    name = "uk-summers-368-summers-heat-calendar" + ("-mobile" if mobile else "") + ".svg"
    open(os.path.join(CH, name), "w").write("\n".join(o))
    return W, Hh


# 2. Poster 1080 x 1350 --------------------------------------------------------------------------------------------
def poster():
    W, Hh = 1080, 1350
    o = [svg_open(W, Hh, f"{N} summers: are British summers getting hotter?", DESC, "uksp")]
    o.append(f'<rect width="{W}" height="14" fill="{RED}"/>')
    o.append(f'<text x="56" y="92" font-size="54" font-weight="800" fill="{INK}">Are British summers getting hotter?</text>')
    o.append(f'<text x="56" y="144" font-size="30" font-weight="600" fill="{MUTED}">Every summer in Central England since {Y0}, by decade</text>')
    x0, cw, rh = 122, 42, 23.5
    gy0 = 218
    grid_block(o, x0, gy0, cw, rh, 16, 0, 0, 14, titles=False, ann=False, dec_mean_x=x0 + 10 * cw + 52, boxes=(1976, Y1))
    gh = len(DECS) * rh
    o.append(legend(56, gy0 + gh + 52, 46, 16, 15))
    px = 650

    def stat(yy, big, l1, l2="", c=INK):
        o.append(f'<text x="{px}" y="{yy}" font-size="58" font-weight="800" fill="{c}">{big}</text>')
        o.append(f'<text x="{px}" y="{yy + 34}" font-size="20" fill="{INK}">{l1}</text>')
        if l2:
            o.append(f'<text x="{px}" y="{yy + 60}" font-size="20" fill="{INK}">{l2}</text>')

    o.append(f'<text x="{px}" y="236" font-size="21" font-weight="700" fill="{RED}" letter-spacing="1">YES, AND FAST</text>')
    stat(306, f"{JJA[Y1]:.1f}°C", f"summer {Y1}, a new record by {S['record_2026']['margin_over_previous_record']:.2f}°C", "(provisional)", RED)
    stat(452, f"{S['top10_since_2000']} of 10", f"hottest summers since {Y0}", "came after 2000")
    stat(598, f"{HS['post1990']} of {HS['post1990_n']}", f"summers since 1990 averaged 17°C+,", f"vs {HS['pre1990']} of {HS['pre1990_n']} before")
    stat(744, f"{S['hot_days_28']['avg_1961_1990']} → {S['hot_days_28']['avg_last10']}", "days a year at 28°C+: 1961–90", "vs the last 10 years")
    o.append(f'<text x="{px}" y="884" font-size="21" font-weight="700" fill="{BLUE}" letter-spacing="1">BUT 1976 WAS REAL</text>')
    o.append(f'<text x="{px}" y="918" font-size="20" fill="{INK}">1976 still ties 2025 as the 2nd-hottest</text>')
    o.append(f'<text x="{px}" y="944" font-size="20" fill="{INK}">summer in this record. Then it was a</text>')
    o.append(f'<text x="{px}" y="970" font-size="20" fill="{INK}">one-off; now hot summers come in runs.</text>')
    o.append(f'<text x="{px}" y="1036" font-size="17" font-weight="700" fill="{INK}">Days at 28°C+ each year, 1878–{Y1}</text>')
    o.append(strip(px, W - 56, 1160, 92, 14, titles=False, lab_years=(1976, Y1)))
    o.append(f'<text x="56" y="{Hh - 64}" font-size="15" fill="{MUTED}">June–August mean temperature, Central England. Values before about 1722 are reconstructions rounded to 0.5–1°C.</text>')
    o.append(f'<text x="56" y="{Hh - 40}" font-size="15" fill="{MUTED}">Source: Met Office Hadley Centre HadCET, 2026 provisional (to 7 Dec). Dashed line: 1990. Right column: decade average °C.</text>')
    o.append(f'<rect y="{Hh - 22}" width="{W}" height="22" fill="{INK}"/>')
    o.append(f'<text x="56" y="{Hh - 6}" font-size="15" font-weight="800" fill="#ffffff" letter-spacing="1">TRUTH WITH DATA</text>')
    o.append(f'<text x="{W - 56}" y="{Hh - 6}" font-size="15" fill="#ffffff" text-anchor="end">truthwithdata.com</text>')
    o.append("</svg>\n")
    open(os.path.join(RD, "uk-summers-poster-1080x1350.svg"), "w").write("\n".join(o))


# 3. Open Graph 1200 x 630 (transposed grid: columns = decades) ------------------------------------------------------
def og():
    W, Hh = 1200, 630
    o = [svg_open(W, Hh, "Are British summers getting hotter?", DESC, "uksog")]
    o.append(f'<rect width="{W}" height="12" fill="{RED}"/>')
    o.append(f'<text x="48" y="84" font-size="50" font-weight="800" fill="{INK}">Are British summers getting hotter?</text>')
    o.append(f'<text x="48" y="136" font-size="29" fill="{INK}"><tspan font-weight="800">{S["top10_since_2000"]} of the 10</tspan> hottest summers since {Y0} came after 2000.</text>')
    o.append(f'<text x="48" y="178" font-size="29" fill="{INK}">{Y1} set a new record: <tspan font-weight="800" fill="{RED}">{JJA[Y1]:.1f}°C</tspan> (1976: {JJA[1976]:.2f}°C).</text>')
    x0, gy0, rh = 64, 236, 29
    cw = (W - 48 - x0) / len(DECS)
    o.append(cells(x0, gy0, cw, rh, gap=2, titles=False, transpose=True))
    for dc in DECS:
        if dc % 50 == 0:
            di = (dc - 1650) // 10
            o.append(f'<text x="{x0 + di * cw + cw / 2:.1f}" y="{gy0 + 10 * rh + 22}" font-size="16" fill="{MUTED}" text-anchor="middle">{dc}s</text>')
    di = (2020 - 1650) // 10
    o.append(f'<rect x="{x0 + di * cw - 2:.1f}" y="{gy0 + 6 * rh - 2:.1f}" width="{cw + 2:.1f}" height="{rh + 2:.1f}" rx="2" fill="none" stroke="{INK}" stroke-width="2.5"/>')
    o.append(f'<text x="{x0 - 10}" y="{gy0 + 18}" font-size="14" fill="{MUTED}" text-anchor="end">0</text>')
    o.append(f'<text x="{x0 - 10}" y="{gy0 + 9 * rh + 18}" font-size="14" fill="{MUTED}" text-anchor="end">9</text>')
    o.append(f'<text x="48" y="{Hh - 22}" font-size="15" fill="{MUTED}">One cell per summer (Jun–Aug), Central England, vs the 1961–1990 average: blue cooler, red warmer. Data: Met Office HadCET.</text>')
    o.append(f'<text x="{W - 48}" y="{Hh - 22}" font-size="16" font-weight="800" fill="{BLUE}" text-anchor="end" letter-spacing="1">TRUTH WITH DATA</text>')
    di = (1970 - 1650) // 10
    o.append(f'<rect x="{x0 + di * cw - 2:.1f}" y="{gy0 + 6 * rh - 2:.1f}" width="{cw + 2:.1f}" height="{rh + 2:.1f}" rx="2" fill="none" stroke="{INK}" stroke-width="2.5"/>')
    o.append(f'<text x="{x0 + di * cw + cw / 2:.1f}" y="{gy0 - 8}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">1976</text>')
    o.append(f'<text x="{x0 + 37 * cw + cw / 2:.1f}" y="{gy0 - 8}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">{Y1}</text>')
    o.append("</svg>\n")
    open(os.path.join(RD, "uk-summers-og-1200x630.svg"), "w").write("\n".join(o))


h1 = signature()
h2 = signature(mobile=True)
poster()
og()
print("signature heights", h1, h2)

# 4. Supporting charts (matplotlib) ------------------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": ["Inter", "Segoe UI", "Arial", "sans-serif"], "svg.fonttype": "none",
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.labelsize": 11,
    "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "svg.hashsalt": "truthwithdata",
})


def frame(fig, title, subtitle, source=SRC, top=0.8, bottom=0.15, left=0.08, right=0.97):
    fig.subplots_adjust(top=top, bottom=bottom, left=left, right=right)
    w, h = fig.get_figwidth() * 72, fig.get_figheight() * 72
    fig.text(18 / w, 1 - 29 / h, title, fontsize=15, fontweight=700, color=INK, ha="left")
    fig.text(18 / w, 1 - 50 / h, subtitle, fontsize=10.5, color=MUTED, ha="left", va="top", linespacing=1.4)
    fig.text(18 / w, 10 / h, source, fontsize=8.2, color=MUTED, va="bottom", linespacing=1.35)


def save(fig, name, alt):
    path = os.path.join(CH, name)
    fig.savefig(path, format="svg", metadata={"Date": None})
    plt.close(fig)
    s = open(path).read().replace("<svg ", f'<svg role="img" aria-label="{escape(alt)}" ', 1)
    open(path, "w").write(s)


def style(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


SRC2 = "Source: Met Office Hadley Centre, Central England Temperature (HadCET); 2026 provisional. Analysis: truthwithdata.com"

# 4a. Every summer with the 30-year average
fig, ax = plt.subplots(figsize=(12.4, 6.2))
style(ax)
ax.scatter(rk.year, rk.jja_mean, s=11, color=GREY, zorder=2, linewidths=0)
t10 = rk[rk.year.isin(top10)]
ax.scatter(t10.year, t10.jja_mean, s=30, color=RED, zorder=3, linewidths=0)
ax.plot(rk.year, rk.rolling_30yr_mean, color=BLUE, lw=2.2, zorder=4)
ax.axhline(BASE, color=INK, lw=0.8, ls=(0, (4, 3)), zorder=1)
ax.text(1868, BASE - 0.26, f"1961–1990 average {BASE:.1f}°C", color=INK, fontsize=9.5)
ax.text(1700, 15.95, "30-year average", color=BLUE, fontsize=10.5, fontweight=700)
for r in t10.itertuples():
    dy = {2025: 0.16, 1976: 0.16, 2006: -0.28, 2022: -0.42, 2003: -0.56, 1995: 0.12, 2018: 0.12, 2026: 0.12}.get(r.year, 0.12)
    dx = {2025: 4, 1976: -6, 2006: 3, 2022: 4, 2003: 3, 1995: -8, 2018: -9}.get(r.year, 0)
    ax.text(r.year + dx, r.jja_mean + dy, str(r.year), fontsize=9, color=INK, ha="center", fontweight=700 if r.year == Y1 else 400)
ax.set_xlim(1655, Y1 + 6)
ax.set_ylim(12.9, 18.9)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}°C"))
frame(fig, "Three centuries of flat summers, then a jump",
      f"Summer (June–August) mean temperature, Central England, {Y0}–{Y1}. Red: the ten warmest. Blue line: average of the previous 30 summers.",
      source=SRC2, left=0.06)
save(fig, "uk-summers-every-summer-1659-2026.svg",
     f"Scatter of every summer's mean temperature in Central England from {Y0} to {Y1} with a 30-year average line. The 30-year average stays "
     f"between about 14.7 and 15.6°C from the 1690s to the 1980s, then climbs to {S['rolling30_latest']:.1f}°C. Six of the ten warmest summers are after 2000; "
     f"{Y1} is the warmest at {JJA[Y1]:.1f}°C.")

# 4b. Hot days per year since 1878
fig, ax = plt.subplots(figsize=(12.4, 5.4))
style(ax)
yy = y[y.year >= 1878]
ax.bar(yy.year, yy.days_max_ge_28, width=0.8, color=RED, zorder=2)
d10 = dec[dec.decade >= 1880]
for r in d10.itertuples():
    ax.plot([r.decade - 0.4, min(r.decade + 9.4, Y1 + 0.4)], [r.days_max_ge_28] * 2, color=INK, lw=2, zorder=3)
ax.text(1881, 3.4, "decade average", fontsize=9.5, color=INK, fontweight=700)
for yr in (1911, 1976, 1995, 2022, 2026):
    ax.text(yr, D28[yr] + 0.4, str(yr), ha="center", fontsize=9, color=INK)
ax.set_xlim(1876, Y1 + 2)
ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
frame(fig, "Hot days: rare until the 1990s, routine now",
      f"Days each year when the Central England daily maximum reached 28°C or more, 1878–{Y1}. Black bars: decade averages ({Y1 // 10 * 10}s = {Y1 - Y1 // 10 * 10 + 1} years so far).",
      source=SRC2, left=0.05)
save(fig, "uk-summers-hot-days-28c-1878-2026.svg",
     f"Bar chart of days a year at 28°C or more in Central England since 1878. Most years before 1990 had 0 to 2; peaks in 1911 (10), 1976 (17) and 1995 (17). "
     f"The 2020s average is {d10.days_max_ge_28.iloc[-1]:.1f} days a year, led by {Y1} with {D28[Y1]}.")

# 4c. Share of very hot summers by era
eras = per.iloc[:6]
fig, ax = plt.subplots(figsize=(10, 5))
style(ax)
xs = np.arange(len(eras))
ax.bar(xs, eras.share_summers_ge_17_pct, width=0.62, color=[GREY] * 5 + [RED], zorder=2)
for i, r in enumerate(eras.itertuples()):
    ax.text(i, r.share_summers_ge_17_pct + 0.5, f"{r.summers_ge_17} of {r.summers}", ha="center", fontsize=10.5, color=INK, fontweight=700)
ax.set_xticks(xs, [p.replace("-", "–") for p in eras.period])
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.set_ylim(0, 22)
ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5))
frame(fig, "A 17°C summer used to be a once-in-a-generation event",
      "Share of summers with a June–August mean of 17°C or more, Central England, by period",
      source=SRC2, left=0.08, bottom=0.14)
save(fig, "uk-summers-share-of-17c-summers-by-era.svg",
     "Bar chart: share of summers averaging 17°C or more. 1659–1699: 0 of 41; 1700–1799: 0 of 100; 1800–1899: 2 of 100; 1900–1949: 2 of 50; "
     f"1950–1989: 2 of 40; 1990–{Y1}: {HS['post1990']} of {HS['post1990_n']} (19%).")

# 4d. Winters and frost
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.2))
for ax in (a1, a2):
    style(ax)
w = y.dropna(subset=["djf_mean"])
a1.scatter(w.year, w.djf_mean, s=9, color=GREY, linewidths=0, zorder=2)
a1.plot(w.year, w.djf_mean.rolling(30).mean(), color=BLUE, lw=2.2, zorder=3)
for yr in (1684, 1740, 1963):
    a1.text(yr, w.set_index("year").djf_mean[yr] - 0.55, str(yr), ha="center", fontsize=9, color=INK)
a1.set_title("Winter (Dec–Feb) mean, °C, and 30-year average", fontsize=10.5, color=INK, loc="left")
a1.set_ylim(-2, 8)
fr = y[(y.year >= 1878) & (y.partial_year == 0)]
a2.bar(fr.year, fr.frost_nights_min_lt_0, width=0.8, color="#7fa6d8", zorder=2)
a2.plot(fr.year, fr.frost_nights_min_lt_0.rolling(30).mean(), color=INK, lw=2, zorder=3)
a2.set_title(f"Frost nights a year (min below 0°C), 1878–{Y1 - 1}, and 30-year average", fontsize=10.5, color=INK, loc="left")
frame(fig, "Winters have warmed too: no winter below 2°C since 1979",
      "Central England. Winters are labelled with the year of their January.", source=SRC2, top=0.74, left=0.05, right=0.98)
save(fig, "uk-winters-and-frost-nights-1659-2026.svg",
     f"Left: winter mean temperature since 1660 with a 30-year average rising from about 3.5°C before 1900 to {S['winters']['mean_last10']:.1f}°C in the last ten winters. "
     f"Coldest: 1684, 1740, 1963. Right: frost nights a year since 1878, falling from about 47 (1878–1960) to {S['winters']['frost_nights_last10_complete']:.0f} in the last ten complete years.")
print("charts written")
