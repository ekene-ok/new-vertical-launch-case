"""Turn the public source files into the small, tidy tables the analysis uses.

Inputs in data/raw/ (not committed; see the README for where each comes from):
  hpd_complaints_2025.csv        NYC HPD Housing Maintenance Code Complaints and Problems, 2025
                                 (download it with scripts/fetch_hpd.py)
  nmhc_managers_ranking.xlsx     NMHC 50 Top Managers list, 2025

Outputs in data/processed/ (committed, so the analysis runs without the large raw file):
  hpd_problems.csv               one row per month, category and urgency, with counts and days to close
  nmhc_managers.csv              the top 50 apartment managers and the units each manages

Also in data/processed/, not built here: bls_wages.csv, typed in by hand from the BLS table, and
acs_renter_movers.csv, downloaded by scripts/fetch_acs.py.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"


def hpd():
    d = pd.read_csv(RAW / "hpd_complaints_2025.csv", parse_dates=["received_date", "problem_status_date"])
    d = d[(d.received_date >= "2025-01-01") & (d.received_date < "2026-01-01")]
    d["month"] = d.received_date.dt.month
    d["urgency"] = d["type"].str.title()
    d["days_to_close"] = (d.problem_status_date - d.received_date).dt.total_seconds() / 86400
    d.loc[d.problem_status != "CLOSE", "days_to_close"] = np.nan
    g = (d.groupby(["month", "major_category", "urgency"])
           .agg(problems=("problem_id", "count"),
                complaints=("complaint_id", "nunique"),
                closed=("days_to_close", "count"),
                days_to_close_sum=("days_to_close", "sum"),
                days_to_close_median=("days_to_close", "median"))
           .reset_index())
    g["days_to_close_median"] = g.days_to_close_median.round(2)
    g["days_to_close_sum"] = g.days_to_close_sum.round(2)
    g.to_csv(OUT / "hpd_problems.csv", index=False)
    print(f"hpd_problems.csv: {len(d):,} problems in {g.shape[0]} rows")


def nmhc():
    m = pd.read_excel(RAW / "nmhc_managers_ranking.xlsx")
    m = m.rename(columns={"2025 Manager Rank": "rank", "Company Name": "company",
                          "Units Managed 2025": "units_2025", "Units Managed 2024": "units_2024"})
    m = m[["rank", "company", "units_2025", "units_2024"]].dropna(subset=["units_2025"])
    m["company"] = m.company.str.replace("*", "", regex=False).str.strip()
    m[["rank", "units_2025"]] = m[["rank", "units_2025"]].astype(int)
    m["units_2024"] = m.units_2024.astype("Int64")
    m.to_csv(OUT / "nmhc_managers.csv", index=False)
    print(f"nmhc_managers.csv: {len(m)} managers")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    hpd()
    nmhc()
