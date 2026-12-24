-- SQLite. Input table: motor(district, car_group, age_band, holders, claims).
-- One-way frequencies next to each level's share of business: the view a dashboard gives.
-- analysis.R compares these with GLM relativities, which allow for the mix of the other factors.
WITH long(factor, level, holders, claims) AS (
    SELECT 'district', district, holders, claims FROM motor
    UNION ALL SELECT 'car_group', car_group, holders, claims FROM motor
    UNION ALL SELECT 'age_band', age_band, holders, claims FROM motor
)
SELECT factor, level,
       SUM(holders) AS policyholders,
       SUM(claims) AS claims,
       ROUND(100.0 * SUM(claims) / SUM(holders), 2) AS claims_per_100,
       ROUND(100.0 * SUM(holders) / SUM(SUM(holders)) OVER (PARTITION BY factor), 1) AS share_of_business_pct
FROM long
GROUP BY factor, level
ORDER BY factor, claims_per_100;
