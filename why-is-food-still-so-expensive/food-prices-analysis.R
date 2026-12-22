# Why is food still so expensive when inflation has fallen? Independent R cross-check (Truth with Data, Dec 2026)
#
#   Rscript food-prices-analysis.R DATA_DIR
#
# Base R only. Reads the processed tables written by food-prices-analysis.py and recomputes every headline number
# from the index levels (not from the Python change columns), then compares with food-prices-summary.json.
args <- commandArgs(trailingOnly = TRUE)
d <- if (length(args)) args[1] else "data"
m <- read.csv(file.path(d, "food-prices-uk-monthly-2019-2026.csv"), stringsAsFactors = FALSE)
it <- read.csv(file.path(d, "food-prices-items-2021-2026.csv"), stringsAsFactors = FALSE)
txt <- paste(readLines(file.path(d, "food-prices-summary.json"), warn = FALSE), collapse = "")
num <- function(key) as.numeric(sub(paste0('.*"', key, '": *(-?[0-9.]+).*'), "\\1", txt))
pct <- function(a, b) round((a / b - 1) * 100, 1)
at <- function(col, month) m[[col]][m$month == month]

base <- "2021-01"
latest <- max(m$month[!is.na(m$cpi_food)])
awe_month <- max(m$month[!is.na(m$awe_weekly_gbp)])
items <- it[it$level == "item", ]
food_chg <- pct(at("cpi_food", latest), at("cpi_food", base))
pay_chg <- pct(at("awe_weekly_gbp", awe_month), at("awe_weekly_gbp", base))
f_since <- m$cpi_food[m$month > base]
rate_peak_month <- m$month[m$month >= base][which.max(m$cpi_food_annual_rate[m$month >= base])]
item_chg <- pct(items$index_latest, items$jan_2021)
us <- m[!is.na(m$us_cpi_food_at_home), ]

r <- c(
  food_change_since_base_pct = food_chg,
  all_items_change_since_base_pct = pct(at("cpi_all_items", latest), at("cpi_all_items", base)),
  food_annual_rate_peak = max(m$cpi_food_annual_rate[m$month >= base]),
  food_change_since_rate_peak_pct = pct(at("cpi_food", latest), at("cpi_food", rate_peak_month)),
  months_food_prices_fell = sum(diff(m$cpi_food[m$month >= base]) < 0),
  pay_change_since_base_pct = pay_chg,
  pay_in_food_terms_change_pct = round(((at("awe_weekly_gbp", awe_month) / at("awe_weekly_gbp", base)) /
                                          (at("cpi_food", awe_month) / at("cpi_food", base)) - 1) * 100, 1),
  items_total = nrow(items),
  items_up_more_than_food_avg = sum(item_chg > food_chg),
  items_up_more_than_pay = sum(item_chg > pay_chg),
  items_below_jan_2021 = sum(items$index_latest < items$jan_2021),
  items_down_5pct_or_more_from_peak = sum(pct(items$index_latest, items$peak_index) <= -5),
  items_fell_last_12m = sum(items$index_latest < items$index_year_ago),
  inputs_change_pct = pct(at("ppi_food_manufacturing_inputs", latest), at("ppi_food_manufacturing_inputs", base)),
  factory_gate_change_pct = pct(at("ppi_food_factory_gate", latest), at("ppi_food_factory_gate", base)),
  eu27_change_pct = pct(at("eu27_hicp_food", latest), at("eu27_hicp_food", base)),
  us_change_pct = pct(tail(us$us_cpi_food_at_home, 1), at("us_cpi_food_at_home", base)),
  shop_100_now = round(100 * at("cpi_food", latest) / at("cpi_food", base), 2)
)
py <- sapply(names(r), num)
out <- data.frame(measure = names(r), r = unname(r), python = unname(py), diff = round(unname(r - py), 4))
print(out, row.names = FALSE)
cat(sprintf("\nPeak of the annual rate: %s; latest month: %s; pay to: %s\n", rate_peak_month, latest, awe_month))
cat(sprintf("Item changes recomputed from index levels vs Python column: max abs difference %.3f points\n",
            max(abs(item_chg - items$change_since_jan_2021_pct))))
top <- items[order(-item_chg), ][1:5, ]
cat("Biggest rises:", paste0(top$name, " +", round(sort(item_chg, decreasing = TRUE)[1:5]), "%", collapse = "; "), "\n")
if (any(abs(out$diff) > 0.05)) stop("R and Python disagree") else cat("All headline numbers match the Python results.\n")
