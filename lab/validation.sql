-- At each year end, learn only from matched pairs already visible.
WITH pairs AS (
 SELECT a.basis,a.ay,a.age,a.amount AS initial,b.amount AS later,
        b.ay+b.age AS known
 FROM triangle a JOIN triangle b
 ON a.ay=b.ay AND a.basis=b.basis AND b.age=a.age+1
), eligible AS (
 SELECT t.basis,t.ay,t.age,t.initial,t.later,t.known-1 AS cutoff,
        COUNT(*) AS support, SUM(h.later)*1.0/SUM(h.initial) AS volume,
        AVG(h.later*1.0/h.initial) AS equal_weight, MAX(h.known) AS last_seen
 FROM pairs t JOIN pairs h ON t.basis=h.basis AND t.age=h.age AND h.known<t.known
 GROUP BY t.basis,t.ay,t.age HAVING COUNT(*)>=3
)
SELECT basis,ay,age,cutoff,support,last_seen,later AS actual,
       initial AS unchanged,initial*volume AS pooled,initial*equal_weight AS equal_weight
FROM eligible ORDER BY basis,cutoff,age;
