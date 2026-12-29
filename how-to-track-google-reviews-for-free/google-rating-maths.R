# Independent R cross-check of google-rating-maths.py
# (How to Track Your Google Reviews Without Paying for a Tool, truthwithdata.com)
#
#   Rscript google-rating-maths.R [data_dir]
#
# Recomputes every table from the formulas, using integer arithmetic in tenths of a
# star so that ceilings are exact, and compares with the CSVs written by Python.

args <- commandArgs(trailingOnly = TRUE)
dir <- if (length(args) > 0) args[1] else "."

# Ratings in tenths (4.6 -> 46) keep everything in integers.
ceil_div <- function(a, b) ifelse(a <= 0, 0, (a + b - 1) %/% b)
fives_to_undo <- function(r10, bad) ceil_div(r10 - 10 * bad, 50 - r10)
shown10 <- function(num, den) floor((20 * num + den) / (2 * den))  # mean in tenths, rounded half up

# 1. Repair bill
py <- read.csv(file.path(dir, "google-rating-repair-bill.csv"))
r10 <- round(py$start_average * 10)
chk1 <- all(fives_to_undo(r10, 1) == py$five_stars_to_undo_one_1_star,
            fives_to_undo(r10, 2) == py$five_stars_to_undo_one_2_star,
            fives_to_undo(r10, 3) == py$five_stars_to_undo_one_3_star)
cat("Repair bill matches Python:", chk1, "\n")
print(setNames(fives_to_undo(40:49, 1), sprintf("%.1f", (40:49) / 10)))

# 2. One 1-star, by review count
py <- read.csv(file.path(dir, "google-rating-one-1-star-by-review-count.csv"))
r10 <- round(py$start_average * 10); n <- py$reviews_before
after <- (n * r10 / 10 + 1) / (n + 1)
shown_after <- shown10(n * r10 + 10, 10 * (n + 1)) / 10
chk2 <- all(abs(after - py$average_after_one_1_star) < 1e-4, abs(shown_after - py$shown_after) < 1e-9)
cat("One 1-star table matches Python:", chk2, "\n")

# 3. The climb
py <- read.csv(file.path(dir, "google-rating-climb-by-review-count.csv"))
a <- round(py$from_average * 10); t <- round(py$to_rating * 10); n <- py$reviews_now
k_true <- ceil_div(n * (t - a), 50 - t)
# shown target t once the mean reaches t - 0.05: work in twentieths
k_shown <- ceil_div(n * (2 * t - 1 - 2 * a), 100 - (2 * t - 1))
k_48 <- ifelse(96 <= 2 * t - 1, NA, ceil_div(n * (2 * t - 1 - 2 * a), 96 - (2 * t - 1)))
py48 <- suppressWarnings(as.numeric(py$reviews_averaging_4_8_until_google_shows_target))
chk3 <- all(k_true == py$five_stars_to_average_target,
            k_shown == py$five_stars_until_google_shows_target,
            (is.na(k_48) & is.na(py48)) | (!is.na(k_48) & !is.na(py48) & k_48 == py48))
cat("Climb table matches Python:", chk3, "\n")
cat("4.2 -> 4.5 at 40 and 400 reviews (true average):",
    k_true[py$from_average == 4.2 & py$to_rating == 4.5 & n %in% c(40, 400)], "\n")

# 4. Precision of the implied average of new reviews
py <- read.csv(file.path(dir, "google-rating-new-review-average-precision.csv"))
err <- round(0.05 * (2 * py$reviews_at_start + py$new_reviews) / py$new_reviews, 2)
chk4 <- all(abs(err - py$worst_case_error_in_stars) < 1e-9)
cat("Precision table matches Python:", chk4, "\n")

if (all(chk1, chk2, chk3, chk4)) cat("All tables match the Python results.\n") else quit(status = 1)
