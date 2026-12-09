# Are British summers really getting hotter? Independent R re-implementation (Truth with Data, Dec 2026).
# Usage: Rscript uk-summers-analysis.R DATA_DIR
# Recomputes the headline numbers from the processed HadCET table (uk-summers-cet-yearly-1659-2026.csv) in base R and
# checks them against the files written by uk-summers-analysis.py (by-period, trends and ranked summers).

args <- commandArgs(trailingOnly = TRUE)
d <- if (length(args) > 0) args[1] else "data"
y <- read.csv(file.path(d, "uk-summers-cet-yearly-1659-2026.csv"))
Y0 <- min(y$year); Y1 <- max(y$year)
between <- function(lo, hi) y[y$year >= lo & y$year <= hi, ]
ok <- function(a, b, tol = 0.006) if (isTRUE(abs(a - b) <= tol)) "OK" else "MISMATCH"

# Baseline and ranking
base <- mean(between(1961, 1990)$jja_mean)
o <- y[order(-y$jja_mean, -y$year), c("year", "jja_mean")]
cat(sprintf("1961-1990 summer average: %.2f C\n", base))
cat("Ten warmest summers:", paste0(o$year[1:10], " (", o$jja_mean[1:10], ")", collapse = ", "), "\n")
cat(sprintf("Of the ten warmest, %d since 2000; record margin %.2f C\n", sum(o$year[1:10] >= 2000), o$jja_mean[1] - o$jja_mean[2]))
rk <- read.csv(file.path(d, "uk-summers-ranked-1659-2026.csv"))
r_rank <- rank(-y$jja_mean, ties.method = "min")
cat("Ranks match Python:", ifelse(all(r_rank == rk$rank_warmest[match(y$year, rk$year)]), "OK", "MISMATCH"), "\n")

# Eras
per <- read.csv(file.path(d, "uk-summers-by-period.csv"))
for (i in seq_len(nrow(per))) {
  e <- between(per$start[i], per$end[i])
  m <- mean(e$jja_mean); h <- sum(e$jja_mean >= 17); w <- mean(e$djf_mean, na.rm = TRUE)
  cat(sprintf("%-10s summer %.2f C (Python %.2f, %s), >=17 C: %d (Python %d), winter %.2f C (Python %.2f, %s)\n",
              per$period[i], m, per$summer_mean[i], ok(m, per$summer_mean[i]), h, per$summers_ge_17[i],
              w, per$winter_mean[i], ok(w, per$winter_mean[i])))
}

# Hot summers before and after 1990: one-sided Fisher exact test
pre <- between(Y0, 1989)$jja_mean; post <- between(1990, Y1)$jja_mean
tab <- matrix(c(sum(post >= 17), sum(post < 17), sum(pre >= 17), sum(pre < 17)), nrow = 2, byrow = TRUE)
ft <- fisher.test(tab, alternative = "greater")
cat(sprintf("Summers >= 17 C: %d of %d before 1990, %d of %d since; Fisher one-sided p = %.2g\n",
            tab[2, 1], length(pre), tab[1, 1], length(post), ft$p.value))

# Trends with an AR(1)-adjusted standard error
tr <- read.csv(file.path(d, "uk-summers-trends.csv"))
for (i in seq_len(nrow(tr))) {
  e <- between(tr$start[i], tr$end[i]); e <- e[!is.na(e[[tr$series[i]]]), ]
  x <- e$year; v <- e[[tr$series[i]]]; n <- length(x)
  fit <- lm(v ~ x); res <- resid(fit)
  r1 <- cor(res[-n], res[-1])
  neff <- if (r1 > 0) n * (1 - r1) / (1 + r1) else n
  se <- summary(fit)$coefficients[2, 2] * sqrt((n - 2) / max(neff - 2, 1))
  b <- coef(fit)[2]
  cat(sprintf("Trend %-22s %d-%d: %+.3f per decade (95%% CI %+.3f to %+.3f) Python %+.3f [%+.3f, %+.3f] %s\n",
              tr$series[i], tr$start[i], tr$end[i], 10 * b, 10 * (b - 1.96 * se), 10 * (b + 1.96 * se),
              tr$per_decade[i], tr$ci_low[i], tr$ci_high[i],
              ok(10 * b, tr$per_decade[i], 0.0015)))
}

# Hot days and frost nights
cat(sprintf("Days with CET max >= 28 C: %.1f a year 1961-1990, %.1f in %d-%d\n",
            mean(between(1961, 1990)$days_max_ge_28), mean(between(Y1 - 9, Y1)$days_max_ge_28), Y1 - 9, Y1))
full <- y[y$partial_year == 0, ]
cat(sprintf("Frost nights: %.1f a year 1961-1990, %.1f in %d-%d (complete years)\n",
            mean(full$frost_nights_min_lt_0[full$year >= 1961 & full$year <= 1990]),
            mean(full$frost_nights_min_lt_0[full$year >= Y1 - 10 & full$year <= Y1 - 1]), Y1 - 10, Y1 - 1))
cat(sprintf("Winters below 2 C: last one %d\n", max(y$year[!is.na(y$djf_mean) & y$djf_mean < 2])))
