# API Documentation

Base URL (local dev): `http://localhost:8000`

Interactive, always-current docs are also available at `/docs` (Swagger
UI) and `/redoc` whenever the app is running — this document is a
hand-written companion for quick reference and example payloads.

All endpoints return JSON. All error responses share this envelope:

```json
{ "error": "validation_error", "detail": "..." }
```

---

## POST /api/recommendations

Generate ranked institute + branch recommendations for a student profile.

### Request body

```json
{
  "profile": {
    "jee_advanced_rank": 8000,
    "jee_main_rank": 8000,
    "gender": "Female",
    "home_state": "Karnataka",
    "category": "OPEN",
    "career_goal": "AI/ML",
    "interests": ["Love coding", "Prefer mathematics"]
  },
  "institute_types": null,
  "limit": 200
}
```

| Field                       | Type            | Required | Notes |
|-----------------------------|-----------------|----------|-------|
| `profile.jee_advanced_rank`| integer (1-200000) | one of advanced/main required | Omit to skip IITs |
| `profile.jee_main_rank`    | integer (1-2000000)| one of advanced/main required | Omit to skip NIT/IIIT/GFTI |
| `profile.gender`           | `"Male"` \| `"Female"` \| `"Other"` | yes | |
| `profile.home_state`       | string           | no       | Used for HS/OS quota matching |
| `profile.category`         | `"OPEN"` (others defined for future use) | no, default `OPEN` | |
| `profile.career_goal`      | one of the 8 CareerGoal values | no, default `"Undecided"` | |
| `profile.interests`        | array of Interest strings | no, default `[]` | |
| `institute_types`          | array of `"IIT"\|"NIT"\|"IIIT"\|"GFTI"` | no | Restrict to specific types |
| `limit`                    | integer (1-1000) | no, default 200 | Max results returned |

Providing neither `jee_advanced_rank` nor `jee_main_rank` returns a `422`
validation error.

### Response body

```json
{
  "results": [
    {
      "result_id": "3f9a1e2b-...",
      "institute": "National Institute of Technology, Tiruchirappalli",
      "institute_type": "NIT",
      "branch": "Computer Science and Engineering",
      "branch_category": "Computer Science & AI",
      "state": "Tamil Nadu",
      "opening_rank": 1840,
      "closing_rank": 8420,
      "student_rank": 8000,
      "rank_type_used": "JEE Main",
      "quota": "OS",
      "gender_pool": "Gender-Neutral",
      "chance": "Competitive",
      "score": 87.3,
      "reason": "Matches your interest in love coding, prefer mathematics; directly aligned with a AI/ML career path. Admission outlook: you have a realistic, competitive chance of admission here.",
      "career_match": "Strong fit for an AI/ML path."
    }
  ],
  "insights": {
    "total_options": 142,
    "total_iit_options": 12,
    "total_nit_options": 58,
    "total_iiit_options": 49,
    "total_gfti_options": 23,
    "top_recommended_institute": "Indian Institute of Technology Bombay (Computer Science and Engineering)",
    "best_branch": "Computer Science and Engineering",
    "safest_option": "National Institute of Technology Goa (Civil Engineering)",
    "most_ambitious_option": "Indian Institute of Technology Bombay (Computer Science and Engineering)"
  },
  "sort_applied": "best_match"
}
```

### Errors

| Status | Cause |
|--------|-------|
| 422    | Missing both ranks, rank out of range, invalid enum value |
| 503    | Dataset failed to load (missing/corrupt Excel file) |

---

## GET /api/institutes

List institutes in the dataset.

### Query parameters

| Param            | Type | Notes |
|-------------------|------|-------|
| `institute_type` | `IIT\|NIT\|IIIT\|GFTI` | optional filter |

### Example

```
GET /api/institutes?institute_type=IIT
```

```json
[
  { "name": "Indian Institute of Technology Bombay", "institute_type": "IIT", "state": null, "branch_count": 24 }
]
```

Note `state` is `null` for IITs — they have no home-state quota, so a
state association is intentionally not modeled for them.

---

## GET /api/branches

List distinct branches/programs in the dataset.

### Query parameters

| Param      | Type | Notes |
|------------|------|-------|
| `category` | one of the 14 BranchCategory values | optional filter |

### Example

```json
[
  { "name": "Computer Science and Engineering", "category": "Computer Science & AI", "institute_count": 41 }
]
```

---

## GET /api/search

Free-text and structured search across the dataset.

### Query parameters

| Param            | Type    | Notes |
|-------------------|---------|-------|
| `q`               | string  | Substring match against institute or branch name |
| `institute_type`  | `IIT\|NIT\|IIIT\|GFTI` | optional |
| `state`           | string  | exact match (case-insensitive) |
| `branch`          | string  | substring match on branch name |
| `limit`           | integer (1-500), default 100 | |

### Example

```
GET /api/search?q=computer&institute_type=NIT&limit=20
```

```json
{
  "results": [
    { "institute": "National Institute of Technology, Tiruchirappalli", "institute_type": "NIT", "branch": "Computer Science and Engineering", "state": "Tamil Nadu", "opening_rank": 1840, "closing_rank": 8420 }
  ],
  "total_matches": 31
}
```

`total_matches` reflects the full match count before `limit` truncation.

---

## POST /api/compare

Look up 2–4 previously generated recommendation results by `result_id`,
for side-by-side display.

### Request body

```json
{ "result_ids": ["3f9a1e2b-...", "7c2d4f1a-...", "9e1b3c5d-..."] }
```

`result_ids` must contain 2–4 entries (enforced by request validation).
IDs come from a prior `/api/recommendations` response and are only valid
for the lifetime of the server process (see the README's "Notes on
scaling" section for the multi-replica caveat).

### Response body

```json
{ "items": [ /* same shape as RecommendationResult above */ ] }
```

### Errors

| Status | Cause |
|--------|-------|
| 422    | Fewer than 2 or more than 4 ids supplied |
| 404    | None or only 1 of the supplied ids were found (e.g. expired) |

---

## GET /health

Liveness/readiness probe.

```json
{ "status": "ok", "rows_loaded": 2410 }
```

If the dataset failed to load at startup:

```json
{ "status": "degraded", "detail": "Cutoff dataset not found at '...'" }
```
