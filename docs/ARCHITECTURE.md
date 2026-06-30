# Architecture

## Design goals

1. **Explainability over cleverness.** No LLM, no opaque ML model. Every
   recommendation can be traced back to a specific rule, a specific
   number comparison, and a specific weight. This was a hard requirement
   from the project brief, and it shaped almost every other decision below.
2. **Swap the dataset, not the code.** A new cutoff Excel file should be
   a drop-in replacement as long as it has the same 7 columns.
3. **Swap the scorer, not the pipeline.** If a future iteration wants to
   try a learned ranking model, it should only need to replace
   `app/recommendation/scoring.py`.
4. **Routes are thin.** `app/api/*.py` files do almost nothing besides:
   load the dataset, call a service/engine function, handle the
   dataset-error case, and return. All actual logic lives in
   `services/`, `recommendation/`, and `utils/`.

## Layered structure

```
┌─────────────────────────────────────────────┐
│  Frontend (templates/ + static/)              │  vanilla HTML/CSS/JS,
│  talks to the API over fetch()                │  no build step
└───────────────────┬───────────────────────────┘
                     │ HTTP / JSON
┌───────────────────▼───────────────────────────┐
│  API layer (app/api/*.py)                      │  thin FastAPI routers
└───────────────────┬───────────────────────────┘
                     │
        ┌────────────┼─────────────┐
        ▼                          ▼
┌───────────────┐         ┌─────────────────────┐
│ services/      │         │ recommendation/      │
│ - data_loader  │◄────────┤ - engine             │
│ - lookup_svc   │  reads  │ - scoring             │
│ - result_cache │ enriched│ - guidance            │
└───────┬────────┘  df     └─────────────────────┘
        │
        ▼
┌───────────────────────────┐
│ utils/                     │  pure functions, no FastAPI/
│ - institute_classifier     │  pandas-shape-aware code lives
│ - branch_classifier        │  here in isolation, fully
│ - state_mapper             │  unit-testable
│ - exceptions               │
└───────────────────────────┘
        │
        ▼
┌───────────────────────────┐
│ app/data/cutoffs_2025.xlsx │  the only file that should
└───────────────────────────┘  change when the dataset updates
```

## Why an enriched in-memory DataFrame, not a database

The dataset is ~2,400 rows. A full SQL database would add operational
complexity (migrations, a connection pool, a place to host it) without
buying anything a 2,400-row, sub-millisecond-to-filter pandas DataFrame
doesn't already give for free. `app/services/data_loader.py` loads the
Excel file once per process (cached via a thread-safe singleton,
`get_dataset()`), enriches it with four derived columns
(`institute_type`, `state`, `branch_category`, `branch_display`), and
every other module reads from that enriched frame — never the raw Excel
file directly.

If a future dataset grows to genuinely large size (hundreds of thousands
of rows) or needs to support concurrent writes, this is the seam to
introduce a real database at — `get_dataset()` is the single function
every consumer calls, so swapping its internals for a DB-backed loader
would not require touching `recommendation/`, `services/lookup_service.py`,
or any API route.

## Why classification is rule-based text matching, not a lookup table

The raw dataset has no `institute_type`, `state`, or `branch_category`
columns — they have to be derived from free-text institute and program
names that are inconsistently capitalized and punctuated across 128
institutes and 250+ program name variants. A pure lookup table keyed on
exact institute name would silently break the moment a future dataset
spells an institute slightly differently (e.g. an extra comma, different
capitalization).

Instead:
- `institute_classifier.py` uses ordered regex rules (checked against a
  lowercased, whitespace-normalized version of the name) that mirror how
  JoSAA itself defines the four categories. It falls back to `GFTI` (the
  correct "catch-all" institute type) for anything unrecognized, and logs
  a debug message rather than crashing.
- `branch_classifier.py` does the same for the ~250 program name variants,
  collapsing them into 14 broad subject categories the guidance engine can
  reason about ("does this branch suit someone who loves coding") without
  needing to special-case every individual program string.
- `state_mapper.py` is the one place that genuinely can't be inferred from
  the institute name alone (e.g. "Surathkal" → Karnataka isn't decodable
  by regex) and is therefore an explicit, hand-verified lookup table,
  cross-checked against the real dataset (105/105 non-IIT institutes
  mapped with zero gaps at the time of writing).

## The four-stage recommendation pipeline

See the README's "How the Recommendation Engine Works" section for the
user-facing explanation. Architecturally, the reason `engine.py` is split
into `filter_candidate_rows` → `classify_chance` → (scoring.py)
`score_result` → (guidance.py) `build_reason`/`build_career_match` as
separate, independently testable functions (rather than one big loop) is
specifically to support future extension: scoring could become a learned
model, guidance text could become templated differently per locale, and
filtering logic could grow new eligibility rules (e.g. category-based
reservation, once the dataset has that column) — all without the other
stages needing to change.

## Error handling strategy

Three custom exception types (`app/utils/exceptions.py`) model the
distinct failure modes:

- `DatasetMissingError` — the configured Excel file doesn't exist.
- `DatasetParsingError` — the file exists but is malformed (missing
  columns, corrupted, etc).
- `NoMatchingResultsError` — modeled but not raised as an exception in
  practice; "zero results" is treated as a valid, non-exceptional response
  (`results: []` with all-zero insights) so the frontend can render a
  helpful empty state rather than an error page.

`app/main.py` registers handlers for `DatasetError` (the shared base class
of the first two), `RequestValidationError` (Pydantic validation
failures — e.g. missing rank, negative rank, invalid enum value), and a
catch-all `Exception` handler, so every failure mode returns a consistent
JSON envelope (`{"error": ..., "detail": ...}`) instead of a raw traceback
leaking to the client.

## Frontend architecture

No build step, no framework, per the project's explicit constraint. State
that needs to survive navigation between `/recommend` → `/results` →
`/compare` (the generated recommendation list, the selected comparison
items) is kept in `sessionStorage` via the small `Store` helper in
`api.js`, rather than round-tripping through the backend or URL
parameters — this keeps the backend fully stateless aside from the
short-lived `result_id` cache used only by `/api/compare`.
