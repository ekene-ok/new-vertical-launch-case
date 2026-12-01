# Which renter task should an AI agent take on next, and what should it cost?

**In one line:** In most US cities, maintenance requests are the biggest job an agent could take on, about 600 staff hours a year per 1,000 apartments. A fair price is about 45 cents per apartment a month.

This project plays a new-product team at a company that builds AI agents for apartment owners. It picks the agent's next task, sets a price and reads a first pilot. It uses only US public data: 856,280 New York City repair complaints, how often renters move in US cities, the largest apartment managers and pay for property managers. Task times are stated guesses. The pilot is made up.

## What I found

- **Maintenance comes first in most places.** At the US average, where about 1 in 5 renters moves each year, an agent could save about 607 staff hours a year per 1,000 apartments. It beat the other tasks in 71% of 10,000 runs with different guesses.
- **Leasing wins where many renters move.** It matches maintenance once about 29% of renters move in a year. Only 4 of the 34 largest US metros are past that: San Antonio, Austin, Salt Lake City and Denver.
- **Demand spikes in winter.** January complaints were 2.5 times the August low, mostly about heat.
- **A fair price is about 45 cents per apartment a month,** a quarter of what the saved time is worth. Across the 50 largest US managers, that is about \$24 million a year.
- **The pilot shows one weak link.** On one software system (System C), the agent finished 43% of requests alone, against 66% elsewhere.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/01_hours_by_workflow_dark.png"><img alt="Hours saved per 1,000 apartments by task" src="charts/01_hours_by_workflow.png"></picture>

**How to read it:** each bar is a year of staff time an agent could take on, per 1,000 apartments.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/02_turnover_break_even_dark.png"><img alt="Share of renters who moved in the past year by US metro" src="charts/02_turnover_break_even.png"></picture>

**How to read it:** each bar is the share of renters who moved in the past year. In the green metros, leasing is the bigger job.

## What I'd do

1. Launch the maintenance agent first, but lead with leasing in fast-moving metros like San Antonio and Austin.
2. Charge about 45 cents per apartment a month, with lower prices for the largest owners.
3. Fix the link to System C before selling to more owners who use it.

## Why it matters

An owner with 50,000 apartments would get back about 30,000 staff hours a year (25,000 to 45,000), the work of about 17 full-time staff.

## Words used here

- **Mover rate:** the share of people in rented homes who moved in the past year
- **Break-even:** the point where two options are worth the same
- **Software system:** what an owner runs its buildings on; the agent connects to it

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

| Source | What it gives | Period | Where |
|---|---|---|---|
| NYC Department of Housing Preservation and Development (HPD), Housing Maintenance Code Complaints and Problems | 856,280 problems on 532,962 complaints across 59,649 buildings, with category, urgency and close date | Jan to Dec 2025 | [NYC Open Data, ygpa-z7cr](https://data.cityofnewyork.us/d/ygpa-z7cr) |
| American Community Survey, table B07013 (Geographical Mobility in the Past Year by Tenure) | People in renter households and how many lived in the same house a year ago, for the US and its 34 largest metros. Mover rate = 1 minus same house / all renters: 21.6% nationally, 12.2% (New York) to 33.0% (San Antonio) | 2024 1-year | [Census Reporter, B07013](https://censusreporter.org/tables/B07013/) |
| NMHC 50, Top Managers | Units managed by the 50 largest US apartment managers (4,955,453 units) | 2025 list | [NMHC 50](https://www.nmhc.org/research-insight/the-nmhc-50/) |
| BLS Occupational Employment and Wage Statistics, 11-9141 | Property, Real Estate and Community Association Managers: median \$33.65 an hour, mean \$40.25 | May 2025 | [BLS OEWS](https://data.bls.gov/oes/#/area/0000000/2025) |
| Pilot (made up) | 10 fictional owners, 13 weeks, 3 property systems, planted effects | Sep to Nov 2025 | `scripts/generate_pilot.py` (seed 11) |

Every source is American, so the inputs describe the same market. The raw HPD file is about 160 MB, so it is not committed. `scripts/fetch_hpd.py` downloads it and `scripts/prepare_data.py` turns the raw files into the small tables in `data/processed/`, which are committed. `scripts/fetch_acs.py` downloads the ACS table through Census Reporter, because the Census Bureau's own API now needs a key.

### Method

**1. Workload.** For four workflows, staff hours an agent could take on per 1,000 apartments a year:

- Leasing enquiries = move-ins (mover rate x 1,000) x enquiries per move-in x minutes per enquiry x share the agent finishes
- Renewals = households staying x minutes per renewal x share the agent finishes
- Maintenance requests = requests per unit x minutes of coordination per request x share the agent finishes, where the share is weighted by the real HPD urgency mix: 33.7% non-emergency, 62.5% emergency, 3.8% immediate emergency
- Resident questions = contacts per unit x minutes per contact x share the agent finishes

Each assumption has a low, likely and high value. The likely case gives the headline, at the US mover rate of 21.6%. 10,000 draws from triangular distributions give a range (10th to 90th percentile) and how often each workflow ranks first.

| Assumption | Low | Likely | High |
|---|---|---|---|
| Leasing enquiries per move-in | 10 | 15 | 25 |
| Staff minutes per enquiry | 8 | 12 | 20 |
| Share of enquiry work the agent finishes | 60% | 70% | 80% |
| Staff minutes per renewal | 15 | 25 | 40 |
| Share of renewal work the agent finishes | 30% | 40% | 50% |
| Maintenance requests per unit per year | 2.0 | 3.0 | 4.5 |
| Staff minutes per request (intake, triage, booking, updates; not the repair) | 15 | 20 | 30 |
| Agent share: non-emergency / emergency / immediate emergency | 75% / 35% / 10% | 85% / 50% / 20% | 95% / 65% / 30% |
| Resident questions per unit per year | 3 | 5 | 8 |
| Staff minutes per question | 4 | 6 | 9 |
| Share of questions the agent finishes | 60% | 70% | 80% |

**2. Break-even mover rate.** Maintenance hours do not depend on how often renters move; leasing hours rise by 21 hours per 1,000 units for each point of mover rate in the likely case. They meet at 28.9%. Maintenance ranks first in 71% of draws at the US average, 94% in New York (12.2%) and 28% in San Antonio (33.0%). `results/break_even_curve.csv` gives, for each mover rate from 0% to 60%, the share of draws in which maintenance still beats leasing.

**3. Price.** Maintenance hours saved per unit (0.61 a year, likely case) x the BLS median wage, divided by 12, is \$1.70 per unit per month (\$2.03 at the mean wage). Wages only, with no benefits or overhead, so this is a floor on the value. The price captures 20% to 30% of that value (\$0.34 to \$0.51), with a list price of \$0.45 and volume discounts of 20% for managers with 200,000+ units and 10% for 75,000 to 199,999.

| Manager size (NMHC 2025) | Managers | Units | Price per unit a month | Typical manager a year | All managers in tier a year |
|---|---|---|---|---|---|
| 200,000+ units | 4 | 1,674,744 | \$0.36 | \$1.10M | \$7.2M |
| 75,000 to 199,999 | 16 | 1,738,892 | \$0.41 | \$0.47M | \$8.5M |
| Under 75,000 | 30 | 1,541,817 | \$0.45 | \$0.27M | \$8.3M |
| **Total** | **50** | **4,955,453** | | | **\$24.0M** |

"Typical manager" is the median manager in the tier.

**4. Pilot readout.** Weeks 1 to 5 are a ramp-up (41% of requests finished without staff in week 1, 60% by week 6), so the readout uses weeks 6 to 13.

| Property system | Owners | Requests | Finished without staff |
|---|---|---|---|
| System A | 4 | 33,028 | 68% |
| System B | 3 | 21,765 | 64% |
| System C | 3 | 14,083 | 43% |

By size, mid-sized owners look weakest (55%), but two of their four are on System C. Mid-sized owners on Systems A and B finish 65% to 68%, in line with the rest, so the gap is the integration, not owner size. The pilot data was made up with System C planted at 45% and the others at 66% to 70% (3 points lower for small owners); the readout recovers that, and all three of the lowest owners are the System C owners.

### Maintenance demand in detail

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/03_monthly_demand_dark.png"><img alt="NYC housing maintenance problems by month in 2025, from 117,000 in January to 47,000 in June and August, rising again to 112,000 in December" src="charts/03_monthly_demand.png"></picture>

| Category | Problems | Share | Non-emergency share | Average days to close |
|---|---|---|---|---|
| Heat/hot water | 318,652 | 37.2% | 0% | 1.7 |
| Unsanitary condition | 134,642 | 15.7% | 67% | 22.9 |
| Plumbing | 81,236 | 9.5% | 27% | 20.6 |
| Paint/plaster | 70,320 | 8.2% | 69% | 18.0 |
| Door/window | 55,272 | 6.5% | 22% | 25.0 |
| Water leak | 41,619 | 4.9% | 58% | 24.9 |
| General | 37,636 | 4.4% | 79% | 28.3 |

The long-running categories (20 to 30 days on average) are where residents chase updates, which is the work an agent handles well. Full table: `results/category_mix.csv`.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/04_pilot_by_system_dark.png"><img alt="Share of maintenance requests the agent finished without staff in pilot weeks 6 to 13: System A 68%, System B 64%, System C 43%" src="charts/04_pilot_by_system.png"></picture>

### What would change the answer

- **A fast-moving market.** Above about 29% of renters moving a year, leasing becomes the bigger job. Four large metros are past that today, and Orlando, Phoenix, Seattle, Atlanta and Dallas are within 3 points. A specific owner's own move-out rate beats the metro average
- **Fewer maintenance requests.** At 2 requests per unit a year (the low case) with every other assumption at its likely value, maintenance still saves about 400 hours, more than resident questions in the likely case
- **Agent quality.** If the agent finishes far less than assumed, the hours and the price fall in proportion. The pilot readout is how to check this early

### Limitations

- HPD complaints are what tenants report to the city, often after a landlord has not fixed something. They show the mix of problems and the seasonal pattern well, but they undercount routine requests a landlord fixes quickly. They are used for the mix and the timing, not the volume, which is an assumption
- The mover rate counts people in rented homes who moved, including houses and small buildings, not apartment units that changed tenants. A large apartment manager's own turnover can differ from its metro's, so the break-even point is the result to carry over: compare it with each owner's own figure
- Wages exclude benefits and overhead, so the value per apartment is conservative
- The pilot is made up. It shows how the readout works, not how a real agent performs

### How to run

```bash
pip install -r requirements.txt
python scripts/fetch_hpd.py          # optional: about 160 MB; the processed tables are already in data/processed
python scripts/fetch_acs.py          # optional: refreshes data/processed/acs_renter_movers.csv
python scripts/prepare_data.py       # optional: needs the raw files in data/raw
python scripts/generate_pilot.py
python scripts/run_analysis.py
python scripts/make_charts.py
CHART_THEME=dark python scripts/make_charts.py
pytest
```

### What's in the repo

| Path | What it holds |
|---|---|
| `scripts/fetch_hpd.py` | Downloads the 2025 HPD complaints from NYC Open Data |
| `scripts/fetch_acs.py` | Downloads renter mover rates for the US and its 34 largest metros |
| `scripts/prepare_data.py` | Turns the raw public files into the tables in `data/processed/` |
| `scripts/generate_pilot.py` | Makes up the 13-week pilot with planted effects |
| `sql/` | Six DuckDB queries: load, maintenance mix, seasonality, renter mover rates, manager tiers, pilot readout |
| `scripts/run_analysis.py` | Workload model, 10,000 draws, break-even, price and summary |
| `scripts/make_charts.py`, `scripts/brand_style.py` | Charts in light and dark |
| `results/` | Every table behind the README |
| `tests/` | Checks that the numbers reproduce and the pilot effect is found |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest.

</details>
