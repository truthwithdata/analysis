# How to track your Google reviews (and your competitors') without paying for a tool

Article: https://truthwithdata.com/blog/how-to-track-google-reviews-for-free.html · Calculator: https://truthwithdata.com/tools/google-rating-calculator.html

A free, vendor-neutral method for tracking Google ratings and review counts: Business Profile notifications, a weekly Google Sheet, and a free Apps Script (`google-review-tracker.gs`) that adds each week's row, writes a summary tab and emails you every Monday. The script deliberately does **not** fetch ratings from Google: Google's Places API policies restrict storing Places content such as ratings (only the place ID is exempt), so the tracker stores only numbers you record yourself.

The rating tables follow from the definition of an average, so there is no external dataset. A Google rating is treated as the mean of all star ratings, shown to one decimal place and rounded half up (Google doesn't publish its exact rule). The Python script uses exact fractions; the R script recomputes every table independently with integer arithmetic and checks it against the Python output.

## Source data

No external data is used. The Google policy and pricing facts cited in the article were checked on 29 December 2026 against these pages:

| Page | Publisher | Used for |
| --- | --- | --- |
| [Core services pricing list](https://developers.google.com/maps/billing-and-pricing/pricing) (last updated 16 Dec 2026) | Google Maps Platform | Place Details Enterprise: 1,000 free billable events a month, then $20 per 1,000 |
| [Place data fields (New)](https://developers.google.com/maps/documentation/places/web-service/data-fields) (16 Dec 2026) | Google Maps Platform | `rating` and `userRatingCount` are Place Details Enterprise fields |
| [Policies and attributions for Places API](https://developers.google.com/maps/documentation/places/web-service/policies) (19 Dec 2026) | Google Maps Platform | Caching and scraping restrictions |
| [Service Specific Terms](https://cloud.google.com/maps-platform/terms/maps-service-terms) (last modified 15 Oct 2026) | Google Maps Platform | Places caching: latitude/longitude up to 30 days; place ID |
| [Manage your notifications](https://support.google.com/business/answer/7198436?hl=en-my) | Google Business Profile Help | "Customer activity" review notifications |

## Run

```bash
pip install pandas matplotlib cairosvg pillow
python google-rating-maths.py data            # writes the 4 CSVs and the summary JSON in data/
Rscript google-rating-maths.R data            # independent R cross-check (base R only)
python google-rating-charts.py data charts [TWD_Logo_white.png]   # the article's figures
```

To use the tracker: create a Google Sheet, open Extensions > Apps Script, paste `google-review-tracker.gs`, save, reload the sheet and use the **Review tracker** menu (set up, fill in the Businesses tab, start weekly emails).

## Outputs (`data/`)

| File | Contents |
| --- | --- |
| `google-rating-repair-bill.csv` | Five-star reviews needed to undo one 1-, 2- or 3-star review, starting averages 3.5 to 4.9 (does not depend on review count) |
| `google-rating-one-1-star-by-review-count.csv` | Average and shown rating after one 1-star, for starting averages 4.2, 4.5, 4.6, 4.8 and 5 to 2,000 reviews |
| `google-rating-climb-by-review-count.csv` | New reviews needed to reach 6 target ratings (true average, and until Google shows the target), if all are 5 stars or they average 4.8 |
| `google-rating-new-review-average-precision.csv` | Worst-case error of the implied average of new reviews, given Google's rounding |
| `google-rating-maths-summary.json` | Every headline number in the article |
| `google-review-tracker-template.csv` | Blank weekly tracker layout for Google Sheets |

Headline results: undoing one 1-star takes 9 five-stars at a 4.6 average (3 at 4.0, 19 at 4.8, 39 at 4.9) at any review count; one 1-star moves a 4.6 average by 0.088 at 40 reviews and 0.009 at 400; going from 4.2 to a shown 4.5 takes 19 five-stars in a row at 40 reviews and 182 at 400.
