#!/usr/bin/env python3
"""Charts for 'Are British winters really getting milder?' (Truth with Data, Dec 2026).
Usage: python uk-winters-charts.py DATA_DIR CHART_DIR [RENDER_DIR]
Reads the CSVs written by uk-winters-analysis.py. Writes:
  * uk-winters-frost-season-ribbon.svg (+ -mobile)   signature visual: every frost season since 1878-79, one row per winter,
                                                     a bar from the first to the last air frost shaded by each month's frost
                                                     nights, 30-year average frost dates, and frost nights per winter
  * uk-winters-poster-1080x1350.svg / uk-winters-og-1200x630.svg   poster and share-image sources (rendered to PNG with
    Playwright/headless Chromium; RENDER_DIR defaults to CHART_DIR)
  * four supporting matplotlib charts in the site's house style (Inter, #0f172a ink, #2563eb blue)."""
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
INK, MUTED, GRID, BLUE, GREY, RED, NAVY = "#0f172a", "#64748b", "#e2e8f0", "#2563eb", "#94a3b8", "#b91c1c", "#123a73"
S = json.load(open(os.path.join(D, "uk-winters-summary.json")))
a = pd.read_csv(os.path.join(D, "uk-winters-cet-by-winter-1660-2027.csv"))
w = a[a.complete == 1].copy()
rk = pd.read_csv(os.path.join(D, "uk-winters-ranked-1660-2026.csv"))
per = pd.read_csv(os.path.join(D, "uk-winters-by-period.csv"))
dec = pd.read_csv(os.path.join(D, "uk-winters-by-decade.csv"))
W1 = int(w.winter.max())
F = w.dropna(subset=["frost_nights"]).reset_index(drop=True)          # winters with daily minimum data (1879 on)
F0 = int(F.winter.min())
CW = S["cold_winters"]
FR = S["frost"]
OLD, NEW = FR["1879-1960"], FR[f"{W1 - 9}-{W1}"]
SRC = "Source: Met Office Hadley Centre, Central England Temperature (HadCET), Open Government Licence. Analysis: truthwithdata.com"

# Season geometry: day 1 = 1 July (non-leap reference year)
MONTHS = [("sep", "Sep", 63, 30), ("oct", "Oct", 93, 31), ("nov", "Nov", 124, 30), ("dec", "Dec", 154, 31),
          ("jan", "Jan", 185, 31), ("feb", "Feb", 216, 28), ("mar", "Mar", 244, 31), ("apr", "Apr", 275, 30), ("may", "May", 305, 31)]
D0, D1 = 75, 336                                                        # window: 13 September to 31 May
EDGES = [0.0, 0.1, 0.25, 0.45, 0.7]
SHADES = ["#dfe9f6", "#b7cfee", "#82abe0", "#4b80c4", "#24569e", NAVY]
SHADE_LABS = ["none", "under 10%", "10–25%", "25–45%", "45–70%", "over 70%"]


def shade(frac):
    if frac <= 0:
        return SHADES[0]
    return SHADES[int(np.searchsorted(EDGES, frac, side="left"))]


def svg_open(wd, h, title, desc, idp):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wd} {h}" width="{wd}" height="{h}" role="img" '
            f'aria-labelledby="{idp}-t {idp}-d" font-family="Inter, \'Segoe UI\', Arial, sans-serif">\n'
            f'<title id="{idp}-t">{escape(title)}</title>\n<desc id="{idp}-d">{escape(desc)}</desc>\n'
            f'<rect width="{wd}" height="{h}" fill="#ffffff"/>\n')


roll_first = F.first_frost_doy.rolling(30, min_periods=15).mean()
roll_last = F.last_frost_doy.rolling(30, min_periods=15).mean()
DESC = (f"One row per winter in Central England from {F.label.iloc[0]} to {F.label.iloc[-1]}. Each row's bar runs from the "
        f"first autumn air frost to the last spring air frost, shaded by the share of nights with frost in each month; a bar "
        f"chart on the right shows frost nights each winter. The bars get shorter and paler towards the bottom. On average "
        f"the first frost moved from {OLD['first_frost_typical']} (1879-1960) to {NEW['first_frost_typical']} "
        f"({W1 - 9}-{W1}) and the last frost from {OLD['last_frost_typical']} to {NEW['last_frost_typical']}; frost nights fell "
        f"from {OLD['frost_nights']:.0f} to {NEW['frost_nights']:.0f} a winter. The frostiest winters were 1888 (96 nights), "
        f"1917 (92), 1879 (90), 1891 (89) and 1963 (85); the least frosty was 2014 with 7. No winter has averaged below 2°C "
        f"since 1979; before 1990, {CW['pre1990']} of {CW['pre1990_n']} winters did.")


def ribbon(o, x0, x1, y0, rh, fs, bx0, bx1, titles=True, label_years=(1880, 1900, 1920, 1940, 1960, 1980, 2000, 2020),
           notes=(), month_labels=True, bars=True):
    kx = (x1 - x0) / (D1 - D0)
    X = lambda d: x0 + (min(max(d, D0), D1) - D0) * kx  # noqa: E731
    mx = F.frost_nights.max()
    if month_labels:
        for key, lab, start, n in MONTHS:
            o.append(f'<text x="{X(start + n / 2):.1f}" y="{y0 - 8}" font-size="{fs}" fill="{MUTED}" text-anchor="middle">{lab}</text>')
            o.append(f'<line x1="{X(start):.1f}" x2="{X(start):.1f}" y1="{y0 - 4}" y2="{y0 + len(F) * rh}" stroke="#f1f5f9" stroke-width="1"/>')
    for i, r in F.iterrows():
        yy = y0 + i * rh
        if pd.isna(r.first_frost_doy):
            continue
        f0, f1 = r.first_frost_doy, r.last_frost_doy
        for key, lab, start, n in MONTHS:
            s0, s1 = max(start, f0), min(start + n, f1 + 1)
            if s1 <= s0:
                continue
            frac = r[f"frost_{key}"] / n
            o.append(f'<rect x="{X(s0):.2f}" y="{yy:.2f}" width="{max(X(s1) - X(s0), 0.6):.2f}" height="{rh * 0.86:.2f}" fill="{shade(frac)}"/>')
        if titles:
            o.append(f'<rect x="{X(f0):.2f}" y="{yy:.2f}" width="{X(f1 + 1) - X(f0):.2f}" height="{rh:.2f}" fill="transparent">'
                     f'<title>Winter {r.label}: first frost {pd.Timestamp(r.first_frost):%-d %b}, last frost {pd.Timestamp(r.last_frost):%-d %b}, '
                     f'{int(r.frost_nights)} frost nights, winter mean {r.djf_mean:.1f}°C</title></rect>')
        if bars:
            bw = r.frost_nights / mx * (bx1 - bx0)
            o.append(f'<rect x="{bx0}" y="{yy:.2f}" width="{bw:.2f}" height="{rh * 0.86:.2f}" fill="{GREY}">'
                     + (f'<title>{r.label}: {int(r.frost_nights)} frost nights</title>' if titles else '') + '</rect>')
    # 30-year average frost dates
    for roll in (roll_first, roll_last):
        pts = " ".join(f"{X(v):.1f},{y0 + i * rh + rh / 2:.1f}" for i, v in roll.items() if not pd.isna(v))
        o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" stroke-width="{3.2 if rh > 5 else 2.6}" stroke-linejoin="round"/>')
        o.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="{1.6 if rh > 5 else 1.3}" stroke-linejoin="round"/>')
    for yr in label_years:
        i = yr - F0
        if 0 <= i < len(F):
            o.append(f'<text x="{x0 - 6}" y="{y0 + i * rh + rh / 2 + fs * 0.35:.1f}" font-size="{fs}" fill="{MUTED}" text-anchor="end">{yr}</text>')
    for yr, text in notes:
        i = yr - F0
        r = F.iloc[i]
        yy = y0 + i * rh + rh / 2
        tx = bx0 + r.frost_nights / mx * (bx1 - bx0) + 4 if bars else X(r.last_frost_doy + 1) + 4
        o.append(f'<text x="{tx:.1f}" y="{yy + fs * 0.35:.1f}" font-size="{fs}" font-weight="700" fill="{INK}" stroke="#ffffff" stroke-width="3" paint-order="stroke">{text}</text>')
    return X


def legend(o, x, y, sw, h, fs):
    o.append(f'<text x="{x}" y="{y - 6}" font-size="{fs}" fill="{MUTED}">Share of nights with frost that month</text>')
    for k, (c, lab) in enumerate(zip(SHADES, SHADE_LABS)):
        o.append(f'<rect x="{x + k * sw:.1f}" y="{y}" width="{sw - 2:.1f}" height="{h}" fill="{c}"/>')
        o.append(f'<text x="{x + k * sw:.1f}" y="{y + h + fs + 2}" font-size="{fs * 0.92:.1f}" fill="{MUTED}">{lab}</text>')


def signature(mobile=False):
    if mobile:
        Wd, x0, x1, bx0, bx1, rh, fs, hf = 400, 44, 282, 292, 380, 4.4, 11, 21
    else:
        Wd, x0, x1, bx0, bx1, rh, fs, hf = 560, 50, 376, 392, 480, 4.6, 11, 24
    y0 = 150 if not mobile else 162
    gh = len(F) * rh
    Hh = int(y0 + gh + (170 if not mobile else 205))
    o = [svg_open(Wd, Hh, f"England's frost season, {F.label.iloc[0]} to {F.label.iloc[-1]}", DESC, "uw" + ("m" if mobile else ""))]
    o.append(f'<rect width="{Wd}" height="6" fill="{NAVY}"/>')
    o.append(f'<text x="16" y="40" font-size="{hf}" font-weight="800" fill="{INK}">England\'s frost season</text>')
    o.append(f'<text x="16" y="{40 + hf * 1.2:.0f}" font-size="{hf}" font-weight="800" fill="{INK}">is shrinking</text>')
    lines = ([f"Each row is a winter since {F.label.iloc[0]}: a bar from the first", "to the last air frost, shaded by how frosty each",
              "month was. Black lines: 30-year average frost dates."] if mobile else
             [f"Each row is a winter since {F.label.iloc[0]}: a bar from the first to the last air", "frost, shaded by how frosty each month was. Black lines: 30-year",
              "average first and last frost dates. Grey bars: frost nights that winter."])
    for i, t in enumerate(lines):
        o.append(f'<text x="16" y="{40 + hf * 2.2 + 16 * i:.0f}" font-size="{12.5 if not mobile else 12.5}" fill="{MUTED}">{t}</text>')
    notes = [(1888, "96"), (1917, "92"), (1963, "1963: 85"), (2014, "2014: 7")] if not mobile else [(2014, "2014: 7")]
    o.append(f'<text x="{bx0}" y="{y0 - 8}" font-size="{fs}" fill="{MUTED}">Frost nights</text>')
    ribbon(o, x0, x1, y0, rh, fs, bx0, bx1, notes=notes,
           label_years=(1880, 1900, 1920, 1940, 1960, 1980, 2000, 2020) if not mobile else (1880, 1920, 1960, 2000, 2020))
    yb = y0 + gh + 22
    if mobile:
        lines = [f'<tspan font-weight="700">First frost:</tspan> {OLD["first_frost_typical"]} → <tspan font-weight="700">{NEW["first_frost_typical"]}</tspan>',
                 f'<tspan font-weight="700">Last frost:</tspan> {OLD["last_frost_typical"]} → <tspan font-weight="700">{NEW["last_frost_typical"]}</tspan>',
                 f'<tspan font-weight="700">Frost nights:</tspan> {OLD["frost_nights"]:.0f} → <tspan font-weight="700">{NEW["frost_nights"]:.0f}</tspan> (1879–1960 vs {W1 - 9}–{W1})',
                 f'<tspan font-weight="700">Winters below 2°C:</tspan> none since {CW["last"]}']
    else:
        lines = [f'<tspan font-weight="700">First frost:</tspan> {OLD["first_frost_typical"]} (1879–1960) → <tspan font-weight="700">{NEW["first_frost_typical"]}</tspan> ({W1 - 9}–{W1})',
                 f'<tspan font-weight="700">Last frost:</tspan> {OLD["last_frost_typical"]} → <tspan font-weight="700">{NEW["last_frost_typical"]}</tspan> · <tspan font-weight="700">Frost nights:</tspan> {OLD["frost_nights"]:.0f} → <tspan font-weight="700">{NEW["frost_nights"]:.0f}</tspan>',
                 f'<tspan font-weight="700">Cold winters (below 2°C):</tspan> {CW["pre1990"]} of {CW["pre1990_n"]} before 1990, none since {CW["last"]}']
    for i, t in enumerate(lines):
        o.append(f'<text x="16" y="{yb + 18 * i}" font-size="12.5" fill="{INK}">{t}</text>')
    ly = yb + 18 * len(lines) + 34
    legend(o, 16, ly, 62 if not mobile else 60, 10, 10.5)
    if mobile:
        o.append(f'<text x="16" y="{Hh - 30}" font-size="10" fill="{MUTED}">Data: Met Office HadCET daily minimum temperature.</text>')
        o.append(f'<text x="16" y="{Hh - 16}" font-size="10" fill="{MUTED}">Frost: minimum below 0°C.</text>')
    else:
        o.append(f'<text x="16" y="{Hh - 14}" font-size="10" fill="{MUTED}">Data: Met Office HadCET daily minimum temperature. Frost: minimum below 0°C.</text>')
    o.append(f'<text x="{Wd - 16}" y="{Hh - 14}" font-size="11" font-weight="800" fill="{BLUE}" text-anchor="end" letter-spacing="0.8">TRUTH WITH DATA</text>')
    o.append("</svg>\n")
    open(os.path.join(CH, "uk-winters-frost-season-ribbon" + ("-mobile" if mobile else "") + ".svg"), "w").write("\n".join(o))
    return Wd, Hh


def poster():
    Wd, Hh = 1080, 1350
    o = [svg_open(Wd, Hh, "Are British winters getting milder?", DESC, "uwp")]
    o.append(f'<rect width="{Wd}" height="14" fill="{NAVY}"/>')
    o.append(f'<text x="56" y="92" font-size="54" font-weight="800" fill="{INK}">Are British winters getting milder?</text>')
    o.append(f'<text x="56" y="144" font-size="30" font-weight="600" fill="{MUTED}">Every frost season in Central England since {F.label.iloc[0]}</text>')
    y0, rh = 228, 6.4
    ribbon(o, 110, 560, y0, rh, 16, 574, 650, titles=False, notes=[], label_years=(1880, 1900, 1920, 1940, 1960, 1980, 2000, 2020))
    o.append(f'<text x="574" y="{y0 - 8}" font-size="14" fill="{MUTED}">nights</text>')
    legend(o, 56, y0 + len(F) * rh + 46, 92, 16, 15)
    px = 700

    def stat(yy, big, l1, l2="", c=INK):
        o.append(f'<text x="{px}" y="{yy}" font-size="58" font-weight="800" fill="{c}">{big}</text>')
        o.append(f'<text x="{px}" y="{yy + 34}" font-size="20" fill="{INK}">{l1}</text>')
        if l2:
            o.append(f'<text x="{px}" y="{yy + 60}" font-size="20" fill="{INK}">{l2}</text>')

    o.append(f'<text x="{px}" y="236" font-size="21" font-weight="700" fill="{NAVY}" letter-spacing="1">YES, IN THE WAYS</text>')
    o.append(f'<text x="{px}" y="262" font-size="21" font-weight="700" fill="{NAVY}" letter-spacing="1">YOU NOTICE</text>')
    stat(336, f"{CW['run_since']}", f"winters in a row without a cold", f"one (below 2°C). Last: {CW['last']}", NAVY)
    stat(482, f"{OLD['frost_nights']:.0f} → {NEW['frost_nights']:.0f}", "frost nights a winter,", f"1879–1960 vs {W1 - 9}–{W1}")
    P = per.set_index("period")
    later = round(P.loc[f"{W1 - 9}-{W1}", "first_frost_doy"]) - round(P.loc["1879-1960", "first_frost_doy"])
    stat(628, f"{later:.0f} days",
         f"later first frost: {OLD['first_frost_typical']}", f"→ {NEW['first_frost_typical']}")
    stat(774, f"{S['mean_pre1990']:.1f} → {S['mean_last10']:.1f}°C", f"average winter: before 1990", "vs the last ten")
    o.append(f'<text x="{px}" y="916" font-size="21" font-weight="700" fill="{RED}" letter-spacing="1">BUT MILD WINTERS</text>')
    o.append(f'<text x="{px}" y="942" font-size="21" font-weight="700" fill="{RED}" letter-spacing="1">AREN\'T NEW</text>')
    for i, t in enumerate(["1869 and 1834 are still among the", "ten mildest. What has gone is the", "really cold winter: 1963 was the last", "of the great freezes."]):
        o.append(f'<text x="{px}" y="{980 + 26 * i}" font-size="20" fill="{INK}">{t}</text>')
    o.append(f'<text x="56" y="{Hh - 64}" font-size="15" fill="{MUTED}">Bars: first to last air frost (daily minimum below 0°C), shaded by share of frosty nights each month. Black lines: 30-year averages.</text>')
    o.append(f'<text x="56" y="{Hh - 40}" font-size="15" fill="{MUTED}">Source: Met Office Hadley Centre HadCET, data to 7 Dec 2026. Winter = December to February.</text>')
    o.append(f'<rect y="{Hh - 22}" width="{Wd}" height="22" fill="{INK}"/>')
    o.append(f'<text x="56" y="{Hh - 6}" font-size="15" font-weight="800" fill="#ffffff" letter-spacing="1">TRUTH WITH DATA</text>')
    o.append(f'<text x="{Wd - 56}" y="{Hh - 6}" font-size="15" fill="#ffffff" text-anchor="end">truthwithdata.com</text>')
    o.append("</svg>\n")
    open(os.path.join(RD, "uk-winters-poster-1080x1350.svg"), "w").write("\n".join(o))


def og():
    Wd, Hh = 1200, 630
    o = [svg_open(Wd, Hh, "Are British winters getting milder?", DESC, "uwog")]
    o.append(f'<rect width="{Wd}" height="12" fill="{NAVY}"/>')
    o.append(f'<text x="48" y="84" font-size="50" font-weight="800" fill="{INK}">Are British winters getting milder?</text>')
    o.append(f'<text x="48" y="136" font-size="29" fill="{INK}">No winter has averaged below 2°C since <tspan font-weight="800">{CW["last"]}</tspan>.</text>')
    o.append(f'<text x="48" y="178" font-size="29" fill="{INK}">Frost nights: <tspan font-weight="800">{OLD["frost_nights"]:.0f}</tspan> a winter (1879–1960) → '
             f'<tspan font-weight="800" fill="{NAVY}">{NEW["frost_nights"]:.0f}</tspan> now.</text>')
    # transposed ribbon: x = winters, y = season (Sep top, May bottom)
    x0, x1, y0, y1 = 96, Wd - 48, 222, 548
    cw = (x1 - x0) / len(F)
    ky = (y1 - y0) / (D1 - D0)
    Y = lambda d: y0 + (min(max(d, D0), D1) - D0) * ky  # noqa: E731
    for i, r in F.iterrows():
        for key, lab, start, n in MONTHS:
            s0, s1 = max(start, r.first_frost_doy), min(start + n, r.last_frost_doy + 1)
            if s1 <= s0:
                continue
            o.append(f'<rect x="{x0 + i * cw:.2f}" y="{Y(s0):.2f}" width="{cw * 0.84:.2f}" height="{max(Y(s1) - Y(s0), 0.6):.2f}" fill="{shade(r[f"frost_{key}"] / n)}"/>')
    for roll in (roll_first, roll_last):
        pts = " ".join(f"{x0 + i * cw + cw / 2:.1f},{Y(v):.1f}" for i, v in roll.items() if not pd.isna(v))
        o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" stroke-width="4"/>')
        o.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="2"/>')
    for key, lab, start, n in MONTHS:
        if lab in ("Oct", "Dec", "Feb", "Apr"):
            o.append(f'<text x="{x0 - 10}" y="{Y(start + n / 2) + 5:.1f}" font-size="15" fill="{MUTED}" text-anchor="end">{lab}</text>')
    for yr in (1880, 1920, 1960, 2000):
        o.append(f'<text x="{x0 + (yr - F0 + 0.5) * cw:.1f}" y="{y1 + 24}" font-size="16" fill="{MUTED}" text-anchor="middle">{yr}</text>')
    o.append(f'<text x="48" y="{Hh - 22}" font-size="15" fill="{MUTED}">Each column: one winter, from first to last air frost, shaded by frosty nights. Central England. Data: Met Office HadCET.</text>')
    o.append(f'<text x="{Wd - 48}" y="{Hh - 22}" font-size="16" font-weight="800" fill="{BLUE}" text-anchor="end" letter-spacing="1">TRUTH WITH DATA</text>')
    o.append("</svg>\n")
    open(os.path.join(RD, "uk-winters-og-1200x630.svg"), "w").write("\n".join(o))


print("signature", signature(), signature(mobile=True))
poster()
og()

# Supporting charts -------------------------------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": ["Inter", "Segoe UI", "Arial", "sans-serif"], "svg.fonttype": "none",
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.labelsize": 11,
    "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "svg.hashsalt": "truthwithdata",
})


def frame(fig, title, subtitle, source=SRC, top=0.8, bottom=0.15, left=0.08, right=0.97):
    fig.subplots_adjust(top=top, bottom=bottom, left=left, right=right)
    wd, h = fig.get_figwidth() * 72, fig.get_figheight() * 72
    fig.text(18 / wd, 1 - 29 / h, title, fontsize=15, fontweight=700, color=INK, ha="left")
    fig.text(18 / wd, 1 - 50 / h, subtitle, fontsize=10.5, color=MUTED, ha="left", va="top", linespacing=1.4)
    fig.text(18 / wd, 10 / h, source, fontsize=8.2, color=MUTED, va="bottom", linespacing=1.35)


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


BASE = S["baseline_1961_1990"]
fmt_c = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}°C")

# 1. Every winter
fig, ax = plt.subplots(figsize=(12.4, 6.2))
style(ax)
ax.scatter(rk.winter, rk.djf_mean, s=11, color=GREY, zorder=2, linewidths=0)
c10 = rk[rk.winter.isin([x["winter"] for x in S["coldest10"]])]
m10 = rk[rk.winter.isin([x["winter"] for x in S["mildest10"]])]
ax.scatter(c10.winter, c10.djf_mean, s=30, color=NAVY, zorder=3, linewidths=0)
ax.scatter(m10.winter, m10.djf_mean, s=30, color=RED, zorder=3, linewidths=0)
ax.plot(rk.winter, rk.rolling_30yr_mean, color=BLUE, lw=2.2, zorder=4)
ax.axhline(BASE, color=INK, lw=0.8, ls=(0, (4, 3)), zorder=1)
ax.text(1757, BASE + 0.12, f"1961–1990 average {BASE:.2f}°C", color=INK, fontsize=9.5)
ax.text(1700, 2.3, "30-year average", color=BLUE, fontsize=10.5, fontweight=700)
for yr, dy in [(1684, -0.45), (1740, -0.45), (1963, -0.45), (1814, -0.45), (1795, -0.45), (1879, -0.45)]:
    ax.text(yr, rk.set_index("winter").djf_mean[yr] + dy, str(yr), ha="center", fontsize=9, color=INK)
for yr, dy in [(2016, 0.22), (1869, 0.22), (1834, 0.22), (2007, 0.22), (2024, 0.22), (1686, 0.22)]:
    ax.text(yr, rk.set_index("winter").djf_mean[yr] + dy, str(yr), ha="center", fontsize=9, color=INK)
ax.set_xlim(1655, W1 + 6)
ax.set_ylim(-2, 7.6)
ax.yaxis.set_major_formatter(fmt_c)
frame(fig, "Winters have warmed for 300 years, fastest since the 1980s",
      f"Winter (December–February) mean temperature, Central England, 1660–{W1}. Navy: the ten coldest. Red: the ten mildest. Blue line: 30-year average.",
      left=0.06)
save(fig, "uk-winters-every-winter-1660-2026.svg",
     f"Scatter of every winter's mean temperature in Central England from 1660 to {W1} with a 30-year average line that rises from about 3°C in the "
     f"late 1600s to {S['rolling30_latest']:.1f}°C. The ten coldest winters include 1684, 1740 and 1963; only 1963 is after 1900. The ten mildest "
     f"include 2016, 2007, 2024 and 2020, but also 1869, 1834, 1686 and 1796.")

# 2. Cold and mild winters by era
eras = per.iloc[:6]
fig, ax = plt.subplots(figsize=(10, 5))
style(ax)
xs = np.arange(len(eras))
ax.bar(xs - 0.2, eras.share_cold_pct, width=0.38, color=NAVY, zorder=2, label="Cold: below 2°C")
ax.bar(xs + 0.2, eras.share_mild_pct, width=0.38, color=RED, zorder=2, label="Mild: above 6°C")
for i, r in enumerate(eras.itertuples()):
    ax.text(i - 0.2, r.share_cold_pct + 0.6, f"{r.cold_winters_below_2}", ha="center", fontsize=10, color=INK, fontweight=700)
    ax.text(i + 0.2, r.share_mild_pct + 0.6, f"{r.mild_winters_above_6}", ha="center", fontsize=10, color=INK, fontweight=700)
ax.set_xticks(xs, [f"{p.replace('-', '–')}\n({n} winters)" for p, n in zip(eras.period, eras.winters)])
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5))
ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=10)
ax.set_ylim(0, 31)
frame(fig, "Cold winters have disappeared; mild ones have become more common",
      "Share of winters (December–February) below 2°C and above 6°C in Central England, by period. Numbers: count of winters.",
      left=0.08, bottom=0.17)
save(fig, "uk-winters-cold-and-mild-winters-by-era.svg",
     f"Grouped bars by period. Winters below 2°C: 11 of 40 in 1660–1699, 11 of 100 in the 1700s, 11 of 100 in the 1800s, 4 of 50 in 1900–1949, "
     f"2 of 40 in 1950–1989 and 0 of 37 since 1990. Winters above 6°C: 1, 2, 2, 1, 2 and 7 respectively.")

# 3. Frost nights and ice days
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.4, 5.2))
for ax in (a1, a2):
    style(ax)
a1.bar(F.winter, F.frost_nights, width=0.8, color="#82abe0", zorder=2)
a2.bar(F.winter, F.ice_days, width=0.8, color=NAVY, zorder=2)
d = dec[dec.decade >= 1880]
for r in d.itertuples():
    a1.plot([r.decade - 0.4, min(r.decade + 9.4, W1 + 0.4)], [r.frost_nights] * 2, color=INK, lw=2, zorder=3)
    a2.plot([r.decade - 0.4, min(r.decade + 9.4, W1 + 0.4)], [r.ice_days] * 2, color=RED, lw=2, zorder=3)
a1.set_title(f"Frost nights each winter (minimum below 0°C), {F0}–{W1}", fontsize=10.5, color=INK, loc="left")
a2.set_title("Ice days each winter (maximum below 0°C)", fontsize=10.5, color=INK, loc="left")
for yr in (1963, 2014):
    a1.text(yr, F.set_index("winter").frost_nights[yr] + 2, str(yr), ha="center", fontsize=9, color=INK)
for yr in (1947, 1963, 1895, 2011):
    a2.text(yr, F.set_index("winter").ice_days[yr] + 0.4, str(yr), ha="center", fontsize=9, color=INK)
a2.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
frame(fig, "Fewer frosts, and days that stay below freezing have almost gone",
      "Central England, winters labelled by the year of their January (July–June frost season). Lines: decade averages.",
      top=0.74, left=0.05, right=0.98)
save(fig, "uk-winters-frost-nights-and-ice-days-1879-2026.svg",
     f"Left: frost nights each winter since {F0}, with decade averages falling from about 50 in the 1880s to {d.frost_nights.iloc[-1]:.0f} in the 2020s; "
     f"1963 had 85 and 2014 only 7. Right: ice days each winter, with peaks of 21 in 1947, 20 in 1963 and 14 in 1895; "
     f"in the last ten winters there were 3 in total.")

# 4. Frost dates
fig, ax = plt.subplots(figsize=(12.4, 5.6))
style(ax)
ax.scatter(F.winter, F.first_frost_doy, s=10, color="#82abe0", zorder=2, linewidths=0, label="First autumn frost")
ax.scatter(F.winter, F.last_frost_doy, s=10, color=GREY, zorder=2, linewidths=0, label="Last spring frost")
ax.plot(F.winter, roll_first, color=BLUE, lw=2.2, zorder=3)
ax.plot(F.winter, roll_last, color=INK, lw=2.2, zorder=3)
ticks = [93, 124, 154, 185, 216, 244, 275, 305, 336]
ax.set_yticks(ticks, ["1 Oct", "1 Nov", "1 Dec", "1 Jan", "1 Feb", "1 Mar", "1 Apr", "1 May", "1 Jun"])
ax.invert_yaxis()
ax.set_xlim(F0 - 2, W1 + 2)
ax.legend(frameon=False, loc="center", fontsize=10.5, ncol=2, markerscale=2.2)
frame(fig, "The first frost comes later and the last one earlier",
      f"Dates of the first autumn and last spring air frost in Central England, winters {F.label.iloc[0]} to {F.label.iloc[-1]}. Lines: 30-year averages.",
      left=0.07)
save(fig, "uk-winters-first-and-last-frost-dates-1879-2026.svg",
     f"Scatter of first and last frost dates each winter since {F0}. The 30-year average first frost moves from early November to mid-November; "
     f"the average last frost moves from mid-April to early April. Individual years vary by weeks: last frosts have come as late as May and June.")
print("charts written")
