"""Draw the README charts from the results files. Run again with CHART_THEME=dark for the dark versions."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import brand_style as bs

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
C = bs.PROJECT["new-vertical-launch-case"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def main():
    OUT.mkdir(exist_ok=True)
    s = pd.read_csv(RES / "summary.csv").set_index("metric")["value"]

    # 1. Staff hours an agent could save, by workflow, at the US renter mover rate
    w = pd.read_csv(RES / "workload.csv")
    w = w[w.market == "United States"].sort_values("hours_likely", ascending=False)
    fig, ax = bs.chart(height=3.9, label_in=1.9)
    bs.titles(fig, "Maintenance requests are the biggest block of work an agent could take on",
              f"Staff hours saved a year for every 1,000 apartments, likely case, at the US mover rate of "
              f"{s['us_mover_pct']:.1f}%")
    bs.hbar(ax, list(w.workflow), list(w.hours_likely), {0}, lambda x: f"{x:,.0f} hours", C, room=0.75)
    bs.note_after(ax, f"{w.hours_likely.iloc[0]:,.0f} hours",
                  f"first in {s['maint_first_us']:.0%} of 10,000 checks")
    bs.credit(fig, "NYC HPD complaints 2025, American Community Survey 2024, stated assumptions")
    bs.save(fig, OUT / "01_hours_by_workflow.png")

    # 2. Renter mover rate by metro against the break-even point
    t = pd.read_csv(RES / "turnover.csv").set_index("short_name")
    metros = ["San Antonio", "Austin", "Salt Lake City", "Denver", "Orlando", "Phoenix", "Atlanta", "Dallas",
              "Houston", "Seattle", "Washington", "United States", "Boston", "Chicago", "Los Angeles", "New York"]
    metros = sorted(metros, key=lambda m: -t.loc[m, "mover_pct"])
    vals = [t.loc[m, "mover_pct"] for m in metros]
    be = s["break_even_turnover_pct"]
    labels = ["US average" if m == "United States" else m for m in metros]
    fig, ax = bs.chart(height=6.2, label_in=1.6)
    bs.titles(fig, f"Only {int(s['metros_above_break_even'])} of the {int(s['metros_total'])} largest US metros "
                   "move enough renters for leasing to win",
              "Share of people in rented homes who moved in the past year, 2024")
    bs.hbar(ax, labels, vals, {i for i, v in enumerate(vals) if v > be}, lambda x: f"{x:.1f}%", C, xmax=38)
    n = len(vals)
    # draw the line only where it clears the value labels: up to the first row whose label would cross it
    clear = next(i for i, v in enumerate(vals[::-1]) if v + 4.5 > be)
    ax.axvline(be, ymax=(clear - 0.5 + 0.6) / (n + 0.2), color=bs.INK, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(be + 0.5, 0, f"break-even\n{be:.0f}% a year", fontsize=bs.NOTE, color=bs.INK, va="center")
    bs.credit(fig, "American Community Survey 2024 1-year, table B07013; break-even from the likely-case assumptions")
    bs.save(fig, OUT / "02_turnover_break_even.png")

    # 3. Maintenance demand by month
    m = pd.read_csv(RES / "monthly.csv")
    v = list(m.problems / 1000)
    hi = {i for i, x in enumerate(m.vs_average) if x > 1}
    fig, ax = bs.chart(height=4.0, label_in=0.0, xaxis="ticks")
    bs.titles(fig, f"Complaints in January ran {s['peak_to_low']:.1f} times the summer low",
              "NYC housing maintenance problems reported each month in 2025, thousands")
    bs.vbar(ax, MONTHS, v, hi, lambda x: f"{x:.0f}", C)
    bs.credit(fig, f"NYC HPD Housing Maintenance Code Complaints and Problems, {int(s['hpd_problems']):,} problems")
    bs.save(fig, OUT / "03_monthly_demand.png")

    # 4. Pilot readout by property system
    p = pd.read_csv(RES / "pilot_by_system.csv")
    fig, ax = bs.chart(height=3.4, label_in=1.6)
    bs.titles(fig, f"Operators on System C finish {s['pilot_gap_points']:.0f} points fewer requests without staff",
              "Share of maintenance requests the agent finished on its own, pilot weeks 6 to 13")
    bs.hbar(ax, list(p.system), list(p.finished_share * 100), {2}, lambda x: f"{x:.0f}%", C, xmax=100,
            sublabels=[f"{n} operators" for n in p.operators])
    bs.credit(fig, "Made-up 13-week pilot with 10 fictional operators (scripts/generate_pilot.py)")
    bs.save(fig, OUT / "04_pilot_by_system.png")

    if not bs.DARK:
        social_card()
    print("charts saved")


def social_card():
    """1280 x 640 preview for GitHub: the lead chart on a white card with a strip of the project colour."""
    img = plt.imread(OUT / "01_hours_by_workflow.png")
    fig = plt.figure(figsize=(12.8, 6.4), dpi=100)
    fig.patch.set_facecolor("#ffffff")
    fig.add_axes([0, 1 - 12 / 640, 1, 12 / 640]).set_facecolor(C)
    for a in fig.axes:
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    h, w_ = img.shape[:2]
    box_h = 0.9
    box_w = box_h * (w_ / h) * (640 / 1280)
    ax = fig.add_axes([(1 - box_w) / 2, 0.03, box_w, box_h])
    ax.imshow(img)
    ax.axis("off")
    out = ROOT / ".github"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "social-preview.png", dpi=100, facecolor="#ffffff")
    plt.close(fig)


if __name__ == "__main__":
    main()
