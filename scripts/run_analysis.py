"""Which renter task should an AI agent take on next, what should it cost, and what must the pilot prove?

All data is American. Real inputs:
  - NYC HPD 2025 maintenance complaints: the urgency mix, the category mix and the winter spike
  - American Housing Survey 2023: how many rented homes have pests, holes and peeling paint, which sets a floor
    on maintenance requests per home
  - American Community Survey 2024: renter mover rates, median rent, rental vacancy and renter units in buildings
    of 5+ units, for the US and its 34 largest metros
  - BLS May 2025: property manager wages
  - NMHC 2025: the 50 largest apartment managers
  - Seattle 2025 landlord and tenant complaints: a second-city check
Assumed inputs (ASSUME below) are a low, likely and high value each. 10,000 random draws show how often each
call holds, and a one-at-a-time swing shows which assumptions decide it.

1. Value per 1,000 apartments a year, in dollars, for four tasks. Staff time is valued at the loaded BLS wage.
   Two second-order effects are added: a faster leasing reply cuts empty days (rent recovered), and better
   maintenance lifts renewals (move-outs avoided, each worth the empty days, a make-ready and leasing time).
2. The call for each metro: the share of draws in which maintenance is worth more than leasing.
3. Launch scope: the maintenance categories an agent can own end to end.
4. Price and market: price at a share of the staff time saved (the part a customer can verify); market size from
   ACS renter units in buildings of 5+ units and the NMHC top 50.
5. Pilot: results by property system with intervals that resample operators, the number of operators needed to
   detect a 10-point gap, and pass or fail rules set before the pilot.
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DRAWS, SEED = 10_000, 7
UNITS = 1_000
HOURS_PER_FTE = 1_800

# Assumptions: (low, likely, high). requests_per_unit's low value is replaced by the AHS floor at run time.
ASSUME = {
    "requests_per_unit": (None, 2.5, 4.0),   # maintenance requests per home per year
    "min_per_request": (15, 20, 30),         # intake, triage, booking, status updates (not the repair)
    "non_emergency_agent": (0.75, 0.85, 0.95),
    "emergency_agent": (0.35, 0.50, 0.65),   # agent takes intake; a person still dispatches
    "immediate_agent": (0.10, 0.20, 0.30),
    "leads_per_move_in": (10, 15, 25),       # leasing enquiries for each move-in
    "min_per_lead": (8, 12, 20),
    "lead_agent": (0.60, 0.70, 0.80),
    "min_per_renewal": (15, 25, 40),
    "renewal_agent": (0.30, 0.40, 0.50),
    "contacts_per_unit": (3, 5, 8),          # rent, payment and lease questions per home per year
    "min_per_contact": (4, 6, 9),
    "contact_agent": (0.60, 0.70, 0.80),
    "wage_load": (1.20, 1.30, 1.40),         # benefits and payroll costs on top of the BLS wage
    "vacancy_cut": (0.02, 0.05, 0.10),       # share of empty days a faster leasing reply removes
    "renewal_lift": (0.00, 0.01, 0.02),      # renewal points gained from better maintenance service
    "make_ready": (500, 1000, 2000),         # cost to turn a unit between tenants, dollars
}
LABELS = {
    "requests_per_unit": "Maintenance requests per home", "min_per_request": "Staff minutes per request",
    "non_emergency_agent": "Agent share, non-emergency", "emergency_agent": "Agent share, emergency",
    "immediate_agent": "Agent share, immediate", "leads_per_move_in": "Enquiries per move-in",
    "min_per_lead": "Staff minutes per enquiry", "lead_agent": "Agent share, enquiries",
    "min_per_renewal": "Staff minutes per renewal", "renewal_agent": "Agent share, renewals",
    "contacts_per_unit": "Resident questions per home", "min_per_contact": "Staff minutes per question",
    "contact_agent": "Agent share, questions", "wage_load": "Benefits load on wages",
    "vacancy_cut": "Empty days cut by faster leasing", "renewal_lift": "Renewal lift from better maintenance",
    "make_ready": "Cost to turn a unit",
}
PRICE_SHARE = (0.20, 0.25, 0.30)
VOLUME_DISCOUNT = {"1. 200,000+ units": 0.20, "2. 75,000 to 199,999": 0.10, "3. Under 75,000": 0.0}
WORKFLOWS = ["Maintenance requests", "Leasing enquiries", "Resident questions", "Renewals"]
PASS_OVERALL, PASS_SYSTEM = 0.55, 0.50     # pilot rules: lower bound of overall share, and every system's share
GAPS_TO_DETECT, POWER_TARGET = (0.10, 0.05), 0.80


def run_sql(con):
    for f in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(f.read_text())


def value(p, m, mix, wage):
    """Hours and dollars per 1,000 apartments a year. p: assumptions (scalars or arrays); m: one metro row."""
    mover = m["mover_pct"] / 100
    daily_rent = m["median_gross_rent"] * 12 / 365
    rate = wage * p["wage_load"]
    move_ins = UNITS * mover
    maint_share = (mix["Non Emergency"] * p["non_emergency_agent"] + mix["Emergency"] * p["emergency_agent"]
                   + mix["Immediate Emergency"] * p["immediate_agent"])
    hours = {
        "Maintenance requests": UNITS * p["requests_per_unit"] * p["min_per_request"] * maint_share / 60,
        "Leasing enquiries": move_ins * p["leads_per_move_in"] * p["min_per_lead"] * p["lead_agent"] / 60,
        "Resident questions": UNITS * p["contacts_per_unit"] * p["min_per_contact"] * p["contact_agent"] / 60,
        "Renewals": (UNITS - move_ins) * p["min_per_renewal"] * p["renewal_agent"] / 60,
    }
    staff = {w: hr * rate for w, hr in hours.items()}
    rent_recovered = move_ins * m["days_empty_per_move"] * p["vacancy_cut"] * daily_rent
    cost_per_move_out = (m["days_empty_per_move"] * daily_rent + p["make_ready"]
                         + p["leads_per_move_in"] * p["min_per_lead"] / 60 * rate)
    retention = UNITS * p["renewal_lift"] * cost_per_move_out
    extra = {"Maintenance requests": retention, "Leasing enquiries": rent_recovered,
             "Resident questions": 0 * rent_recovered, "Renewals": 0 * rent_recovered}
    dollars = {w: staff[w] + extra[w] for w in WORKFLOWS}
    return hours, staff, extra, dollars


def bootstrap_rate(df, rng, reps=4000):
    """Interval for a pooled share by resampling operators (the independent unit), not requests or weeks."""
    ops = df.groupby("operator")[["requests", "finished_without_staff"]].sum().to_numpy()
    idx = rng.integers(0, len(ops), size=(reps, len(ops)))
    s = ops[idx]
    rates = s[..., 1].sum(1) / s[..., 0].sum(1)
    return np.percentile(rates, [2.5, 97.5])


def main():
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    run_sql(con)
    names = ["urgency_mix", "category_mix", "monthly", "turnover", "manager_tiers", "launch_scope",
             "seattle_topics", "city_seasons", "ahs_volume", "pilot_by_system", "pilot_by_size",
             "pilot_by_week", "pilot_by_operator"]
    t = {n: con.execute(f"SELECT * FROM {n}").df() for n in names}
    for n, df in t.items():
        df.to_csv(RES / f"{n}.csv", index=False)

    mix = t["urgency_mix"].set_index("urgency")["share"]
    wage = con.execute("SELECT hourly_median_wage FROM wages").fetchone()[0]
    floor = float(t["ahs_volume"].implied_problems_per_home.iloc[0])
    assume = dict(ASSUME)
    assume["requests_per_unit"] = (round(floor, 1), 2.5, 4.0)
    likely = {k: v[1] for k, v in assume.items()}
    rng = np.random.default_rng(SEED)
    draws = {k: rng.triangular(lo, mid, hi, DRAWS) for k, (lo, mid, hi) in assume.items()}
    metros = t["turnover"].set_index("short_name")
    us = metros.loc["United States"]

    # 1. Value at the US average, likely case
    h, staff, extra, dollars = value(likely, us, mix, wage)
    work = pd.DataFrame({"workflow": WORKFLOWS, "hours": [h[w] for w in WORKFLOWS],
                         "staff_dollars": [staff[w] for w in WORKFLOWS], "extra_dollars": [extra[w] for w in WORKFLOWS],
                         "total_dollars": [dollars[w] for w in WORKFLOWS]})
    hd, _, _, dd = value(draws, us, mix, wage)
    work["dollars_low"] = [np.percentile(dd[w], 10) for w in WORKFLOWS]
    work["dollars_high"] = [np.percentile(dd[w], 90) for w in WORKFLOWS]
    stack_h = np.column_stack([hd[w] for w in WORKFLOWS])
    stack_d = np.column_stack([dd[w] for w in WORKFLOWS])
    work["first_by_hours"] = np.bincount(stack_h.argmax(1), minlength=4) / DRAWS
    work["first_by_dollars"] = np.bincount(stack_d.argmax(1), minlength=4) / DRAWS
    work.to_csv(RES / "workload_us.csv", index=False)

    # Break-even mover rate on hours alone (likely case): where leasing hours equal maintenance hours
    per_point = value(likely, {**us.to_dict(), "mover_pct": 1.0}, mix, wage)[0]["Leasing enquiries"]
    hours_break_even = h["Maintenance requests"] / per_point

    # 2. The call for every metro
    rows = []
    for name, m in metros.iterrows():
        _, _, _, dl = value(likely, m, mix, wage)
        hd_m, _, _, dd_m = value(draws, m, mix, wage)
        rows.append({"metro": name, "mover_pct": m.mover_pct, "median_gross_rent": m.median_gross_rent,
                     "days_empty_per_move": m.days_empty_per_move, "renter_units_5plus": m.renter_units_5plus,
                     "maintenance_dollars": dl["Maintenance requests"], "leasing_dollars": dl["Leasing enquiries"],
                     "p_maintenance_wins_hours": float(np.mean(hd_m["Maintenance requests"] > hd_m["Leasing enquiries"])),
                     "p_maintenance_wins_dollars": float(np.mean(dd_m["Maintenance requests"] > dd_m["Leasing enquiries"]))})
    calls = pd.DataFrame(rows)
    calls["lead_with"] = np.where(calls.p_maintenance_wins_dollars >= 0.6, "Maintenance",
                                  np.where(calls.p_maintenance_wins_dollars <= 0.4, "Leasing", "Too close to call"))
    calls.sort_values("p_maintenance_wins_dollars").to_csv(RES / "metro_calls.csv", index=False)
    mc = calls[calls.metro != "United States"]
    units_by_call = mc.groupby("lead_with").renter_units_5plus.sum() / mc.renter_units_5plus.sum()

    # One-at-a-time swing at the US average: maintenance dollars minus leasing dollars
    def gap(p):
        d = value(p, us, mix, wage)[3]
        return d["Maintenance requests"] - d["Leasing enquiries"]
    base_gap = gap(likely)
    sens = []
    for k, (lo, _, hi) in assume.items():
        g_lo, g_hi = gap({**likely, k: lo}), gap({**likely, k: hi})
        sens.append({"assumption": k, "label": LABELS[k], "low": lo, "high": hi,
                     "gap_at_low": g_lo, "gap_at_high": g_hi, "swing": abs(g_hi - g_lo)})
    sens = pd.DataFrame(sens).sort_values("swing", ascending=False)
    sens.to_csv(RES / "sensitivity.csv", index=False)

    # 3. Launch scope
    ls = t["launch_scope"]
    first = ls[ls.in_first_release]

    # 4. Price and market (price on the staff time a customer can verify; retention is upside)
    rate = wage * likely["wage_load"]
    verified_month = h["Maintenance requests"] / UNITS * rate / 12
    price = [verified_month * x for x in PRICE_SHARE]
    list_price = round(price[1] * 20) / 20
    tiers = t["manager_tiers"].copy()
    tiers["discount"] = tiers.tier.map(VOLUME_DISCOUNT)
    tiers["price_per_unit_month"] = list_price * (1 - tiers.discount)
    tiers["median_firm_annual"] = tiers.median_units * tiers.price_per_unit_month * 12
    tiers["tier_annual"] = tiers.units * tiers.price_per_unit_month * 12
    tiers.to_csv(RES / "pricing.csv", index=False)
    us_5plus = float(us.renter_units_5plus)
    market_all = us_5plus * list_price * 12
    top50_units = float(tiers.units.sum())

    # 5. Pilot readout
    p = pd.read_csv(ROOT / "data" / "pilot" / "pilot_weekly.csv")
    settled = p[p.week >= 6]
    prng = np.random.default_rng(SEED + 1)
    by_sys = []
    for s_name, g in settled.groupby("system"):
        lo, hi = bootstrap_rate(g, prng)
        by_sys.append({"system": s_name, "operators": g.operator.nunique(),
                       "finished_share": g.finished_without_staff.sum() / g.requests.sum(), "low": lo, "high": hi})
    by_sys = pd.DataFrame(by_sys)
    overall_lo, overall_hi = bootstrap_rate(settled, prng)
    overall = settled.finished_without_staff.sum() / settled.requests.sum()
    ops = settled.groupby(["operator", "system"])[["requests", "finished_without_staff"]].sum().reset_index()
    ops["rate"] = ops.finished_without_staff / ops.requests
    c_ops, ab_ops = ops[ops.system == "System C"], ops[ops.system != "System C"]

    def pooled(d, idx):
        x = d.iloc[idx]
        return x.finished_without_staff.sum() / x.requests.sum()
    gaps = [pooled(ab_ops, prng.integers(0, len(ab_ops), len(ab_ops)))
            - pooled(c_ops, prng.integers(0, len(c_ops), len(c_ops))) for _ in range(4000)]
    gap_lo, gap_hi = np.percentile(gaps, [2.5, 97.5])
    gap_point = pooled(ab_ops, np.arange(len(ab_ops))) - pooled(c_ops, np.arange(len(c_ops)))
    # weeks add requests, not operators: interval width with 4 settled weeks against 8
    short = p[(p.week >= 6) & (p.week <= 9)]
    w4 = np.diff(bootstrap_rate(short, prng))[0]
    w8 = overall_hi - overall_lo
    # between-operator spread (A and B operators around their system's rate), then power by operators per group
    ab_sd = float((ab_ops.rate - ab_ops.groupby("system").rate.transform("mean")).std(ddof=1))
    power_rows = []
    for gap_size in GAPS_TO_DETECT:
        for k in [3, 4, 5, 6, 8, 10, 12, 15, 20]:
            a = prng.normal(0.66, ab_sd, (5000, k))
            b = prng.normal(0.66 - gap_size, ab_sd, (5000, k))
            se = np.sqrt(a.var(1, ddof=1) / k + b.var(1, ddof=1) / k)
            power_rows.append({"gap_points": round(gap_size * 100), "operators_per_group": k,
                               "power": float(np.mean((a.mean(1) - b.mean(1)) / se > 1.96))})
    power = pd.DataFrame(power_rows)
    power.to_csv(RES / "pilot_power.csv", index=False)
    ok = power[power.power >= POWER_TARGET].groupby("gap_points").operators_per_group.min()
    ops_needed_10, ops_needed_5 = int(ok[10]), int(ok[5])
    by_sys["passes"] = by_sys.finished_share >= PASS_SYSTEM
    ab_lo, ab_hi = bootstrap_rate(settled[settled.system != "System C"], prng)
    ab_rate = pooled(ab_ops, np.arange(len(ab_ops)))
    by_sys.to_csv(RES / "pilot_readout.csv", index=False)

    # Second city
    seasons = t["city_seasons"]
    st = t["seattle_topics"].set_index("topic")["share"]

    mon = t["monthly"].set_index("month")["problems"]
    W = work.set_index("workflow")
    s = {
        "hpd_problems": int(mon.sum()),
        "heat_share": float(t["category_mix"].set_index("category").loc["HEAT/HOT WATER", "share"]),
        "non_emergency_share": mix["Non Emergency"],
        "peak_to_low": mon.max() / mon.min(),
        "ahs_incidents_per_home": float(t["ahs_volume"].incidents_per_home.iloc[0]),
        "ahs_floor_requests": floor,
        "us_mover_pct": us.mover_pct,
        "us_rent": us.median_gross_rent,
        "us_days_empty": us.days_empty_per_move,
        "wage_median": wage,
        "maint_hours": W.loc["Maintenance requests", "hours"],
        "leasing_hours": W.loc["Leasing enquiries", "hours"],
        "maint_dollars": W.loc["Maintenance requests", "total_dollars"],
        "maint_staff_dollars": W.loc["Maintenance requests", "staff_dollars"],
        "maint_retention_dollars": W.loc["Maintenance requests", "extra_dollars"],
        "leasing_dollars": W.loc["Leasing enquiries", "total_dollars"],
        "leasing_staff_dollars": W.loc["Leasing enquiries", "staff_dollars"],
        "leasing_rent_dollars": W.loc["Leasing enquiries", "extra_dollars"],
        "questions_dollars": W.loc["Resident questions", "total_dollars"],
        "maint_first_hours_us": W.loc["Maintenance requests", "first_by_hours"],
        "maint_first_dollars_us": W.loc["Maintenance requests", "first_by_dollars"],
        "leasing_first_dollars_us": W.loc["Leasing enquiries", "first_by_dollars"],
        "hours_break_even_pct": hours_break_even,
        "metros_leasing": int((mc.lead_with == "Leasing").sum()),
        "metros_maintenance": int((mc.lead_with == "Maintenance").sum()),
        "metros_close": int((mc.lead_with == "Too close to call").sum()),
        "metros_total": int(len(mc)),
        "units_share_maintenance": float(units_by_call.get("Maintenance", 0)),
        "units_share_leasing": float(units_by_call.get("Leasing", 0)),
        "units_share_close": float(units_by_call.get("Too close to call", 0)),
        "top_swing_1": sens.label.iloc[0],
        "top_swing_2": sens.label.iloc[1],
        "top_two_share_of_swing": float(sens.swing.iloc[:2].sum() / sens.swing.sum()),
        "base_gap_us": base_gap,
        "first_release_share_all": float(first.share_of_all.sum()),
        "first_release_share_non_emergency": float(first.share_of_non_emergency.sum()),
        "first_release_categories": int(len(first)),
        "verified_value_unit_month": verified_month,
        "price_low": price[0],
        "price_high": price[2],
        "list_price": list_price,
        "us_renter_units_5plus": us_5plus,
        "market_all_annual": market_all,
        "top50_units": top50_units,
        "top50_share_of_5plus": top50_units / us_5plus,
        "top50_annual": float(tiers.tier_annual.sum()),
        "hours_50k_likely": W.loc["Maintenance requests", "hours"] * 50,
        "fte_50k_likely": W.loc["Maintenance requests", "hours"] * 50 / HOURS_PER_FTE,
        "pilot_overall": overall,
        "pilot_overall_low": overall_lo,
        "pilot_overall_high": overall_hi,
        "pilot_c_share": float(by_sys.set_index("system").loc["System C", "finished_share"]),
        "pilot_gap_points": gap_point * 100,
        "pilot_gap_low": gap_lo * 100,
        "pilot_gap_high": gap_hi * 100,
        "pilot_width_4_weeks": w4 * 100,
        "pilot_width_8_weeks": w8 * 100,
        "pilot_operator_sd": ab_sd * 100,
        "pilot_ops_needed_10pt": ops_needed_10,
        "pilot_ops_needed_5pt": ops_needed_5,
        "pilot_passes_overall": bool(overall_lo >= PASS_OVERALL),
        "pilot_ab_share": ab_rate,
        "pilot_ab_low": ab_lo,
        "pilot_ab_high": ab_hi,
        "pilot_ab_passes": bool(ab_lo >= PASS_OVERALL),
        "nyc_peak_vs_average": float(seasons.nyc_vs_average.max()),
        "seattle_peak_vs_average": float(seasons.seattle_vs_average.max()),
        "seattle_lease_share": float(st["Rent, lease or notice"]),
        "seattle_repair_share": float(st["Repair"] + st["Both"]),
        "seattle_complaints": int(t["seattle_topics"].complaints.sum()),
    }
    pd.Series(s, name="value").rename_axis("metric").to_csv(RES / "summary.csv")
    for k, v in s.items():
        print(f"{k:34s} {v:,.3f}" if isinstance(v, float) else f"{k:34s} {v}")


if __name__ == "__main__":
    main()
