# Level 2. Motor frequency GLM and excess-of-loss pricing on real claims.
#   Rscript analysis.R      (base R plus MASS, which ships with R)
library(MASS)
args <- commandArgs(FALSE)
here <- dirname(normalizePath(sub("--file=", "", args[grep("--file=", args)])))
data_dir <- file.path(here, "..", "data")
out <- file.path(here, "results")
dir.create(out, showWarnings = FALSE)
save <- function(x, name) write.csv(x, file.path(out, name), row.names = FALSE, quote = FALSE)

# ---- Part A: who should pay what for motor cover? ----
motor <- read.csv(file.path(data_dir, "motor_1973.csv"))
motor$district <- factor(motor$district)
motor$car_group <- factor(motor$car_group, levels = c("<1l", "1-1.5l", "1.5-2l", ">2l"))
motor$age_band <- factor(motor$age_band, levels = c("<25", "25-29", "30-35", ">35"))
# Reference cell is the largest one, so relativities read against the typical policy.
for (f in c("district", "car_group", "age_band")) {
  size <- tapply(motor$holders, motor[[f]], sum)
  motor[[f]] <- relevel(motor[[f]], names(which.max(size)))
}
main <- glm(claims ~ district + car_group + age_band + offset(log(holders)), poisson, motor)
null <- update(main, . ~ 1 + offset(log(holders)))
pairs <- update(main, . ~ . + (district + car_group + age_band)^2)
nb <- suppressWarnings(glm.nb(claims ~ district + car_group + age_band + offset(log(holders)), motor,
                              control = glm.control(maxit = 100)))
dispersion <- sum(residuals(main, "pearson")^2) / main$df.residual

save(data.frame(
  model = c("No rating factors", "Main effects", "All two-way interactions", "Negative binomial main effects"),
  parameters = c(length(coef(null)), length(coef(main)), length(coef(pairs)), length(coef(nb)) + 1),
  deviance = round(c(deviance(null), deviance(main), deviance(pairs), deviance(nb)), 2),
  residual_df = c(null$df.residual, main$df.residual, pairs$df.residual, nb$df.residual - 1),
  aic = round(c(AIC(null), AIC(main), AIC(pairs), AIC(nb)), 2)
), "motor_models.csv")

tests <- drop1(main, test = "Chisq")
inter <- anova(main, pairs, test = "Chisq")
save(data.frame(
  term = c(rownames(tests)[-1], "all interactions"),
  df = c(tests$Df[-1], inter$Df[2]),
  lr_statistic = round(c(tests$LRT[-1], inter$Deviance[2]), 2),
  p_value = signif(c(tests$`Pr(>Chi)`[-1], inter$`Pr(>Chi)`[2]), 3)
), "motor_tests.csv")

rel <- do.call(rbind, lapply(c("district", "car_group", "age_band"), function(f) {
  do.call(rbind, lapply(levels(motor[[f]]), function(l) {
    in_level <- motor[[f]] == l
    one_way <- sum(motor$claims[in_level]) / sum(motor$holders[in_level])
    reference <- motor[[f]] == levels(motor[[f]])[1]
    one_way_ref <- sum(motor$claims[reference]) / sum(motor$holders[reference])
    name <- paste0(f, l)
    b <- if (name %in% names(coef(main))) coef(main)[[name]] else 0
    se <- if (name %in% names(coef(main))) sqrt(vcov(main)[name, name]) else 0
    data.frame(factor = f, level = l, policyholders = sum(motor$holders[in_level]),
               claims = sum(motor$claims[in_level]), one_way = round(one_way / one_way_ref, 3),
               relativity = round(exp(b), 3), lower_95 = round(exp(b - 1.96 * se), 3),
               upper_95 = round(exp(b + 1.96 * se), 3))
  }))
}))
save(rel, "motor_relativities.csv")

# Buhlmann-Straub credibility for each district, on claim frequency relative to the GLM without district.
no_district <- update(main, . ~ . - district)
expected <- fitted(no_district)
cells <- split(data.frame(x = motor$claims / expected, w = expected), motor$district)
w <- sapply(cells, function(d) sum(d$w))
xbar <- sapply(cells, function(d) weighted.mean(d$x, d$w))
overall <- weighted.mean(xbar, w)
n <- length(cells); r <- sapply(cells, nrow)
epv <- sum(sapply(cells, function(d) sum(d$w * (d$x - weighted.mean(d$x, d$w))^2))) / sum(r - 1)
vhm <- max(0, (sum(w * (xbar - overall)^2) - (n - 1) * epv) / (sum(w) - sum(w^2) / sum(w)))
z <- if (vhm > 0) w / (w + epv / vhm) else 0 * w
save(data.frame(district = names(cells), expected_claims = round(w, 1), actual_over_expected = round(xbar, 4),
                credibility = round(z, 4), credibility_estimate = round(z * xbar + (1 - z) * weighted.mean(xbar, z), 4)),
     "motor_credibility.csv")

# Out-of-sample test: predict each cell from a model that never saw it. The score is Poisson deviance.
unit_deviance <- function(y, mu) 2 * (ifelse(y > 0, y * log(y / mu), 0) - (y - mu))
loo <- sapply(seq_len(nrow(motor)), function(i) {
  fit <- function(f) predict(glm(f, poisson, motor[-i, ]), motor[i, ], type = "response")
  c(flat = fit(claims ~ 1 + offset(log(holders))),
    main = fit(claims ~ district + car_group + age_band + offset(log(holders))),
    pairs = fit(claims ~ (district + car_group + age_band)^2 + offset(log(holders))))
})
save(data.frame(model = c("Flat rate", "Main effects", "Two-way interactions"),
                out_of_sample_deviance = round(apply(loo, 1, function(mu) sum(unit_deviance(motor$claims, mu))), 1)),
     "motor_validation.csv")

# ---- Part B: what should a reinsurer charge for the large fires? ----
fire <- read.csv(file.path(data_dir, "danish_fire.csv"))$loss_dkk_m
years <- 11                       # January 1980 to December 1990

gpd_nll <- function(p, y) {
  s <- exp(p[1]); k <- p[2]
  t <- 1 + k * y / s
  if (any(t <= 0)) return(1e10)
  if (abs(k) < 1e-8) return(length(y) * p[1] + sum(y) / s)
  length(y) * p[1] + (1 + 1 / k) * sum(log(t))
}
fit_gpd <- function(x, u) {
  y <- x[x > u] - u
  o <- optim(c(log(mean(y) / 2), 0.4), gpd_nll, y = y, hessian = TRUE,
             control = list(reltol = 1e-12, maxit = 2000))
  cov <- solve(o$hessian)
  list(u = u, n = length(y), sigma = exp(o$par[1]), xi = o$par[2], se_xi = sqrt(cov[2, 2]), y = y)
}
# Expected loss to the layer (cover xs retention) from ONE loss above the threshold u, for retention >= u:
# the integral of the survival function over the layer.
layer_mean <- function(f, retention, cover) {
  # pmax: a negative xi implies a finite largest loss, above which the layer cannot be hit.
  g <- function(x) pmax(0, 1 + f$xi * (x - f$u) / f$sigma)^(1 - 1 / f$xi)
  f$sigma / (1 - f$xi) * (g(retention) - g(retention + cover))
}
thresholds <- do.call(rbind, lapply(c(3, 5, 7, 10, 15, 20), function(u) {
  f <- fit_gpd(fire, u)
  # Cramer-von Mises distance between the fit and the empirical distribution (lower is better).
  p <- sort(1 - pmax(0, 1 + f$xi * f$y / f$sigma)^(-1 / f$xi))
  cvm <- 1 / (12 * f$n) + sum((p - (2 * seq_len(f$n) - 1) / (2 * f$n))^2)
  data.frame(threshold = u, losses = f$n, sigma = round(f$sigma, 3), xi = round(f$xi, 3),
             se_xi = round(f$se_xi, 3), cramer_von_mises = round(cvm, 4),
             layer_20_xs_30 = round(f$n / years * layer_mean(f, 30, 20), 3))
}))
save(thresholds, "fire_thresholds.csv")

u <- 10
f <- fit_gpd(fire, u)
layers <- data.frame(retention = c(10, 30, 50, 100, 250), cover = c(20, 20, 50, 150, 250))
layer_price <- function(x, l, m = length(x[x > u]) / years) {
  g <- fit_gpd(x, u)
  m * layer_mean(g, l[1], l[2])
}
set.seed(2026)
boot <- replicate(1000, {
  # Resample the number of large losses as well as their sizes, so both kinds of uncertainty show.
  k <- rpois(1, f$n)
  x <- sample(fire[fire > u], k, replace = TRUE)
  g <- fit_gpd(x, u)
  apply(layers, 1, function(l) k / years * layer_mean(g, l[1], l[2]))
})
price <- data.frame(
  layers,
  losses_seen = sapply(layers$retention, function(a) sum(fire > a)),
  burning_cost = mapply(function(a, b) sum(pmin(pmax(fire - a, 0), b)) / years, layers$retention, layers$cover),
  gpd_pure_premium = apply(layers, 1, function(l) layer_price(fire, l)),
  lower_90 = apply(boot, 1, quantile, .05), upper_90 = apply(boot, 1, quantile, .95))
price$rate_on_line_pct <- 100 * price$gpd_pure_premium / price$cover
price[4:8] <- round(price[4:8], 3)
save(price, "fire_layers.csv")

# Three ways to model the same tail: what a thin-tailed choice does to the 1-in-200 loss.
all_ln <- c(mean(log(fire)), sd(log(fire)))
excess <- fire[fire > u]
p_exceed <- function(return_years) 1 / (return_years * length(fire) / years)
rp <- c(10, 50, 200)
gpd_q <- u + f$sigma / f$xi * ((p_exceed(rp) * length(fire) / f$n)^(-f$xi) - 1)
save(data.frame(return_period_years = rp,
                gpd = round(gpd_q, 1),
                lognormal = round(qlnorm(1 - p_exceed(rp), all_ln[1], all_ln[2]), 1),
                exponential_tail = round(u - mean(excess - u) * log(p_exceed(rp) * length(fire) / f$n), 1)),
     "fire_tail.csv")

cat(sprintf("Dispersion %.3f, negative binomial theta %.0f, GPD xi %.3f (se %.3f)\n",
            dispersion, nb$theta, f$xi, f$se_xi))
