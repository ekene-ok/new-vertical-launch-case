"""Download renter mover rates for the US and its largest metros from the American Community Survey.

Table B07013, Geographical Mobility in the Past Year by Tenure, ACS 2024 1-year, through Census Reporter's
public API (the Census Bureau's own API needs a key). Columns kept:
  B07013003  people in renter households
  B07013006  people in renter households who lived in the same house a year ago
The renter mover rate is 1 - B07013006 / B07013003.
"""
import csv
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "acs_renter_movers.csv"
RELEASE = "acs2024_1yr"
# Core-based statistical area codes for the 34 largest US metros
METROS = ["35620", "31080", "16980", "19100", "26420", "12060", "47900", "37980", "33100", "38060", "14460",
          "40140", "41860", "19820", "42660", "33460", "45300", "41740", "19740", "36740", "16740", "12580",
          "41180", "41700", "12420", "38900", "40900", "29820", "34980", "18140", "26900", "28140", "39580", "41620"]

if __name__ == "__main__":
    geo = ["01000US"] + [f"31000US{c}" for c in METROS]
    url = f"https://api.censusreporter.org/1.0/data/show/{RELEASE}?table_ids=B07013&geo_ids={','.join(geo)}"
    j = json.load(urllib.request.urlopen(url))
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["geo_id", "area", "renters", "renters_same_house", "renters_moe", "renters_same_house_moe"])
        for g in sorted(j["data"]):
            e, m = j["data"][g]["B07013"]["estimate"], j["data"][g]["B07013"]["error"]
            name = j["geography"][g]["name"].replace(" Metro Area", "")
            w.writerow([g, name, int(e["B07013003"]), int(e["B07013006"]), int(m["B07013003"]), int(m["B07013006"])])
    print(f"Saved {OUT}")
