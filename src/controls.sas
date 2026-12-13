/* Supply the extracted portfolio root as ROOT. SAS 9.4 / SAS Studio. */
%macro reconcile(root);
data earnings;
 infile "&root/data/service.csv" dsd firstobs=2 truncover;
 length scope $20;
 input year scope :$20. revenue expense held service issued_finance held_finance net;
 service_diff=revenue+expense+held-service;
 net_diff=service+issued_finance+held_finance-net;
 if nmiss(of year revenue expense held service issued_finance held_finance net)>0 or missing(scope) then invalid=1;
 else invalid=0;
run;
proc sql;
 create table exceptions as
 select year,count(*) as rows_seen,
 sum(case when scope='Group' then net else -net end) as allocation_gap,
 sum(case when scope='Group' then service else -service end) as service_gap
 from earnings
 group by year
 having count(*) ne 3 or count(distinct scope) ne 3 or
 sum(scope not in ('Shareholder','Policyholder','Group'))>0 or
 sum(abs(service_diff)+abs(net_diff)+invalid)>0 or
 calculated allocation_gap ne 0 or calculated service_gap ne 0;
 select count(*) into :issues trimmed from exceptions;
 select count(*) into :validrows trimmed from earnings where year in (2023,2024);
quit;
%if &issues ne 0 or &validrows ne 6 %then %do;
 proc print data=exceptions; run;
 %put ERROR: Investigate IFRS 17 reconciliation.;
 %abort cancel;
%end;
proc sql;
 select a.scope,a.service-b.service as service_change,
 (a.net-a.service)-(b.net-b.service) as finance_change,
 a.net-b.net as net_change
 from earnings a inner join earnings b on a.scope=b.scope
 where a.year=2024 and b.year=2023;
quit;
%mend;
/* Example invocation after setting the actual folder
%reconcile(C:/Portfolio)
*/
