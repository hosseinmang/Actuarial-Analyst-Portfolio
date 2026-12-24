# Level 4, step 1. Do lines of business go wrong together, and more so in bad years?
#   Rscript dependence.R     (base R; run before capital.py)
# Fits Gaussian and Student-t copulas to loss-ratio residuals from real insurers.
args <- commandArgs(FALSE)
here <- dirname(normalizePath(sub("--file=", "", args[grep("--file=", args)])))
out <- file.path(here, "results")
dir.create(out, showWarnings = FALSE)
p <- read.csv(gzfile(file.path(here, "..", "data", "schedule_p.csv.gz")))
p <- p[p$lag == 10 & p$premium > 1000, ]
p <- p[!(p$line == "wkcomp" & p$accident_year == 2001), ]      # corrupt premium in the source: see DATA.md
p$lr <- p$incurred / p$premium
# Residual: each insurer's loss ratio against its own average for that line, in standard deviations.
key <- paste(p$line, p$group_code)
p <- p[ave(p$lr, key, FUN = length) >= 8, ]
key <- paste(p$line, p$group_code)
p$z <- ave(p$lr, key, FUN = function(x) (x - mean(x)) / sd(x))
lines <- c("comauto", "othliab", "ppauto", "prodliab", "wkcomp")
p <- p[p$line %in% lines & is.finite(p$z), ]
wide <- reshape(p[c("line", "group_code", "accident_year", "z")], direction = "wide",
                idvar = c("group_code", "accident_year"), timevar = "line")

t_copula_loglik <- function(rho, nu, u, v) {
  x <- qt(u, nu); y <- qt(v, nu)
  q <- (x^2 - 2 * rho * x * y + y^2) / (1 - rho^2)
  sum(lgamma((nu + 2) / 2) + lgamma(nu / 2) - 2 * lgamma((nu + 1) / 2) - 0.5 * log(1 - rho^2) -
        (nu + 2) / 2 * log1p(q / nu) + (nu + 1) / 2 * (log1p(x^2 / nu) + log1p(y^2 / nu)))
}
gauss_loglik <- function(rho, u, v) {
  x <- qnorm(u); y <- qnorm(v)
  sum(-0.5 * log(1 - rho^2) - (rho^2 * (x^2 + y^2) - 2 * rho * x * y) / (2 * (1 - rho^2)))
}
pseudo <- function(x) rank(x) / (length(x) + 1)
rows <- NULL
joint <- 0; joint_grid <- c(3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100); joint_ll <- rep(0, length(joint_grid))
for (i in 1:4) for (j in (i + 1):5) {
  d <- na.omit(wide[paste0("z.", lines[c(i, j)])])
  u <- pseudo(d[[1]]); v <- pseudo(d[[2]])
  g <- optimize(gauss_loglik, c(-.9, .9), u = u, v = v, maximum = TRUE)
  prof <- sapply(joint_grid, function(nu) optimize(t_copula_loglik, c(-.9, .9), nu = nu, u = u, v = v, maximum = TRUE)$objective)
  joint_ll <- joint_ll + prof; joint <- joint + g$objective
  k <- cor.test(d[[1]], d[[2]], method = "kendall", exact = FALSE)
  rows <- rbind(rows, data.frame(line_a = lines[i], line_b = lines[j], insurer_years = nrow(d),
    kendall_tau = round(k$estimate, 4), p_value = signif(k$p.value, 3), gaussian_rho = round(g$maximum, 4),
    # How often both lines are in their worst tenth, over what independence would give.
    worst_tenth_ratio = round(mean(u > .9 & v > .9) / .01, 2)))
}
write.csv(rows, file.path(out, "dependence.csv"), row.names = FALSE, quote = FALSE)
write.csv(data.frame(copula = c("Gaussian", paste("Student-t with", joint_grid, "df")),
                     composite_log_likelihood = round(c(joint, joint_ll), 2)),
          file.path(out, "copula_fit.csv"), row.names = FALSE, quote = FALSE)
