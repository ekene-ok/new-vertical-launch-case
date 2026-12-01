-- Load the tidy public tables and the made-up pilot
CREATE OR REPLACE TABLE hpd AS SELECT * FROM read_csv_auto('data/processed/hpd_problems.csv');
CREATE OR REPLACE TABLE cmhc AS SELECT * FROM read_csv_auto('data/processed/cmhc_turnover.csv');
CREATE OR REPLACE TABLE managers AS SELECT * FROM read_csv_auto('data/processed/nmhc_managers.csv');
CREATE OR REPLACE TABLE wages AS SELECT * FROM read_csv_auto('data/processed/bls_wages.csv');
CREATE OR REPLACE TABLE pilot AS SELECT * FROM read_csv_auto('data/pilot/pilot_weekly.csv');
