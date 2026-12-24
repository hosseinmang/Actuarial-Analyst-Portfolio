-- SQLite. Input table: q(tbl, basis, age, duration, qx), loaded from data/sa_mortality.csv.
-- Average annual change in ultimate mortality between the three investigations,
-- using the midpoint of each investigation period as its date.
WITH dated(tbl, midpoint) AS (
    VALUES ('SA56-62', 1959.5), ('SA72-77', 1975.0), ('SA85-90', 1988.0)
),
bands AS (
    SELECT tbl, midpoint, (age / 10) * 10 AS age_from, AVG(LN(qx)) AS mean_log_q
    FROM q JOIN dated USING (tbl)
    WHERE basis = 'ultimate' AND age BETWEEN 20 AND 79
    GROUP BY tbl, midpoint, age_from
),
stepped AS (
    SELECT *,
           LAG(tbl) OVER w AS previous,
           LAG(mean_log_q) OVER w AS previous_log_q,
           LAG(midpoint) OVER w AS previous_midpoint
    FROM bands
    WINDOW w AS (PARTITION BY age_from ORDER BY midpoint)
)
SELECT age_from,
       previous AS from_table,
       tbl AS to_table,
       ROUND(100 * (EXP(mean_log_q - previous_log_q) - 1), 1) AS total_change_pct,
       ROUND(100 * (EXP((mean_log_q - previous_log_q) / (midpoint - previous_midpoint)) - 1), 2)
           AS annual_change_pct
FROM stepped
WHERE previous IS NOT NULL
ORDER BY age_from, midpoint;
