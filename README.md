# PurityProp Services – Professional Service Discovery & Matching Platform

A local web app where property buyers and owners in Chennai can find real-estate professionals
(property lawyers, land surveyors, architects, civil engineers, brokers, builders, interior
designers), request a service and track the appointment, while professionals review requests and
update their status.

> Independent local prototype for the HeyRam Infrastructure data-science assignment.
> It does **not** connect to the live PurityProp website, backend or database.

| Home | Directory |
|---|---|
| ![](docs/screenshots/home.png) | ![](docs/screenshots/directory.png) |

---

## Features

| Requirement in the brief | Where |
|---|---|
| Directory of 8–12 records with source + date checked, demo labelled | **11 real Chennai records** in `data/real_professionals.csv` (log: `docs/DATA_SOURCES.md`); 8 labelled DEMO records |
| Add / update records form | **Manage directory** |
| Search & filter by category and area | **Find professionals** (short result cards) |
| Open one profile: name, services, areas, public contact/website, source and date checked | **View profile** → profile page (`pages/profile.py`) |
| Service request form (service, date/time, area, notes) | **Request a service** |
| Pick an open slot *or* suggest a preferred time | **Request a service**; slots managed in **Professional portal → My availability** |
| Statuses Requested / Confirmed / Rescheduled / Cancelled | `core/booking.py` |
| Professional-side view to review & update | **Professional portal** |
| User sees the updated status | **Track my request** (reference code + contact) |
| Testing | `tests/` – 36 automated tests + manual test table in `docs/TEST_EVIDENCE.md` |

**Beyond the brief**

- **Smart match** – describe your need in words; professionals are ranked behind the scenes
  (area fit 50%, TF-IDF text similarity 40%, source freshness 10%) and shown best match first, with
  a "Best match" tag and plain-language reasons – no numeric score, like redBus. No invented ratings.
- **Market gap analytics** – every search is logged as a demand signal. Supply vs demand per
  category × area (heatmap + gap index), TF-IDF detection of **unmet needs**, plain-English
  recommendations and a downloadable analyst report. Demo traffic is flagged `is_simulated` and
  can be excluded with one toggle.
- **Insights** – request funnel, confirmation rate, average response time, coverage gaps, data quality.
- **Booking safeguards** – a request is never shown as an appointment; double-booking blocked;
  slots released on reschedule/cancel; users can't confirm their own request; cancelled is final;
  every status change logged as a timeline.
- **Design** – a calm, minimal look (warm cream, serif type, no emojis) inspired by PurityProp's
  own visual style so the feature could sit alongside the existing product. Own name and layout;
  no PurityProp logo or branding used.

## Tech stack

Python 3.10+, Streamlit (UI), SQLite (database, built into Python), pandas, scikit-learn
(TF-IDF), Altair (charts), pytest.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/seed.py --reset     # builds data/purityprop.db from the CSV files
streamlit run app.py               # opens http://localhost:8501
```

The app also builds the database automatically on first run.

## Run the tests

```bash
python -m pytest -v
```

## Project structure

```
app.py                     entry point: router, sidebar, styling
pages/                     one file per screen
  home.py  find.py  profile.py  match.py  request.py  track.py   customer side
  portal.py  manage.py                                       professional side
  insights.py  market_gaps.py                                business side
core/db.py                 SQLite schema, directory CRUD, search, search log
core/booking.py            request/appointment workflow and status rules
core/matching.py           Smart match ranking
core/analytics.py          market-gap analysis (demand vs supply, unmet needs, report)
core/simulate.py           clearly flagged simulated search traffic for demos
texts.py                   all on-screen text in one place
ui_common.py               shared UI: DB connection, sidebar, profile cards, CSS
scripts/seed.py            loads the CSVs and opens sample slots
data/*.csv                 professional records (real + demo)
tests/                     automated tests
docs/                      data sources, test evidence, screenshots, implementation notes
```

## Status workflow

```
Requested ──► Confirmed ──► Rescheduled ──► Confirmed
    │             │              │
    └──► Rescheduled   └──► Cancelled   └──► Cancelled (final)
```
Professional: confirm, propose a new time (Rescheduled) or cancel.
User: accept a proposed new time, or cancel.

## Data safeguards

- REAL records cannot be saved without a source and a date checked.
- Only details the business publishes were recorded; masked or missing details left blank.
- No ratings, reviews, qualifications or "verified" badges are stored or shown.
- DEMO records are labelled "Demo profile – not a real business" and have no contact details.
- Every profile says listing here does not mean the professional is licensed, vetted or verified.

## Known limitations

- The professional portal uses an "acting as" selector instead of a login (out of scope).
- No email/SMS notifications – users check status with their reference code.
- Areas are matched by locality name; there is no map/distance search.
- English only; all text lives in `texts.py`, so another language could be added there.

## AI assistance

This project was built with help from Claude (Anthropic). See `docs/IMPLEMENTATION_NOTES.md`
for what was AI-assisted and what I did myself.
