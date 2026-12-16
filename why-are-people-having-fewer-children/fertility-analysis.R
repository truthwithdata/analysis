# Independent R cross-check for 'Why are people having fewer children?' (Truth with Data, Dec 2026)
# Usage: Rscript fertility-analysis.R DATA_DIR      (base R only)
# Re-implements the headline numbers from the nine input tables and compares them with the Python outputs.
args <- commandArgs(trailingOnly = TRUE)
D <- if (length(args)) args[1] else "."
rd <- function(n) read.csv(file.path(D, n), check.names = FALSE, stringsAsFactors = FALSE)
REP <- 2.1
tfr <- rd("fertility-wpp-tfr-by-country-1950-2100.csv")
tfr <- tfr[tfr$iso3 != "VAT", ]
other <- rd("fertility-wpp-other-indicators.csv")
pop24 <- setNames(other$population_thousands[other$year == 2024], other$iso3[other$year == 2024])
obs <- as.character(1950:2024)

# 1. Crossing year: first year below 2.1 after the 1950-2024 peak
cross_year <- apply(tfr[, obs], 1, function(v) {
  v <- as.numeric(v); pk <- which.max(v)
  i <- which(v[pk:length(v)] < REP)
  if (length(i)) as.integer(obs[pk + i[1] - 1]) else NA_integer_
})
below <- !is.na(cross_year) & tfr[["2024"]] < REP
cat(sprintf("Countries: %d; below 2.1 in 2024: %d; share of population: %.4f\n", nrow(tfr), sum(below),
            sum(pop24[tfr$iso3[below]]) / sum(pop24[tfr$iso3])))
cat("Crossed, now back above:", paste(tfr$country[!is.na(cross_year) & !below], collapse = ", "), "\n")
cat("Crossings by decade:\n"); print(table(cut(cross_year[below], c(0, 1969, 1979, 1989, 1999, 2009, 2019, 2024),
                                               labels = c("<1970", "1970s", "1980s", "1990s", "2000s", "2010s", "2020-24"))))
py <- rd("fertility-crossing-year-by-country.csv")
m <- merge(data.frame(iso3 = tfr$iso3, r_year = cross_year), py[, c("iso3", "crossing_year")], by = "iso3")
cat("Crossing years identical to Python:", identical(is.na(m$r_year), is.na(m$crossing_year)) &&
      all(m$r_year == m$crossing_year, na.rm = TRUE), "\n")

# 2. Income and fertility, countries with 1m+ people, TFR 2023
wdi <- rd("fertility-wdi-latest-2019-2024.csv")
cc <- merge(data.frame(iso3 = tfr$iso3, tfr_2023 = tfr[["2023"]]), wdi, by = "iso3")
cc <- cc[!is.na(pop24[cc$iso3]) & pop24[cc$iso3] >= 1000, ]
g <- cc[!is.na(cc$gdp_pc_ppp), ]
fit <- lm(tfr_2023 ~ log2(gdp_pc_ppp), data = g)
cat(sprintf("Income slope per doubling %.3f (R2 %.3f, n %d)\n", coef(fit)[2], summary(fit)$r.squared, nrow(g)))
bands <- list(c(0, 5000), c(5000, 20000), c(20000, 40000), c(40000, Inf))
for (b in bands) {
  s <- g[g$gdp_pc_ppp >= b[1] & g$gdp_pc_ppp < b[2], ]
  f <- lm(tfr_2023 ~ log2(gdp_pc_ppp), data = s)
  cat(sprintf("  $%s-%s: n %d, median TFR %.2f, slope %.3f\n", b[1], b[2], nrow(s), median(s$tfr_2023), coef(f)[2]))
}
for (v in c("female_tertiary_enrol", "urban_share", "female_lfp")) {
  x <- cc[!is.na(cc[[v]]), ]
  cat(sprintf("  Spearman rho, TFR vs %s: %.3f (n %d)\n", v, cor(x$tfr_2023, x[[v]], method = "spearman"), nrow(x)))
}

# 3. Multivariable model, standardised predictors, HC1 robust standard errors
M <- cc[complete.cases(cc[, c("gdp_pc_ppp", "female_tertiary_enrol", "urban_share", "female_lfp", "infant_mortality_wb")]), ]
Z <- scale(data.frame(log2_gdp = log2(M$gdp_pc_ppp), female_tertiary_enrol = M$female_tertiary_enrol, urban_share = M$urban_share,
                      female_lfp = M$female_lfp, log_infant_mortality = log(M$infant_mortality_wb)))
X <- cbind(1, Z); y <- M$tfr_2023
b <- solve(t(X) %*% X, t(X) %*% y); e <- as.vector(y - X %*% b)
n <- nrow(X); k <- ncol(X); XtXi <- solve(t(X) %*% X)
V <- XtXi %*% t(X) %*% diag(e^2) %*% X %*% XtXi * n / (n - k)
reg <- data.frame(term = c("intercept", colnames(Z)), coef = round(as.vector(b), 4), se_hc1 = round(sqrt(diag(V)), 4))
print(reg, row.names = FALSE)
pyreg <- rd("fertility-regression-2023.csv")
cat(sprintf("Regression: n %d, R2 %.3f; max abs difference vs Python %.2e\n", n, 1 - sum(e^2) / sum((y - mean(y))^2),
            max(abs(reg$coef - pyreg$coef_per_sd), abs(reg$se_hc1 - pyreg$se_hc1))))

# 4. England and Wales: postponed or forgone (each cohort against women born in 1953)
coh <- rd("fertility-england-wales-cohorts-1920-2034.csv")
ref <- coh[coh$cohort == 1953, ]
for (c in c(1965, 1979, 1990, 2000)) {
  r <- coh[coh$cohort == c, ]
  d30 <- ref$children_by_30 - r$children_by_30; dc <- ref$completed_family_size - r$completed_family_size
  cat(sprintf("  Born %d: %.2f by 30, %.2f completed (%s); %.0f%% of the gap at 30 made up\n", c, r$children_by_30,
              r$completed_family_size, r$status, 100 * (1 - dc / d30)))
}
uk <- rd("fertility-england-wales-annual-1938-2025.csv")
u <- function(y, cols) sum(uk[uk$year == y, cols]) * 5 / 1000
cat(sprintf("Births per woman before 30: %.3f (2010) -> %.3f (2025); from 30: %.3f -> %.3f\n",
            u(2010, c("asfr_under20", "asfr_20_24", "asfr_25_29")), u(2025, c("asfr_under20", "asfr_20_24", "asfr_25_29")),
            u(2010, c("asfr_30_34", "asfr_35_39", "asfr_40plus")), u(2025, c("asfr_30_34", "asfr_35_39", "asfr_40plus"))))

# 5. India, NFHS-5
ind <- rd("fertility-india-states-nfhs-1992-2021.csv")
ind <- ind[ind$state != "All India" & !is.na(ind$nfhs5_2019_21), ]
cat(sprintf("India: %d of %d states and UTs below 2.1 in NFHS-5\n", sum(ind$nfhs5_2019_21 < REP), nrow(ind)))
