"""Download Seattle's 2025 landlord and tenant complaints and sort them into lease questions and repairs.

Dataset: Seattle Department of Construction and Inspections, Code Complaints and Violations (ez4a-iug7),
complaints whose record type includes "LandLord/Tenant", opened in 2025. The description is free text, so
each complaint is tagged by keywords: about rent, leases or notices, about repairs, both, or neither.
Writes data/processed/seattle_tenant_complaints.csv (counts by month and topic).
"""
import csv
import json
import re
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "seattle_tenant_complaints.csv"
WHERE = ("opendate >= '2025-01-01' AND opendate < '2026-01-01' AND recordtype='Complaint' "
         "AND recordtypedesc like '%LandLord/Tenant%'")
LEASE = re.compile(r"\b(rent|rents|rental increase|increase|lease|leases|notice|notices|evict|eviction|evicted|deposit|"
                   r"fees?|late fee|utility|utilities|bill|billing|owes?|owed|payment|paid|vacate|terminat\w*|"
                   r"retaliat\w*|harass\w*|rights?|relocation|move[- ]?out|month[- ]to[- ]month)\b")
REPAIR = re.compile(r"\b(heat|heater|heating|furnace|hot water|boiler|mold|mould|mildew|pests?|roach(es)?|rodents?|"
                    r"rats?|mice|bed ?bugs?|leak\w*|plumbing|toilet|sink|drain|pipes?|flood\w*|windows?|doors?|"
                    r"locks?|electric\w*|outlets?|wiring|stove|oven|fridge|refrigerator|appliances?|dishwasher|"
                    r"repairs?|broken|damage\w*|floors?|ceiling|walls?|roof|smoke|detectors?|maintenance)\b")


def topic(text):
    t = (text or "").lower()
    a, b = bool(LEASE.search(t)), bool(REPAIR.search(t))
    return "Both" if a and b else "Rent, lease or notice" if a else "Repair" if b else "Other"


if __name__ == "__main__":
    q = urllib.parse.urlencode({"$select": "opendate,recordtypedesc,description", "$limit": 50000, "$where": WHERE})
    rows = json.load(urllib.request.urlopen(f"https://cos-data.seattle.gov/resource/ez4a-iug7.json?{q}"))
    counts = Counter((int(r["opendate"][5:7]), topic(r.get("description"))) for r in rows)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "topic", "complaints"])
        for (m, t), n in sorted(counts.items()):
            w.writerow([m, t, n])
    print(f"{len(rows)} complaints saved to {OUT}")
