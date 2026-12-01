-- Monthly demand, against an average month
CREATE OR REPLACE TABLE monthly AS
SELECT month, SUM(problems) AS problems,
       SUM(problems) / AVG(SUM(problems)) OVER () AS vs_average
FROM hpd GROUP BY month ORDER BY month;
