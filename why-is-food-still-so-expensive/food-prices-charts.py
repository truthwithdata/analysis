#!/usr/bin/env python3
"""Charts for 'Why is food still so expensive when inflation has fallen?' (Truth with Data, Dec 2026).
Usage: python food-prices-charts.py DATA_DIR CHART_DIR [LOGO_LIGHT_BG_PNG]
Reads the CSVs and summary written by food-prices-analysis.py.
* Signature visual, "The shopping basket, resized": 12 everyday items, each drawn as a disc whose AREA is
  proportional to its price now relative to January 2021 (the dotted ring is the January 2021 size, the same for every
  item). The orange ring is what the same item would cost if its price had risen exactly as fast as average weekly pay.
  Discs that spill past the orange ring got less affordable. Plain SVG in a desktop and a mobile layout.
* A 1080x1350 poster and the 1200x630 share image (SVG converted to PNG with cairosvg).
* Supporting charts use matplotlib in the site's house style."""
import base64
import html
import io
import json
import math
import os
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402

D, CH = sys.argv[1], sys.argv[2]
LOGO = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(CH, exist_ok=True)
INK, MUTED, GRID, BLUE, AMBER, GREY, RED, TEAL = "#0f172a", "#64748b", "#e2e8f0", "#2563eb", "#d97706", "#94a3b8", "#c2410c", "#0f766e"
PAPER, WICKER, WICKER_D = "#fffaf0", "#d6a461", "#a8742f"
HOT, COOL, PAYC = "#dc5a1e", "#1f8a70", "#f59e0b"
esc = html.escape
FONT = "Inter, Segoe UI, Arial, sans-serif"

S = json.load(open(os.path.join(D, "food-prices-summary.json")))
items = pd.read_csv(os.path.join(D, "food-prices-items-2021-2026.csv"))
m = pd.read_csv(os.path.join(D, "food-prices-uk-monthly-2019-2026.csv"))
m["date"] = pd.to_datetime(m["month"])
it = items[items.level == "item"].set_index("name")
PAY = S["pay_change_since_base_pct"]
FOOD = S["food_change_since_base_pct"]
MONTH = pd.Timestamp(S["latest_month"]).strftime("%B %Y")
SRC = ("Source: ONS Consumer price inflation (CPI indices, release of 16 Dec 2026); ONS average weekly earnings (KAB9, total pay); "
       "analysis: truthwithdata.com")

# The 12 items in the basket and the glyph drawn on each
BASKET = ["Olive oil", "Sugar", "Eggs", "Beef & veal", "Whole milk", "Potatoes", "Coffee", "Chocolate", "Cheese",
          "Butter", "Bread", "Fresh fruit"]
LABEL = {"Beef & veal": "Beef", "Whole milk": "Milk"}


def glyph(name, cx, cy, s, col="#ffffff"):
    """A simple white pictogram of each item, s = half-size in px."""
    g = f'fill="{col}"'
    u = s / 10
    P = lambda x, y: f"{cx + x * u:.1f},{cy + y * u:.1f}"  # noqa: E731
    if name == "Olive oil":
        return (f'<path {g} d="M{P(-1.6,-9)} L{P(1.6,-9)} L{P(1.6,-5)} Q{P(4.5,-3)} {P(4.5,1)} L{P(4.5,8.5)} Q{P(4.5,9.5)} {P(3.5,9.5)} '
                f'L{P(-3.5,9.5)} Q{P(-4.5,9.5)} {P(-4.5,8.5)} L{P(-4.5,1)} Q{P(-4.5,-3)} {P(-1.6,-5)} Z"/>'
                f'<ellipse cx="{cx:.1f}" cy="{cy + 3 * u:.1f}" rx="{1.8 * u:.1f}" ry="{2.6 * u:.1f}" fill="none" stroke="rgba(0,0,0,.25)" stroke-width="{0.8 * u:.1f}"/>')
    if name == "Sugar":
        o = ""
        for (x, y) in [(-5.5, 1), (0.5, 1), (-2.5, -5)]:
            o += f'<rect x="{cx + x * u:.1f}" y="{cy + y * u:.1f}" width="{5 * u:.1f}" height="{5 * u:.1f}" rx="{0.8 * u:.1f}" {g}/>'
        return o
    if name == "Eggs":
        return (f'<ellipse cx="{cx - 3 * u:.1f}" cy="{cy + 1 * u:.1f}" rx="{3.6 * u:.1f}" ry="{4.8 * u:.1f}" {g}/>'
                f'<ellipse cx="{cx + 3.4 * u:.1f}" cy="{cy - 0.5 * u:.1f}" rx="{3.6 * u:.1f}" ry="{4.8 * u:.1f}" {g} stroke="rgba(0,0,0,.18)" stroke-width="{0.6 * u:.1f}"/>')
    if name == "Beef & veal":
        return (f'<path {g} d="M{P(-7,-2)} Q{P(-7,-7)} {P(-1,-6.5)} Q{P(6,-6)} {P(7,0)} Q{P(7.5,6)} {P(1,6)} Q{P(-3,6)} {P(-4,3)} Q{P(-7,2)} {P(-7,-2)} Z"/>'
                f'<circle cx="{cx + 2 * u:.1f}" cy="{cy - 0.5 * u:.1f}" r="{1.8 * u:.1f}" fill="rgba(0,0,0,.22)"/>')
    if name == "Whole milk":
        return (f'<path {g} d="M{P(-4,-3)} L{P(-2,-7.5)} L{P(2,-7.5)} L{P(4,-3)} L{P(4,9)} L{P(-4,9)} Z"/>'
                f'<rect x="{cx - 1.5 * u:.1f}" y="{cy - 9.5 * u:.1f}" width="{3 * u:.1f}" height="{2 * u:.1f}" {g}/>'
                f'<rect x="{cx - 4 * u:.1f}" y="{cy + 0.5 * u:.1f}" width="{8 * u:.1f}" height="{3.5 * u:.1f}" fill="rgba(0,0,0,.18)"/>')
    if name == "Potatoes":
        return (f'<ellipse cx="{cx - 2.5 * u:.1f}" cy="{cy + 1.5 * u:.1f}" rx="{5 * u:.1f}" ry="{3.8 * u:.1f}" {g} transform="rotate(-12 {cx:.1f} {cy:.1f})"/>'
                f'<ellipse cx="{cx + 3.5 * u:.1f}" cy="{cy - 2.5 * u:.1f}" rx="{4 * u:.1f}" ry="{3 * u:.1f}" {g} stroke="rgba(0,0,0,.18)" stroke-width="{0.6 * u:.1f}"/>'
                f'<circle cx="{cx - 4 * u:.1f}" cy="{cy + 1 * u:.1f}" r="{0.6 * u:.1f}" fill="rgba(0,0,0,.25)"/>'
                f'<circle cx="{cx - 1 * u:.1f}" cy="{cy + 3 * u:.1f}" r="{0.6 * u:.1f}" fill="rgba(0,0,0,.25)"/>')
    if name == "Coffee":
        return (f'<path {g} d="M{P(-6,-2)} L{P(4,-2)} L{P(3,6)} Q{P(2.6,8)} {P(0.5,8)} L{P(-3.5,8)} Q{P(-5.4,8)} {P(-5.6,6)} Z"/>'
                f'<path d="M{P(3.8,0)} Q{P(8,0)} {P(7,3)} Q{P(6.3,5)} {P(3.2,4.6)}" fill="none" stroke="{col}" stroke-width="{1.3 * u:.1f}"/>'
                f'<path d="M{P(-3,-4)} Q{P(-4,-6)} {P(-3,-8)} M{P(0,-4)} Q{P(-1,-6)} {P(0,-8)}" fill="none" stroke="{col}" stroke-width="{1 * u:.1f}" stroke-linecap="round"/>')
    if name == "Chocolate":
        o = f'<rect x="{cx - 5 * u:.1f}" y="{cy - 7 * u:.1f}" width="{10 * u:.1f}" height="{14 * u:.1f}" rx="{1 * u:.1f}" {g}/>'
        for x in (-1.7, 1.7):
            o += f'<line x1="{cx + x * u:.1f}" x2="{cx + x * u:.1f}" y1="{cy - 7 * u:.1f}" y2="{cy + 7 * u:.1f}" stroke="rgba(0,0,0,.22)" stroke-width="{0.7 * u:.1f}"/>'
        for y in (-3.5, 0, 3.5):
            o += f'<line x1="{cx - 5 * u:.1f}" x2="{cx + 5 * u:.1f}" y1="{cy + y * u:.1f}" y2="{cy + y * u:.1f}" stroke="rgba(0,0,0,.22)" stroke-width="{0.7 * u:.1f}"/>'
        return o
    if name == "Cheese":
        return (f'<path {g} d="M{P(-7,5)} L{P(-7,-1)} L{P(6,-6)} L{P(7,5)} Z"/>'
                f'<circle cx="{cx - 3 * u:.1f}" cy="{cy + 2 * u:.1f}" r="{1.3 * u:.1f}" fill="rgba(0,0,0,.22)"/>'
                f'<circle cx="{cx + 2.5 * u:.1f}" cy="{cy + 0.5 * u:.1f}" r="{1.6 * u:.1f}" fill="rgba(0,0,0,.22)"/>')
    if name == "Butter":
        return (f'<path {g} d="M{P(-7,-1)} L{P(-3,-5)} L{P(8,-5)} L{P(4,-1)} Z" opacity=".75"/>'
                f'<rect x="{cx - 7 * u:.1f}" y="{cy - 1 * u:.1f}" width="{11 * u:.1f}" height="{6 * u:.1f}" {g}/>'
                f'<path {g} d="M{P(4,-1)} L{P(8,-5)} L{P(8,1)} L{P(4,5)} Z" opacity=".6"/>')
    if name == "Bread":
        return (f'<path {g} d="M{P(-7,6)} L{P(-7,-1)} Q{P(-7,-6)} {P(0,-6)} Q{P(7,-6)} {P(7,-1)} L{P(7,6)} Z"/>'
                f'<path d="M{P(-3,-4)} L{P(-4.5,-1)} M{P(0.5,-4.5)} L{P(-1,-1.5)} M{P(4,-4)} L{P(2.5,-1)}" stroke="rgba(0,0,0,.22)" stroke-width="{0.8 * u:.1f}" stroke-linecap="round"/>')
    if name == "Fresh fruit":
        return (f'<circle cx="{cx:.1f}" cy="{cy + 1.5 * u:.1f}" r="{6 * u:.1f}" {g}/>'
                f'<path d="M{P(0,-4)} Q{P(0.5,-7)} {P(2,-8)}" stroke="{col}" stroke-width="{1.2 * u:.1f}" fill="none"/>'
                f'<path {g} d="M{P(1,-6)} Q{P(5,-9)} {P(6,-5.5)} Q{P(3,-4)} {P(1,-6)} Z"/>')
    return ""


def logo_tag(path, x, y, w):
    if not (path and os.path.exists(path)):
        return f'<text x="{x}" y="{y + 24}" font-size="20" font-weight="800" fill="{INK}">Truth with Data</text>'
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    h = int(im.height * w * 2 / im.width)
    b = io.BytesIO()
    im.resize((int(w * 2), h), Image.LANCZOS).save(b, "PNG", optimize=True)
    return f'<image x="{x}" y="{y}" width="{w}" height="{h / 2:.0f}" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>'


def basket_shape(x0, y0, x1, y1, hh=80):
    """A wicker basket outline behind the item grid: handle arc, rim and woven body."""
    w = x1 - x0
    o = [f'<path d="M{x0 + w * 0.18:.0f},{y0 + 6} C{x0 + w * 0.24:.0f},{y0 - hh} {x1 - w * 0.24:.0f},{y0 - hh} {x1 - w * 0.18:.0f},{y0 + 6}" '
         f'fill="none" stroke="{WICKER_D}" stroke-width="14" stroke-linecap="round" opacity=".55"/>',
         f'<path d="M{x0},{y0} L{x1},{y0} L{x1 - 26},{y1} Q{x1 - 30},{y1 + 14} {x1 - 46},{y1 + 14} L{x0 + 46},{y1 + 14} '
         f'Q{x0 + 30},{y1 + 14} {x0 + 26},{y1} Z" fill="#f6e7cc" stroke="{WICKER_D}" stroke-width="3"/>']
    for k in range(1, 12):  # vertical weave
        t = k / 12
        xa, xb = x0 + w * t, x0 + 26 + (w - 52) * t
        o.append(f'<line x1="{xa:.0f}" y1="{y0}" x2="{xb:.0f}" y2="{y1 + 12}" stroke="{WICKER}" stroke-width="1.5" opacity=".35"/>')
    yy = y0 + 44
    while yy < y1:  # horizontal weave
        f = (yy - y0) / (y1 - y0) * 26
        o.append(f'<line x1="{x0 + f:.0f}" y1="{yy:.0f}" x2="{x1 - f:.0f}" y2="{yy:.0f}" stroke="{WICKER}" stroke-width="1.5" opacity=".35"/>')
        yy += 44
    o.append(f'<rect x="{x0 - 10}" y="{y0 - 12}" width="{w + 20}" height="22" rx="11" fill="{WICKER}" stroke="{WICKER_D}" stroke-width="2.5"/>')
    return o


def item_cell(name, cx, cy, r0, fs=15, sub=True):
    r = it.loc[name]
    ratio = r.index_latest / r.jan_2021
    rad = r0 * math.sqrt(ratio)
    rpay = r0 * math.sqrt(1 + PAY / 100)
    worse = r.change_since_jan_2021_pct > PAY
    col = HOT if worse else COOL
    lab = LABEL.get(name, name)
    peak = "at its peak" if r.change_from_peak_pct >= -0.05 else f"{r.change_from_peak_pct:.0f}% from its peak"
    o = [f'<g><title>{esc(lab)}: +{r.change_since_jan_2021_pct:.0f}% since January 2021 ({peak}); pay +{PAY:.0f}%</title>',
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{col}" opacity=".93"/>',
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r0:.1f}" fill="none" stroke="#ffffff" stroke-width="1.6" stroke-dasharray="2 4" opacity=".9"/>',
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rpay:.1f}" fill="none" stroke="{PAYC}" stroke-width="3"/>',
         glyph(name, cx, cy, r0 * 0.62),
         f'<text x="{cx:.1f}" y="{cy + max(rad, rpay) + fs + 6:.1f}" font-size="{fs}" font-weight="700" fill="{INK}" text-anchor="middle">{esc(lab)}</text>',
         f'<text x="{cx:.1f}" y="{cy + max(rad, rpay) + 2 * fs + 9:.1f}" font-size="{fs + 1}" font-weight="800" fill="{col}" text-anchor="middle">+{r.change_since_jan_2021_pct:.0f}%</text>']
    if sub:
        o.append(f'<text x="{cx:.1f}" y="{cy + max(rad, rpay) + 3 * fs + 10:.1f}" font-size="{fs - 3}" fill="{MUTED}" text-anchor="middle">{peak}</text>')
    o.append('</g>')
    return o


def legend_key(x, y, r0, fs, col_text=MUTED):
    rp = r0 * math.sqrt(1 + PAY / 100)
    return [f'<circle cx="{x}" cy="{y}" r="{r0 * 1.32:.1f}" fill="{HOT}" opacity=".93"/>',
            f'<circle cx="{x}" cy="{y}" r="{r0:.1f}" fill="none" stroke="#fff" stroke-width="1.5" stroke-dasharray="2 4"/>',
            f'<circle cx="{x}" cy="{y}" r="{rp:.1f}" fill="none" stroke="{PAYC}" stroke-width="3"/>',
            f'<text x="{x + r0 * 1.32 + 12:.0f}" y="{y - fs * 0.6:.0f}" font-size="{fs}" fill="{col_text}"><tspan font-weight="700" fill="{INK}">Disc</tspan> = price now (area)</text>',
            f'<text x="{x + r0 * 1.32 + 12:.0f}" y="{y + fs * 0.5:.0f}" font-size="{fs}" fill="{col_text}"><tspan font-weight="700" fill="{INK}">Dotted ring</tspan> = price in Jan 2021</text>',
            f'<text x="{x + r0 * 1.32 + 12:.0f}" y="{y + fs * 1.6:.0f}" font-size="{fs}" fill="{col_text}"><tspan font-weight="700" fill="{PAYC}">Orange ring</tspan> = if it had risen like pay (+{PAY:.0f}%)</text>']


def colour_key(x, y, fs):
    return [f'<circle cx="{x}" cy="{y - fs * 0.35:.1f}" r="{fs * 0.45:.1f}" fill="{HOT}"/>',
            f'<text x="{x + fs * 0.9:.1f}" y="{y}" font-size="{fs}" fill="{MUTED}">rose faster than pay</text>',
            f'<circle cx="{x + fs * 12.6:.1f}" cy="{y - fs * 0.35:.1f}" r="{fs * 0.45:.1f}" fill="{COOL}"/>',
            f'<text x="{x + fs * 13.5:.1f}" y="{y}" font-size="{fs}" fill="{MUTED}">slower</text>']


def signature(mobile=False):
    order = sorted(BASKET, key=lambda n: -it.loc[n, "change_since_jan_2021_pct"])
    if mobile:
        W, cols, r0, cw, ch, top, fs = 420, 2, 40, 190, 212, 372, 14
    else:
        W, cols, r0, cw, ch, top, fs = 1000, 4, 50, 232, 250, 330, 15
    rows = math.ceil(len(order) / cols)
    gx0 = (W - cols * cw) / 2
    gy1 = top + rows * ch
    H = gy1 + (110 if not mobile else 110)
    tid = "fb-t-m" if mobile else "fb-t"
    did = "fb-d-m" if mobile else "fb-d"
    worse = sum(1 for n in BASKET if it.loc[n, "change_since_jan_2021_pct"] > PAY)
    desc = (f"Twelve everyday foods drawn as discs whose area shows today's price ({MONTH}) relative to January 2021. "
            + "; ".join(f"{LABEL.get(n, n)} up {it.loc[n, 'change_since_jan_2021_pct']:.0f}%" for n in order)
            + f". Average weekly pay rose {PAY:.0f}% over the same period, shown as an orange ring: {worse} of the 12 items rose faster than pay. "
            f"All UK food and soft drinks together rose {FOOD:.0f}%.")
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" '
         f'aria-labelledby="{tid} {did}" font-family="{FONT}">',
         f'<title id="{tid}">The shopping basket, resized: what January 2021\'s food costs now</title>',
         f'<desc id="{did}">{esc(desc)}</desc>',
         f'<rect width="{W}" height="{H:.0f}" fill="{PAPER}"/>']
    if mobile:
        o += [f'<text x="18" y="40" font-size="13" font-weight="700" fill="{AMBER}" letter-spacing="2">UK FOOD PRICES · 2021 → 2026</text>',
              f'<text x="18" y="76" font-size="27" font-weight="800" fill="{INK}">The shopping basket,</text>',
              f'<text x="18" y="108" font-size="27" font-weight="800" fill="{INK}">resized</text>',
              f'<text x="18" y="138" font-size="14" fill="{MUTED}">Each item is drawn at the size of its price</text>',
              f'<text x="18" y="157" font-size="14" fill="{MUTED}">now. Food overall: <tspan font-weight="700" fill="{HOT}">+{FOOD:.0f}%</tspan>. Pay: <tspan font-weight="700" fill="{PAYC}">+{PAY:.0f}%</tspan>.</text>']
        o += legend_key(46, 210, 22, 12.5)
    else:
        o += [f'<text x="30" y="46" font-size="15" font-weight="700" fill="{AMBER}" letter-spacing="3">UK FOOD PRICES · JANUARY 2021 → {MONTH.upper()}</text>',
              f'<text x="30" y="92" font-size="40" font-weight="800" fill="{INK}">The shopping basket, resized</text>',
              f'<text x="30" y="124" font-size="17" fill="{MUTED}">Each item is drawn at the size of its price today. Inflation has fallen, but prices have not: UK food and soft</text>',
              f'<text x="30" y="146" font-size="17" fill="{MUTED}">drinks cost <tspan font-weight="700" fill="{HOT}">{FOOD:.0f}% more</tspan> than in January 2021, while average weekly pay rose <tspan font-weight="700" fill="{PAYC}">{PAY:.0f}%</tspan>.</text>']
        o += legend_key(70, 200, 26, 14)
        o.append(logo_tag(LOGO, W - 30 - 100, 22, 100))
        o += colour_key(W - 250, 192, 14)
    if mobile:
        o += colour_key(26, top - 96, 12.5)
    o += basket_shape(gx0 - 6, top - 30, gx0 + cols * cw + 6, gy1 - 10, hh=60 if mobile else 80)
    for k, n in enumerate(order):
        cx = gx0 + (k % cols + 0.5) * cw
        cy = top + (k // cols) * ch + ch * 0.40
        o += item_cell(n, cx, cy, r0, fs=fs)
    ys = gy1 + 40
    if mobile:
        o += [f'<text x="18" y="{ys}" font-size="12.5" fill="{INK}">{worse} of these 12 rose faster than pay. No food</text>',
              f'<text x="18" y="{ys + 18}" font-size="12.5" fill="{INK}">ONS tracks is cheaper than in January 2021.</text>',
              f'<text x="18" y="{ys + 50}" font-size="11" fill="{MUTED}">Source: ONS CPI item indices (Nov 2026) and average</text>',
              f'<text x="18" y="{ys + 65}" font-size="11" fill="{MUTED}">weekly earnings (KAB9, Oct 2026). truthwithdata.com</text>']
        o.append(logo_tag(LOGO, W - 18 - 70, 18, 70))
    else:
        o += [f'<text x="30" y="{ys}" font-size="15" fill="{INK}">{worse} of these 12 rose faster than pay. Of the {S["items_total"]} food and drink items ONS tracks, '
              f'<tspan font-weight="700">none</tspan> is cheaper than in January 2021.</text>',
              f'<text x="30" y="{ys + 40}" font-size="12.5" fill="{MUTED}">Source: ONS consumer price indices by item (release of 16 Dec 2026, data to {MONTH}); ONS average weekly earnings, whole economy,</text>',
              f'<text x="30" y="{ys + 58}" font-size="12.5" fill="{MUTED}">total pay (KAB9, to October 2026). Disc area is proportional to the price index relative to January 2021. Analysis: truthwithdata.com</text>']
    o.append("</svg>")
    return "\n".join(o)


def poster():
    W, H = 1080, 1350
    order = sorted(BASKET, key=lambda n: -it.loc[n, "change_since_jan_2021_pct"])
    cols, r0, cw, ch, top = 3, 49, 320, 200, 430
    gx0 = (W - cols * cw) / 2
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<text x="60" y="84" font-size="22" font-weight="700" fill="{AMBER}" letter-spacing="3">UK FOOD PRICES · JAN 2021 → {MONTH.upper()}</text>',
         f'<text x="60" y="152" font-size="62" font-weight="800" fill="{INK}">Inflation fell.</text>',
         f'<text x="60" y="222" font-size="62" font-weight="800" fill="{INK}">Food prices <tspan fill="{HOT}">didn\'t.</tspan></text>',
         f'<text x="60" y="274" font-size="25" fill="{MUTED}">Food and soft drinks: <tspan font-weight="800" fill="{HOT}">+{FOOD:.0f}%</tspan> since January 2021.</text>',
         f'<text x="60" y="308" font-size="25" fill="{MUTED}">Average weekly pay: <tspan font-weight="800" fill="{PAYC}">+{PAY:.0f}%</tspan>. Each item is drawn at its price now.</text>']
    o += basket_shape(gx0 - 6, top - 34, gx0 + cols * cw + 6, top + 4 * ch - 20, hh=50)
    for k, n in enumerate(order):
        cx = gx0 + (k % cols + 0.5) * cw
        cy = top + (k // cols) * ch + ch * 0.36
        o += item_cell(n, cx, cy, r0, fs=19, sub=False)
    o += legend_key(90, 1268, 22, 15)
    o.append(f'<text x="60" y="1336" font-size="14" fill="{MUTED}">Source: ONS CPI item indices (Nov 2026), average weekly earnings (Oct 2026). truthwithdata.com</text>')
    o.append(logo_tag(LOGO, W - 60 - 120, 1236, 120))
    o.append("</svg>")
    return "\n".join(o)


def og():
    W, H = 1200, 630
    pick = ["Olive oil", "Sugar", "Eggs", "Butter", "Coffee", "Bread"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<text x="56" y="92" font-size="20" font-weight="700" fill="{AMBER}" letter-spacing="3">UK FOOD PRICES SINCE JAN 2021</text>',
         f'<text x="56" y="160" font-size="54" font-weight="800" fill="{INK}">Inflation fell.</text>',
         f'<text x="56" y="222" font-size="54" font-weight="800" fill="{INK}">Prices <tspan fill="{HOT}">didn\'t.</tspan></text>',
         f'<text x="56" y="296" font-size="26" fill="{MUTED}">Food and soft drinks</text>',
         f'<text x="56" y="352" font-size="52" font-weight="800" fill="{HOT}">+{FOOD:.0f}%</text>',
         f'<text x="56" y="392" font-size="23" fill="{MUTED}">Pay: <tspan font-weight="800" fill="{PAYC}">+{PAY:.0f}%</tspan></text>']
    o += basket_shape(600, 150, 1160, 575, hh=50)
    for k, n in enumerate(pick):
        cx = 600 + (k % 3 + 0.5) * (560 / 3)
        cy = 222 + (k // 3) * 192
        o += item_cell(n, cx, cy, 38, fs=16, sub=False)
    o.append(logo_tag(LOGO, 56, 470, 140))
    o.append(f'<text x="{W - 40}" y="608" font-size="14" fill="{MUTED}" text-anchor="end">Data: ONS CPI and average weekly earnings · truthwithdata.com</text>')
    o.append("</svg>")
    return "\n".join(o)


open(os.path.join(CH, "food-prices-basket-resized.svg"), "w").write(signature())
open(os.path.join(CH, "food-prices-basket-resized-mobile.svg"), "w").write(signature(mobile=True))
open(os.path.join(CH, "_poster.svg"), "w").write(poster())
open(os.path.join(CH, "_og.svg"), "w").write(og())
try:
    import cairosvg
    cairosvg.svg2png(url=os.path.join(CH, "_og.svg"), write_to=os.path.join(CH, "food-prices-og-1200x630.png"), output_width=1200, output_height=630)
    cairosvg.svg2png(url=os.path.join(CH, "_poster.svg"), write_to=os.path.join(CH, "food-prices-poster-1080x1350.png"),
                     output_width=1080, output_height=1350)
    cairosvg.svg2png(url=os.path.join(CH, "food-prices-basket-resized.svg"), write_to=os.path.join(CH, "food-prices-basket-resized.png"),
                     output_width=2000)
    for n in ["_og.svg", "_poster.svg"]:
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


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(axis="x", length=0)


base = pd.Timestamp(S["base_month"])
last = m.date.max()

# A. Food prices vs all prices vs pay, January 2021 = 100
fig, ax = plt.subplots(figsize=(10.5, 5.6))
for col, lab, c, lw in [("cpi_food_jan2021_100", "Food & soft drinks", HOT, 2.6), ("awe_weekly_gbp_jan2021_100", "Average weekly pay", PAYC, 2.2),
                        ("cpi_all_items_jan2021_100", "All prices (CPI)", BLUE, 1.8)]:
    s = m.dropna(subset=[col])
    ax.plot(s.date, s[col], color=c, lw=lw)
    off = {"Average weekly pay": 1.6, "All prices (CPI)": -1.6}.get(lab, 0)
    ax.text(s.date.iloc[-1] + pd.Timedelta(days=25), s[col].iloc[-1] + off, f"{lab}  {s[col].iloc[-1] - 100:+.0f}%", color=c, fontsize=10, fontweight=700, va="center")
ax.axhline(100, color=GREY, lw=0.8, ls=":")
ax.axvline(base, color=GREY, lw=0.8, ls=":")
ax.text(base, 89, " January 2021 = 100", color=MUTED, fontsize=9, va="bottom")
ax.set_xlim(m.date.min(), last + pd.Timedelta(days=640))
ax.set_ylim(88, 148)
date_axis(ax)
frame(fig, f"Food prices rose {FOOD:.0f}% in under six years, faster than pay",
      "Price indices and average weekly earnings, January 2021 = 100. Food = CPI food and non-alcoholic beverages. Pay = whole economy, total pay,\n"
      "seasonally adjusted (to October 2026). Pay caught up with prices in general, but not with food.", top=0.78, bottom=0.12, right=0.97)
save(fig, "food-prices-vs-pay-2019-2026.svg",
     f"Since January 2021 UK food prices rose {FOOD:.0f}%, all prices {S['all_items_change_since_base_pct']:.0f}% and average weekly pay {PAY:.0f}%.")

# B. Inflation rate vs price level
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=True, gridspec_kw={"height_ratios": [1, 1.15], "hspace": 0.25})
a1.bar(m.date, m.cpi_food_annual_rate, width=25, color=[HOT if v > 0 else COOL for v in m.cpi_food_annual_rate])
a1.set_ylabel("Annual rate, %")
pk = m.loc[m.cpi_food_annual_rate.idxmax()]
a1.annotate(f"Peak {pk.cpi_food_annual_rate:.1f}%\n{pk.date:%B %Y}", (pk.date, pk.cpi_food_annual_rate), xytext=(30, -8),
            textcoords="offset points", fontsize=9.5, color=INK, va="top")
a1.annotate(f"{m.cpi_food_annual_rate.iloc[-1]:.1f}% in {MONTH}", (last, m.cpi_food_annual_rate.iloc[-1]), xytext=(-10, 30),
            textcoords="offset points", fontsize=9.5, color=INK, ha="right", arrowprops={"arrowstyle": "-", "color": GREY})
a1.set_title("How fast food prices are rising (inflation)", loc="left", fontsize=11, color=INK, fontweight=600)
a2.plot(m.date, m.cpi_food, color=HOT, lw=2.4)
a2.fill_between(m.date, m.cpi_food, m.cpi_food.min() - 3, color=HOT, alpha=0.08)
a2.set_ylabel("CPI index, 2015 = 100")
a2.set_title("How high food prices are (the price level)", loc="left", fontsize=11, color=INK, fontweight=600)
a2.annotate(f"{pk.date:%b %Y}: {pk.cpi_food:.1f}", (pk.date, pk.cpi_food), xytext=(-20, 22), textcoords="offset points", fontsize=9.5, ha="right",
            arrowprops={"arrowstyle": "-", "color": GREY})
a2.annotate(f"{MONTH}: {m.cpi_food.iloc[-1]:.1f}\n(a record, {S['food_change_since_rate_peak_pct']:+.0f}% since the peak rate)", (last, m.cpi_food.iloc[-1]),
            xytext=(-14, -42), textcoords="offset points", fontsize=9.5, ha="right", arrowprops={"arrowstyle": "-", "color": GREY})
for a in (a1, a2):
    date_axis(a)
frame(fig, "Inflation fell from 19% to under 2%. Prices kept rising",
      "Top: the annual rate of UK food and soft drink inflation. Bottom: the price level it describes. A falling rate means prices rise more slowly, not\n"
      f"that they fall. The index has dropped month on month in {S['months_food_prices_fell']} of the {S['months_since_base']} months since January 2021, always by small amounts.",
      top=0.80, bottom=0.1, left=0.08)
save(fig, "food-prices-inflation-rate-vs-price-level.svg",
     f"UK food inflation peaked at {S['food_annual_rate_peak']}% in March 2023 and was {S['food_annual_rate_latest']}% in {MONTH}, but the food price index "
     f"kept rising and is {S['food_change_since_rate_peak_pct']}% higher than at the peak of inflation.")

# C. Every item: change since January 2021, with the peak
iv = it.sort_values("change_since_jan_2021_pct")
fig, ax = plt.subplots(figsize=(10.5, 13.2))
y = range(len(iv))
peakchg = (iv.peak_index / iv.jan_2021 - 1) * 100
ax.hlines(y, 0, iv.change_since_jan_2021_pct, color=[HOT if v > PAY else COOL for v in iv.change_since_jan_2021_pct], lw=6, alpha=0.9)
ax.scatter(peakchg, y, marker="|", s=110, color=INK, lw=1.6, zorder=3)
ax.axvline(PAY, color=PAYC, lw=2)
ax.axvline(FOOD, color=INK, lw=1, ls="--")
ax.text(PAY, len(iv) + 0.3, f"Pay +{PAY:.0f}%", color=PAYC, fontsize=10, fontweight=700, ha="right")
ax.text(FOOD, len(iv) + 0.3, f" All food +{FOOD:.0f}%", color=INK, fontsize=10, ha="left")
ax.set_yticks(list(y), [f"{n}" for n in iv.index], fontsize=9.6)
for yy, (v, p) in enumerate(zip(iv.change_since_jan_2021_pct, iv.change_from_peak_pct)):
    ax.text(max(v, peakchg.iloc[yy]) + 2, yy, f"+{v:.0f}%" + (f"  ({p:.0f}% from peak)" if p <= -3 else ""), va="center", fontsize=8.8, color=INK)
ax.set_xlim(0, 200)
ax.set_ylim(-0.8, len(iv) + 1.2)
ax.tick_params(axis="y", length=0)
ax.set_xlabel(f"Price change, January 2021 to {MONTH} (%)")
ax.grid(axis="x", color=GRID, lw=0.8)
frame(fig, f"Every food ONS tracks costs more than in January 2021",
      f"Change in the CPI index for each of {len(iv)} food and drink items, January 2021 to {MONTH}. The black tick marks each item's\n"
      f"highest point since 2021: where it sits right of the bar, the price has come down from its peak. Orange bars rose faster than\naverage pay, green bars slower.",
      top=0.905, bottom=0.06, left=0.25, right=0.97)
save(fig, "food-prices-every-item-since-2021.svg",
     f"All {len(iv)} food and drink items in the CPI cost more than in January 2021, from olive oil (+125%) to pizza (+12%). "
     f"{S['items_up_more_than_pay']} rose faster than pay.")

# D. Supply chain: what manufacturers pay, what they charge, what shoppers pay
fig, ax = plt.subplots(figsize=(10.5, 5.6))
for col, lab, c, lw in [("ppi_food_manufacturing_inputs_jan2021_100", "Manufacturers' input costs", GREY, 2.0),
                        ("ppi_food_factory_gate_jan2021_100", "Factory-gate food prices", BLUE, 2.0),
                        ("cpi_food_jan2021_100", "Shop prices (CPI food)", HOT, 2.6)]:
    ax.plot(m.date, m[col], color=c, lw=lw)
    short_lab = {"Manufacturers' input costs": "Input costs", "Factory-gate food prices": "Factory gate", "Shop prices (CPI food)": "Shop prices"}[lab]
    ax.text(last + pd.Timedelta(days=25), m[col].iloc[-1] + (1.3 if "CPI" in lab else (-0.6 if "input" in lab else 0)),
            f"{short_lab}  {m[col].iloc[-1] - 100:+.0f}%", color=c, fontsize=10, fontweight=700, va="center")
ax.axhline(100, color=GREY, lw=0.8, ls=":")
ax.set_xlim(m.date.min(), last + pd.Timedelta(days=560))
ax.legend(handles=ax.lines[:3], labels=["Manufacturers' input costs", "Factory-gate food prices", "Shop prices (CPI food)"], loc="upper left", frameon=False, fontsize=9.5)
date_axis(ax)
frame(fig, "Costs rose first; shop prices followed, and rose a little further",
      "January 2021 = 100. Inputs = materials and fuels bought by UK food, drink and tobacco manufacturers. Factory gate = UK food manufacturers'\n"
      "domestic output prices. Shop prices include fresh food and imports that never pass through a UK factory, so the lines are not a margin measure.",
      source="Source: ONS producer price indices (GHHV, G6SI) and consumer price indices (D7BU), release of 16 Dec 2026. Analysis: truthwithdata.com",
      top=0.78, bottom=0.12)
save(fig, "food-prices-supply-chain-2019-2026.svg",
     f"Since January 2021 food manufacturers' input costs rose {S['inputs_change_pct']}%, factory-gate prices {S['factory_gate_change_pct']}% "
     f"and shop food prices {S['food_change_to_ppi_month_pct']}%.")

# E. UK vs EU vs US
fig, ax = plt.subplots(figsize=(10.5, 5.2))
for col, lab, c, lw in [("cpi_food_jan2021_100", "UK (CPI food & soft drinks)", HOT, 2.6), ("eu27_hicp_food_jan2021_100", "EU27 (HICP food & soft drinks)", BLUE, 2.0),
                        ("us_cpi_food_at_home_jan2021_100", "US (CPI food at home)", GREY, 2.0)]:
    s = m.dropna(subset=[col])
    ax.plot(s.date, s[col], color=c, lw=lw)
    ax.text(s.date.iloc[-1] + pd.Timedelta(days=25), s[col].iloc[-1], f"{lab.split(' (')[0]}  {s[col].iloc[-1] - 100:+.0f}%", color=c, fontsize=10, fontweight=700, va="center")
ax.axhline(100, color=GREY, lw=0.8, ls=":")
ax.set_xlim(m.date.min(), last + pd.Timedelta(days=420))
ax.legend(handles=ax.lines[:3], labels=["UK: CPI food & soft drinks", "EU27: HICP food & soft drinks", "US: CPI food at home"], loc="upper left", frameon=False, fontsize=9.5)
date_axis(ax)
frame(fig, "Britain's food bill rose more than Europe's and America's",
      "Food price indices, January 2021 = 100. All three cover food and soft drinks bought to eat at home; methods differ in detail between\n"
      "statistics offices. The US figure for October 2025 was not published because of the federal government shutdown.",
      source="Sources: ONS CPI (D7BU); Eurostat HICP prc_hicp_minr CP01, EU27 (updated 17 Dec 2026); US BLS CPI-U CUUR0000SAF11. Analysis: truthwithdata.com",
      top=0.78, bottom=0.12)
save(fig, "food-prices-uk-eu-us-2019-2026.svg",
     f"Food prices since January 2021: UK +{S['food_change_since_base_pct']}%, EU27 +{S['eu27_change_pct']}%, US +{S['us_change_pct']}%.")
print("charts written to", CH)
