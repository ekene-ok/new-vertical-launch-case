-- Which maintenance categories an agent can own end to end: mostly non-emergency, and slow to close
-- (slow to close means residents chase updates, which is the work an agent does well).
-- Rule: at least half non-emergency, and at least 1% of all problems (too small to build for otherwise)
CREATE OR REPLACE TABLE launch_scope AS
WITH c AS (
  SELECT major_category AS category,
         SUM(problems) AS problems,
         SUM(CASE WHEN urgency = 'Non Emergency' THEN problems ELSE 0 END) AS non_emergency,
         SUM(days_to_close_sum) / SUM(closed) AS avg_days_to_close
  FROM hpd GROUP BY major_category
)
SELECT category, problems,
       problems / SUM(problems) OVER () AS share_of_all,
       non_emergency / problems AS non_emergency_share,
       non_emergency / SUM(non_emergency) OVER () AS share_of_non_emergency,
       avg_days_to_close,
       non_emergency / problems >= 0.5 AND problems / SUM(problems) OVER () >= 0.01 AS in_first_release
FROM c ORDER BY problems DESC;
