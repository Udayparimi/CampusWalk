# CampusWalk

**Campus walking-time dashboard for CHRIST Bangalore Central Campus**  
2 MCA A · Python Programming (MCA411-2) · Component 3

CampusWalk answers “When should I leave for my next class?” Choose two landmarks to see their building areas on the university plan and open walking directions. Leave at estimates an arrival time. Arrive by works backwards and optionally allows extra minutes. Both time fields start empty.

Live Streamlit dashboard — campuswalk-christ-central.streamlit.app

## Before recording a walk

Dates use Bengaluru time (Asia/Kolkata). An open form keeps the date you selected across midnight. The default database is temporary and private to one session. Refreshing or disconnecting can start a new session. Export your records from **Walk database** before leaving. Only use the shared database option on a trusted installation.

## Run locally

Extract the submission ZIP. Open a terminal inside the folder containing `app.py`. Use Python 3.11 or newer; this project was tested with Python 3.14.

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. Use the sidebar to switch between **Plan a walk**, **Record a walk**, **Compare routes**, **Campus landmarks**, and **Walk database**. On a small screen, the arrows in the top-left corner open the sidebar.

## Data and database

The database includes **54 checked Google Maps walking directions: 12 between named venues and 42 between a gate and six building reference points**. Each row in `data/map_routes.csv` has the distance, direction-specific time estimate, access warning, check date (28 November 2026), and a link to reproduce the search. Google Maps can revise its routes. Distances refer to venue pins and exclude travel to a particular classroom or floor.

The planner uses the median of recorded walks for the selected direction when available. Otherwise it uses the published map estimate for that exact directional pair. Without either source it invites the first walk. CampusWalk stores student observations separately in SQLite. A new database contains zero invented walks. An upgrade preserves recorded walks and excludes legacy demo observations from the app.

The **Campus landmarks** page lists 19 places with map links. Nine rows open map pins and ten open campus-specific searches. University references are included in data/landmarks.csv. These include general buildings and named venues within them. A measurement for the Knowledge Centre is attached to that venue; other Central Block entrances can have different walking distances.

### Research sources and unresolved routes

- [CHRIST campus map and facilities](https://christuniversity.in/uploads/event/Music%20for%20Harmony_20221110042553.pdf) identifies campus buildings, the gates and the UG Library next to Block I.
- [Central Campus energy audit, facility overview](https://byc.christuniversity.in/uploads/activities/EnergyAuditReport-ChristCentralCampus-2024%20%282%29_20251006085646.pdf) documents the teaching blocks and Research Block.
- [CHRIST auditorium circular](https://christuniversity.in/uploads/userfiles/Circular%20First%20Year%20Inauguration%202022_23_16Aug2022.pdf) and [KE Auditorium venue information](https://icplt.christuniversity.in/theme-concept-note/travel) identify the two distinct auditoriums.
- The [OpenStreetMap Central Block footprint](https://www.openstreetmap.org/way/223373723) and [Auditorium Block footprint](https://www.openstreetmap.org/way/313393159) did not establish connected entrance points. The app uses both named venues and documented building reference points for Google Maps directions. Generic block searches that resolved to the university as a whole, a different campus, or ambiguous access points were excluded.
- An organiser can add another sourced direction once its endpoints, walking distance and link are confirmed. No timing or distance has been inferred from the illustrations or building areas.


## Project structure and lab concepts

| File or folder | Role |
| --- | --- |
| `app.py`, `style.css`, `.streamlit/config.toml` | Streamlit navigation, shared route selector and theme |
| `walks.py` | Campus landmarks, directional filtering and departure calculation |
| `core/database.py` | Python DB-API, SQL queries, transactions and map data import (Lab 10) |
| `views/record.py`, `views/database.py` | Streamlit forms connected to SQLite, data inspection and export (Lab 11) |
| `views/planner.py`, `views/compare.py` | Streamlit layout, Pandas summaries and two Altair charts (Lab 9 visualisation concepts) |
| `tests/test_campuswalk.py` | Database, calculation and Streamlit interaction tests |

## Verification

From the project folder run:

```sh
python -m unittest discover -s tests -v
```

Tests use temporary database files. They cover concurrent initialization, persistence in a new process, validation, reverse directions, empty routes, midnight departures and the record-to-planner-to-graphs-to-database flow.

## Submission and hosting

Upload the contents of the extracted CampusWalk folder to the repository root, including the hidden .streamlit folder. The release contains public map data. On first launch the app creates its SQLite file and imports those routes. No API keys are needed. In Streamlit Community Cloud, select that repository, its branch and `app.py` (or `CampusWalk/app.py` if uploaded as a subfolder). Use the repository URL and deployed app URL for Classroom. The source CSV files are included in Git; the runtime database is excluded to keep real submissions out of source control.

By default each browser session gets its own temporary database. Download your walks before closing the session. For a trusted single-user installation, set `CAMPUSWALK_DB` to an absolute path outside the checkout. This opts into shared, persistent storage. Every visitor to that instance can see all saved routes, times and dates. Existing database files are left intact.

## Block and gate measurements 

The 42 directions cover all ordered pairs among Main Gate, Blocks I to IV, Central Block and Auditorium Block. Each CSV row records the displayed distance, time, street names, access warning and a reproducible Google Maps walking link. Routes involving Block I use external streets. Entry doors and floor changes can affect the real distance. The official campus map groups Block III with Jonas Hall. The selected Block III listing is about 7 m from the Google Maps hostel pin at 12.9316458, 77.6063852. The competing pin lies about 82 m away. For Block IV, CHRIST identifies KE Auditorium inside the building, so the planner uses that named venue as its reference. Both points represent destinations and leave the exact entrance open.

The seven coordinates and their source objects are in data/block_points.csv. Block I and Gate 1 use mapped nodes. Central Block, Auditorium Block and Block II use the mean of the distinct outer-ring vertices of their building footprint (closing vertex omitted). The planner uses their latitude and longitude to calculate an approximate straight-line distance rounded to the nearest ten metres. Departure time uses a recorded walk or the Google walking estimate.

Sources include the [CHRIST student handbook, Main Gate / Gate 1](https://ncr.christuniversity.in/uploads/cmsmenu/Student%20Handbook%202025-26_For%20the%20website_20250723045801.pdf), [Convergence campus plan](https://christuniversity.in/uploads/activities/Convergence2023_20230318095505.pdf) and [OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright).

## Compare walking times

Open **Compare routes** to see the median time for the selected route. With ten or more matching walks, the page shows the 90th percentile to help plan for slower trips. With fewer walks it reports the longest observation. The chart shows up to 50 recent observations, while the metrics use all matching walks.

Expand the table below the comparison chart to download mapped distances or aggregated walk times as CSV.

## Interface notes

The small header mark is an original isometric illustration, not a route or a building location. The campus plan retains its existing source and attribution. Only mapped data and submitted walks inform the planner.
