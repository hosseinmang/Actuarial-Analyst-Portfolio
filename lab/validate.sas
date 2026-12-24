/* Set root to the project folder visible to the SAS session. */
%macro audit(root);
data forecasts;
  infile "&root/lab/out/forecasts.csv" dsd firstobs=2 truncover;
  length basis $5 period $11;
  input basis $ ay age cutoff support last_seen actual unchanged pooled equal_weight;
  if cmiss(basis,ay,age,cutoff,support,last_seen,actual,unchanged,pooled,equal_weight)>0 or support<3 or last_seen>cutoff
     or ay+age ne cutoff then abort cancel;
  if cutoff=2023 then period='holdout';
  else period='development';
run;
proc sql;
  create table review as
    select basis,period,count(*) as cells,mean(abs(actual-pooled)) as mae,
    mean(abs(actual-equal_weight)) as challenger
    from forecasts group by basis,period;
quit;
data _null_;
  set review end=done;
  if period='holdout' and cells ne 5 then abort cancel;
  if period='development' and cells ne 10 then abort cancel;
  if done and _n_ ne 4 then abort cancel;
run;
proc print data=review; run;
%mend;
