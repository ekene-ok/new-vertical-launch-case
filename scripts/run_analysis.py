"""Which renter workflow should an AI agent take on next, what should it cost, and is the pilot working?

1. Workload: staff hours an agent could take off a 1,000-unit portfolio in a year, for four workflows.
   Real inputs: the urgency mix of 2025 NYC maintenance complaints (HPD) and metro turnover rates (CMHC).
   Assumed inputs (ASSUME below): volumes per unit, staff minutes per task, and the share an agent can finish.
   Each assumption is a low, likely and high value; 10,000 random draws show how often each workflow comes first.
2. Price: the value of maintenance hours saved at the BLS May 2025 wage for property managers, a price set at a
   share of that value, and what it would be worth across the 50 largest US managers (NMHC 2025).
3. Pilot: the made-up 13-week pilot (scripts/generate_pilot.py), read once the ramp-up is over (weeks 6 to 13).
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DRAWS, SEED = 10_000, 7
UNITS = 1_000
MARKETS = ["Toronto", "Edmonton"]           # lowest and highest turnover of Canada's large metros

# Assumptions: (low, likely, high)
ASSUME = {
    "leads_per_move_in": (10, 15, 25),       # leasing enquiries for each move-in
    "min_per_lead": (8, 12, 20),             # staff minutes per enquiry (reply, questions, tour booking)
    "lead_agent": (0.60, 0.70, 0.80),        # share of enquiry work an agent can finish
    "min_per_renewal": (15, 25, 40),         # staff minutes per renewal (offer, follow-ups, signature)
    "renewal_agent": (0.30, 0.40, 0.50),
    "requests_per_unit": (2.0, 3.0, 4.5),    # maintenance requests per unit per year
    "min_per_request": (15, 20, 30),         # intake, triage, booking, status updates (not the repair itself)
    "non_emergency_agent": (0.75, 0.85, 0.95),
    "emergency_agent": (0.35, 0.50, 0.65),   # agent takes intake; a person still dispatches
    "immediate_agent": (0.10, 0.20, 0.30),
    "contacts_per_unit": (3, 5, 8),          # rent, payment and general questions per unit per year
    "min_per_contact": (4, 6, 9),
    "contact_agent": (0.60, 0.70, 0.80),
}
PRICE_SHARE = (0.20, 0.25, 0.30)             # share of the value created that the price captures
VOLUME_DISCOUNT = {"1. 200,000+ units": 0.20, "2. 75,000 to 199,999": 0.10, "3. Under 75,000": 0.0}
WORKFLOWS = ["Maintenance requests", "Resident questions", "Leasing enquiries", "Renewals"]


def run_sql(con):
    for f in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(f.read_text())


def hours(p, turnover, mix):
    """Staff hours an agent takes off 1,000 units in a year, by workflow. p holds arrays or scalars."""
    move_ins = UNITS * turnover
    maint_share = (mix["Non Emergency"] * p["non_emergency_agent"] + mix["Emergency"] * p["emergency_agent"]
                   + mix["Immediate Emergency"] * p["immediate_agent"])
    return {
        "Leasing enquiries": move_ins * p["leads_per_move_in"] * p["min_per_lead"] * p["lead_agent"] / 60,
        "Renewals": (UNITS - move_ins) * p["min_per_renewal"] * p["renewal_agent"] / 60,
        "Maintenance requests": UNITS * p["requests_per_unit"] * p["min_per_request"] * maint_share / 60,
        "Resident questions": UNITS * p["contacts_per_unit"] * p["min_per_contact"] * p["contact_agent"] / 60,
    }


def main():
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    run_sql(con)
    t = {name: con.execute(f"SELECT * FROM {name}").df() for name in
         ["urgency_mix", "category_mix", "monthly", "turnover", "manager_tiers",
          "pilot_by_system", "pilot_by_size", "pilot_by_week", "pilot_by_operator"]}
    for name, df in t.items():
        df.to_csv(RES / f"{name}.csv", index=False)

    mix = t["urgency_mix"].set_index("urgency")["share"]
    turnover = t["turnover"].set_index("metro")["turnover_pct"] / 100
    wage = con.execute("SELECT hourly_median_wage, hourly_mean_wage FROM wages").fetchone()

    # 1. Workload, likely case and 10,000 draws per market
    rng = np.random.default_rng(SEED)
    draws = {k: rng.triangular(lo, mid, hi, DRAWS) for k, (lo, mid, hi) in ASSUME.items()}
    likely = {k: v[1] for k, v in ASSUME.items()}
    rows = []
    for m in MARKETS:
        h_mid = hours(likely, turnover[m], mix)
        h_draw = hours(draws, turnover[m], mix)
        stack = np.column_stack([h_draw[w] for w in WORKFLOWS])
        first = np.bincount(stack.argmax(axis=1), minlength=len(WORKFLOWS)) / DRAWS
        for i, w in enumerate(WORKFLOWS):
            rows.append({"market": m, "turnover_pct": turnover[m] * 100, "workflow": w,
                         "hours_likely": h_mid[w], "hours_low": np.percentile(h_draw[w], 10),
                         "hours_high": np.percentile(h_draw[w], 90), "share_ranked_first": first[i]})
    work = pd.DataFrame(rows)
    work.to_csv(RES / "workload.csv", index=False)

    # Turnover at which leasing work overtakes maintenance work (likely case, and share of draws)
    h0 = hours(likely, 0.0, mix)
    per_point = hours(likely, 0.01, mix)["Leasing enquiries"]          # leasing hours per point of turnover
    break_even = h0["Maintenance requests"] / per_point
    curve = []
    for tp in range(0, 61):
        hd = hours(draws, tp / 100, mix)
        curve.append({"turnover_pct": tp,
                      "share_maintenance_beats_leasing": float(np.mean(hd["Maintenance requests"] > hd["Leasing enquiries"]))})
    pd.DataFrame(curve).to_csv(RES / "break_even_curve.csv", index=False)

    # 2. Price for the maintenance agent
    maint = work[(work.market == MARKETS[0]) & (work.workflow == "Maintenance requests")].iloc[0]
    hrs_unit = maint.hours_likely / UNITS
    value_month = (hrs_unit * wage[0] / 12, hrs_unit * wage[1] / 12)      # at median and mean wage
    price = [value_month[0] * s for s in PRICE_SHARE]
    list_price = round(price[1] * 20) / 20                                  # nearest 5 cents
    tiers = t["manager_tiers"].copy()
    tiers["discount"] = tiers.tier.map(VOLUME_DISCOUNT)
    tiers["price_per_unit_month"] = list_price * (1 - tiers.discount)
    tiers["median_firm_annual"] = tiers.median_units * tiers.price_per_unit_month * 12
    tiers["tier_annual"] = tiers.units * tiers.price_per_unit_month * 12
    tiers.to_csv(RES / "pricing.csv", index=False)

    # 3. Pilot
    ps = t["pilot_by_system"].set_index("system")["finished_share"]
    ab = con.execute("""SELECT SUM(finished_without_staff) / SUM(requests) FROM pilot
                        WHERE week >= 6 AND system <> 'System C'""").fetchone()[0]
    week1 = t["pilot_by_week"].set_index("week")["all_share"]

    cat = t["category_mix"].set_index("category")
    mon = t["monthly"].set_index("month")["problems"]
    first = work.set_index(["market", "workflow"])["share_ranked_first"]
    hl = work.set_index(["market", "workflow"])["hours_likely"]
    s = {
        "hpd_problems": int(mon.sum()),
        "heat_share": cat.loc["HEAT/HOT WATER", "share"],
        "non_emergency_share": mix["Non Emergency"],
        "emergency_share": mix["Emergency"],
        "immediate_share": mix["Immediate Emergency"],
        "peak_month_problems": int(mon.max()),
        "low_month_problems": int(mon.min()),
        "peak_to_low": mon.max() / mon.min(),
        "peak_vs_average": mon.max() / mon.mean(),
        "toronto_turnover_pct": turnover["Toronto"] * 100,
        "edmonton_turnover_pct": turnover["Edmonton"] * 100,
        "maint_hours_toronto": hl[("Toronto", "Maintenance requests")],
        "leasing_hours_toronto": hl[("Toronto", "Leasing enquiries")],
        "leasing_hours_edmonton": hl[("Edmonton", "Leasing enquiries")],
        "questions_hours_toronto": hl[("Toronto", "Resident questions")],
        "renewal_hours_toronto": hl[("Toronto", "Renewals")],
        "break_even_turnover_pct": break_even,
        "metros_above_break_even": int((turnover * 100 > break_even).sum()),
        "metros_total": int(len(turnover)),
        "maint_first_toronto": first[("Toronto", "Maintenance requests")],
        "maint_first_edmonton": first[("Edmonton", "Maintenance requests")],
        "maint_low_toronto": work[(work.market == "Toronto") & (work.workflow == "Maintenance requests")].hours_low.iloc[0],
        "maint_high_toronto": work[(work.market == "Toronto") & (work.workflow == "Maintenance requests")].hours_high.iloc[0],
        "hours_50k_low": work[(work.market == "Toronto") & (work.workflow == "Maintenance requests")].hours_low.iloc[0] * 50,
        "hours_50k_likely": hl[("Toronto", "Maintenance requests")] * 50,
        "hours_50k_high": work[(work.market == "Toronto") & (work.workflow == "Maintenance requests")].hours_high.iloc[0] * 50,
        "fte_50k_likely": hl[("Toronto", "Maintenance requests")] * 50 / 1_800,
        "fte_per_10k_units": hl[("Toronto", "Maintenance requests")] * 10 / 1_800,  # 1,800 working hours a year
        "wage_median": wage[0],
        "wage_mean": wage[1],
        "value_unit_month_median": value_month[0],
        "value_unit_month_mean": value_month[1],
        "price_low": price[0],
        "price_high": price[2],
        "list_price": list_price,
        "top50_units": int(tiers.units.sum()),
        "top50_annual": tiers.tier_annual.sum(),
        "pilot_c_share": ps["System C"],
        "pilot_ab_share": ab,
        "pilot_gap_points": (ab - ps["System C"]) * 100,
        "pilot_week1_share": week1.loc[1],
        "pilot_week6_share": week1.loc[6],
    }
    pd.Series(s, name="value").rename_axis("metric").to_csv(RES / "summary.csv")
    for k, v in s.items():
        print(f"{k:28s} {v:,.3f}" if isinstance(v, float) else f"{k:28s} {v:,}")


if __name__ == "__main__":
    main()
