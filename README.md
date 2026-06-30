# JEE College & Branch Recommendation Portal

A production-ready, rule-based recommendation engine for JEE Advanced and
JEE Main rank holders — covering **IITs, NITs, IIITs, and GFTIs** — built
with FastAPI and a vanilla HTML/CSS/JS frontend.

No LLM is used anywhere. Every recommendation comes from a transparent,
deterministic pipeline over real JoSAA cutoff data, so every result is
explainable: you can see exactly *why* a college and branch were
recommended and *how* the chance was computed.

![Status](https://img.shields.io/badge/status-active-success)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)

---

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [How the Recommendation Engine Works](#how-the-recommendation-engine-works)
- [Swapping in a New Cutoff Dataset](#swapping-in-a-new-cutoff-dataset)
- [API Documentation](#api-documentation)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Architecture Notes](docs/ARCHITECTURE.md)

---

## Features

- **Unified or single-track recommendations** — provide a JEE Advanced
  rank, a JEE Main rank, or both, and get IIT-only, NIT/IIIT/GFTI-only, or
  a single blended list, automatically.
- **Dream / Competitive / Safe classification** for every result, based on
  how your rank compares to last year's opening/closing band.
- **0–100 recommendation score** blending rank fit, career-goal alignment,
  competition, institute quality, and branch quality.
- **Career-goal and interest-aware guidance** — every result includes a
  plain-language reason grounded in what you said you care about.
- **Home-state quota awareness** — NIT/IIIT/GFTI cutoffs correctly switch
  between home-state and other-state bands; IITs correctly never apply a
  home-state quota (they don't have one).
- **Female-only supernumerary seats** are included for female applicants
  alongside gender-neutral seats.
- **Search, filter, sort, and side-by-side compare** (2–4 options) on the
  results page.
- **Insights panel** — total options by institute type, top pick, safest
  option, most ambitious option, best branch.
- **Zero LLM dependency** — fully deterministic and auditable; designed so
  a learned model could later replace `app/recommendation/scoring.py`
  without touching the rest of the pipeline.

---

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# 1. Clone / unzip the project, then enter it
cd project

# 2. Create and activate a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) copy the example env file and adjust settings
cp .env.example .env

# 5. Run the app
python run.py
```

The app will be running at **http://localhost:8000**.

- Frontend: `http://localhost:8000/`
- Interactive API docs (Swagger): `http://localhost:8000/docs`
- Alternative API docs (ReDoc): `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/health`

### Running with Docker

```bash
docker build -t jee-recommender .
docker run -p 8000:8000 jee-recommender
```

---

## Project Structure

```text
project/
│
├── app/
│   ├── main.py                  # FastAPI app factory, routes, error handlers
│   ├── config.py                # Settings (pydantic-settings, .env-driven)
│   │
│   ├── api/                     # Route handlers (thin - delegate to services/recommendation)
│   │   ├── recommendations.py   # POST /api/recommendations
│   │   ├── institutes.py        # GET  /api/institutes
│   │   ├── branches.py          # GET  /api/branches
│   │   ├── search.py            # GET  /api/search
│   │   └── compare.py           # POST /api/compare
│   │
│   ├── models/
│   │   ├── enums.py             # InstituteType, Gender, CareerGoal, Interest, Chance, ...
│   │   └── schemas.py           # Pydantic request/response models
│   │
│   ├── services/
│   │   ├── data_loader.py       # Reads + validates + enriches the cutoff Excel file
│   │   ├── lookup_service.py    # Institutes / branches / search query logic
│   │   └── result_cache.py      # In-memory cache backing the /compare endpoint
│   │
│   ├── recommendation/          # The rule-based "brain" - swappable for an ML model later
│   │   ├── engine.py            # filter -> classify chance -> score -> sort pipeline
│   │   ├── scoring.py           # 0-100 composite score
│   │   └── guidance.py          # career/interest -> branch affinity + reasoning text
│   │
│   ├── utils/
│   │   ├── institute_classifier.py  # Institute name -> IIT/NIT/IIIT/GFTI
│   │   ├── branch_classifier.py     # Program name -> broad subject category
│   │   ├── state_mapper.py          # Institute -> home state (for HS/OS quota)
│   │   ├── exceptions.py            # DatasetMissingError, DatasetParsingError, ...
│   │   └── logging_config.py
│   │
│   ├── templates/                # Jinja2-rendered pages (home, form, results, compare)
│   ├── static/
│   │   ├── css/style.css         # Full design system
│   │   └── js/                   # api.js, form.js, results.js, compare.js
│   └── data/
│       └── cutoffs_2025.xlsx      # The dataset (swap-in-place, see below)
│
├── tests/                         # pytest suite (unit + API integration)
├── docs/
│   ├── ARCHITECTURE.md
│   └── API.md
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── .dockerignore
├── .env.example
├── .gitignore
├── run.py
└── README.md  (this file)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for a deeper explanation
of why the code is organized this way, and [docs/API.md](docs/API.md) for
full endpoint documentation.

---

## How the Recommendation Engine Works

The pipeline (`app/recommendation/engine.py`) runs in four explicit stages
for every request:

1. **Filter** (`filter_candidate_rows`) — cuts the ~2,400-row dataset down
   to rows the student is actually eligible for:
   - JEE Advanced rank → IIT rows only. JEE Main rank → NIT/IIIT/GFTI rows
     only. Both ranks → both sets, unified.
   - Home-state vs other-state quota selected per institute, based on
     where each institute is actually located (IITs never apply a
     home-state quota — they don't have one).
   - Female applicants are matched against both Gender-Neutral and
     Female-only seats; everyone else only Gender-Neutral.
   - Mathematically impossible rows (rank far beyond last year's closing
     rank) are dropped entirely.

2. **Classify** (`classify_chance`) — every surviving row is labelled:
   - **Safe** — your rank is comfortably under the closing rank (≤ 85% of it).
   - **Competitive** — your rank falls within last year's actual admitted band.
   - **Dream** — your rank is just beyond closing rank, but within a 15%
     stretch margin (a real, if optimistic, shot).

3. **Score** (`scoring.py`) — a 0–100 composite of five weighted factors:
   rank match (35%), career/interest match (25%), competition (15%),
   institute quality (15%), branch quality (10%).

4. **Guide** (`guidance.py`) — generates the plain-language "reason" and
   "career match" text for each result, based on which of your interests
   and career goal the branch aligns with.

Because every stage is a separate function with primitive inputs/outputs,
a future ML-based ranker could replace just `scoring.py` without touching
filtering or chance classification.

---

## Swapping in a New Cutoff Dataset

This is intentionally a one-step operation:

1. Make sure your new Excel file has exactly these 7 columns: `Institute`,
   `Academic Program Name`, `Quota`, `Seat Type`, `Gender`,
   `Opening Rank`, `Closing Rank`.
2. Drop it into `app/data/`.
3. Either name it `cutoffs_2025.xlsx` (the default), or set
   `CUTOFF_FILE=your_filename.xlsx` in `.env`.
4. Restart the app (or call a process manager's reload).

No application code needs to change. The institute/branch classifiers
work off the `Institute` and `Academic Program Name` text, so new
institutes are classified automatically — though a genuinely novel
institute name might default to "GFTI" until a manual override is added
to `app/utils/institute_classifier.py`, and its state will be `None`
(treated as "other state") until added to
`app/utils/state_mapper.py`. Both modules log a clear message when this
happens so it's easy to spot and patch.

---

## API Documentation

Full request/response documentation lives in [docs/API.md](docs/API.md).
Interactive, always-up-to-date docs are also auto-generated by FastAPI at
`/docs` (Swagger UI) and `/redoc` whenever the app is running.

Quick reference:

| Method | Path                  | Purpose                                      |
|--------|-----------------------|-----------------------------------------------|
| POST   | `/api/recommendations`| Generate ranked recommendations for a profile |
| GET    | `/api/institutes`     | List institutes, optionally filtered by type  |
| GET    | `/api/branches`       | List branches/programs, optionally filtered   |
| GET    | `/api/search`         | Free-text + structured search                 |
| POST   | `/api/compare`        | Side-by-side comparison of 2-4 result ids      |
| GET    | `/health`             | Liveness/readiness probe                      |

---

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

The suite covers the institute/branch classifiers, the state mapper, the
data loader's validation and enrichment logic, the recommendation engine's
filtering/classification/sorting behavior, the scoring function, and
full API integration tests (happy paths + validation/error paths).

---

## Deployment

### Option 1 — Docker (recommended)

```bash
docker build -t jee-recommender .
docker run -d -p 8000:8000 --name jee-recommender jee-recommender
```

### Option 2 — Bare metal / VM

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Run behind a reverse proxy (nginx, Caddy) for TLS termination in
production. Set `CORS_ORIGINS` in `.env` to your actual frontend origin(s)
rather than `*` once you're not testing locally.

### Option 3 — Platform-as-a-service (Render, Railway, Fly.io, etc.)

Point the platform at this repo; it will detect `Dockerfile` automatically
on most platforms, or you can set the start command to:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Notes on scaling

- The dataset is loaded once per process into memory (~2,400 rows is
  trivial). For larger future datasets, this remains fine into the tens
  of thousands of rows.
- The `/api/compare` endpoint relies on an in-memory result cache
  (`app/services/result_cache.py`). If you deploy multiple replicas behind
  a load balancer, a request to `/api/compare` may land on a different
  replica than the one that generated the `result_id`s. For multi-replica
  deployments, swap this cache for Redis (the module's interface —
  `store_results` / `get_results` — is intentionally small to make that a
  drop-in change).

---

## License

This project is open-source and provided as-is for educational and
personal use.
