-- How much of each metro's rental stock turns over in a year (move-outs drive leasing work)
CREATE OR REPLACE TABLE turnover AS
SELECT metro, turnover_pct, vacancy_pct, rent_2bed
FROM cmhc ORDER BY turnover_pct DESC;
