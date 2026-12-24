# Run from repository root. Only aggregated clinical results leave R.
library(survival)
save_result <- function(x, name) {
  x[] <- lapply(x, function(y) if(is.numeric(y)) round(y, 7) else y)
  write.csv(x, paste0("lab/out/",name,".csv"),row.names=FALSE)
}
d <- MASS::Insurance
stopifnot(nrow(d)==64, all(d$Holders>0), all(d$Claims>=0), !anyDuplicated(d[1:3]))
# Hold out one engine/age combination per district in each block.
fold <- (as.integer(d$Group)+as.integer(d$Age)+as.integer(d$District)) %% 4
form <- Claims ~ District + Group + Age + offset(log(Holders))
d$flat <- d$glm <- NA_real_
for(k in 0:3){
  train <- d[fold!=k,]
  test <- d[fold==k,]
  m <- glm(form, poisson(), train)
  stopifnot(m$converged)
  d$glm[fold==k] <- predict(m,test,type="response")
  d$flat[fold==k] <- test$Holders*sum(train$Claims)/sum(train$Holders)
}
dev <- function(mu) sum(poisson()$dev.resids(d$Claims,mu,rep(1,nrow(d))))
fit <- glm(form,poisson(),d)
stopifnot(all(d$glm>0), abs(sum(fitted(fit))-sum(d$Claims))<1e-5)
save_result(data.frame(holders=sum(d$Holders),claims=sum(d$Claims),
  flat_dev=dev(d$flat),model_dev=dev(d$glm),
  dispersion=sum(residuals(fit,type="pearson")^2)/df.residual(fit)), "pricing")
save_result(aggregate(cbind(Holders,Claims,flat,glm)~Age,d,sum),"calibration")
# One year fixed term. Monthly benefits in arrears, death benefit at month end.
km <- survfit(Surv(time,status==2)~1,data=lung,conf.type="log-log")
s <- summary(km,times=round(365*(1:12)/12))
stopifnot(length(s$surv)==12, all(diff(s$surv)<=0), all(s$n.risk>0))
deaths <- -diff(c(1,s$surv))
v <- 1.05^(-(1:12)/12)
stopifnot(abs(sum(deaths)+tail(s$surv,1)-1)<1e-10)
save_result(data.frame(day=s$time,at_risk=s$n.risk,survival=s$surv,
 lower=s$lower,upper=s$upper,death_mass=deaths,
 pv_living=1000*v*s$surv,pv_death=10000*v*deaths),"health")
print(read.csv("lab/out/pricing.csv"))
print(tail(read.csv("lab/out/health.csv"),1))
