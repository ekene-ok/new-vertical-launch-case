# Which renter task should an AI agent take on next, and what should it cost?

**Problem:** An AI agent company has to choose which renter task its agent takes on next, set a price, and know what its first pilot must prove.

**Answer:** There is no single answer for the US. Lead with leasing in fast-moving cities and maintenance in slow ones, and use the pilot to measure the two numbers that decide it.

This project plays a new-product team at a company that builds AI agents for apartment owners. It picks the agent's next task, sets a price and designs the pilot, using US public data and stated guesses. The pilot is made up.

## What I found

- **Staff time alone gives the wrong answer.** Most of the value is a knock-on effect: faster leasing fills empty units, and good repairs keep renters. Counted that way, maintenance is worth about \$80K a year per 1,000 apartments and leasing about \$70K.
- **Two unmeasured numbers decide it:** empty days saved and extra renters who stay. They drive 65% of the swing.
- **The answer depends on the city.** Leasing leads in 13 fast-moving metros like San Antonio. Maintenance leads in the 7 slowest, like New York.
- **Start maintenance narrow.** Six repair types hold 82% of the requests an agent can finish alone. Emergencies stay with people.
- **Value shows up at different times.** Leasing pays off in weeks. Maintenance pays off a year later, at renewal. So price on staff time saved, which owners can check in month one.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/01_value_by_task_dark.png"><img alt="Yearly value per 1,000 apartments by task" src="charts/01_value_by_task.png"></picture>

**How to read it:** each bar is a year of value per 1,000 apartments, split into staff time and the knock-on effect.

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/03_call_by_metro_dark.png"><img alt="Chance leasing is worth more than maintenance, by metro" src="charts/03_call_by_metro.png"></picture>

**How to read it:** each bar is how often leasing came out ahead in 10,000 runs. In green metros, leasing should lead.

## What I'd do

1. Launch by city: leasing first where renters move often, maintenance first where they don't.
2. Ship maintenance with six repair types at about 45 cents per apartment a month.
3. Sell first to mid-sized owners on software the agent connects to well.
4. Use the pilot to measure empty days saved and renewals, not just requests handled.

## Why it matters

The maintenance agent alone is about a \$119 million a year market. In the clearest cities, picking the wrong lead product gives up \$29K to \$49K a year per 1,000 apartments.

## Words used here

- **Knock-on effect:** a result that follows from the first one, like fewer move-outs because repairs went well
- **Empty days:** days an apartment sits without a tenant, earning no rent

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### The question, framed as a launch decision

A new-verticals team has one agent and four places to point it next: maintenance requests, leasing enquiries, resident questions and renewals. The first-order question is "which saves the most staff time?" The useful question is "which creates the most value for the owner, where, and how will we know?" That needs three things the first-order view misses:

1. **Knock-on value.** Leasing speed changes vacancy. Maintenance quality changes renewals. Both are worth more than the staff time saved
2. **Market variation.** Renter moves, rents and vacancy differ widely across US metros, so the best first product differs too
3. **Proof timing.** A customer can see some value in weeks and some only after a year, which changes how to price, sell and run the pilot

### Data (all American)

| Source | What it gives | Period | Where |
|---|---|---|---|
| NYC Housing Preservation and Development, Housing Maintenance Code Complaints and Problems | 856,280 problems on 532,962 complaints, with category, urgency and close date | 2025 | [NYC Open Data, ygpa-z7cr](https://data.cityofnewyork.us/d/ygpa-z7cr) |
| American Housing Survey, Housing Quality, renters | Rented homes with rodents, cockroaches, floor holes, wall cracks and peeling paint in the last 12 months | 2023 | [AHS Table Creator](https://www.census.gov/programs-surveys/ahs/data/interactive/ahstablecreator.html) |
| American Community Survey, tables B07013, B25064, B25004, B25003, B25032 | Renter mover rate, median gross rent, rental vacancy and renter units in 5+ unit buildings, for the US and its 34 largest metros | 2024 1-year | [Census Reporter](https://censusreporter.org/) |
| BLS Occupational Employment and Wage Statistics, 11-9141 | Property manager wage: median \$33.65 an hour | May 2025 | [BLS OEWS](https://data.bls.gov/oes/#/area/0000000/2025) |
| NMHC 50, Top Managers | Units managed by the 50 largest apartment managers (4,955,453) | 2025 list | [NMHC 50](https://www.nmhc.org/research-insight/the-nmhc-50/) |
| Seattle Department of Construction and Inspections, Code Complaints and Violations | 2,851 landlord and tenant complaints, tagged by topic from their text | 2025 | [Seattle Open Data, ez4a-iug7](https://cos-data.seattle.gov/d/ez4a-iug7) |
| Pilot (made up) | 10 fictional owners, 13 weeks, 3 property systems, planted effects and operator-to-operator noise | Sep to Nov 2025 | `scripts/generate_pilot.py` (seed 11) |

### 1. Value in dollars, not hours

For each task, per 1,000 apartments a year:

- **Staff time** = volume x minutes x share the agent finishes, valued at the BLS median wage x a benefits load
- **Leasing knock-on** = move-ins x empty days per move-out x share of those days a faster reply removes x daily rent
- **Maintenance knock-on** = renewal lift x 1,000 x the cost of one move-out (empty days x daily rent + make-ready + leasing staff time)

**Empty days per move-out** come from the ACS by stock and flow: vacant-for-rent units = move-outs x days empty / 365, so days empty = rental vacancy rate x 365 / mover rate. At the US average that is 96 days (5.7% vacancy, 21.6% mover rate). It counts every unit listed for rent, including slow-to-let ones, so the agent is credited with only a small share of it (2% to 10%).

**Maintenance volume is anchored on the American Housing Survey.** In 2023, renter homes reported 0.41 of the five tracked problems per home. In NYC, those same categories are 27.6% of all problems. That implies at least 1.5 problems per home a year, which is the low end of the range. The likely value (2.5) and high value (4.0) allow for routine requests the survey doesn't ask about.

| Task (US average, likely case) | Staff hours | Staff time | Knock-on value | Total | 10th to 90th percentile |
|---|---|---|---|---|---|
| Maintenance requests | 506 | \$22K | \$58K fewer move-outs | \$80K | \$51K to \$120K |
| Leasing enquiries | 455 | \$20K | \$51K rent recovered | \$70K | \$59K to \$107K |
| Resident questions | 350 | \$15K | none counted | \$15K | \$12K to \$23K |
| Renewals | 131 | \$6K | none counted | \$6K | \$4K to \$8K |

Maintenance is first in 54% of 10,000 draws at the US average, leasing in 46%. On staff hours alone, leasing overtakes maintenance once 24% of renters move a year; adding the knock-on effects moves the line city by city, because rent and vacancy differ.

**Assumptions** (triangular low, likely, high):

| Assumption | Low | Likely | High |
|---|---|---|---|
| Maintenance requests per home per year | 1.5 (AHS floor) | 2.5 | 4.0 |
| Staff minutes per request (intake, triage, booking, updates) | 15 | 20 | 30 |
| Agent share: non-emergency / emergency / immediate | 75% / 35% / 10% | 85% / 50% / 20% | 95% / 65% / 30% |
| Enquiries per move-in | 10 | 15 | 25 |
| Staff minutes per enquiry | 8 | 12 | 20 |
| Agent share of enquiry work | 60% | 70% | 80% |
| Staff minutes per renewal / agent share | 15 / 30% | 25 / 40% | 40 / 50% |
| Resident questions per home / minutes / agent share | 3 / 4 / 60% | 5 / 6 / 70% | 8 / 9 / 80% |
| Benefits load on wages | 1.2 | 1.3 | 1.4 |
| Share of empty days a faster reply removes | 2% | 5% | 10% |
| Renewal lift from better maintenance (points) | 0 | 1 | 2 |
| Cost to turn a unit | \$500 | \$1,000 | \$2,000 |

### 2. What decides it

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/02_what_decides_it_dark.png"><img alt="How maintenance minus leasing value moves as each assumption goes from low to high" src="charts/02_what_decides_it.png"></picture>

Moving one guess at a time, the renewal lift and the empty days removed swing the gap by \$116K and \$81K. Together they are 65% of all the swing. The next biggest, maintenance requests per home, swings it by \$22K and never flips it. Second-order effects decide the product call, and they are exactly the numbers no public source has. Hence the pilot design below.

### 3. The call by metro

A metro gets "leasing first" if leasing wins in 60%+ of draws, "maintenance first" if maintenance wins in 60%+, and "too close to call" otherwise.

| Call | Metros | Share of renter units in 5+ unit buildings (34 metros) |
|---|---|---|
| Leasing first (13) | San Antonio, Austin, Denver, Salt Lake City, Orlando, Phoenix, Nashville, Atlanta, Dallas, Seattle, Houston, Raleigh, Tampa | 31% |
| Maintenance first (7) | Boston, San Diego, Philadelphia, Chicago, Riverside, Los Angeles, New York | 42% |
| Too close to call (14) | Charlotte, Minneapolis, Portland, Washington, Las Vegas, Columbus, St. Louis, Kansas City, Miami, Baltimore, Indianapolis, San Francisco, Detroit, Sacramento | 27% |

High mover rates and long empty spells go together in the Sun Belt (Houston: 25% moved, about 150 days empty per move-out), which doubles leasing's edge there. New York is the reverse: 12% moved and high rent, so each renewal kept is worth a lot. Full table: `results/metro_calls.csv`.

### 4. Launch scope for the maintenance agent

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/04_launch_scope_dark.png"><img alt="Share of non-emergency NYC maintenance problems by category" src="charts/04_launch_scope.png"></picture>

Rule: a category goes in the first release if at least half its problems are non-emergency and it is at least 1% of all problems. Six qualify: pests and mould, paint and plaster, general, water leaks, floors and stairs, appliances. They are 40% of all problems but 82% of the non-emergency ones. Heat and hot water (37% of all problems, every one logged as an emergency) stays with people.

Second-order points on scope:

- **The bottleneck after intake is the repair, not the request.** The six categories take 18 to 29 days on average to close. An agent that only takes requests faster leaves that untouched; the renewal lift depends on status updates and vendor scheduling, so those belong in the first release
- **Easier reporting brings more requests.** Lowering the effort to report usually raises volume. That adds hours the agent absorbs, but it also adds vendor work. Owners should expect it, or the first month will look like service got worse
- **Liability stays with people.** Leaving emergencies out of the first release keeps the agent away from the cases where a mistake is most costly, at the cost of only 18% of non-emergency volume

### 5. Price and market

Price on what a customer can verify in the first month: maintenance staff time saved, worth \$1.84 per apartment a month at the loaded wage. Charging 20% to 30% of that gives \$0.37 to \$0.55; the list price is \$0.45. Renewal lift is upside to prove over a year and price later.

**Why per apartment and not per request:** NYC complaints in January ran 2.5 times the August low, and easier reporting adds volume. A per-request price would bill owners most in the months they are most stretched, and punish them for the behaviour the agent encourages.

| Manager size (NMHC 2025) | Managers | Units | Price per unit a month | Typical manager a year | All managers in tier a year |
|---|---|---|---|---|---|
| 200,000+ units | 4 | 1,674,744 | \$0.36 | \$1.10M | \$7.2M |
| 75,000 to 199,999 | 16 | 1,738,892 | \$0.41 | \$0.47M | \$8.5M |
| Under 75,000 | 30 | 1,541,817 | \$0.45 | \$0.27M | \$8.3M |
| **Top 50** | **50** | **4,955,453** | | | **\$24.0M** |
| All US renter units in 5+ unit buildings (ACS) | | 22,008,638 | \$0.45 | | \$118.8M |

The top 50 manage 22.5% of renter units in larger buildings. The 30 managers under 75,000 units are worth as much in total as the four giants, pay full price and decide faster, which makes them the better first customers. The catch is integrations: smaller managers use a wider spread of property software, so integration coverage limits who can be sold to (see the pilot).

### 6. Second city: Seattle

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/05_two_cities_dark.png"><img alt="Monthly complaints against each city's average month, New York and Seattle" src="charts/05_two_cities.png"></picture>

Seattle's 2,851 landlord and tenant complaints in 2025 tell a different story from New York's repair complaints. Tagged by their text, 71% are about rent, leases or notices; only 19% mention a repair. They peak at 1.2 times an average month, against 1.6 for New York. Two lessons:

- **What a city's complaint line records depends on the city.** New York's heating law sends heat to the city; Seattle's tenant line hears about rent increases. The NYC mix is used here for the share of emergencies and repair types, not as a national volume
- **Resident questions may be undercounted.** If rent, lease and notice questions dominate where repairs don't, the resident-questions agent (valued here on staff time only) may matter more in some markets than this model shows

### 7. Pilot design and readout

<picture><source media="(prefers-color-scheme: dark)" srcset="charts/06_pilot_readout_dark.png"><img alt="Share of requests finished without staff by property system, with ranges" src="charts/06_pilot_readout.png"></picture>

| Property system | Owners | Finished without staff (weeks 6 to 13) | 95% range (resampling owners) | Pass (50%+) |
|---|---|---|---|---|
| System A | 4 | 68% | 62% to 68% | Yes |
| System B | 3 | 66% | 65% to 67% | Yes |
| System C | 3 | 43% | 35% to 46% | No |

**Rules set before the pilot:** go if the share finished without staff has a lower bound of 55% or more, and every system is at 50% or more. Systems A and B together pass (67%, range 65% to 68%). With System C included, the lower bound is 52%, so the overall rule fails. Decision: expand on A and B, fix C before selling to its customers.

**Second-order points on the pilot:**

- **Owners are the sample, not weeks.** Four settled weeks gave a range 15.0 points wide; eight weeks gave 15.3. Extra weeks add requests from the same owners, not new evidence. Owner-to-owner spread (about 3.6 points) is what limits certainty
- **Size the pilot by owners.** With that spread, 3 owners per system detect a 10-point gap 90% of the time. Telling A from B, a 5-point question, needs about 10 per system
- **Measure the two deciding numbers.** Track empty days on units the leasing agent handles against similar units it doesn't, and renewal rates for residents whose repairs went through the agent against those that didn't. Those two results settle the product call far more than requests handled

The pilot data was made up with System C planted at 45% and the others at 66% to 70% (3 points lower for small owners), plus owner-to-owner noise. The readout recovers the planted gap: 24 points, range 21 to 32.

### What would change the answer

- **A measured renewal lift near zero.** Then maintenance falls back to staff time only, and leasing leads in most metros
- **A measured vacancy effect at the low end (2%).** Then maintenance leads almost everywhere outside the Sun Belt
- **A specific owner's own figures.** Metro averages include houses and small buildings. An owner's own move-out rate and days on market beat the metro numbers

### Limitations

- Maintenance mix and urgency come from New York, which has old buildings and a strict heating law. Seattle shows the mix differs by city
- The ACS mover rate counts people in rented homes who moved, not units that changed tenants, and includes houses
- Days empty per move-out is a stock-and-flow estimate that counts every unit listed for rent
- AHS gives a floor for maintenance volume, not a count of requests
- The pilot is made up. It shows the readout, not real agent performance

### How to run

```bash
pip install -r requirements.txt
python scripts/fetch_hpd.py          # optional: about 160 MB; processed tables are already in data/processed
python scripts/fetch_acs.py          # optional: refreshes the ACS mover table
python scripts/fetch_seattle.py      # optional: refreshes the Seattle table
python scripts/prepare_data.py       # optional: needs the raw files in data/raw
python scripts/generate_pilot.py
python scripts/run_analysis.py
python scripts/make_charts.py
CHART_THEME=dark python scripts/make_charts.py
pytest
```

The ACS rent, vacancy and building-size table and the AHS table were read from Census Reporter and the AHS Table Creator and saved in `data/processed/`.

### What's in the repo

| Path | What it holds |
|---|---|
| `scripts/fetch_*.py`, `scripts/prepare_data.py` | Download and tidy the public data |
| `scripts/generate_pilot.py` | Makes up the 13-week pilot with planted effects |
| `sql/` | Nine DuckDB queries: load, maintenance mix, seasons, metro economics, manager tiers, pilot, launch scope, second city, housing-survey volume |
| `scripts/run_analysis.py` | Value model, 10,000 draws, metro calls, swing test, price, market and pilot readout |
| `scripts/make_charts.py`, `scripts/brand_style.py` | Charts in light and dark |
| `results/` | Every table behind the README |
| `tests/` | Checks that the numbers reproduce and the pilot effect is found |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest.

</details>
