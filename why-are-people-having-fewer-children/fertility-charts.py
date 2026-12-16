#!/usr/bin/env python3
"""Charts for 'Why are people having fewer children?' (Truth with Data, Dec 2026).

    python fertility-charts.py DATA_DIR CHART_DIR WORLD_TOPOJSON [LOGO_DARK_BG_PNG]

WORLD_TOPOJSON is countries-110m.json from the npm package world-atlas@2.0.2 (Natural Earth 1:110m, public domain);
its country ids are ISO 3166 numeric codes, the same as the UN's location codes.
Reads the tables written by fertility-analysis.py.
* The signature visual "Crossing the line" is plain SVG: (a) every country's fertility rate 1950-2024 as a thin line
  that turns blue the year it drops below 2.1, in a desktop and a mobile layout, and (b) a world map coloured by the
  decade each country crossed (Equal Earth projection). The legend sits under the map in the article's HTML.
* The poster (1080x1350) and share image (1200x630) are SVG converted to PNG with cairosvg.
* Supporting charts use matplotlib in the site's house style.
"""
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

D, CH, TOPO = sys.argv[1], sys.argv[2], sys.argv[3]
LOGO_DARK = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(CH, exist_ok=True)
esc = html.escape
INK, MUTED, GRID, BLUE, AMBER, GREY = "#0f172a", "#64748b", "#e2e8f0", "#2563eb", "#d97706", "#94a3b8"
FONT = "Inter, Segoe UI, Arial, sans-serif"
S = json.load(open(os.path.join(D, "fertility-summary.json")))
tfr = pd.read_csv(os.path.join(D, "fertility-wpp-tfr-by-country-1950-2100.csv"))
cross = pd.read_csv(os.path.join(D, "fertility-crossing-year-by-country.csv"))
regions = pd.read_csv(os.path.join(D, "fertility-wpp-tfr-regions-1950-2100.csv"), index_col=0)
OBS = [str(y) for y in range(1950, 2025)]

# Ordinal blue ramp for the crossing decade (earliest = strongest), validated light and dark steps;
# orange for "not yet", grey for "back above" and no data.
BANDS = ["Before 1970", "1970s", "1980s", "1990s", "2000s", "2010s", "2020–2024",
         "Not yet: projected by 2050", "Not yet: not before 2050", "Crossed, now back above"]
COL_L = dict(zip(BANDS, ["#0e3d7e", "#1757ac", "#2370cd", "#257de0", "#338ced", "#6aabf1", "#9dc8f7",
                         "#f8b26a", "#d9600b", "#cbd5e1"]))
COL_D = dict(zip(BANDS, ["#cce3fd", "#9dc8f7", "#6aabf1", "#519ced", "#338ced", "#2370cd", "#1b64be",
                         "#f8b26a", "#ef7a2a", "#475569"]))
SHORTB = {"Not yet: projected by 2050": "Not yet, but by 2050", "Not yet: not before 2050": "Not before 2050",
          "Crossed, now back above": "Crossed, back above"}
SHORT = {"Republic of Korea": "South Korea", "United Kingdom": "UK", "United States of America": "US",
         "China, Hong Kong SAR": "Hong Kong", "China, Taiwan Province of China": "Taiwan", "Russian Federation": "Russia",
         "Iran (Islamic Republic of)": "Iran", "Democratic Republic of the Congo": "DR Congo", "Türkiye": "Turkey",
         "Viet Nam": "Vietnam"}
short = lambda c: SHORT.get(c, c)  # noqa: E731


def halo_text(x, y, txt, fs, fill, halo, weight=700, anchor="start", sw=4):
    common = f'x="{x:.0f}" y="{y:.0f}" font-size="{fs}" font-weight="{weight}" text-anchor="{anchor}"'
    return (f'<text {common} fill="{halo}" stroke="{halo}" stroke-width="{sw}" stroke-linejoin="round" aria-hidden="true">{esc(txt)}</text>'
            f'<text {common} fill="{fill}">{esc(txt)}</text>')
cx_ = cross.set_index("iso3")


def logo_tag(path, x, y, w):
    if not (path and os.path.exists(path)):
        return f'<text x="{x}" y="{y + 30}" font-size="22" font-weight="800" fill="#ffffff">Truth with Data</text>'
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    h = int(im.height * w * 2 / im.width)
    im = im.resize((int(w * 2), h), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return f'<image x="{x}" y="{y}" width="{w}" height="{h / 2:.0f}" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>'


# ---------------------------------------------------------------------------------------------------------------
# Panel A: every country's line, 1950-2024
def halo_col(dark):
    return "#0f172a" if dark else "#ffffff"


class LScale:
    def __init__(self, x0, x1, y0, y1, ymax=8.6):
        self.x0, self.x1, self.y0, self.y1, self.ymax = x0, x1, y0, y1, ymax

    def x(self, yr):
        return self.x0 + (yr - 1950) / (2024 - 1950) * (self.x1 - self.x0)

    def y(self, v):
        return self.y1 - min(v, self.ymax) / self.ymax * (self.y1 - self.y0)


HL = {"KOR": ("South Korea", 0, 6), "IND": ("India", 0, 1), "GBR": ("UK", 0, 3), "NGA": ("Nigeria", 0, 0), "CHN": ("China", 0, -4)}


def lines_panel(sc, dark=False, step=2, fs=12, label_fs=13, world_lw=3.0, show_hl=True):
    cols = COL_D if dark else COL_L
    pre = "#334155" if dark else "#cbd5e1"
    o = []
    g, t = ("#1e293b", "#94a3b8") if dark else (GRID, MUTED)
    for v in range(0, 9):
        y = sc.y(v)
        o.append(f'<line x1="{sc.x0}" x2="{sc.x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{g}" stroke-width="1"/>')
        o.append(f'<text x="{sc.x0 - 8}" y="{y + fs * 0.35:.1f}" font-size="{fs}" fill="{t}" text-anchor="end">{v}</text>')
    for yr in range(1950, 2025, 10):
        o.append(f'<text x="{sc.x(yr):.1f}" y="{sc.y1 + fs + 8}" font-size="{fs}" fill="{t}" text-anchor="middle">{yr}</text>')
    o.append(f'<text x="{sc.x(2024):.1f}" y="{sc.y1 + fs + 8}" font-size="{fs}" fill="{t}" text-anchor="middle"> 2024</text>' if False else "")
    o.append('<g class="cl-lines" fill="none" stroke-linejoin="round" stroke-linecap="round">')
    years = list(range(1950, 2025, step))
    if years[-1] != 2024:
        years.append(2024)
    for _, r in tfr.iterrows():
        if r.iso3 not in cx_.index:
            continue
        c = cx_.loc[r.iso3]
        cy = c.crossing_year if c.status_2024 == "below" else None
        pts_pre, pts_post = [], []
        for yr in years:
            v = r[str(yr)]
            p = f"{sc.x(yr):.0f},{sc.y(v):.0f}"
            if cy and yr >= cy:
                pts_post.append(p)
            else:
                pts_pre.append(p)
        if cy:   # join the two halves exactly at the crossing year
            jp = f"{sc.x(cy):.0f},{sc.y(r[str(int(cy))]):.0f}"
            pts_pre.append(jp)
            pts_post.insert(0, jp)
        tip = (f"{r.country}: {r['1950']:.2f} children per woman in 1950, {r['2024']:.2f} in 2024"
               + (f"; below 2.1 since {int(cy)}" if cy else ("; crossed, then rose again" if c.status_2024 == "back above" else "; still above 2.1")))
        col = cols[c.band]
        o.append(f'<g data-iso="{r.iso3}"><title>{esc(tip)}</title>')
        if len(pts_pre) > 1:
            o.append(f'<polyline points="{" ".join(pts_pre)}" stroke="{pre if cy else cols[c.band] if not dark else cols[c.band]}" '
                     f'stroke-width="1" opacity="{0.9 if cy else 0.55}"/>')
        if len(pts_post) > 1:
            o.append(f'<polyline points="{" ".join(pts_post)}" stroke="{col}" stroke-width="1.1" opacity="0.75"/>')
        o.append('</g>')
    o.append('</g>')
    # Replacement line
    yr_ = sc.y(2.1)
    o.append(f'<line x1="{sc.x0}" x2="{sc.x1}" y1="{yr_:.1f}" y2="{yr_:.1f}" stroke="{"#fbbf24" if dark else INK}" stroke-width="2" stroke-dasharray="7 5"/>')
    kc = "#fbbf24" if dark else INK          # key for the dashed line, above the plot's top-right corner
    kx = sc.x1 - (150 if sc.x1 - sc.x0 < 500 else 250) * label_fs / 13
    o.append(f'<line x1="{kx:.0f}" x2="{kx + 26:.0f}" y1="{sc.y0 - 12 - label_fs * 0.35:.0f}" y2="{sc.y0 - 12 - label_fs * 0.35:.0f}" stroke="{kc}" stroke-width="2" stroke-dasharray="7 5"/>')
    o.append(f'<text x="{kx + 32:.0f}" y="{sc.y0 - 12:.0f}" font-size="{label_fs}" font-weight="700" fill="{kc}">'
             f'{"Replacement level 2.1" if sc.x1 - sc.x0 < 500 else "Replacement level: 2.1 children per woman"}</text>')
    # World line
    wv = regions.loc["World"]
    pts = " ".join(f"{sc.x(y):.1f},{sc.y(wv[str(y)]):.1f}" for y in range(1950, 2025))
    halo = "#0f172a" if dark else "#ffffff"
    wcol = "#ffffff" if dark else INK
    o.append(f'<polyline points="{pts}" fill="none" stroke="{halo}" stroke-width="{world_lw + 3}" stroke-linejoin="round"/>')
    o.append(f'<polyline points="{pts}" fill="none" stroke="{wcol}" stroke-width="{world_lw}" stroke-linejoin="round"><title>World: '
             f'{wv["1950"]:.2f} in 1950, peak {S["world"]["peak_tfr"]:.2f} in {S["world"]["peak_year"]}, {wv["2024"]:.2f} in 2024</title></polyline>')
    ends = [(sc.y(wv["2024"]), f'World {wv["2024"]:.2f}', 800)]
    if show_hl:
        for iso, (name, dx, dy) in HL.items():
            r = tfr[tfr.iso3 == iso].iloc[0]
            pts = " ".join(f"{sc.x(y):.1f},{sc.y(r[str(y)]):.1f}" for y in range(1950, 2025))
            o.append(f'<polyline points="{pts}" fill="none" stroke="{halo}" stroke-width="4.2" stroke-linejoin="round"/>')
            c = cx_.loc[iso]
            o.append(f'<polyline points="{pts}" fill="none" stroke="{COL_D[c.band] if dark else COL_L[c.band]}" stroke-width="2.2" stroke-linejoin="round"/>')
            ex, ey = sc.x(2024), sc.y(r["2024"])
            ends.append((ey, f'{name} {r["2024"]:.2f}', 700))
            if not pd.isna(c.crossing_year):
                cy = int(c.crossing_year)
                o.append(f'<circle cx="{sc.x(cy):.1f}" cy="{sc.y(r[str(cy)]):.1f}" r="4.5" fill="{wcol}" stroke="{halo}" stroke-width="1.5"/>')
    # end labels, pushed apart so they never overlap
    ends.sort()
    gap = label_fs + 3
    ys = [e[0] for e in ends]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    for (y0_, txt, wt), yy in zip(ends, ys):
        o.append(halo_text(sc.x(2024) + 6, yy + label_fs * 0.35, txt, label_fs, wcol, halo, weight=wt))
    return o


# ---------------------------------------------------------------------------------------------------------------
# Panel B: world map, Equal Earth projection
topo = json.load(open(TOPO))
tf = topo["transform"]
ARCS = []
for arc in topo["arcs"]:
    x = y = 0
    pts = []
    for dx, dy in arc:
        x += dx
        y += dy
        pts.append((x * tf["scale"][0] + tf["translate"][0], y * tf["scale"][1] + tf["translate"][1]))
    ARCS.append(pts)


def ring(idx):
    out = []
    for i in idx:
        a = ARCS[i] if i >= 0 else ARCS[~i][::-1]
        out.extend(a if not out else a[1:])
    return out


A1, A2, A3, A4, MM = 1.340264, -0.081106, 0.000893, 0.003796, math.sqrt(3) / 2


def ee(lon, lat):
    lam, phi = math.radians(lon), math.radians(lat)
    th = math.asin(MM * math.sin(phi))
    t2, t6 = th * th, th ** 6
    x = lam * math.cos(th) / (MM * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, y


XMAX = ee(180, 0)[0]
YMAX = ee(0, 90)[1]


def map_paths(x0, y0, w, dark=False, prec=1, stroke=None):
    """Country paths scaled to width w, top-left (x0, y0). Antarctica dropped; map spans latitudes 84N to 56S."""
    cols = COL_D if dark else COL_L
    ytop, ybot = ee(0, 84)[1], ee(0, -56)[1]
    k = w / (2 * XMAX)
    h = (ytop - ybot) * k
    o = []
    stroke = stroke or ("#0f172a" if dark else "#ffffff")
    for geo in topo["objects"]["countries"]["geometries"]:
        gid = geo.get("id")
        if gid == "010":
            continue
        polys = geo["arcs"] if geo["type"] == "MultiPolygon" else [geo["arcs"]] if geo["type"] == "Polygon" else []
        dstr = []
        for poly in polys:
            for rg in poly:
                rr = ring(rg)
                if any(abs(a[0] - b_[0]) > 180 for a, b_ in zip(rr, rr[1:])):   # crosses the antimeridian: fold onto the edge
                    rr = [(min(lo + 360 if lo < 0 else lo, 180), la) for lo, la in rr]
                pts = [ee(lo, max(min(la, 89.9), -89.9)) for lo, la in rr]
                pp = [(x0 + (px + XMAX) * k, y0 + (ytop - py) * k) for px, py in pts]
                seg, last = [], None
                for px, py in pp:
                    s = f"{px:.{prec}f},{py:.{prec}f}"
                    if s != last:
                        seg.append(s)
                    last = s
                if len(seg) > 2:
                    dstr.append("M" + "L".join(seg) + "Z")
        if not dstr:
            continue
        code = int(gid) if gid else None
        row = cross[cross.un_code == code]
        name = geo.get("properties", {}).get("name", "")
        if len(row):
            r = row.iloc[0]
            fill = cols[r.band]
            if r.status_2024 == "below":
                tip = f"{r.country}: below 2.1 since {int(r.crossing_year)}; {r.tfr_2024:.2f} children per woman in 2024"
            elif r.status_2024 == "back above":
                tip = f"{r.country}: fell below 2.1 in {int(r.crossing_year)}, back to {r.tfr_2024:.2f} in 2024"
            else:
                p = r.projected_crossing_year
                tip = (f"{r.country}: {r.tfr_2024:.2f} children per woman in 2024; " +
                       (f"UN projects below 2.1 from {int(p)}" if not pd.isna(p) else "UN projects it stays above 2.1 to 2100"))
            iso = r.iso3
        else:
            fill, tip, iso = ("#334155" if dark else "#e2e8f0"), f"{name}: no separate UN estimate", ""
        o.append(f'<path data-iso="{iso}" d="{"".join(dstr)}" fill="{fill}" stroke="{stroke}" stroke-width="0.5"><title>{esc(tip)}</title></path>')
    return o, h


def legend_svg(x, y, fs, per_row, colw, dark=False, rowh=None):
    cols = COL_D if dark else COL_L
    rowh = rowh or fs + 12
    o = []
    for i, b in enumerate(BANDS):
        cx = x + (i % per_row) * colw
        cy = y + (i // per_row) * rowh
        o.append(f'<rect x="{cx}" y="{cy - fs * 0.85:.1f}" width="{fs * 1.2:.0f}" height="{fs * 0.95:.0f}" rx="2" fill="{cols[b]}"/>')
        o.append(f'<text x="{cx + fs * 1.6:.0f}" y="{cy}" font-size="{fs}" fill="{"#cbd5e1" if dark else "#334155"}">{esc(SHORTB.get(b, b))}</text>')
    return o


N_BELOW, N_ALL = S["countries_below_2024"], S["countries_total"]
SHARE = S["share_pop_below_2024"]


def signature_lines(mobile=False):
    if mobile:
        W, H = 420, 590
        sc = LScale(34, 312, 182, 525)
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="cl-tm cl-dm" font-family="{FONT}">']
        tid, did = "cl-tm", "cl-dm"
    else:
        W, H = 1000, 560
        sc = LScale(60, 880, 172, 506)
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="cl-t cl-d" font-family="{FONT}">']
        tid, did = "cl-t", "cl-d"
    o.append(f'<title id="{tid}">Crossing the line: {N_BELOW} of {N_ALL} countries now have fewer than 2.1 children per woman</title>')
    o.append(f'<desc id="{did}">Line chart of the total fertility rate of every country and territory from 1950 to 2024. Each line is grey while the '
             f'country is above the replacement level of 2.1 children per woman and turns blue from the year it falls below, darker for earlier '
             f'crossings. The world average fell from {S["world"]["tfr_1950"]:.2f} in 1950 to {S["world"]["tfr_2024"]:.2f} in 2024. '
             f'{N_BELOW} countries, home to {SHARE:.0%} of the world population, are now below 2.1. South Korea is lowest of the large countries at '
             f'{S["selected"]["South Korea"]["tfr_2024"]:.2f}; India crossed in {S["selected"]["India"]["crossing_year"]}; Nigeria is still at '
             f'{S["selected"]["Nigeria"]["tfr_2024"]:.2f}.</desc>')
    o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    if mobile:
        o += [f'<text x="16" y="34" font-size="12" font-weight="700" fill="{BLUE}" letter-spacing="1.5">CROSSING THE LINE · 1950–2024</text>',
              f'<text x="16" y="62" font-size="21" font-weight="800" fill="{INK}">{N_BELOW} of {N_ALL} countries are</text>',
              f'<text x="16" y="87" font-size="21" font-weight="800" fill="{INK}">now below 2.1 children</text>',
              f'<text x="16" y="110" font-size="12" fill="{MUTED}">Each line is a country: grey, then blue once below 2.1</text>',
              f'<text x="16" y="125" font-size="12" fill="{MUTED}">(darker = earlier). Orange: still above. The {N_BELOW} below</text>',
              f'<text x="16" y="140" font-size="12" fill="{MUTED}">are home to {SHARE:.0%} of the world’s people.</text>']
        o += lines_panel(sc, step=3, fs=10.5, label_fs=10.5, world_lw=2.6)
        o.append(f'<text x="{sc.x0 - 8}" y="{sc.y0 - 8}" font-size="10.5" fill="{MUTED}">Children per woman ↑</text>')
        o.append(f'<text x="16" y="567" font-size="9.5" fill="{MUTED}">Source: UN World Population Prospects 2024 (2024 = UN</text>')
        o.append(f'<text x="16" y="580" font-size="9.5" fill="{MUTED}">estimate). Analysis: Truth with Data, truthwithdata.com</text>')
    else:
        o += [f'<text x="24" y="38" font-size="14" font-weight="700" fill="{BLUE}" letter-spacing="2">CROSSING THE LINE · EVERY COUNTRY, 1950–2024</text>',
              f'<text x="24" y="74" font-size="29" font-weight="800" fill="{INK}">{N_BELOW} of {N_ALL} countries are now below 2.1 children per woman</text>',
              f'<text x="24" y="102" font-size="15" fill="{MUTED}">Each line is a country or territory. Grey while above the replacement level, then blue from the year it drops '
              f'below (darker = earlier).</text>',
              f'<text x="24" y="122" font-size="15" fill="{MUTED}">Orange: still above 2.1. The {N_BELOW} below are home to {SHARE:.0%} of the world’s people. World average '
              f'{S["world"]["tfr_2024"]:.2f}, down from {S["world"]["peak_tfr"]:.2f} in {S["world"]["peak_year"]}.</text>']
        o += lines_panel(sc, step=2)
        o.append(f'<text x="{sc.x0 - 8}" y="{sc.y0 - 10}" font-size="12" fill="{MUTED}" dx="-30">Children per woman (total fertility rate) ↑</text>')
        o.append(f'<text x="24" y="548" font-size="11" fill="{MUTED}">Source: UN DESA, World Population Prospects 2024, medium variant (estimates to 2023; 2024 = first projection year). '
                 f'Analysis: Truth with Data, truthwithdata.com</text>')
    o.append('</svg>')
    return "\n".join(o)


def signature_map():
    W = 1000
    paths, h = map_paths(0, 6, W, prec=0)
    H = int(h + 12)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="cm-t cm-d" font-family="{FONT}">',
         '<title id="cm-t">The year each country fell below 2.1 children per woman</title>',
         f'<desc id="cm-d">World map. Countries are coloured blue by the decade their fertility rate fell below 2.1 for the first time after its '
         f'1950-2024 peak, darker for earlier: most of Europe, North America, Japan and Australia in the 1970s or before; China and Brazil in '
         f'the 1990s and 2000s; India in 2020. Countries still above 2.1 are orange: light orange if the UN projects them to cross by 2050, '
         f'dark orange if not, which is most of sub-Saharan Africa plus Pakistan and Afghanistan.</desc>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    o += paths
    o.append('</svg>')
    return "\n".join(o)


sig_l = signature_lines()
sig_m = signature_lines(mobile=True)
sig_map = signature_map()
open(os.path.join(CH, "fertility-crossing-the-line-lines.svg"), "w").write(sig_l)
open(os.path.join(CH, "fertility-crossing-the-line-lines-mobile.svg"), "w").write(sig_m)
open(os.path.join(CH, "fertility-crossing-the-line-map.svg"), "w").write(sig_map)


# ---------------------------------------------------------------------------------------------------------------
# Poster 1080x1350 and share image 1200x630 (dark)
def poster():
    W, H = 1080, 1350
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#0f172a"/>',
         '<text x="60" y="84" font-size="22" font-weight="700" fill="#93c5fd" letter-spacing="3">CROSSING THE LINE · 1950–2024</text>',
         f'<text x="60" y="150" font-size="58" font-weight="800" fill="#ffffff">{N_BELOW} of {N_ALL} countries</text>',
         '<text x="60" y="214" font-size="58" font-weight="800" fill="#ffffff">now have fewer than</text>',
         '<text x="60" y="278" font-size="58" font-weight="800" fill="#fbbf24">2.1 children per woman</text>',
         f'<text x="60" y="324" font-size="23" fill="#cbd5e1">Home to {SHARE:.0%} of the world’s people. The level needed to replace each generation is 2.1.</text>']
    sc = LScale(100, 860, 392, 700)
    o += lines_panel(sc, dark=True, step=2, fs=16, label_fs=17, world_lw=3.4)
    paths, h = map_paths(90, 752, 900, dark=True, prec=1)
    o += paths
    o.append(f'<text x="60" y="{752 + h + 30:.0f}" font-size="17" font-weight="700" fill="#ffffff">The decade each country fell below 2.1</text>')
    o += legend_svg(60, 752 + h + 62, 15, 5, 196, dark=True, rowh=28)
    o.append(f'<line x1="60" x2="{W - 60}" y1="1262" y2="1262" stroke="#334155"/>')
    o.append('<text x="60" y="1292" font-size="15" fill="#94a3b8">Crossing = first year below 2.1 after the country’s post-1950 peak.</text>')
    o.append('<text x="60" y="1316" font-size="15" fill="#94a3b8">Source: UN World Population Prospects 2024. Analysis: truthwithdata.com</text>')
    o.append(logo_tag(LOGO_DARK, W - 60 - 130, 1276, 130))
    o.append('</svg>')
    return "\n".join(o)


def og():
    W, H = 1200, 630
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#0f172a"/>',
         '<text x="56" y="92" font-size="20" font-weight="700" fill="#93c5fd" letter-spacing="3">CROSSING THE LINE</text>',
         '<text x="56" y="160" font-size="50" font-weight="800" fill="#ffffff">Why are people</text>',
         '<text x="56" y="220" font-size="50" font-weight="800" fill="#ffffff">having fewer</text>',
         '<text x="56" y="280" font-size="50" font-weight="800" fill="#ffffff">children?</text>',
         f'<text x="56" y="350" font-size="46" font-weight="800" fill="#fbbf24">{N_BELOW} of {N_ALL}</text>',
         '<text x="56" y="386" font-size="21" fill="#cbd5e1">countries are below 2.1 children</text>',
         f'<text x="56" y="414" font-size="21" fill="#cbd5e1">per woman: {SHARE:.0%} of humanity.</text>']
    sc = LScale(560, 1100, 74, 330)
    o += lines_panel(sc, dark=True, step=3, fs=12, label_fs=13, world_lw=2.6, show_hl=False)
    paths, h = map_paths(540, 360, 620, dark=True, prec=1)
    o += paths
    o.append(logo_tag(LOGO_DARK, 56, 470, 150))
    o.append(f'<text x="{W - 40}" y="612" font-size="14" fill="#94a3b8" text-anchor="end">Data: UN World Population Prospects 2024 · truthwithdata.com</text>')
    o.append('</svg>')
    return "\n".join(o)


open(os.path.join(CH, "fertility-poster-1080x1350.svg"), "w").write(poster())
open(os.path.join(CH, "fertility-og.svg"), "w").write(og())
import cairosvg  # noqa: E402
cairosvg.svg2png(url=os.path.join(CH, "fertility-og.svg"), write_to=os.path.join(CH, "fertility-og-1200x630.png"), output_width=1200, output_height=630)
cairosvg.svg2png(url=os.path.join(CH, "fertility-poster-1080x1350.svg"), write_to=os.path.join(CH, "fertility-poster-1080x1350.png"),
                 output_width=1080, output_height=1350)
for n in ["fertility-og.svg", "fertility-poster-1080x1350.svg"]:
    os.remove(os.path.join(CH, n))

# ---------------------------------------------------------------------------------------------------------------
# Supporting charts (matplotlib)
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "svg.fonttype": "none", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "axes.labelsize": 11, "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 10,
    "ytick.labelsize": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "svg.hashsalt": "truthwithdata"})
SRC_UN = "Source: UN DESA, World Population Prospects 2024, medium variant. Analysis: truthwithdata.com"


def frame(fig, title, subtitle, source=SRC_UN, top=0.8, bottom=0.15, left=0.08, right=0.97):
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


# A. Selected countries 1950-2100, projections dashed
sel = pd.read_csv(os.path.join(D, "fertility-selected-countries-1950-2100.csv"))
CAT = {"World": INK, "Nigeria": "#f47230", "India": "#00a888", "United Kingdom": "#257de0", "Japan": "#e24d8b", "South Korea": "#6a4ce2"}
fig, ax = plt.subplots(figsize=(12.4, 6.6))
ends = []
for name, col in CAT.items():
    s_ = sel[sel.name == name]
    e, p = s_[s_.year <= 2023], s_[s_.year >= 2023]
    lw = 2.8 if name == "World" else 2.2
    ax.plot(e.year, e.tfr, color=col, lw=lw)
    ax.plot(p.year, p.tfr, color=col, lw=lw, ls=(0, (4, 3)), alpha=0.9)
    ends.append([s_[s_.year == 2100].tfr.iloc[0], {"United Kingdom": "UK"}.get(name, name)])
ends.sort()
ys = [e[0] for e in ends]
for i in range(1, len(ys)):
    ys[i] = max(ys[i], ys[i - 1] + 0.2)
for (v, lab), yy in zip(ends, ys):
    ax.text(2102, yy, f"{lab} {v:.2f}", color=INK, fontsize=9.6, va="center", fontweight=600)
ax.axhline(2.1, color=INK, lw=1, ls=":")
ax.text(1951, 2.17, "Replacement level 2.1", fontsize=9.5, color=INK)
ax.axvspan(2023.5, 2100, color="#f1f5f9", zorder=0)
ax.text(2026, 6.9, "UN projection (medium variant)", fontsize=9.5, color=MUTED)
ax.set_xlim(1950, 2100)
ax.set_ylim(0, 7.6)
ax.set_ylabel("Children per woman")
frame(fig, "Almost everywhere is heading below 2.1, at very different speeds",
      "Total fertility rate, 1950–2023 (solid) and UN projections to 2100 (dashed); 2100 value labelled. South Korea fell from 6.06 to 0.73;\n"
      "India crossed 2.1 in 2020; Nigeria is still above 4. The UN assumes very low rates drift back up a little, which is uncertain.", top=0.82, bottom=0.1, left=0.07, right=0.86)
save(fig, "fertility-selected-countries-1950-2100.svg",
     "Fertility rates 1950 to 2100 for the world, Nigeria, India, the UK, Japan and South Korea. All fall; South Korea lowest at 0.73 "
     "in 2024; Nigeria still 4.38; the world 2.25, projected to reach 2.1 around 2050.")

# B. Income and fertility
cc = pd.read_csv(os.path.join(D, "fertility-correlates-by-country-2023.csv")).dropna(subset=["gdp_pc_ppp"])
cc["wb_region"] = cc.wb_region.str.strip()
RC = {"Sub-Saharan Africa": "#f47230", "South Asia": "#ee7fac", "Middle East, North Africa, Afghanistan & Pakistan": "#f2a600",
      "East Asia & Pacific": "#00b894", "Latin America & Caribbean": "#008a17", "Europe & Central Asia": "#257de0", "North America": "#6a4ce2"}
RS = {"Middle East, North Africa, Afghanistan & Pakistan": "Middle East & N. Africa*"}
fig, ax = plt.subplots(figsize=(12.4, 7.0))
sz = 14 + 900 * np.sqrt(cc.population_2024_thousands / 1.45e6)
ax.scatter(np.log2(cc.gdp_pc_ppp), cc.tfr_2023, s=sz, c=[RC.get(r, GREY) for r in cc.wb_region], alpha=0.8, edgecolor="white", lw=1)
bands = pd.read_csv(os.path.join(D, "fertility-by-income-band-2023.csv"))
edges = [(800, 5000), (5000, 20000), (20000, 40000), (40000, 150000)]
for (lo, hi), r in zip(edges, bands.itertuples()):
    ax.hlines(r.median_tfr, np.log2(lo), np.log2(hi), color=INK, lw=2)
    ax.text(np.log2(math.sqrt(lo * hi)), r.median_tfr + 0.2, f"median {r.median_tfr:.2f}", ha="center", fontsize=9.3, color=INK, fontweight=600,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.5))
ax.axhline(2.1, color=INK, lw=1, ls=":")
for v in [5000, 20000, 40000]:
    ax.axvline(np.log2(v), color=GRID, lw=1)
ticks = [1000, 2000, 5000, 10000, 20000, 40000, 100000]
ax.set_xticks([np.log2(t) for t in ticks], [f"${t // 1000}k" for t in ticks])
for name in ["Niger", "Nigeria", "India", "China", "Republic of Korea", "United States", "Israel", "Japan", "United Kingdom", "Kazakhstan",
             "Pakistan", "Brazil", "Italy", "Saudi Arabia"]:
    r = cc[cc.country == name]
    if len(r):
        r = r.iloc[0]
        ax.annotate(short(name), (np.log2(r.gdp_pc_ppp), r.tfr_2023), xytext=(6, 4), textcoords="offset points", fontsize=9.2, color=INK, fontweight=600)
ax.set_xlabel("GDP per person, PPP, latest year 2019–2024 (log scale)")
ax.set_ylabel("Children per woman, 2023")
hb = S["income_bands"]["$40,000 and over"]
ax.text(0.99, 0.95, f"Above $40,000: slope {hb['slope_per_doubling']:+.2f} per doubling\n(95% CI {hb['boot_ci_low']:+.2f} to {hb['boot_ci_high']:+.2f}): "
        f"no relationship", transform=ax.transAxes, ha="right", va="top", fontsize=9.8, color=INK)
handles = [plt.Line2D([], [], marker="o", ls="", color=c, ms=8, label=RS.get(k, k)) for k, c in RC.items()]
ax.legend(handles=handles, loc="upper center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.45, -0.12))
frame(fig, "Richer countries have fewer children, until about $20,000. After that, income stops mattering",
      f"Total fertility rate in 2023 against GDP per person for {S['income_countries']} countries with 1 million+ people. Bubbles sized by population. "
      f"Across all of them each doubling of\nincome goes with {S['income_slope_per_doubling']:+.2f} children (R² {S['income_r2']:.2f}); "
      "black bars show the median in each income band.",
      source="Sources: UN World Population Prospects 2024; World Bank WDI, GDP per capita PPP (constant 2021 $), updated 11 Nov 2026. "
             "*Incl. Afghanistan & Pakistan. Analysis: truthwithdata.com",
      top=0.84, bottom=0.23, left=0.07)
save(fig, "fertility-income-vs-children-2023.svg",
     f"Scatter of {S['income_countries']} countries: fertility falls steeply with income up to about $20,000 per person (median 4.14 children under $5,000, "
     f"2.42 at $5,000 to $20,000) then flattens: median 1.50 at $20,000 to $40,000 and 1.44 above $40,000, with no slope among the richest.")

# C. England and Wales: births per woman by mother's age, 1990, 2010, 2025
uk = pd.read_csv(os.path.join(D, "fertility-england-wales-annual-1938-2025.csv"))
ag = ["asfr_under20", "asfr_20_24", "asfr_25_29", "asfr_30_34", "asfr_35_39", "asfr_40plus"]
labs = ["Under 20", "20–24", "25–29", "30–34", "35–39", "40+"]
fig, ax = plt.subplots(figsize=(11.5, 5.4))
yrs, cols3 = [1990, 2010, 2025], ["#9dc8f7", "#338ced", "#0e3d7e"]
xs = np.arange(len(ag))
for i, (yy, cl) in enumerate(zip(yrs, cols3)):
    r = uk[uk.year == yy].iloc[0]
    v = [r[a] for a in ag]
    ax.bar(xs + (i - 1) * 0.26, v, width=0.24, color=cl, label=str(yy))
    for x_, vv in zip(xs + (i - 1) * 0.26, v):
        ax.text(x_, vv + 1.5, f"{vv:.0f}", ha="center", fontsize=8.6, color=INK)
ax.set_xticks(xs, labs)
ax.set_ylabel("Births per 1,000 women in the age group")
ax.legend(frameon=False, loc="upper right")
ax.tick_params(axis="x", length=0)
frame(fig, "In England and Wales, births before 30 have halved since 2010; after 30 they have barely moved",
      f"Age-specific fertility rates. Births per woman before 30 fell from {S['ew_births_per_woman_under30']['2010']:.2f} in 2010 to "
      f"{S['ew_births_per_woman_under30']['2025']:.2f} in 2025; from 30 on, from {S['ew_births_per_woman_30plus']['2010']:.2f} to "
      f"{S['ew_births_per_woman_30plus']['2025']:.2f}.",
      source="Source: ONS, Births in England and Wales: 2025 (birth registrations, Table 10), released 8 September 2026. Analysis: truthwithdata.com",
      top=0.83, bottom=0.12, left=0.08)
save(fig, "fertility-england-wales-births-by-age-1990-2025.svg",
     "Births per 1,000 women by age group in England and Wales, 1990, 2010 and 2025. Rates under 30 fell sharply (20 to 24: 74 in 2010 to 35 in 2025); "
     "30 to 34 fell from 112 to 94; 35 and over stayed level.")

# D. Postponed or forgone: children by age for cohorts
coh = pd.read_csv(os.path.join(D, "fertility-england-wales-cohorts-1920-2034.csv"))
ages = [25, 30, 35, 40, 45]
fig, ax = plt.subplots(figsize=(11.5, 5.8))
CC = {1953: "#94a3b8", 1965: "#6aabf1", 1979: "#2370cd", 1990: "#0e3d7e", 2000: "#d9600b"}
lab_y = []
for c, col in CC.items():
    r = coh[coh.cohort == c].iloc[0]
    v = [r.children_by_25, r.children_by_30, r.children_by_35, r.children_by_40, r.completed_family_size]
    obs_upto = {1953: 45, 1965: 45, 1979: 45, 1990: 35, 2000: 25}[c]
    oi = [a for a in ages if a <= obs_upto]
    ax.plot(oi, v[:len(oi)], color=col, lw=2.4, marker="o", ms=6)
    if len(oi) < len(ages):
        ax.plot(ages[len(oi) - 1:], v[len(oi) - 1:], color=col, lw=2.2, ls=(0, (4, 3)), marker="o", ms=5, mfc="white")
    lab_y.append([v[-1], f"Born {c}: {v[-1]:.2f}"])
lab_y.sort()
ys = [e[0] for e in lab_y]
for i in range(1, len(ys)):
    ys[i] = max(ys[i], ys[i - 1] + 0.075)
for (v, t), yy in zip(lab_y, ys):
    ax.text(45.6, yy, t, va="center", fontsize=9.8, color=INK, fontweight=600)
ax.set_ylim(0.2, 2.25)
ax.set_xticks(ages, ["by 25", "by 30", "by 35", "by 40", "by 45\n(completed)"])
ax.set_xlim(24, 50)
ax.set_ylabel("Average children per woman")
ax.axhline(2.1, color=INK, lw=1, ls=":")
frame(fig, "Women born in 1979 caught up after 30. The ONS does not expect younger women to",
      "Average number of children by age, England and Wales, for women born in different years. Solid: observed; dashed: ONS projection.\n"
      f"Women born in 1979 had {S['cohort']['1979']['children_by_30']:.2f} child by 30 (1953-born: {S['cohort']['1953']['children_by_30']:.2f}) "
      f"but {S['cohort']['1979']['completed_family_size']:.2f} by 45, making up {S['cohort']['1979']['share_of_gap_at_30_made_up']:.0%} of the gap.",
      source="Source: ONS, Fertility for those born in different years, England and Wales: 2024 (Table 1b), released 10 June 2026. Analysis: truthwithdata.com",
      top=0.78, bottom=0.15, left=0.08, right=0.86)
save(fig, "fertility-england-wales-postponed-or-forgone.svg",
     "Children by age 25, 30, 35, 40 and 45 for women born in 1953, 1965, 1979, 1990 and 2000. The 1979 cohort had 1.00 by 30 but 1.95 by 45; "
     "the ONS projects 1.79 for women born in 1990 and 1.51 for those born in 2000.")

# E. India: NFHS-3 to NFHS-5 by state
ind = pd.read_csv(os.path.join(D, "fertility-india-states-nfhs-1992-2021.csv"))
ind = ind[(ind.state != "All India") & ind.nfhs5_2019_21.notna()].sort_values("nfhs5_2019_21")
fig, ax = plt.subplots(figsize=(11.5, 10.5))
ys = np.arange(len(ind))
for y_, r in zip(ys, ind.itertuples()):
    if not pd.isna(r.nfhs3_2005_06):
        ax.plot([r.nfhs3_2005_06, r.nfhs5_2019_21], [y_, y_], color=GRID, lw=3, zorder=1)
        ax.scatter(r.nfhs3_2005_06, y_, color="#9dc8f7", s=46, zorder=2)
    ax.scatter(r.nfhs5_2019_21, y_, color=AMBER if r.nfhs5_2019_21 >= 2.1 else "#1757ac", s=60, zorder=3)
    ax.text(r.nfhs5_2019_21 - 0.08 if pd.isna(r.nfhs3_2005_06) or r.nfhs3_2005_06 >= r.nfhs5_2019_21 else r.nfhs5_2019_21 + 0.08, y_,
            f"{r.nfhs5_2019_21:.1f}", va="center", ha="right" if pd.isna(r.nfhs3_2005_06) or r.nfhs3_2005_06 >= r.nfhs5_2019_21 else "left",
            fontsize=8.6, color=INK)
ax.set_yticks(ys, [s.replace(" (UT)", " (UT)") for s in ind.state], fontsize=9)
ax.axvline(2.1, color=INK, lw=1, ls=":")
ax.text(2.13, len(ind) - 0.6, "2.1", fontsize=9.5, color=INK)
ax.axvline(2.0, color="#00a888", lw=1)
ax.text(1.98, len(ind) - 0.6, "All India 2.0", fontsize=9.5, color="#00a888", ha="right")
ax.set_xlabel("Total fertility rate (children per woman)")
ax.tick_params(axis="y", length=0)
ax.set_xlim(0.8, 4.3)
frame(fig, f"{S['india_states_below_2_1_nfhs5']} of {S['india_states_nfhs5']} Indian states and UTs are below 2.1",
      "Total fertility rate by state, NFHS-3 (2005–06, light dot) and NFHS-5 (2019–21, dark dot; orange if still at or above 2.1).",
      source="Source: National Family Health Survey rounds, MoHFW, as tabulated in Economic Survey 2023-24, Statistical Appendix Table 8.18. Analysis: truthwithdata.com",
      top=0.92, bottom=0.1, left=0.28)
save(fig, "fertility-india-states-nfhs.svg",
     "India's states: fertility in NFHS-5 (2019-21) from Sikkim 1.1 to Bihar 3.0. Five remain above 2.1: Bihar, Meghalaya, Uttar Pradesh, Jharkhand and Manipur.")
print("Charts written to", CH)

# ---------------------------------------------------------------------------------------------------------------
# Data for the Fertility explorer tool (tools/fertility-explorer.html)
yrs_tool = [str(y) for y in range(1950, 2051)] + [str(y) for y in range(2060, 2101, 10)]
tool = {"years": [int(y) for y in yrs_tool], "estimate_last_year": 2023, "c": {}}
for _, r in tfr.iterrows():
    if r.iso3 not in cx_.index:
        continue
    c = cx_.loc[r.iso3]
    tool["c"][r.iso3] = {
        "n": r.country, "r": (c.wb_region.strip() if isinstance(c.wb_region, str) else ""),
        "t": [None if pd.isna(r[y]) else round(float(r[y]), 2) for y in yrs_tool],
        "x": None if pd.isna(c.crossing_year) else int(c.crossing_year), "s": c.status_2024,
        "p": None if pd.isna(c.projected_crossing_year) else int(c.projected_crossing_year),
        "pk": [int(c.peak_year), round(float(c.peak_tfr), 2)],
        "m": [None if pd.isna(c.mean_age_childbearing_1990) else float(c.mean_age_childbearing_1990),
              None if pd.isna(c.mean_age_childbearing_2024) else float(c.mean_age_childbearing_2024)],
        "pop": None if pd.isna(c.population_2024_thousands) else int(c.population_2024_thousands)}
w_ = regions.loc["World"]
tool["world"] = [round(float(w_[y]), 2) for y in yrs_tool]
json.dump(tool, open(os.path.join(D, "fertility-explorer-data.json"), "w"), separators=(",", ":"), ensure_ascii=False)
print("Tool data written")
