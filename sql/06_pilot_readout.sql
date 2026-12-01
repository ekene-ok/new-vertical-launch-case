-- Pilot readout: share of requests finished without staff, once the ramp-up is over (weeks 6 to 13)
CREATE OR REPLACE TABLE pilot_by_system AS
SELECT system, COUNT(DISTINCT operator) AS operators,
       SUM(requests) AS requests,
       SUM(finished_without_staff) / SUM(requests) AS finished_share
FROM pilot WHERE week >= 6 GROUP BY system ORDER BY system;

CREATE OR REPLACE TABLE pilot_by_size AS
SELECT size_tier, COUNT(DISTINCT operator) AS operators,
       SUM(finished_without_staff) / SUM(requests) AS finished_share
FROM pilot WHERE week >= 6 GROUP BY size_tier ORDER BY size_tier;

CREATE OR REPLACE TABLE pilot_by_week AS
SELECT week,
       SUM(finished_without_staff) / SUM(requests) AS all_share,
       SUM(CASE WHEN system <> 'System C' THEN finished_without_staff END)
         / SUM(CASE WHEN system <> 'System C' THEN requests END) AS ab_share,
       SUM(CASE WHEN system = 'System C' THEN finished_without_staff END)
         / SUM(CASE WHEN system = 'System C' THEN requests END) AS c_share
FROM pilot GROUP BY week ORDER BY week;

CREATE OR REPLACE TABLE pilot_by_operator AS
SELECT operator, system, size_tier, MAX(units) AS units,
       SUM(requests) AS requests,
       SUM(finished_without_staff) / SUM(requests) AS finished_share
FROM pilot WHERE week >= 6 GROUP BY operator, system, size_tier ORDER BY finished_share DESC;
