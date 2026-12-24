/* Poisson frequency GLM, matching analysis.R. NOT RUN: no SAS licence was available.
   Expected: residual deviance 51.42 on 54 df. */
%macro motor(root);
proc import datafile="&root/data/motor_1973.csv" out=motor dbms=csv replace;
  guessingrows=max;
run;
data motor; set motor; log_holders = log(holders); run;
proc genmod data=motor;
  class district(ref='1') car_group(ref='1-1.5l') age_band(ref='>35') / param=ref;
  model claims = district car_group age_band / dist=poisson link=log offset=log_holders type3;
  estimate 'District 4 v 1' district 0 0 1 / exp;
run;
%mend;
/* %motor(<path to ladder>) */
