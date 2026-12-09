# Are British winters really getting milder? Independent R re-implementation (Truth with Data, Dec 2026).
# Usage: Rscript uk-winters-analysis.R DATA_DIR
# Recomputes the headline numbers in base R from uk-winters-cet-by-winter-1660-2027.csv and checks them against the
# files written by uk-winters-analysis.py (ranked winters, by-period and trends).

args <- commandArgs(trailingOnly = TRUE)
d <- if (length(args) > 0) args[1] else "data"
a <- read.csv(file.path(d, "uk-winters-cet-by-winter-1660-2027.csv"))
w <- a[a$complete == 1, ]
W0 <- min(w$winter); W1 <- max(w$winter)
between <- function(lo, hi) w[w$winter >= lo & w$winter <= hi, ]
ok <- function(x, y, tol = 0.006) if (isTRUE(abs(x - y) <= tol)) "OK" else "MISMATCH"

base <- mean(between(1961, 1990)$djf_mean)
o <- w[order(w$djf_mean, w$winter), c("winter", "djf_mean")]
cat(sprintf("Winters %d-%d: 1961-1990 average %.2f C\n", W0, W1, base))
cat("Ten coldest:", paste0(o$winter[1:10], " (", o$djf_mean[1:10], ")", collapse = ", "), "\n")
m <- w[order(-w$djf_mean, -w$winter), c("winter", "djf_mean")]
cat("Ten mildest:", paste0(m$winter[1:10], " (", m$djf_mean[1:10], ")", collapse = ", "), "\n")
rk <- read.csv(file.path(d, "uk-winters-ranked-1660-2026.csv"))
r_rank <- rank(w$djf_mean, ties.method = "min")
cat("Ranks match Python:", ifelse(all(r_rank == rk$rank_coldest[match(w$winter, rk$winter)]), "OK", "MISMATCH"), "\n")

per <- read.csv(file.path(d, "uk-winters-by-period.csv"))
for (i in seq_len(nrow(per))) {
  e <- between(per$start[i], per$end[i])
  mu <- mean(e$djf_mean); cw <- sum(e$djf_mean < 2); fr <- mean(e$frost_nights, na.rm = TRUE)
  cat(sprintf("%-10s winter %.2f C (Python %.2f, %s), < 2 C: %d (Python %d), frost nights %s (Python %s)\n",
              per$period[i], mu, per$winter_mean[i], ok(mu, per$winter_mean[i]), cw, per$cold_winters_below_2[i],
              ifelse(is.nan(fr), "-", sprintf("%.1f", fr)), ifelse(is.na(per$frost_nights[i]), "-", sprintf("%.1f", per$frost_nights[i]))))
}

pre <- between(W0, 1989)$djf_mean; post <- between(1990, W1)$djf_mean
tab <- matrix(c(sum(post < 2), sum(post >= 2), sum(pre < 2), sum(pre >= 2)), nrow = 2, byrow = TRUE)
ft <- fisher.test(tab, alternative = "less")
cat(sprintf("Winters below 2 C: %d of %d before 1990, %d of %d since; Fisher one-sided p = %.2g\n",
            tab[2, 1], length(pre), tab[1, 1], length(post), ft$p.value))

tr <- read.csv(file.path(d, "uk-winters-trends.csv"))
for (i in seq_len(nrow(tr))) {
  e <- between(tr$start[i], tr$end[i]); e <- e[!is.na(e[[tr$series[i]]]), ]
  x <- e$winter; v <- e[[tr$series[i]]]; n <- length(x)
  fit <- lm(v ~ x); res <- resid(fit)
  r1 <- cor(res[-n], res[-1])
  neff <- if (r1 > 0) n * (1 - r1) / (1 + r1) else n
  se <- summary(fit)$coefficients[2, 2] * sqrt((n - 2) / max(neff - 2, 1))
  b <- coef(fit)[2]
  cat(sprintf("Trend %-18s %d-%d: %+.3f per decade (95%% CI %+.3f to %+.3f) Python %+.3f [%+.3f, %+.3f] %s\n",
              tr$series[i], tr$start[i], tr$end[i], 10 * b, 10 * (b - 1.96 * se), 10 * (b + 1.96 * se),
              tr$per_decade[i], tr$ci_low[i], tr$ci_high[i], ok(10 * b, tr$per_decade[i], 0.0015)))
}
cat(sprintf("Last winter below 2 C: %d\n", max(w$winter[w$djf_mean < 2])))
