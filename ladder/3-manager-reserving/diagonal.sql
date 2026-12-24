-- SQLite. Input table: p(line, group_code, group_name, accident_year, lag, premium, incurred, paid, ibnr).
-- What a reserving manager could see at 31 December 2007, beside what was known by lag 10.
-- hindsight = incurred at lag 10, the last value in the data (it still contains a little IBNR).
SELECT line, group_code, accident_year,
       MAX(premium) AS premium,
       MAX(CASE WHEN accident_year + lag - 1 = 2007 THEN paid END) AS paid_2007,
       MAX(CASE WHEN accident_year + lag - 1 = 2007 THEN incurred - ibnr END) AS case_incurred_2007,
       MAX(CASE WHEN accident_year + lag - 1 = 2007 THEN incurred END) AS booked_2007,
       MAX(CASE WHEN lag = 10 THEN paid END) AS paid_lag10,
       MAX(CASE WHEN lag = 10 THEN incurred END) AS hindsight
FROM p
GROUP BY line, group_code, accident_year
ORDER BY line, group_code, accident_year;
