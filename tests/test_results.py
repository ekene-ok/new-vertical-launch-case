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
    assert s["hpd_problems"] == 856_280
    assert round(s["us_mover_pct"], 1) == 21.6
    assert round(s["nyc_mover_pct"], 1) == 12.2
    assert round(s["sa_mover_pct"], 1) == 33.0
    assert s["top50_units"] == 4_955_453
    assert s["wage_median"] == 33.65


def test_headline_numbers_match_readme():
    s = summary()
    assert round(s["maint_hours"]) == 607
    assert round(s["maint_first_us"] * 100) == 71
    assert s["metros_above_break_even"] == 4 and s["metros_total"] == 34
    assert round(s["break_even_turnover_pct"]) == 29
    assert round(s["peak_to_low"], 1) == 2.5
    assert s["list_price"] == 0.45
    assert round(s["top50_annual"] / 1e6) == 24


def test_pilot_finds_the_weak_integration():
    s = summary()
    truth = pd.read_csv(ROOT / "data" / "pilot" / "_truth.csv")
    worst = pd.read_csv(ROOT / "results" / "pilot_by_operator.csv").tail(3)
    assert set(worst.system) == {"System C"}
    assert set(worst.operator) == set(truth[truth.system == "C"].operator)
    assert 20 < s["pilot_gap_points"] < 27
