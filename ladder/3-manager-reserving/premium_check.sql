-- SQLite. Finds lines whose earned premium is an exact copy of another line's in the same year.
-- One or two matches are coincidence. Every insurer matching in one year is a fault in the source file.
SELECT a.line AS line, b.line AS same_as, a.accident_year,
       SUM(a.premium = b.premium) AS exact_matches, COUNT(*) AS insurers
FROM p a JOIN p b USING (group_code, accident_year, lag)
WHERE a.lag = 1 AND a.line <> b.line AND a.premium <> 0
  AND a.line = 'wkcomp'
GROUP BY a.line, b.line, a.accident_year
HAVING exact_matches > 0
ORDER BY exact_matches DESC, same_as, accident_year;
