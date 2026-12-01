-- What NYC renters report, how urgent it is, and how long it stays open
CREATE OR REPLACE TABLE urgency_mix AS
SELECT urgency, SUM(problems) AS problems,
       SUM(problems) / SUM(SUM(problems)) OVER () AS share
FROM hpd GROUP BY urgency ORDER BY problems DESC;

CREATE OR REPLACE TABLE category_mix AS
SELECT major_category AS category,
       SUM(problems) AS problems,
       SUM(problems) / SUM(SUM(problems)) OVER () AS share,
       SUM(CASE WHEN urgency = 'Non Emergency' THEN problems ELSE 0 END) / SUM(problems) AS non_emergency_share,
       SUM(days_to_close_sum) / SUM(closed) AS avg_days_to_close
FROM hpd GROUP BY major_category ORDER BY problems DESC;
