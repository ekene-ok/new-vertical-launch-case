"""Checks that the results reproduce, find the planted pilot effects, and match the README."""
import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def run(script):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, cwd=ROOT, capture_output=True)


def summary():
    return pd.read_csv(ROOT / "results" / "summary.csv").set_index("metric")["value"]


def test_pilot_data_is_reproducible():
    run("generate_pilot.py")
    first = hashlib.md5((ROOT / "data" / "pilot" / "pilot_weekly.csv").read_bytes()).hexdigest()
    run("generate_pilot.py")
    assert hashlib.md5((ROOT / "data" / "pilot" / "pilot_weekly.csv").read_bytes()).hexdigest() == first


def test_public_data_totals():
    run("run_analysis.py")
    s = summary()
    assert float(s["hpd_problems"]) == 856_280
    assert round(float(s["us_mover_pct"]), 1) == 21.6
    assert round(float(s["ahs_floor_requests"]), 1) == 1.5
    assert float(s["us_renter_units_5plus"]) == 22_008_638
    assert float(s["top50_units"]) == 4_955_453
    assert float(s["wage_median"]) == 33.65


def test_headline_numbers_match_readme():
    s = summary()
    f = lambda k: float(s[k])
    assert round(f("maint_dollars") / 1000) == 80
    assert round(f("leasing_dollars") / 1000) == 70
    assert round(f("maint_first_dollars_us") * 100) == 54
    assert round(f("top_two_share_of_swing") * 100) == 65
    assert s["top_swing_1"] == "Renewal lift from better maintenance"
    assert s["top_swing_2"] == "Empty days cut by faster leasing"
    assert (f("metros_leasing"), f("metros_maintenance"), f("metros_close")) == (13, 7, 14)
    assert round(f("first_release_share_non_emergency") * 100) == 82
    assert f("list_price") == 0.45
    assert round(f("market_all_annual") / 1e6) == 119
    assert round(f("top50_annual") / 1e6) == 24


def test_pilot_finds_the_weak_integration():
    s = summary()
    truth = pd.read_csv(ROOT / "data" / "pilot" / "_truth.csv")
    worst = pd.read_csv(ROOT / "results" / "pilot_by_operator.csv").tail(3)
    assert set(worst.system) == {"System C"}
    assert set(worst.operator) == set(truth[truth.system == "C"].operator)
    assert float(s["pilot_gap_low"]) > 15
    assert s["pilot_ab_passes"] in (True, "True")
    assert s["pilot_passes_overall"] in (False, "False")
