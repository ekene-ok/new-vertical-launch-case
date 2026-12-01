-- How many maintenance problems a rented home has a year, from the American Housing Survey.
-- AHS counts homes with at least one sign of each problem; HPD gives those categories' share of all problems,
-- so AHS incidents / that share = an implied floor on problems per home.
CREATE OR REPLACE TABLE ahs_volume AS
WITH a AS (
  SELECT SUM(CASE WHEN matching_hpd_category IS NOT NULL THEN renter_homes_thousands END)
           / MAX(CASE WHEN matching_hpd_category IS NULL THEN renter_homes_thousands END) AS incidents_per_home
  FROM ahs
), h AS (
  SELECT SUM(CASE WHEN major_category IN (SELECT DISTINCT matching_hpd_category FROM ahs
                                          WHERE matching_hpd_category IS NOT NULL) THEN problems END)
           / SUM(problems) AS matched_share
  FROM hpd
)
SELECT incidents_per_home, matched_share, incidents_per_home / matched_share AS implied_problems_per_home FROM a, h;
