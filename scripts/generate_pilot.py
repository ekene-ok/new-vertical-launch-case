"""Make up a 13-week pilot of a maintenance request agent at 10 fictional apartment operators.

This is the only made-up data in the project. No company publishes how often its agents finish
requests without staff, so the pilot shows how the readout would work, with effects planted at known
rates so the analysis can be checked:
  - Operators on property system C finish far fewer requests without staff (a weak integration)
  - Every operator ramps up over the first few weeks
  - Small operators sit a little below larger ones
  - Every operator differs a little for reasons the pilot can't see (staff habits, building age): a random
    operator effect with a standard deviation of 4 points. This is what makes a pilot with few operators uncertain
Weekly request volume follows the real 2025 NYC monthly pattern from data/processed/hpd_problems.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = 11
WEEKS = 13
START = pd.Timestamp("2025-09-01")          # pilot runs September to November, into the heating season
REQUESTS_PER_UNIT_YEAR = 3.0               # same central assumption as the workload model
SYSTEM_BASE = {"A": 0.70, "B": 0.66, "C": 0.45}   # planted settled share finished without staff
SMALL_PENALTY = 0.03
OPERATOR_SD = 0.04                         # between-operator spread in the settled rate
RAMP = 0.35                                # share of the settled rate missing in week 1, fading over ~3 weeks

OPERATORS = [
    # name, units, property system
    ("Northgate Residential", 41000, "A"),
    ("Cedar & Pine Living", 26500, "B"),
    ("Harbourline Homes", 14800, "C"),
    ("Brightwater Communities", 12200, "A"),
    ("Juniper Lane Properties", 9600, "B"),
    ("Stonebridge Apartments", 8100, "C"),
    ("Willowmere Rentals", 3900, "A"),
    ("Oak Hollow Living", 2700, "B"),
    ("Riverside Row", 2100, "C"),
    ("Maple Court Homes", 1600, "A"),
]


def size_tier(units):
    return "Large (20,000+ units)" if units >= 20000 else "Mid (5,000 to 19,999)" if units >= 5000 else "Small (under 5,000)"


def main():
    rng = np.random.default_rng(SEED)
    hpd = pd.read_csv(ROOT / "data" / "processed" / "hpd_problems.csv")
    monthly = hpd.groupby("month").problems.sum()
    season = monthly / monthly.mean()                      # 1.0 = an average month

    rows, truth = [], []
    for name, units, system in OPERATORS:
        tier = size_tier(units)
        settled = SYSTEM_BASE[system] - (SMALL_PENALTY if units < 5000 else 0) + rng.normal(0, OPERATOR_SD)
        truth.append({"operator": name, "system": system, "settled_rate": settled})
        for w in range(1, WEEKS + 1):
            week_start = START + pd.Timedelta(weeks=w - 1)
            expected = units * REQUESTS_PER_UNIT_YEAR / 52 * season[week_start.month]
            requests = int(rng.poisson(expected))
            rate = settled * (1 - RAMP * np.exp(-(w - 1) / 3))
            done = int(rng.binomial(requests, rate))
            rows.append({"operator": name, "units": units, "size_tier": tier, "system": f"System {system}",
                         "week": w, "week_start": week_start.date(), "requests": requests,
                         "finished_without_staff": done})

    out = ROOT / "data" / "pilot"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "pilot_weekly.csv", index=False)
    pd.DataFrame(truth).to_csv(out / "_truth.csv", index=False)
    print(f"pilot_weekly.csv: {len(rows)} operator-weeks")


if __name__ == "__main__":
    main()
