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
- **Search, filter, and sort** capabilities natively on the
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
│   │   └── search.py            # GET  /api/search
│   │
│   ├── models/
│   │   ├── enums.py             # InstituteType, Gender, CareerGoal, Interest, Chance, ...
│   │   └── schemas.py           # Pydantic request/response models
│   │
│   ├── services/
│   │   ├── data_loader.py       # Reads + validates + enriches the cutoff Excel file
│   │   └── lookup_service.py    # Institutes / branches / search query logic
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
│   ├── templates/                # Jinja2-rendered pages (home, form, results)
│   ├── static/
│   │   ├── css/style.css         # Full design system
│   │   └── js/                   # api.js, form.js, results.js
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

The pipeline (`app/recommendation/engine.py`) runs in four explicit stages for every request. The algorithm relies entirely on strict mathematics and rule-based logic over historical data:

### 1. Filter (`filter_candidate_rows`)
Cuts the ~2,400-row dataset down to rows the student is actually eligible for:
- **Eligibility Matches**: JEE Advanced rank applies to IIT rows only. JEE Main rank applies to NIT/IIIT/GFTI rows only. Home-state quotas are computed per institute based on geographic location. Gender pools are correctly assigned (female applicants access both Gender-Neutral and Female-only supernumerary pools).
- **Impossible Drop**: Mathematically impossible rows are dropped (where student rank > `Closing Rank * 1.15`).
- **Sliding-Scale Overqualification Drop**: To prevent high-rank students from having their results cluttered with "super safe" options they are vastly overqualified for, we apply a sliding scale: `student_rank >= (Opening Rank * 0.5) - 2000`. If a student's rank is drastically numerically smaller than this boundary, the option is dropped.

### 2. Classify (`classify_chance`)
Every surviving row is assigned a probability label based on where the student's rank falls relative to the historical opening/closing band:
- **Safe**: `student_rank <= Closing Rank * 0.85`. The student has a comfortable 15% cushion below the closing cutoff.
- **Competitive**: `0.85 * Closing Rank < student_rank <= Closing Rank`. The rank falls exactly within the competitive admitted band.
- **Dream**: `Closing Rank < student_rank <= Closing Rank * 1.15`. The rank is just beyond the closing cutoff, representing a realistic stretch/ambitious goal if cutoffs shift.

### 3. Score (`scoring.py`)
A `0–100` composite score is computed to sort the "Best Match" options. The algorithm blends five factors:
- **Rank Match (35%)**: Closer to the closing rank yields a higher score (optimizing for the "best possible" seat without wasting rank).
- **Career/Interest Affinity (25%)**: Branches are evaluated against the student's chosen career goal and academic interests using a deterministic mapping matrix. 
- **Competition (15%)**: Driven by the `chance` classification (Safe options score higher than Dream options for reliability).
- **Institute Quality (15%)**: A reputation proxy multiplier (IIT > NIT > IIIT > GFTI).
- **Branch Quality (10%)**: A proxy metric based on the branch's overall closing rank competitiveness across all institutes.

### 4. Guide (`guidance.py`)
Generates the plain-language "reason" and "career match" text for each result (e.g. *"Matches your interest in coding; directly aligned with a Software Engineer career path."*). This text is prominently featured in the **"Top Pick for You"** banner on the frontend so the student instantly understands *why* the top algorithmic recommendation was chosen.

Because every stage is a separate, pure-ish function with primitive inputs/outputs, a future ML-based ranker could replace just `scoring.py` without touching filtering, quota logic, or chance classification.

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
- The application is entirely stateless. If you deploy multiple replicas behind
  a load balancer, traffic can be routed arbitrarily without session affinity issues.

---

## License

This project is open-source and provided as-is for educational and
personal use.
