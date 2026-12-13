-- Only pairs observable by the close. Target-year development stays outside the fit.
SELECT SUM(b.amount)*1.0/SUM(a.amount)
FROM triangle a JOIN triangle b ON a.basis=b.basis AND a.ay=b.ay AND b.age=a.age+1
WHERE a.basis=:basis AND a.age=0 AND b.ay+b.age<=:cut;
