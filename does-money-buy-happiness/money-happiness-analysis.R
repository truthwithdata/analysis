# Does money buy happiness? Independent R re-implementation (Truth with Data, Dec 2026).
# Usage: Rscript money-happiness-analysis.R DATA_DIR      (base R only)
# Recomputes the headline numbers from the three input tables and checks them against the Python outputs.

args <- commandArgs(trailingOnly = TRUE)
D <- if (length(args) > 0) args[1] else "."
rd <- function(f) read.csv(file.path(D, f), stringsAsFactors = FALSE, check.names = FALSE)
panel <- merge(rd("money-happiness-panel-2011-2025.csv"), rd("money-happiness-countries.csv"), by = "country", all.x = TRUE)
fac <- rd("money-happiness-whr-factors-2025.csv")
panel$lg <- log2(panel$gdp_pc_ppp)
LATEST <- max(panel$year); FIRST <- min(panel$year)

# 1. Cross-section, latest window
cs <- panel[panel$year == LATEST & !is.na(panel$gdp_pc_ppp), ]
m <- lm(ladder ~ lg, data = cs)
ci <- confint(m)["lg", ]
cat(sprintf("Cross-section %d-%d: %d countries; slope %.3f per doubling (95%% CI %.3f to %.3f); R2 %.3f; linear-$ R2 %.3f\n",
            LATEST - 2, LATEST, nrow(cs), coef(m)[2], ci[1], ci[2], summary(m)$r.squared,
            summary(lm(ladder ~ I(gdp_pc_ppp / 10000), data = cs))$r.squared))
q <- lm(ladder ~ I(lg - mean(lg)) + I((lg - mean(lg))^2), data = cs)
cat(sprintf("Log-quadratic term %.4f (t = %.2f)\n", coef(q)[3], summary(q)$coefficients[3, 3]))
rich <- cs[cs$gdp_pc_ppp >= 50000, ]
mr <- lm(ladder ~ lg, data = rich)
cat(sprintf("Countries >= $50,000: n = %d, slope %.3f (95%% CI %.3f to %.3f)\n", nrow(rich), coef(mr)[2], confint(mr)[2, 1], confint(mr)[2, 2]))
cs$residual <- resid(m)
o <- cs[order(-cs$residual), c("country", "residual")]
cat("Over: ", paste(sprintf("%s %+.2f", head(o$country, 5), head(o$residual, 5)), collapse = "; "), "\n")
cat("Under:", paste(sprintf("%s %+.2f", rev(tail(o$country, 5)), rev(tail(o$residual, 5))), collapse = "; "), "\n")

# 2. Slope by window
yrs <- sort(unique(panel$year))
by_year <- t(sapply(yrs, function(y) {
  g <- panel[panel$year == y & !is.na(panel$gdp_pc_ppp), ]
  mm <- lm(ladder ~ lg, data = g)
  c(year = y, n = nrow(g), slope = unname(coef(mm)[2]), r2 = summary(mm)$r.squared)
}))
cat(sprintf("Slope per doubling across windows: %.3f to %.3f; R2 %.3f to %.3f\n",
            min(by_year[, "slope"]), max(by_year[, "slope"]), min(by_year[, "r2"]), max(by_year[, "r2"])))

# 3. Change within countries, first to latest window
a <- panel[panel$year == FIRST, c("country", "ladder", "lg")]
b <- panel[panel$year == LATEST, c("country", "ladder", "lg")]
ch <- na.omit(merge(a, b, by = "country", suffixes = c("_start", "_end")))
ch$d_ladder <- ch$ladder_end - ch$ladder_start
ch$d_lg <- ch$lg_end - ch$lg_start
mc <- lm(d_ladder ~ d_lg, data = ch)
cat(sprintf("Change: %d countries; slope %.3f per doubling; R2 %.3f; Spearman %.3f; richer %.0f%%, happier %.0f%%\n",
            nrow(ch), coef(mc)[2], summary(mc)$r.squared, cor(ch$d_lg, ch$d_ladder, method = "spearman"),
            100 * mean(ch$d_lg > 0), 100 * mean(ch$d_ladder > 0)))

# Two-way fixed effects (country and window), countries with 5+ windows
fe <- panel[!is.na(panel$gdp_pc_ppp), ]
fe <- fe[fe$country %in% names(which(table(fe$country) >= 5)), ]
mf <- lm(ladder ~ lg + factor(country) + factor(year), data = fe)
cat(sprintf("Fixed effects: %.3f per doubling, %d countries, %d country-windows\n", coef(mf)["lg"], length(unique(fe$country)), nrow(fe)))

# 4. Shapley decomposition of R2 over WHR's six factors
F <- c("x_gdp", "x_social", "x_health", "x_freedom", "x_generosity", "x_corruption")
ff <- na.omit(fac[, c("ladder", F)])
r2 <- function(vars) if (length(vars) == 0) 0 else summary(lm(reformulate(vars, "ladder"), data = ff))$r.squared
shap <- sapply(F, function(f) {
  others <- setdiff(F, f); tot <- 0
  for (k in 0:length(others)) {
    sets <- if (k == 0) list(character(0)) else combn(others, k, simplify = FALSE)
    for (S in sets) tot <- tot + factorial(k) * factorial(length(F) - k - 1) / factorial(length(F)) * (r2(c(S, f)) - r2(S))
  }
  tot
})
full <- r2(F)
cat(sprintf("Six factors R2 %.3f; GDP alone %.3f\n", full, r2("x_gdp")))
print(round(sort(shap / full, decreasing = TRUE), 3))

# 5. Check against the Python outputs
py <- rd("money-happiness-by-country-2025.csv")
k <- merge(py[, c("country", "residual")], cs[, c("country", "residual")], by = "country")
cat(sprintf("Residuals: %d matched, max abs difference vs Python %.2e\n", nrow(k), max(abs(k$residual.x - k$residual.y))))
pf <- rd("money-happiness-factors-2025.csv")
cat(sprintf("Shapley shares: max abs difference vs Python %.2e\n",
            max(abs(sort(pf$share_of_explained) - sort(unname(shap / full))))))
pc <- rd("money-happiness-fit-by-year-2011-2025.csv")
cat(sprintf("Slopes by window: max abs difference vs Python %.2e\n", max(abs(pc$slope_per_doubling - by_year[, "slope"]))))
