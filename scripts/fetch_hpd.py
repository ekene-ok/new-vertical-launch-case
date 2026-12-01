"""Download the 2025 NYC housing maintenance complaints from NYC Open Data (about 160 MB).

Dataset: Housing Maintenance Code Complaints and Problems (ygpa-z7cr), Department of Housing
Preservation and Development. Only the 13 columns this project uses are requested.
"""
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "hpd_complaints_2025.csv"
COLUMNS = ("received_date,complaint_id,problem_id,building_id,borough,unit_type,space_type,type,"
           "major_category,minor_category,problem_code,problem_status,problem_status_date")
WHERE = "received_date>='2025-01-01T00:00:00' AND received_date<'2026-01-01T00:00:00'"

if __name__ == "__main__":
    query = urllib.parse.urlencode({"$select": COLUMNS, "$where": WHERE, "$limit": 2000000})
    url = f"https://data.cityofnewyork.us/resource/ygpa-z7cr.csv?{query}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading to {OUT} ...")
    urllib.request.urlretrieve(url, OUT)
    print("Done")
