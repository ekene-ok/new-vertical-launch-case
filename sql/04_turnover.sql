-- Metro economics: how often renters move, what rent is lost while a unit sits empty, and how many units are addressable.
-- Days empty per move-out comes from stock and flow: empty-for-rent units = move-outs x days empty / 365.
CREATE OR REPLACE TABLE turnover AS
SELECT a.geo_id,
       a.area,
       split_part(split_part(a.area, ',', 1), '-', 1) AS short_name,
       100 * (1 - a.renters_same_house / a.renters) AS mover_pct,
       h.median_gross_rent,
       100 * h.vacant_for_rent / (h.renter_occupied + h.vacant_for_rent + h.rented_not_occupied) AS rental_vacancy_pct,
       (h.vacant_for_rent / (h.renter_occupied + h.vacant_for_rent + h.rented_not_occupied)) * 365
         / (1 - a.renters_same_house / a.renters) AS days_empty_per_move,
       h.renter_occupied,
       h.renter_units_5plus,
       h.renter_units_50plus
FROM acs a JOIN acs_housing h USING (geo_id)
ORDER BY mover_pct DESC;
