# Monte Carlo evaluation of the authors' posterior-median CDF statistic.
# Package commit 909f9a8696fb25dea555560201026b6bf8ede96f.
suppressPackageStartupMessages(library(mcleod))
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) == 1)
run_design <- function(m, n) {
  null_count <- 199L
  repetitions <- 200L
  scenarios <- c(rep("calibration", null_count), rep("one_percent", repetitions),
                 rep("near_boundary", repetitions))
  score <- function(i) {
    set.seed(100000L*m+i)
    kind <- scenarios[i]
    p <- switch(kind, calibration=rbinom(m, 1, .10)*.05,
                one_percent=rep(.01,m), near_boundary=rbinom(m,1,.10001)*.05001)
    x <- rbinom(m,n,p)
    fit <- mcleod(x,rep(n,m), a.limits=c(-8, 0),
                  prior_parameters=mcleod.prior.parameters(Beta.Heirarchical.Levels=4),
                  computational_parameters=mcleod.computational.parameters(
                    nr.gibbs=200, nr.gibbs.burnin=100))
    curve <- mcleod:::compute_medians_curve(fit)
    approx(fit$parameters_list$a.vec, curve, xout=qlogis(.05))$y
  }
  scores <- unlist(parallel::mclapply(seq_along(scenarios), score, mc.cores=3))
  stopifnot(is.numeric(scores), all(is.finite(scores)), length(scores)==length(scenarios))
  bank <- scores[scenarios=="calibration"]
  do.call(rbind,lapply(c("one_percent","near_boundary"), function(name) {
    sample <- scores[scenarios==name]
    cleared <- sum(vapply(sample,function(s) (1+sum(bank >= s))/(1+length(bank)) <= .05, logical(1)))
    ci <- binom.test(cleared,length(sample))$conf.int
    data.frame(tasks=m,seeds=n,scenario=name,calibration_draws=length(bank),
               simulated_datasets=length(sample),cleared=cleared,rate=cleared/length(sample),
               conditional_lower=ci[1],conditional_upper=ci[2])
  }))
}
write.csv(rbind(run_design(36,60),run_design(90,24)),args[1],row.names=FALSE)
