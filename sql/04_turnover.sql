-- How many renters moved in the past year, nationally and in the 34 largest metros (moves drive leasing work)
CREATE OR REPLACE TABLE turnover AS
SELECT geo_id,
       area,
       split_part(split_part(area, ',', 1), '-', 1) AS short_name,
       renters,
       100 * (1 - renters_same_house / renters) AS mover_pct
FROM acs ORDER BY mover_pct DESC;
