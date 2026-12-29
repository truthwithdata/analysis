#!/usr/bin/env python3
"""Charts for 'How to Track Your Google Reviews (and Your Competitors') Without Paying for a Tool'
(Truth with Data, Dec 2026).
Usage: python google-rating-charts.py DATA_DIR CHART_DIR [LOGO_WHITE_PNG]
Reads the CSVs written by google-rating-maths.py.
* Signature visual, "The repair bill": for each starting average from 4.0 to 4.9, one red star (a single
  1-star review) and the number of gold stars (five-star reviews) it takes to win the average back.
  Icon array, plain SVG, desktop and mobile layouts, plus a 1080x1350 poster and the 1200x630 share image.
* Two supporting charts in matplotlib, house style."""
import base64
import html
import io
import os
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

D, CH = sys.argv[1], sys.argv[2]
LOGO = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(CH, exist_ok=True)
NAVY, NAVY2, WHITE, SOFT, GOLD, RED, AMBER = "#0f172a", "#1e293b", "#ffffff", "#cbd5e1", "#f5b301", "#ef4444", "#fbbf24"
INK, MUTED, GRID, BLUE = "#0f172a", "#64748b", "#e2e8f0", "#2563eb"
FONT = "Inter, Segoe UI, Arial, sans-serif"
esc = html.escape
SRC = "Source: Truth with Data calculation; Google rating treated as the mean of all reviews, shown to one decimal."

repair = pd.read_csv(os.path.join(D, "google-rating-repair-bill.csv"))
one = pd.read_csv(os.path.join(D, "google-rating-one-1-star-by-review-count.csv"))
climb = pd.read_csv(os.path.join(D, "google-rating-climb-by-review-count.csv"))
R = repair[repair.start_average >= 4.0].reset_index(drop=True)
K = dict(zip(R.start_average.round(1), R.five_stars_to_undo_one_1_star))


def star(cx, cy, r, fill, stroke=None):
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    st = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"{st}/>'


def logo_tag(x, y, w):
    if not (LOGO and os.path.exists(LOGO)):
        return f'<text x="{x}" y="{y + 24}" font-size="20" font-weight="800" fill="{WHITE}">Truth with Data</text>'
    from PIL import Image
    im = Image.open(LOGO).convert("RGBA")
    h = int(im.height * w * 2 / im.width)
    b = io.BytesIO()
    im.resize((int(w * 2), h), Image.LANCZOS).save(b, "PNG", optimize=True)
    return f'<image x="{x}" y="{y}" width="{w}" height="{h / 2:.0f}" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>'


def text(x, y, s, size, fill=WHITE, weight=400, anchor="start", ls=None):
    l = f' letter-spacing="{ls}"' if ls else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{l}>{s}</text>'


def rows_block(x, y, label_w, star_r, per_line, ratings, fs, gap=1.25, row_pad=14):
    """One row per starting average: label, red star, '=', k gold stars wrapped every per_line, count."""
    o, step = [], star_r * 2 * gap
    for r in ratings:
        k = int(K[round(r, 1)])
        lines = (k + per_line - 1) // per_line
        cy = y + star_r
        o.append(text(x, cy + fs * 0.36, f"{r:.1f}", fs * 1.25, WHITE, 800))
        o.append(text(x + fs * 2.35, cy + fs * 0.36, "average", fs * 0.72, SOFT))
        sx = x + label_w
        o.append(star(sx + star_r, cy, star_r, RED))
        o.append(text(sx + step + star_r * 0.4, cy + fs * 0.36, "=", fs, SOFT, 700))
        gx = sx + step * 2
        for i in range(k):
            ln, col = divmod(i, per_line)
            o.append(star(gx + col * step + star_r, cy + ln * step, star_r, GOLD))
        endx = gx + ((k - 1) % per_line + 1) * step + 6
        o.append(text(endx, cy + (lines - 1) * step + fs * 0.36, f"{k}", fs * 1.1, GOLD, 800))
        y += lines * step + row_pad
    return "\n".join(o), y


def drop_panel(x, y, w, fs, stacked=False):
    """How far one 1-star drags a 4.6 average at 40 vs 400 reviews, and the climb from 4.2 to 4.5."""
    a = one[(one.start_average == 4.6) & (one.reviews_before.isin([40, 400]))].set_index("reviews_before")
    c = climb[(climb.from_average == 4.2) & (climb.to_rating == 4.5)].set_index("reviews_now")
    o = []
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{(250 if stacked else 150)}" rx="12" fill="{NAVY2}"/>')
    pad = 20
    col_w = w - 2 * pad if stacked else (w - 3 * pad) / 2
    blocks = [
        ("Small businesses feel it more…", [
            f"At <tspan font-weight=\"800\" fill=\"{WHITE}\">40 reviews</tspan>, one 1-star pulls a 4.6 down",
            f"to {a.loc[40, 'average_after_one_1_star']:.2f}: Google now shows <tspan font-weight=\"800\" fill=\"{RED}\">{a.loc[40, 'shown_after']:.1f}</tspan>.",
            f"At <tspan font-weight=\"800\" fill=\"{WHITE}\">400</tspan>, it's {a.loc[400, 'average_after_one_1_star']:.3f}: still <tspan font-weight=\"800\" fill=\"{GOLD}\">{a.loc[400, 'shown_after']:.1f}</tspan>."]),
        ("…but big ones climb slower", [
            "Five-stars in a row to go from 4.2 to",
            f"a shown 4.5: <tspan font-weight=\"800\" fill=\"{GOLD}\">{int(c.loc[40, 'five_stars_until_google_shows_target'])}</tspan> at 40 reviews,",
            f"<tspan font-weight=\"800\" fill=\"{GOLD}\">{int(c.loc[400, 'five_stars_until_google_shows_target'])}</tspan> at 400 reviews."]),
    ]
    for i, (h, lines) in enumerate(blocks):
        bx = x + pad + (0 if stacked else i * (col_w + pad))
        by = y + pad + (i * 118 if stacked else 0)
        o.append(text(bx, by + fs, h, fs * 1.05, AMBER, 700))
        for j, ln in enumerate(lines):
            o.append(text(bx, by + fs * 2.6 + j * fs * 1.45, ln, fs * 0.92, SOFT))
    return "\n".join(o)


TITLE = "One 1-star review. The repair bill."
DESC = ("For a Google rating averaging exactly 4.0 to 4.9, one red star stands for a single new 1-star review and the gold "
        "stars for the five-star reviews needed to win the average back: " +
        "; ".join(f"{r:.1f} needs {int(K[round(r, 1)])}" for r in R.start_average) +
        ". The number does not depend on how many reviews a business has. At 40 reviews one 1-star moves a 4.6 average "
        "to 4.51 and Google shows 4.5; at 400 reviews it moves to 4.591 and Google still shows 4.6. Climbing from 4.2 to a "
        "shown 4.5 takes 19 five-star reviews in a row at 40 reviews and 182 at 400.")


def signature(mobile=False):
    if mobile:
        W, x0, fs = 420, 18, 13
        head = [text(x0, 34, "GOOGLE RATINGS · THE MATHS", 11, AMBER, 700, ls=2),
                text(x0, 70, "One 1-star review.", 28, WHITE, 800), text(x0, 102, "The repair bill.", 28, GOLD, 800),
                text(x0, 130, "Five-star reviews needed to win back your", 13, SOFT),
                text(x0, 148, "average after one 1-star. It is the same", 13, SOFT),
                text(x0, 166, "whether you have 40 reviews or 4,000.", 13, SOFT)]
        body, y = rows_block(x0, 192, 96, 8, 10, list(R.start_average), fs, row_pad=12)
        panel = drop_panel(x0, y + 8, W - 2 * x0, 12.5, stacked=True)
        y2 = y + 8 + 250 + 26
        foot = [text(x0, y2, "Assumes the rating is the mean of all reviews, shown to one", 10.5, SOFT),
                text(x0, y2 + 15, "decimal. Source: Truth with Data calculation.", 10.5, SOFT),
                logo_tag(W - x0 - 80, y2 + 26, 80)]
        H = y2 + 26 + 56
        sid = "gr-m"
    else:
        W, x0, fs = 1000, 36, 18
        head = [text(x0, 50, "GOOGLE RATINGS · THE MATHS OF ONE BAD REVIEW", 15, AMBER, 700, ls=3),
                text(x0, 102, "One 1-star review. <tspan fill=\"" + GOLD + "\">The repair bill.</tspan>", 44, WHITE, 800),
                text(x0, 138, "How many five-star reviews it takes to win back your average after a single 1-star.", 18, SOFT),
                text(x0, 162, "It depends on where you start, not on how many reviews you have.", 18, SOFT)]
        body, y = rows_block(x0, 200, 150, 12.5, 20, list(R.start_average), fs, row_pad=16)
        panel = drop_panel(x0, y + 10, W - 2 * x0, 16)
        y2 = y + 10 + 150 + 34
        foot = [text(x0, y2, "Assumes Google's rating is the mean of all reviews, shown to one decimal place.", 13, SOFT),
                text(x0, y2 + 19, "Source: Truth with Data calculation · truthwithdata.com/blog/how-to-track-google-reviews-for-free", 13, SOFT),
                logo_tag(W - x0 - 110, y2 - 22, 110)]
        H = y2 + 64
        sid = "gr"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img" '
           f'aria-labelledby="{sid}-t {sid}-d" font-family="{FONT}">\n<title id="{sid}-t">{esc(TITLE)}</title>\n'
           f'<desc id="{sid}-d">{esc(DESC)}</desc>\n<rect width="{W}" height="{H:.0f}" fill="{NAVY}"/>\n'
           + "\n".join(head) + "\n" + body + "\n" + panel + "\n" + "\n".join(foot) + "\n</svg>\n")
    return svg


def poster():
    W, H, x0 = 1080, 1350, 60
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{NAVY}"/>',
         text(x0, 92, "GOOGLE RATINGS · THE MATHS OF ONE BAD REVIEW", 18, AMBER, 700, ls=3),
         text(x0, 170, "One 1-star review.", 68, WHITE, 800), text(x0, 248, "The repair bill.", 68, GOLD, 800),
         text(x0, 300, "Five-star reviews needed to win back your average", 26, SOFT),
         text(x0, 334, "after one 1-star. Same at 40 reviews or 4,000.", 26, SOFT)]
    body, y = rows_block(x0, 384, 170, 15, 20, list(R.start_average), 22, row_pad=20)
    o.append(body)
    o.append(text(x0, y + 50, "Your shown rating barely moves at 400 reviews, but every", 24, WHITE, 600))
    o.append(text(x0, y + 82, "climb takes about 10 times the five-stars it does at 40.", 24, WHITE, 600))
    o.append(text(x0, H - 60, "Assumes the rating is the mean of all reviews, shown to one decimal.", 17, SOFT))
    o.append(text(x0, H - 36, "Source: Truth with Data calculation · truthwithdata.com", 17, SOFT))
    o.append(logo_tag(W - x0 - 130, H - 120, 130))
    o.append("</svg>")
    return "\n".join(o)


def og():
    W, H = 1200, 630
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{NAVY}"/>',
         text(56, 84, "GOOGLE REVIEWS · TRACK THEM FOR FREE", 17, AMBER, 700, ls=3),
         text(56, 156, "One 1-star review.", 54, WHITE, 800), text(56, 218, "The repair bill:", 54, GOLD, 800)]
    body, y = rows_block(56, 262, 140, 13, 26, [4.2, 4.5, 4.6, 4.8, 4.9], 19, row_pad=18)
    o.append(body)
    o.append(text(56, H - 34, "Five-stars needed to win back your average · truthwithdata.com", 18, SOFT))
    o.append(logo_tag(W - 56 - 130, H - 112, 130))
    o.append("</svg>")
    return "\n".join(o)


def write(name, s):
    with open(os.path.join(CH, name), "w") as f:
        f.write(s)


write("google-reviews-repair-bill.svg", signature())
write("google-reviews-repair-bill-mobile.svg", signature(mobile=True))
write("google-reviews-poster-1080x1350.svg", poster())
write("google-reviews-og-1200x630.svg", og())
import cairosvg  # noqa: E402
for n, w, h in [("google-reviews-og-1200x630", 1200, 630), ("google-reviews-poster-1080x1350", 1080, 1350)]:
    cairosvg.svg2png(url=os.path.join(CH, n + ".svg"), write_to=os.path.join(CH, n + ".png"), output_width=w, output_height=h)

# ---------- supporting charts (matplotlib, house style) ----------
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "svg.fonttype": "none",
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.labelsize": 11,
    "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "svg.hashsalt": "truthwithdata",
})


def frame(fig, title, subtitle, source=SRC, top=0.76, bottom=0.17, left=0.08, right=0.97):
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


# A. How far one 1-star drags you down, by review count
fig, ax = plt.subplots(figsize=(10.5, 5.4))
for r, c in [(4.6, BLUE), (4.8, "#d97706")]:
    d = one[one.start_average == r]
    ax.plot(d.reviews_before, d.drop_in_stars, marker="o", color=c, lw=2.4, label=f"Starting from {r}")
ax.set_xscale("log")
ticks = [5, 10, 20, 40, 100, 200, 400, 1000, 2000]
ax.set_xticks(ticks, [f"{t:,}" for t in ticks])
ax.minorticks_off()
ax.axhline(0.05, color=MUTED, lw=1, ls="--")
a40 = one[(one.start_average == 4.6) & (one.reviews_before == 40)].iloc[0]
a400 = one[(one.start_average == 4.6) & (one.reviews_before == 400)].iloc[0]
ax.annotate(f"40 reviews: 4.6 → {a40.average_after_one_1_star:.2f}\nGoogle shows {a40.shown_after:.1f}", (40, a40.drop_in_stars),
            xytext=(70, 0.2), fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED))
ax.annotate(f"400 reviews: 4.6 → {a400.average_after_one_1_star:.3f}\nGoogle still shows {a400.shown_after:.1f}", (400, a400.drop_in_stars),
            xytext=(500, 0.13), fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED))
ax.set_ylabel("Fall in average rating (stars)")
ax.set_xlabel("Reviews before the 1-star (log scale)")
ax.grid(axis="y", color=GRID, lw=0.8)
ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, 1.02))
frame(fig, "One 1-star review hurts a small business far more",
      "How much a single 1-star review lowers an average rating, by how many reviews the business already has.\n"
      "The fall is (average − 1) ÷ (reviews + 1): ten times the reviews, about a tenth of the damage. Dashed line: a fall of 0.05;\n"
      "smaller falls often leave the rating Google shows unchanged.", top=0.72)
save(fig, "google-reviews-one-1-star-by-review-count.svg",
     "Line chart: one 1-star review lowers a 4.6 average by 0.60 stars at 5 reviews, 0.09 at 40 and 0.009 at 400; at 40 reviews Google's shown rating drops to 4.5, at 400 it stays 4.6.")

# B. The climb: five-stars until Google shows 4.5, starting from 4.2
d = climb[(climb.from_average == 4.2) & (climb.to_rating == 4.5) & climb.reviews_now.isin([10, 20, 40, 100, 200, 400])]
fig, ax = plt.subplots(figsize=(10.5, 5.4))
xs = range(len(d))
b1 = ax.bar([x - 0.2 for x in xs], d.five_stars_until_google_shows_target, 0.38, color=BLUE, label="Every new review is 5 stars")
b2 = ax.bar([x + 0.2 for x in xs], d.reviews_averaging_4_8_until_google_shows_target.astype(int), 0.38, color="#93c5fd",
            label="New reviews average 4.8 stars")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 4, f"{int(b.get_height())}", ha="center", fontsize=9.5, color=INK)
ax.set_xticks(list(xs), [f"{n:,} reviews now" for n in d.reviews_now])
ax.set_ylabel("New reviews needed")
ax.grid(axis="y", color=GRID, lw=0.8)
ax.legend(frameon=False, loc="upper left")
frame(fig, "…and makes every climb longer for a big one",
      "New reviews needed to lift an average of exactly 4.2 until Google shows 4.5 (a true average of 4.45 or more).\n"
      "The number grows in step with the reviews you already have.")
save(fig, "google-reviews-climb-4-2-to-4-5.svg",
     "Bar chart: to lift a 4.2 average until Google shows 4.5 takes 19 five-star reviews in a row at 40 reviews, 46 at 100 and 182 at 400; if new reviews average 4.8 it takes 29, 72 and 286.")
print("charts written to", CH)
