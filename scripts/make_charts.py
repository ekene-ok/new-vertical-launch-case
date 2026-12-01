"""Draw the README charts from the results files. Run again with CHART_THEME=dark for the dark versions."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import brand_style as bs

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
C = bs.PROJECT["new-vertical-launch-case"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def k(x):
    """Dollars in thousands; the dollar sign is escaped so matplotlib doesn't read it as maths."""
    return f"{'-' if x < 0 else ''}\\${abs(x) / 1000:,.0f}K"


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        if bs.DARK == old.stem.endswith("_dark"):
            old.unlink()
    s = pd.read_csv(RES / "summary.csv").set_index("metric")["value"]
    f = lambda key: float(s[key])

    # 1. Value per 1,000 apartments in dollars, US average
    w = pd.read_csv(RES / "workload_us.csv").set_index("workflow")
    order = ["Maintenance requests", "Leasing enquiries", "Resident questions", "Renewals"]
    subs = [f"{k(w.loc[order[0], 'staff_dollars'])} staff time + {k(w.loc[order[0], 'extra_dollars'])} fewer move-outs",
            f"{k(w.loc[order[1], 'staff_dollars'])} staff time + {k(w.loc[order[1], 'extra_dollars'])} rent recovered",
            "staff time only", "staff time only"]
    fig, ax = bs.chart(height=4.4, label_in=2.9)
    bs.titles(fig, "Counted in dollars, maintenance and leasing are nearly tied",
              "Value a year for every 1,000 apartments at the US average, likely case")
    bs.hbar(ax, ["Maintenance requests", "Leasing enquiries", "Resident questions", "Renewals"],
            [w.loc[o, "total_dollars"] for o in order], {0, 1}, k, C, sublabels=subs, room=0.6)
    bs.note_after(ax, k(w.loc[order[0], "total_dollars"]),
                  f"first in {f('maint_first_dollars_us'):.0%} of checks")
    bs.credit(fig, "HPD, AHS, ACS and BLS public data; stated assumptions in run_analysis.py")
    bs.save(fig, OUT / "01_value_by_task.png")

    # 2. Which assumptions decide maintenance against leasing
    sens = pd.read_csv(RES / "sensitivity.csv").head(6).iloc[::-1]
    fig, ax = bs.chart(height=4.6, label_in=2.7, right_in=0.9)
    bs.titles(fig, "Two effects nobody has measured yet decide the call",
              "Maintenance value minus leasing value, per 1,000 apartments, as each guess moves from low to high")
    for y, (_, r) in enumerate(sens.iterrows()):
        lo, hi = sorted([r.gap_at_low, r.gap_at_high])
        top = y >= len(sens) - 2
        ax.barh(y, hi - lo, left=lo, height=0.55, color=C if top else bs.CONTEXT, linewidth=0)
        ax.text(min(lo, 0) - 2500, y, k(lo), ha="right", va="center", fontsize=bs.VALUE, color=bs.INK if top else bs.MUTED)
        ax.text(hi + 2500, y, k(hi), ha="left", va="center", fontsize=bs.VALUE, color=bs.INK if top else bs.MUTED)
    ax.set_yticks(range(len(sens)))
    ax.set_yticklabels(sens.label)
    for i, tl in enumerate(ax.get_yticklabels()):
        tl.set_color(bs.INK if i >= len(sens) - 2 else bs.MUTED)
    ax.axvline(0, color=bs.INK, linewidth=1)
    lim = max(abs(sens.gap_at_low).max(), abs(sens.gap_at_high).max()) * 1.35
    ax.set_xlim(-lim, lim)
    ax.set_xticks([])
    ax.text(-lim * 0.97, -0.9, "leasing worth more", fontsize=9.5, color=bs.MUTED, ha="left")
    ax.text(lim * 0.97, -0.9, "maintenance worth more", fontsize=9.5, color=bs.MUTED, ha="right")
    ax.set_ylim(-1.2, len(sens) - 0.4)
    bs.credit(fig, "One assumption moved at a time, others at their likely value; US average market")
    bs.save(fig, OUT / "02_what_decides_it.png")

    # 3. The call by metro
    mc = pd.read_csv(RES / "metro_calls.csv").set_index("metro")
    metros = ["San Antonio", "Austin", "Denver", "Phoenix", "Atlanta", "Dallas", "Houston", "Seattle",
              "Washington", "Miami", "United States", "Boston", "Chicago", "Los Angeles", "New York"]
    metros = sorted(metros, key=lambda m: mc.loc[m, "p_maintenance_wins_dollars"])
    vals = [(1 - mc.loc[m, "p_maintenance_wins_dollars"]) * 100 for m in metros]
    labels = ["US average" if m == "United States" else m for m in metros]
    subs = [f"{mc.loc[m, 'mover_pct']:.0f}% of renters moved" for m in metros]
    fig, ax = bs.chart(height=8.2, label_in=1.9)
    bs.titles(fig, f"Lead with leasing in {int(f('metros_leasing'))} fast-moving metros, "
                   f"maintenance in the {int(f('metros_maintenance'))} slowest",
              "Chance that leasing is worth more than maintenance, out of 10,000 checks")
    bs.hbar(ax, labels, vals, {i for i, v in enumerate(vals) if v >= 60}, lambda x: f"{x:.0f}%", C, xmax=100,
            sublabels=subs)
    bs.credit(fig, "ACS 2024 mover rate, rent and vacancy by metro, with the value model in run_analysis.py")
    bs.save(fig, OUT / "03_call_by_metro.png")

    # 4. Launch scope
    ls = pd.read_csv(RES / "launch_scope.csv")
    ls = ls[(ls.share_of_all >= 0.01) & (ls.share_of_non_emergency >= 0.01)].sort_values("share_of_non_emergency",
                                                                                         ascending=False)
    names = {"UNSANITARY CONDITION": "Pests and mould", "PAINT/PLASTER": "Paint and plaster", "GENERAL": "General",
             "WATER LEAK": "Water leaks", "FLOORING/STAIRS": "Floors and stairs", "APPLIANCE": "Appliances",
             "PLUMBING": "Plumbing", "ELECTRIC": "Electrical", "DOOR/WINDOW": "Doors and windows",
             "SAFETY": "Safety", "HEAT/HOT WATER": "Heat and hot water"}
    fig, ax = bs.chart(height=6.6, label_in=2.6)
    bs.titles(fig, f"Six categories hold {f('first_release_share_non_emergency'):.0%} of the requests an agent can finish alone",
              "Share of all non-emergency NYC maintenance problems, 2025; green = first release")
    bs.hbar(ax, [names[c] for c in ls.category], list(ls.share_of_non_emergency * 100),
            {i for i, v in enumerate(ls.in_first_release) if v}, lambda x: f"{x:.0f}%", C,
            sublabels=[f"{ne:.0%} non-emergency, {d:.0f} days to close" for ne, d in
                       zip(ls.non_emergency_share, ls.avg_days_to_close)])
    bs.credit(fig, f"NYC HPD Housing Maintenance Code Complaints and Problems, {int(f('hpd_problems')):,} problems")
    bs.save(fig, OUT / "04_launch_scope.png")

    # 5. Seasons in two cities
    cs = pd.read_csv(RES / "city_seasons.csv")
    fig, ax = bs.chart(height=4.2, label_in=0.5, xaxis="ticks", right_in=1.4)
    bs.titles(fig, f"NYC repair complaints peak at {f('nyc_peak_vs_average'):.1f} times an average month; "
                   "Seattle's barely move",
              "Complaints each month against that city's average month (1.0 = average), 2025")
    ax.plot(range(12), cs.seattle_vs_average, color=bs.CONTEXT, linewidth=2)
    ax.plot(range(12), cs.nyc_vs_average, color=C, linewidth=2.4)
    ax.text(11.2, cs.nyc_vs_average.iloc[-1], "New York\nrepairs", color=bs.INK, fontsize=bs.VALUE, va="center")
    ax.text(11.2, cs.seattle_vs_average.iloc[-1], "Seattle\ntenant line", color=bs.MUTED, fontsize=bs.VALUE,
            va="center")
    ax.axhline(1, color=bs.HAIRLINE, linewidth=1)
    ax.set_xticks(range(12))
    ax.set_xticklabels(MONTHS)
    ax.set_yticks([0.5, 1.0, 1.5])
    bs.line_axes(ax, yfmt=lambda v: f"{v:.1f}")
    ax.set_ylim(0.4, 1.8)
    bs.credit(fig, f"NYC HPD 2025; Seattle SDCI landlord and tenant complaints 2025 ({int(f('seattle_complaints')):,})")
    bs.save(fig, OUT / "05_two_cities.png")

    # 6. Pilot readout with intervals that resample operators
    pr = pd.read_csv(RES / "pilot_readout.csv")
    fig, ax = bs.chart(height=3.6, label_in=1.6)
    bs.titles(fig, f"System C trails by {f('pilot_gap_points'):.0f} points, and eight weeks were enough to see it",
              "Share finished without staff, pilot weeks 6 to 13, with a 95% range from resampling operators")
    bs.dotrange(ax, list(pr.system), list(pr.finished_share * 100), list(pr.low * 100), list(pr.high * 100), {2},
                lambda x: f"{x:.0f}%", C, xlim=(20, 85), zero=False,
                sublabels=[f"{n} operators" for n in pr.operators])
    ax.axvline(50, color=bs.HAIRLINE, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(50.5, -0.5, "pass line 50%", fontsize=9.5, color=bs.MUTED, va="center")
    bs.credit(fig, "Made-up 13-week pilot with 10 fictional operators (scripts/generate_pilot.py)")
    bs.save(fig, OUT / "06_pilot_readout.png")

    if not bs.DARK:
        social_card()
    print("charts saved")


def social_card():
    """1280 x 640 preview for GitHub: the lead chart on a white card with a strip of the project colour."""
    img = plt.imread(OUT / "01_value_by_task.png")
    fig = plt.figure(figsize=(12.8, 6.4), dpi=100)
    fig.patch.set_facecolor("#ffffff")
    strip = fig.add_axes([0, 1 - 12 / 640, 1, 12 / 640])
    strip.set_facecolor(C)
    strip.set_xticks([])
    strip.set_yticks([])
    for sp in strip.spines.values():
        sp.set_visible(False)
    h, w_ = img.shape[:2]
    box_h = 0.9
    box_w = min(0.96, box_h * (w_ / h) * (640 / 1280))
    box_h = box_w / ((w_ / h) * (640 / 1280))
    ax = fig.add_axes([(1 - box_w) / 2, (1 - 12 / 640 - box_h) / 2, box_w, box_h])
    ax.imshow(img)
    ax.axis("off")
    out = ROOT / ".github"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "social-preview.png", dpi=100, facecolor="#ffffff")
    plt.close(fig)


if __name__ == "__main__":
    main()
