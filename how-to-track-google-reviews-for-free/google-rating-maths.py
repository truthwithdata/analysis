"""Google rating maths: the tables behind
"How to Track Your Google Reviews (and Your Competitors') Without Paying for a Tool"
https://truthwithdata.com/blog/how-to-track-google-reviews-for-free.html

No external data: every number follows from the definition of an average.
A Google rating is shown to one decimal place; we treat it as the mean of all
star ratings, rounded half up (Google does not publish its exact rounding rule,
and the shown figure can differ slightly from a simple mean, e.g. after
reviews are removed). Exact fractions are used so that ceilings are exact.

    python3 google-rating-maths.py [out_dir]     # writes 4 CSVs and a JSON summary
"""
import csv
import json
import math
import os
import sys
from fractions import Fraction as F

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)


def d(x):
    """Decimal string -> exact Fraction (avoids 4.6 being 4.59999...)."""
    return F(str(x))


def shown(mean):
    """Google-style display: one decimal, half up."""
    return math.floor(mean * 10 + F(1, 2)) / 10


def ceil_frac(x):
    return math.ceil(x) if x > 0 else 0


def fives_to_undo(r, bad):
    """Five-star reviews needed to bring an average of exactly r back to r after
    one review of `bad` stars. (n r + bad + 5k) / (n + 1 + k) >= r  <=>  k >= (r - bad) / (5 - r).
    Independent of how many reviews you have."""
    return ceil_frac((r - bad) / (5 - r))


def reviews_to_reach(n, r, target, new_avg=F(5)):
    """New reviews averaging `new_avg` stars needed to lift an average of exactly r
    over n reviews to at least `target`: k >= n (target - r) / (new_avg - target)."""
    if target <= r:
        return 0
    if new_avg <= target:
        return None  # never: new reviews at or below the target can't lift you to it
    return ceil_frac(n * (target - r) / (new_avg - target))


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name} ({len(rows)} rows)")


# 1. The repair bill: five-stars needed to undo one bad review
starts = [d(x / 10) for x in range(35, 50)]
rows = []
for r in starts:
    rows.append([f"{float(r):.1f}", fives_to_undo(r, 1), fives_to_undo(r, 2), fives_to_undo(r, 3)])
write("google-rating-repair-bill.csv",
      ["start_average", "five_stars_to_undo_one_1_star", "five_stars_to_undo_one_2_star", "five_stars_to_undo_one_3_star"],
      rows)
repair = {float(r): fives_to_undo(r, 1) for r in starts}

# 2. How far one 1-star drags you, by number of reviews
counts = [5, 10, 20, 40, 60, 100, 150, 200, 400, 1000, 2000]
rows = []
for r in [d("4.2"), d("4.5"), d("4.6"), d("4.8")]:
    for n in counts:
        new = (n * r + 1) / (n + 1)
        rows.append([float(r), n, round(float(new), 4), round(float(r - new), 4),
                     float(shown(r)), float(shown(new)), "yes" if shown(new) != shown(r) else "no"])
write("google-rating-one-1-star-by-review-count.csv",
      ["start_average", "reviews_before", "average_after_one_1_star", "drop_in_stars",
       "shown_before", "shown_after", "shown_rating_changes"], rows)

# 3. The climb: new reviews needed to reach a target, by number of reviews
pairs = [("4.0", "4.5"), ("4.2", "4.5"), ("4.3", "4.6"), ("4.5", "4.8"), ("4.6", "4.8"), ("4.7", "4.9")]
rows = []
for a, b in pairs:
    r, t = d(a), d(b)
    for n in counts:
        k_true = reviews_to_reach(n, r, t)
        k_shown = reviews_to_reach(n, r, t - F(1, 20))  # shows t once the mean reaches t - 0.05
        k_48 = reviews_to_reach(n, r, t - F(1, 20), F(48, 10))
        rows.append([a, b, n, k_true, k_shown, "never" if k_48 is None else k_48])
write("google-rating-climb-by-review-count.csv",
      ["from_average", "to_rating", "reviews_now", "five_stars_to_average_target",
       "five_stars_until_google_shows_target", "reviews_averaging_4_8_until_google_shows_target"], rows)

# 4. How precisely can you infer the average of your newest reviews?
# implied = (R2 N2 - R1 N1) / (N2 - N1). Each shown rating can be off by up to 0.05,
# so the implied average can be off by up to 0.05 (N1 + N2) / (N2 - N1).
rows = []
for n in [20, 50, 100, 200, 500, 1000]:
    for new in [1, 2, 5, 10, 20, 50, 100]:
        err = 0.05 * (n + n + new) / new
        rows.append([n, new, round(err, 2), "yes" if err <= 0.5 else "no"])
write("google-rating-new-review-average-precision.csv",
      ["reviews_at_start", "new_reviews", "worst_case_error_in_stars", "within_half_a_star"], rows)

c = {}
with open(os.path.join(OUT, "google-rating-climb-by-review-count.csv")) as f:
    for row in csv.DictReader(f):
        c[(row["from_average"], row["to_rating"], int(row["reviews_now"]))] = row

summary = {
    "assumptions": "Rating = mean of star ratings, shown to one decimal rounded half up. Exact arithmetic.",
    "five_stars_to_undo_one_1_star": {str(k): v for k, v in repair.items() if k >= 4.0},
    "one_1_star_drop_from_4_6": {
        "at_40_reviews": round(float(d("3.6") / 41), 3),
        "at_400_reviews": round(float(d("3.6") / 401), 3),
        "shown_at_40": float(shown((40 * d("4.6") + 1) / 41)),
        "shown_at_400": float(shown((400 * d("4.6") + 1) / 401)),
    },
    "climb_4_2_to_4_5_true_average": {
        "at_40_reviews": int(c[("4.2", "4.5", 40)]["five_stars_to_average_target"]),
        "at_400_reviews": int(c[("4.2", "4.5", 400)]["five_stars_to_average_target"]),
    },
    "climb_4_2_to_shown_4_5": {
        "at_40_reviews": int(c[("4.2", "4.5", 40)]["five_stars_until_google_shows_target"]),
        "at_400_reviews": int(c[("4.2", "4.5", 400)]["five_stars_until_google_shows_target"]),
    },
    "new_review_average_needs_growth_of": "new reviews >= 2/9 (about 22%) of the starting count before the implied average of the new reviews is good to +/-0.5 stars in the worst case",
}
with open(os.path.join(OUT, "google-rating-maths-summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary, indent=2))
