-- The 50 largest US apartment managers, grouped by size
CREATE OR REPLACE TABLE manager_tiers AS
SELECT CASE WHEN units_2025 >= 200000 THEN '1. 200,000+ units'
            WHEN units_2025 >= 75000 THEN '2. 75,000 to 199,999'
            ELSE '3. Under 75,000' END AS tier,
       COUNT(*) AS managers,
       SUM(units_2025) AS units,
       MEDIAN(units_2025) AS median_units
FROM managers GROUP BY tier ORDER BY tier;
