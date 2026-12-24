/* Term assurance premium on SA85-90, matching model.py (entry age 35, 20 years, 7%).
   NOT RUN: no SAS licence was available. Expected net premium: R3,551.65.
   Usage: %let root = <path to ladder>;  then submit. */
%macro price(root, table=SA85-90, entry=35, term=20, i=0.07, sa=1000000);
proc import datafile="&root/data/sa_mortality.csv" out=q dbms=csv replace;
  guessingrows=max;
run;

proc sql;
  create table path as
  select case when basis='select' then duration else age-&entry end as t, qx
  from q
  where table="&table" and
        ((basis='select' and age=&entry) or
         (basis='ultimate' and age between &entry+3 and &entry+&term-1))
  order by t;
quit;

data result;
  set path end=last;
  where t < &term;
  retain alive 1 assurance 0 annuity 0;
  annuity   + alive*(1+&i)**(-t);
  assurance + alive*qx*(1+&i)**(-(t+1));
  alive = alive*(1-qx);
  if last then do;
    if _n_ ne &term then put "ERROR: expected &term rates, found " _n_;
    net_premium = &sa*assurance/annuity;
    output;
  end;
  keep assurance annuity net_premium;
run;

proc print data=result noobs; format net_premium comma12.2; run;
%mend;
/* %price(&root) */
