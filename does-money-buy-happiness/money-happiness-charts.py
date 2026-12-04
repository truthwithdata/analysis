#!/usr/bin/env python3
"""Charts for 'Does money buy happiness?' (Truth with Data, Dec 2026).
Usage: python money-happiness-charts.py DATA_DIR CHART_DIR [LOGO_DARK_BG_PNG] [LOGO_LIGHT_BG_PNG]
(the site uses TWD_Logo_white.png on the dark poster and share image, TWD_Logo.png on the white signature chart).
Reads the CSVs written by money-happiness-analysis.py.
* The signature bubble chart (life satisfaction vs GDP per person, sized by population, coloured by region)
  is drawn as plain SVG in a desktop and a mobile layout. It shows the latest window; the article animates
  it across every window from 2009-2011 using the frames in money-happiness-bubble-frames.json.
* The poster (1080x1350) and the share image (1200x630) are SVG converted to PNG with cairosvg.
* Supporting charts use matplotlib in the site's house style."""
import base64
import html
import io
import json
import math
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, FixedLocator  # noqa: E402

D, CH = sys.argv[1], sys.argv[2]
LOGO_DARK = sys.argv[3] if len(sys.argv) > 3 else None
LOGO_LIGHT = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(CH, exist_ok=True)
INK, MUTED, GRID, BLUE, AMBER, GREY = "#0f172a", "#64748b", "#e2e8f0", "#2563eb", "#d97706", "#94a3b8"
esc = html.escape

# Regions in a fixed order (poorest median income first) with validated categorical hues (light / dark surface)
REGIONS = [("Sub-Saharan Africa", "Sub-Saharan Africa", "#f47230", "#e76624"),
           ("South Asia", "South Asia", "#ee7fac", "#e24d8b"),
           ("Middle East, North Africa, Afghanistan & Pakistan", "Middle East & N. Africa*", "#f2a600", "#d28e05"),
           ("East Asia & Pacific", "East Asia & Pacific", "#00b894", "#00a888"),
           ("Latin America & Caribbean", "Latin America & Caribbean", "#008a17", "#0aac23"),
           ("Europe & Central Asia", "Europe & Central Asia", "#257de0", "#338ced"),
           ("North America", "North America", "#6a4ce2", "#9887ef")]
RCOL = {r[0]: r[2] for r in REGIONS}
RCOL_D = {r[0]: r[3] for r in REGIONS}
RSHORT = {r[0]: r[1] for r in REGIONS}

S = json.load(open(os.path.join(D, "money-happiness-summary.json")))
panel = pd.read_csv(os.path.join(D, "money-happiness-panel-2011-2025.csv")).merge(
    pd.read_csv(os.path.join(D, "money-happiness-countries.csv")), on="country", how="left")
cs = pd.read_csv(os.path.join(D, "money-happiness-by-country-2025.csv"))
ch = pd.read_csv(os.path.join(D, "money-happiness-change-2011-2025.csv"))
quart = pd.read_csv(os.path.join(D, "money-happiness-change-by-growth-quartile.csv"))
factors = pd.read_csv(os.path.join(D, "money-happiness-factors-2025.csv"))
byyear = pd.read_csv(os.path.join(D, "money-happiness-fit-by-year-2011-2025.csv"))
SHORT = {"Hong Kong SAR of China": "Hong Kong", "United States": "US", "United Kingdom": "UK", "United Arab Emirates": "UAE",
         "Taiwan Province of China": "Taiwan", "State of Palestine": "Palestine", "Republic of Korea": "South Korea",
         "Russian Federation": "Russia", "Bosnia and Herzegovina": "Bosnia", "DR Congo": "DR Congo"}
short = lambda c: SHORT.get(c, c)  # noqa: E731
LATEST = S["latest_window"]
SLOPE, ICPT = S["slope_per_doubling"], S["intercept"]
SRC = ("Sources: World Happiness Report 2026, Data for Figure 2.1 (Gallup World Poll life evaluations, 3-year averages); "
       "World Bank WDI, GDP per capita PPP\n(constant 2021 international $) and population, updated 11 Nov 2026. "
       "Analysis: truthwithdata.com")


def logo_href(path, width_px):
    if not (path and os.path.exists(path)):
        return None
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    h = int(im.height * width_px / im.width)
    im = im.resize((width_px, h), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode(), h


def logo_tag(path, x, y, w, dark=True):
    lg = logo_href(path, int(w * 2))
    if not lg:
        return f'<text x="{x}" y="{y + 30}" font-size="22" font-weight="800" fill="{"#ffffff" if dark else INK}">Truth with Data</text>'
    return f'<image x="{x}" y="{y}" width="{w}" height="{w * lg[1] / (w * 2):.0f}" href="{lg[0]}"/>'


# ---------------------------------------------------------------------------------------------------------------
# Scales shared by every bubble layout
GX0, GX1 = math.log2(1000), math.log2(160000)
LY0, LY1 = 1.0, 8.2
POP_REF = 1.45e9   # population that gets the largest radius


class Scale:
    def __init__(self, x0, x1, y0, y1, rmax, rmin=2.6):
        self.x0, self.x1, self.y0, self.y1, self.rmax, self.rmin = x0, x1, y0, y1, rmax, rmin

    def x(self, gdp):
        return self.x0 + (math.log2(gdp) - GX0) / (GX1 - GX0) * (self.x1 - self.x0)

    def y(self, lad):
        return self.y1 - (lad - LY0) / (LY1 - LY0) * (self.y1 - self.y0)

    def r(self, pop):
        return max(self.rmin, self.rmax * math.sqrt(max(pop, 1) / POP_REF))


def money(v):
    return f"${v / 1000:,.0f}k" if v >= 1000 else f"${v:,.0f}"


def bubbles(sc, df, dark=False, labels=(), label_size=12, ring=None, ids=False):
    """Circles (largest first so small ones stay visible) and labels for one frame."""
    out = []
    cols = RCOL_D if dark else RCOL
    stroke = "#0f172a" if dark else "#ffffff"
    for _, r in df.sort_values("population", ascending=False).iterrows():
        if pd.isna(r.gdp_pc_ppp) or pd.isna(r.population):
            continue
        cx, cy, rr = sc.x(r.gdp_pc_ppp), sc.y(r.ladder), sc.r(r.population)
        tip = (f"{r.country}: life satisfaction {r.ladder:.2f} out of 10, GDP per person ${r.gdp_pc_ppp:,.0f} (PPP), "
               f"population {r.population / 1e6:,.1f} million, {LATEST}")
        idattr = f' data-c="{esc(r.country)}"' if ids else ""
        out.append(f'<circle{idattr} cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="{cols.get(r.region, GREY)}" fill-opacity="0.82" '
                   f'stroke="{stroke}" stroke-width="1.2"><title>{esc(tip)}</title></circle>')
    for name, dx, dy, anchor in labels:
        row = df[df.country == name]
        if not len(row):
            continue
        r = row.iloc[0]
        cx, cy, rr = sc.x(r.gdp_pc_ppp), sc.y(r.ladder), sc.r(r.population)
        tx = cx + (rr + 4) * (1 if anchor == "start" else -1 if anchor == "end" else 0) + dx
        ty = cy + dy + label_size * 0.35
        fill = "#f8fafc" if dark else INK
        idattr = f' data-l="{esc(name)}" data-dx="{tx - cx:.1f}" data-dy="{ty - cy:.1f}"' if ids else ""
        halo = "#0f172a" if dark else "#ffffff"
        common = f'x="{tx:.1f}" y="{ty:.1f}" font-size="{label_size}" font-weight="700" text-anchor="{anchor}"'
        out.append(f'<text{idattr} {common} fill="{halo}" stroke="{halo}" stroke-width="3.5" stroke-linejoin="round" '
                   f'aria-hidden="true">{esc(short(name))}</text>')
        out.append(f'<text{idattr} {common} fill="{fill}">{esc(short(name))}</text>')
    return out


def axes(sc, dark=False, fs=12, xticks=(1000, 2000, 5000, 10000, 20000, 50000, 100000), ylab=True, xlab=True, xtext=None):
    g, t = ("#1e293b", "#94a3b8") if dark else (GRID, MUTED)
    o = []
    for v in range(1, 9):
        if v < LY0 or v > LY1:
            continue
        y = sc.y(v)
        o.append(f'<line x1="{sc.x0}" x2="{sc.x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{g}" stroke-width="1"/>')
        o.append(f'<text x="{sc.x0 - 8}" y="{y + fs * 0.35:.1f}" font-size="{fs}" fill="{t}" text-anchor="end">{v}</text>')
    for v in xticks:
        x = sc.x(v)
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sc.y0}" y2="{sc.y1}" stroke="{g}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{sc.y1 + fs + 6}" font-size="{fs}" fill="{t}" text-anchor="middle">{money(v)}</text>')
    if xlab:
        o.append(f'<text x="{sc.x1}" y="{sc.y1 + 2 * fs + 12}" font-size="{fs}" fill="{t}" text-anchor="end">'
                 f'{xtext or "GDP per person, PPP (log scale: each step doubles or more) →"}</text>')
    if ylab:
        o.append(f'<text x="{sc.x0 - 8}" y="{sc.y0 - 12}" font-size="{fs}" fill="{t}" text-anchor="start" dx="-28">'
                 f'Life satisfaction, 0–10 ↑</text>')
    return o


def fitline(sc, dark=False, label=True, fs=12.5):
    xa, xb = 1300, 150000
    ya, yb = ICPT + SLOPE * math.log2(xa), ICPT + SLOPE * math.log2(xb)
    col = "#e2e8f0" if dark else INK
    o = [f'<line x1="{sc.x(xa):.1f}" y1="{sc.y(ya):.1f}" x2="{sc.x(xb):.1f}" y2="{sc.y(yb):.1f}" stroke="{col}" '
         f'stroke-width="2" stroke-dasharray="6 5" opacity="0.8"/>']
    return o


def legend(x, y, fs, cols_per_row, colw, dark=False, rowh=None):
    rowh = rowh or fs + 10
    o = []
    for i, (full, sh, cl, cd) in enumerate(REGIONS):
        cx = x + (i % cols_per_row) * colw
        cy = y + (i // cols_per_row) * rowh
        o.append(f'<circle cx="{cx + 6}" cy="{cy - fs * 0.35:.1f}" r="6" fill="{cd if dark else cl}"/>')
        o.append(f'<text x="{cx + 17}" y="{cy}" font-size="{fs}" fill="{"#cbd5e1" if dark else "#334155"}">{esc(sh)}</text>')
    return o


latest = panel[panel.year == panel.year.max()].dropna(subset=["gdp_pc_ppp", "population"])
f = cs.set_index("country")
CR, DK = f.loc["Costa Rica"], f.loc["Denmark"]
BW = f.loc["Botswana"]


def signature(mobile=False):
    if mobile:
        W, H = 420, 750
        sc = Scale(44, 404, 146, 588, 26, 2.0)
        labels = [("India", 0, 0, "start"), ("China", 0, 0, "start"), ("United States", 0, -4, "end"), ("Costa Rica", -2, -8, "end"),
                  ("Finland", 0, -6, "middle"), ("Afghanistan", 0, 0, "start"), ("Botswana", 0, 0, "start")]
        fs, lfs = 11, 11
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
             f'aria-labelledby="mh-tm mh-dm" font-family="Inter, Segoe UI, Arial, sans-serif" data-layout="mobile" '
             f'data-scale="{sc.x0},{sc.x1},{sc.y0},{sc.y1},{sc.rmax},{sc.rmin}">']
        tid, did = "mh-tm", "mh-dm"
    else:
        W, H = 1000, 760
        sc = Scale(78, 968, 150, 610, 46, 2.6)
        labels = [("India", 0, 0, "start"), ("China", 0, -2, "start"), ("United States", 0, 0, "start"), ("Nigeria", 0, 0, "end"),
                  ("Pakistan", 0, 4, "end"), ("Costa Rica", 0, -6, "end"), ("Mexico", 0, 0, "end"), ("Finland", 0, -10, "middle"),
                  ("Denmark", 0, 0, "start"), ("Afghanistan", 0, 0, "start"), ("Botswana", 0, 0, "start"), ("Hong Kong SAR of China", 0, 0, "end"),
                  ("Egypt", 0, 0, "start"), ("Singapore", 0, 0, "end"), ("Brazil", 0, 0, "end"), ("Japan", 0, 6, "start"),
                  ("Indonesia", 0, 0, "end")]
        fs, lfs = 12, 12.5
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
             f'aria-labelledby="mh-t mh-d" font-family="Inter, Segoe UI, Arial, sans-serif" data-layout="desktop" '
             f'data-scale="{sc.x0},{sc.x1},{sc.y0},{sc.y1},{sc.rmax},{sc.rmin}">']
        tid, did = "mh-t", "mh-d"
    o.append(f'<title id="{tid}">Richer countries are happier, and the line never flattens</title>')
    o.append(f'<desc id="{did}">Bubble chart of {S["countries_latest"]} countries, {LATEST}. Horizontal axis: GDP per person at purchasing '
             f'power parity on a log scale. Vertical axis: average life satisfaction, 0 to 10. Bubbles are sized by population and '
             f'coloured by region. Life satisfaction rises by about {SLOPE:.2f} points for every doubling of income, and as much '
             f'among the richest third of countries as among the poorest. Costa Rica ({CR.ladder:.2f}) is almost as satisfied as Denmark ({DK.ladder:.2f}) '
             f'on {CR.gdp_pc_ppp / DK.gdp_pc_ppp:.0%} of the income; Botswana and Afghanistan sit far below the line.</desc>')
    o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    # Big background year
    yx, yy, ysz = (sc.x1 - 4, sc.y1 - 10, 46 if mobile else 92)
    o.append(f'<text class="mh-year" x="{yx}" y="{yy}" font-size="{ysz}" font-weight="800" fill="#f1f5f9" text-anchor="end">{LATEST.replace("-", "–")}</text>')
    if mobile:
        o += [f'<text x="16" y="38" font-size="21" font-weight="800" fill="{INK}">Richer countries are happier,</text>',
              f'<text x="16" y="64" font-size="21" font-weight="800" fill="{INK}">all the way to the top</text>',
              f'<text x="16" y="88" font-size="12.5" fill="{MUTED}">Life satisfaction vs income, {S["countries_latest"]} countries, {LATEST.replace("-", "–")}.</text>',
              f'<text x="16" y="106" font-size="12.5" fill="{MUTED}">Bubble size = population.</text>']
        o += legend(16, 132, 11, 2, 200, rowh=18)[:0]
    else:
        o += [f'<text x="22" y="50" font-size="31" font-weight="800" fill="{INK}">Richer countries are happier, all the way to the top</text>',
              f'<text x="22" y="78" font-size="15" fill="{MUTED}">Average life satisfaction (0–10) against GDP per person in {S["countries_latest"]} countries, '
              f'{LATEST.replace("-", "–")}. Each bubble is a country, sized by</text>',
              f'<text x="22" y="98" font-size="15" fill="{MUTED}">population. Every doubling of income goes with about '
              f'+{SLOPE:.2f} points: less per extra dollar, but no plateau. Dashed line: the average.</text>']
        o += legend(22, 128, 12.5, 7, 0)[:0]
    o += axes(sc, fs=fs, xticks=(1000, 2000, 5000, 10000, 20000, 50000, 100000) if not mobile else (1000, 5000, 20000, 100000),
              xtext="GDP per person, PPP, log scale →" if mobile else None)
    o += fitline(sc)
    o.append('<g class="mh-bubbles">')
    # Countries surveyed in earlier windows but not the latest: present but hidden, for the animation
    gone = panel.dropna(subset=["gdp_pc_ppp", "population"])
    gone = gone[~gone.country.isin(latest.country)].sort_values("year").groupby("country").tail(1)
    for _, r in gone.iterrows():
        o.append(f'<circle data-c="{esc(r.country)}" cx="{sc.x(r.gdp_pc_ppp):.1f}" cy="{sc.y(r.ladder):.1f}" r="0" '
                 f'fill="{RCOL.get(r.region, GREY)}" fill-opacity="0.82" stroke="#ffffff" stroke-width="1.2" opacity="0"><title>{esc(r.country)}</title></circle>')
    o += bubbles(sc, latest, labels=labels, label_size=lfs, ids=True)
    o.append('</g>')
    # Annotations (latest window only; hidden by the animation in other years)
    o.append('<g class="mh-notes">')
    if mobile:
        ax, ay = sc.x(CR.gdp_pc_ppp), sc.y(CR.ladder)
        o.append(f'<text x="{sc.x0 + 4}" y="{sc.y0 + 4}" font-size="11" fill="{INK}"><tspan font-weight="700">Costa Rica</tspan> ≈ Denmark</text>')
        o.append(f'<text x="{sc.x0 + 4}" y="{sc.y0 + 19}" font-size="11" fill="{MUTED}">on {CR.gdp_pc_ppp / DK.gdp_pc_ppp:.0%} of the income</text>')
        o.append(f'<text x="{sc.x1}" y="{sc.y(2.3):.0f}" font-size="11" fill="{MUTED}" text-anchor="end">+{SLOPE:.2f} points per doubling</text>')
    else:
        ax, ay = sc.x(CR.gdp_pc_ppp), sc.y(CR.ladder)
        tx, ty = sc.x(2300), sc.y(7.75)
        o.append(f'<path d="M{sc.x(12600):.0f},{ty - 4:.0f} L{ax - 30:.0f},{ty - 4:.0f} L{ax - 7:.0f},{ay - 5:.0f}" stroke="{MUTED}" fill="none" stroke-width="1"/>')
        o.append(f'<text x="{tx:.0f}" y="{ty:.0f}" font-size="13" fill="{INK}"><tspan font-weight="700">Costa Rica</tspan> is almost as satisfied as Denmark</text>')
        o.append(f'<text x="{tx:.0f}" y="{ty + 17:.0f}" font-size="13" fill="{MUTED}">on {CR.gdp_pc_ppp / DK.gdp_pc_ppp:.0%} of the income. Latin America averages</text>')
        o.append(f'<text x="{tx:.0f}" y="{ty + 34:.0f}" font-size="13" fill="{MUTED}">{S_lat:+.1f} points above the line.</text>')
        bx, by = sc.x(BW.gdp_pc_ppp), sc.y(BW.ladder)
        o.append(f'<text x="{bx + 12:.0f}" y="{by + 22:.0f}" font-size="13" fill="{MUTED}">Botswana is richer than {n_poorer_happier} countries</text>')
        o.append(f'<text x="{bx + 12:.0f}" y="{by + 39:.0f}" font-size="13" fill="{MUTED}">that report higher life satisfaction</text>')
        o.append(f'<text x="{sc.x(62000):.0f}" y="{sc.y(4.9):.0f}" font-size="13" fill="{MUTED}" text-anchor="middle">Richest third of countries: same</text>')
        o.append(f'<text x="{sc.x(62000):.0f}" y="{sc.y(4.9) + 17:.0f}" font-size="13" fill="{MUTED}" text-anchor="middle">slope (+{RICH3:.2f} per doubling), no plateau</text>')
    o.append('</g>')
    # Legend and source
    if mobile:
        o += legend(16, 650, 11, 2, 200, rowh=18)
        o.append(f'<text x="16" y="726" font-size="9.5" fill="{MUTED}">*Incl. Afghanistan &amp; Pakistan. Source: World Happiness Report 2026</text>')
        o.append(f'<text x="16" y="740" font-size="9.5" fill="{MUTED}">(Gallup World Poll); World Bank WDI. truthwithdata.com</text>')
    else:
        o += legend(22, 676, 12.5, 4, 232)
        o.append(f'<text x="22" y="730" font-size="11" fill="{MUTED}">*Incl. Afghanistan &amp; Pakistan. Source: World Happiness Report 2026, Data for Figure 2.1 '
                 f'(Gallup World Poll, 3-year averages, about 1,000 people a country a year);</text>')
        o.append(f'<text x="22" y="745" font-size="11" fill="{MUTED}">World Bank WDI, GDP per capita PPP (constant 2021 $), 3-year mean, and population. '
                 f'Truth with Data · truthwithdata.com</text>')
    o.append('</svg>')
    return "\n".join(o)


lat = cs[cs.region == "Latin America & Caribbean"]
RICH3 = pd.read_csv(os.path.join(D, "money-happiness-slope-by-income-third-2025.csv")).set_index("group").loc["richest third", "slope_per_doubling"]
S_lat = lat.residual.mean()
n_poorer_happier = int(((cs.gdp_pc_ppp < BW.gdp_pc_ppp) & (cs.ladder > BW.ladder)).sum())
open(os.path.join(CH, "money-happiness-bubble-chart-2025.svg"), "w").write(signature())
open(os.path.join(CH, "money-happiness-bubble-chart-2025-mobile.svg"), "w").write(signature(mobile=True))

# Animation frames: every country's ladder, GDP and population in every window
fr = {}
for c, g in panel.dropna(subset=["gdp_pc_ppp", "population"]).groupby("country"):
    fr[c] = {str(int(r.year)): [round(r.ladder, 3), int(r.gdp_pc_ppp), int(r.population)] for _, r in g.iterrows()}
years = sorted(int(y) for y in panel.year.unique())
json.dump({"years": years, "gx": [GX0, GX1], "ly": [LY0, LY1], "pop_ref": POP_REF, "c": fr},
          open(os.path.join(D, "money-happiness-bubble-frames.json"), "w"), separators=(",", ":"))


# ---------------------------------------------------------------------------------------------------------------
# Poster 1080x1350 (dark) and share image 1200x630
def poster():
    W, H = 1080, 1350
    sc = Scale(110, 1020, 420, 1040, 52, 3.0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="pt pd" '
         f'font-family="Inter, Segoe UI, Arial, sans-serif">',
         '<title id="pt">Does money buy happiness?</title>',
         f'<desc id="pd">Poster: life satisfaction against GDP per person in {S["countries_latest"]} countries, {LATEST}. Each doubling of '
         f'income goes with about {SLOPE:.2f} more points on a 0 to 10 scale, with no plateau.</desc>',
         f'<rect width="{W}" height="{H}" fill="#0f172a"/>',
         '<text x="60" y="92" font-size="24" font-weight="700" fill="#93c5fd" letter-spacing="3">WORLD HAPPINESS DATA · 2023–2025</text>',
         '<text x="60" y="162" font-size="64" font-weight="800" fill="#ffffff">Does money buy</text>',
         '<text x="60" y="236" font-size="64" font-weight="800" fill="#ffffff">happiness? <tspan fill="#fbbf24">Yes. Slowly.</tspan></text>',
         f'<text x="60" y="290" font-size="24" fill="#cbd5e1">Each doubling of income: <tspan font-weight="800" fill="#ffffff">+{SLOPE:.2f} points</tspan> '
         f'out of 10. No plateau.</text>',
         f'<text x="60" y="324" font-size="24" fill="#cbd5e1">But friends, freedom and health explain more than money does.</text>']
    o += axes(sc, dark=True, fs=17, xticks=(1000, 2000, 5000, 10000, 20000, 50000, 100000), ylab=False, xlab=False)
    o.append(f'<text x="{sc.x0 - 8}" y="{sc.y0 - 22}" font-size="17" fill="#94a3b8" dx="-40">Life satisfaction (0–10)</text>')
    o.append(f'<text x="{sc.x1}" y="{sc.y1 + 52}" font-size="17" fill="#94a3b8" text-anchor="end">GDP per person, PPP, log scale →</text>')
    o += fitline(sc, dark=True)
    o += bubbles(sc, latest, dark=True, label_size=17,
                 labels=[("India", 0, 0, "start"), ("China", 0, 0, "start"), ("United States", 0, 0, "start"), ("Costa Rica", 0, -8, "end"),
                         ("Finland", 0, -12, "middle"), ("Afghanistan", 0, 0, "start"), ("Botswana", 0, 0, "start"),
                         ("Hong Kong SAR of China", 0, 0, "end"), ("Mexico", 0, 0, "end"), ("Nigeria", 0, 0, "end")])
    o += legend(60, 1150, 17, 3, 330, dark=True, rowh=30)
    o.append(f'<line x1="60" x2="{W - 60}" y1="1240" y2="1240" stroke="#334155"/>')
    o.append('<text x="60" y="1274" font-size="15" fill="#94a3b8">Bubbles sized by population. *Incl. Afghanistan &amp; Pakistan.</text>')
    o.append('<text x="60" y="1298" font-size="15" fill="#94a3b8">Source: World Happiness Report 2026 (Gallup World Poll); World Bank WDI.</text>')
    o.append('<text x="60" y="1322" font-size="15" fill="#94a3b8">Analysis: truthwithdata.com</text>')
    o.append(logo_tag(LOGO_DARK, W - 60 - 130, 1252, 130))
    o.append('</svg>')
    return "\n".join(o)


def og():
    W, H = 1200, 630
    sc = Scale(640, 1160, 110, 540, 36, 2.2)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter, Segoe UI, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#0f172a"/>',
         '<text x="56" y="96" font-size="21" font-weight="700" fill="#93c5fd" letter-spacing="3">144 COUNTRIES · 2023–2025</text>',
         '<text x="56" y="168" font-size="56" font-weight="800" fill="#ffffff">Does money</text>',
         '<text x="56" y="234" font-size="56" font-weight="800" fill="#ffffff">buy happiness?</text>',
         f'<text x="56" y="300" font-size="25" fill="#cbd5e1">Each doubling of income:</text>',
         f'<text x="56" y="350" font-size="44" font-weight="800" fill="#fbbf24">+{SLOPE:.2f} points</text>',
         '<text x="56" y="386" font-size="21" fill="#cbd5e1">on a 0–10 scale, rich or poor. No plateau.</text>']
    o += axes(sc, dark=True, fs=13, xticks=(1000, 5000, 20000, 100000), ylab=False, xlab=False)
    o += fitline(sc, dark=True)
    o += bubbles(sc, latest, dark=True, label_size=14,
                 labels=[("India", 0, 0, "start"), ("China", 0, 0, "start"), ("United States", 0, 0, "end"), ("Costa Rica", 0, -6, "end"),
                         ("Finland", 0, -8, "middle"), ("Afghanistan", 0, 0, "start")])
    o.append(logo_tag(LOGO_DARK, 56, 470, 150))
    o.append(f'<text x="{W - 40}" y="608" font-size="14" fill="#94a3b8" text-anchor="end">Data: World Happiness Report 2026; World Bank · truthwithdata.com</text>')
    o.append('</svg>')
    return "\n".join(o)


open(os.path.join(CH, "money-happiness-poster-1080x1350.svg"), "w").write(poster())
open(os.path.join(CH, "money-happiness-og.svg"), "w").write(og())
try:
    import cairosvg
    cairosvg.svg2png(url=os.path.join(CH, "money-happiness-og.svg"), write_to=os.path.join(CH, "money-happiness-og-1200x630.png"),
                     output_width=1200, output_height=630)
    cairosvg.svg2png(url=os.path.join(CH, "money-happiness-poster-1080x1350.svg"),
                     write_to=os.path.join(CH, "money-happiness-poster-1080x1350.png"), output_width=1080, output_height=1350)
    cairosvg.svg2png(url=os.path.join(CH, "money-happiness-bubble-chart-2025.svg"),
                     write_to=os.path.join(CH, "money-happiness-bubble-chart-2025.png"), output_width=2000, output_height=1520)
    for n in ["money-happiness-og.svg", "money-happiness-poster-1080x1350.svg"]:
        os.remove(os.path.join(CH, n))
except ImportError:
    print("cairosvg not installed: PNG versions skipped")

# ---------------------------------------------------------------------------------------------------------------
# Supporting charts (matplotlib)
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "svg.fonttype": "none",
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
    s = open(path).read().replace("<svg ", f'<svg role="img" aria-label="{esc(alt)}" ', 1)
    open(path, "w").write(s)


# A. Over- and under-performers: distance from the income line, with the survey's 95% interval
top = cs.nlargest(12, "residual").iloc[::-1]
bot = cs.nsmallest(12, "residual")
sel = pd.concat([bot.iloc[::-1], top]).reset_index(drop=True)
fig, ax = plt.subplots(figsize=(12.4, 8.4))
ypos = np.arange(len(sel))
hc = ((sel.ladder_hi95 - sel.ladder_lo95) / 2).fillna(0)
cols = [BLUE if v > 0 else AMBER for v in sel.residual]
ax.hlines(ypos, 0, sel.residual, color=cols, lw=2)
ax.errorbar(sel.residual, ypos, xerr=hc, fmt="none", ecolor=GREY, elinewidth=1, capsize=3)
ax.scatter(sel.residual, ypos, s=58, color=cols, zorder=3, edgecolor="white", linewidth=1.5)
ax.axvline(0, color=INK, lw=1)
ax.set_yticks(ypos, [f"{short(c)}  ({money(g)})" for c, g in zip(sel.country, sel.gdp_pc_ppp)])
for yv, (v, l) in enumerate(zip(sel.residual, sel.ladder)):
    ax.text(v + (0.07 if v > 0 else -0.07) + (hc[yv] if v > 0 else -hc[yv]), yv, f"{v:+.2f}  (scores {l:.2f})", va="center",
            ha="left" if v > 0 else "right", fontsize=9.2, color=INK)
ax.set_xlim(-3.6, 2.6)
ax.axhline(11.5, color=GRID, lw=1)
ax.set_xlabel("Points above or below what GDP per person predicts (0–10 scale)")
ax.tick_params(axis="y", length=0)
frame(fig, "Happier, and unhappier, than their income predicts",
      f"Gap between each country's life satisfaction ({LATEST}) and the income line in Figure 1. The 12 furthest above and below. GDP per person\n"
      "in brackets. Grey whiskers: the survey's own 95% interval, so a gap much wider than the whisker is not sampling noise.",
      top=0.86, bottom=0.12, left=0.22, right=0.97)
save(fig, "money-happiness-over-and-under-performers-2025.svg",
     f"Countries furthest above the income line: {', '.join(short(c) for c in top.country.iloc[::-1][:5])}. Furthest below: "
     f"{', '.join(short(c) for c in bot.country[:5])}.")

# B. Did countries that got richer get happier? Change from 2009-11 to 2023-25
fig, ax = plt.subplots(figsize=(12.4, 7.2))
x = np.log2(ch.gdp_pc_ppp_end / ch.gdp_pc_ppp_start)
sz = 12 + 900 * np.sqrt(ch.population_end / 1.45e9)
ax.scatter(x, ch.d_ladder, s=sz, c=[RCOL.get(r, GREY) for r in ch.region], alpha=0.78, edgecolor="white", linewidth=1)
b = np.polyfit(x, ch.d_ladder, 1)
xx = np.linspace(x.min(), x.max(), 50)
ax.plot(xx, b[1] + b[0] * xx, color=INK, lw=1.6, ls="--")
ax.axhline(0, color=GREY, lw=1)
ax.axvline(0, color=GREY, lw=1)
ticks = [-30, 0, 25, 50, 100]
ax.xaxis.set_major_locator(FixedLocator([math.log2(1 + t / 100) for t in ticks]))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{(2 ** v - 1) * 100:+.0f}%"))
for name in ["China", "India", "Georgia", "Serbia", "Bulgaria", "Afghanistan", "Lebanon", "Ireland", "Bangladesh", "Ethiopia",
             "United States", "Jordan", "Botswana", "Malawi", "Viet Nam", "Kuwait", "Congo"]:
    r = ch[ch.country == name]
    if len(r):
        r = r.iloc[0]
        ax.annotate(short(name).replace("Viet Nam", "Vietnam"), (math.log2(r.gdp_pc_ppp_end / r.gdp_pc_ppp_start), r.d_ladder),
                    xytext=(7, 3), textcoords="offset points", fontsize=9.2, color=INK, fontweight=600)
ax.set_xlabel(f"Change in GDP per person, {S['first_window']} to {LATEST} (log scale)")
ax.set_ylabel("Change in life satisfaction (points)")
ax.text(0.99, 0.04, f"Dashed line: {S['change_slope']:+.2f} points per doubling\n(bootstrap 95% CI {S['change_slope_boot_ci'][0]:.2f} to "
        f"{S['change_slope_boot_ci'][1]:.2f}); R² = {S['change_r2']:.2f}", transform=ax.transAxes, ha="right", fontsize=9.5, color=MUTED)
frame(fig, "Countries that got richer mostly got happier, but income explains only a quarter of the change",
      f"Change in average life satisfaction against growth in GDP per person, {S['first_window']} to {LATEST}, {S['change_countries']} countries. "
      "Bubbles sized by population,\ncoloured by region as in Figure 1. Several fast growers, including India, Bangladesh and Ireland, got less satisfied.",
      top=0.83, bottom=0.17, left=0.08)
save(fig, "money-happiness-change-in-income-vs-change-in-happiness-2011-2025.svg",
     f"Scatter of {S['change_countries']} countries: change in GDP per person against change in life satisfaction since {S['first_window']}. "
     f"The fit rises about {S['change_slope']:.2f} points per doubling, with wide scatter: China, Georgia and Serbia gained a lot; "
     "India, Bangladesh and Ireland grew fast but became less satisfied; Afghanistan and Lebanon collapsed.")

# C. By growth quartile
fig, ax = plt.subplots(figsize=(10.5, 5.2))
lab = [f"{q.capitalize()}\n({a:+.0f}% to {b2:+.0f}%)" for q, a, b2 in zip(quart.growth_quartile, quart.min_growth_pct, quart.max_growth_pct)]
bars = ax.bar(lab, quart.median_d_ladder, color=[AMBER if v < 0 else BLUE for v in quart.median_d_ladder], width=0.56)
for i, (v, s_) in enumerate(zip(quart.median_d_ladder, quart.share_happier)):
    ax.text(i, v + (0.03 if v >= 0 else -0.03), f"{v:+.2f}\n{s_:.0%} got happier", ha="center", va="bottom" if v >= 0 else "top",
            fontsize=10, color=INK, fontweight=600)
ax.axhline(0, color=INK, lw=1)
ax.set_ylim(-0.3, 1.3)
ax.set_ylabel("Median change in life satisfaction")
ax.tick_params(axis="x", length=0)
frame(fig, "The fastest-growing quarter of countries gained about a point",
      f"Countries split into four equal groups by growth in GDP per person, {S['first_window']} to {LATEST} (range in brackets).",
      top=0.82, bottom=0.2, left=0.1)
save(fig, "money-happiness-change-by-growth-quartile-2011-2025.svg",
     "Median change in life satisfaction by quarter of GDP growth: " +
     ", ".join(f"{q} {v:+.2f}" for q, v in zip(quart.growth_quartile, quart.median_d_ladder)))

# D. What explains the differences between countries: Shapley shares of WHR's six factors
fz = factors.iloc[::-1]
fig, ax = plt.subplots(figsize=(10.5, 5.2))
ax.barh(fz.factor, fz.shapley_r2 * 100, color=[AMBER if f_ == "GDP per person" else BLUE for f_ in fz.factor], height=0.56)
for i, (v, sh) in enumerate(zip(fz.shapley_r2 * 100, fz.share_of_explained)):
    ax.text(v + 0.6, i, f"{v:.0f} pts  ({sh:.0%} of what the model explains)", va="center", fontsize=10, color=INK)
ax.set_xlim(0, 45)
ax.set_xlabel("Share of the differences between countries explained (percentage points of R²)")
ax.tick_params(axis="y", length=0)
frame(fig, f"Social support explains more of the gap between countries than income does",
      f"How much of the variation in life satisfaction across {S['factor_countries']} countries ({LATEST}) each World Happiness Report factor accounts for, "
      f"splitting shared\ncredit fairly (Shapley decomposition). Together the six explain {S['six_factor_r2']:.0%}; GDP alone, "
      f"{S['gdp_factor_r2']:.0%}. Income is tangled up with health and social support.",
      source="Source: World Happiness Report 2026, Data for Figure 2.1 (factor contributions to the 2023-2025 ladder). Analysis: truthwithdata.com",
      top=0.8, bottom=0.17, left=0.25, right=0.97)
save(fig, "money-happiness-what-explains-it-factors-2025.svg",
     "Shapley shares of explained variation: " + ", ".join(f"{f_} {v:.0%}" for f_, v in zip(factors.factor, factors.share_of_explained)))

# E. The income gradient is stable over time
fig, ax = plt.subplots(figsize=(10.5, 4.6))
xs = np.arange(len(byyear))
ax.fill_between(xs, byyear.slope_per_doubling - 1.96 * byyear.se, byyear.slope_per_doubling + 1.96 * byyear.se, color=BLUE, alpha=0.15, lw=0)
ax.plot(xs, byyear.slope_per_doubling, color=BLUE, lw=2, marker="o", ms=5)
ax.set_xticks(xs, [w.replace("-", "–\n") for w in byyear.window], fontsize=8.6)
ax.set_ylim(0, 0.8)
ax.set_ylabel("Points per doubling of income")
for i in [0, len(byyear) - 1]:
    ax.text(xs[i], byyear.slope_per_doubling.iloc[i] + 0.09, f"{byyear.slope_per_doubling.iloc[i]:.2f}", ha="center", fontsize=10, color=INK, fontweight=700)
frame(fig, "The money-happiness gradient has barely moved in 15 years",
      "Slope of life satisfaction on log2 GDP per person across countries, for each three-year window. Shaded: 95% confidence interval.",
      top=0.8, bottom=0.25, left=0.09)
save(fig, "money-happiness-slope-by-window-2011-2025.svg",
     f"The cross-country slope stays between {byyear.slope_per_doubling.min():.2f} and {byyear.slope_per_doubling.max():.2f} points per doubling of income in every window from 2009–2011 to 2023–2025.")
print("Charts written to", CH)
