# Run from the portfolio root with Rscript src/analysis.R. No packages required.
read <- function(name) read.csv(file.path("data",paste0(name,".csv")))
save_result <- function(d,name) write.csv(d,file.path("results",paste0(name,".csv")),row.names=FALSE)
s <- read("service")
stopifnot(nrow(s)==6,!anyDuplicated(s[c("year","scope")]),
 with(s,all(revenue+expense+held==service & service+issued_finance+held_finance==net)))
for (yr in unique(s$year)){
 a <- subset(s,year==yr)
 stopifnot(all(a[a$scope=="Group",3:9]==colSums(a[a$scope!="Group",3:9])))
}
s$margin <- s$service/s$revenue
s$finance <- s$issued_finance+s$held_finance
save_result(s,"earnings")
x <- read("reinsurance")
stopifnot(all(rowSums(x[,2:4])==x$total),all(colSums(x[1:7,2:5])==unlist(x[8,2:5])))
x$running_csm <- c(cumsum(x$csm[1:7]),NA)
save_result(x,"csm")
a <- read("capital")
a$implied <- a$available/a$required
# Bounds from half a disclosed R0.1bn unit on each side.
a$low <- (a$available-50)/(a$required+50)
a$high <- (a$available+50)/(a$required-50)
stopifnot(all(a$reported_pct/100>=a$low & a$reported_pct/100<=a$high))
a$buffer <- a$available-1.45*a$required
save_result(a,"capital_bounds")
# Cross both observed requirement levels with an available-capital haircut grid.
grid <- expand.grid(required=a$required,loss=seq(0,0.2,0.005))
grid$available <- a$available[a$year==2024]*(1-grid$loss)
grid$coverage <- grid$available/grid$required
grid$distance <- grid$available-1.45*grid$required
grid$band <- ifelse(grid$coverage<1.45,"Below",ifelse(grid$coverage>1.65,"Above","Inside"))
save_result(grid,"capital_grid")
p <- read("pensions")
stopifnot(all(rowSums(p[,4:7])==p$reserves),with(p,all(assets-accrued==before & before-reserves==after)))
p$basic <- p$assets/p$accrued
p$full <- p$assets/(p$accrued+p$reserves)
p$affordable <- p$before/p$reserves
stopifnot(all(round(100*p$basic,1)==p$reported_before),all(round(100*p$full,1)==p$reported_after))
save_result(p,"funding")
# Simplified level additional contribution under equal return and pay growth.
n <- c(10,15,20)
gap <- -p$after[p$year==2024]
save_result(data.frame(years=n,gap=gap,payroll=442430,extra=gap/(442430*n)),"contributions")
cat("Service, CSM, economic capital and pension checks passed.\n")
