"""Deterministic, rule-based recommendation engine.

No LLM is used anywhere in this module by design (per project spec) - every
decision is a transparent, auditable rule over the cutoff dataset. The
pipeline is intentionally structured as a sequence of pure-ish functions
(filter -> classify -> score) so that, if a future iteration wants to swap
in a learned model, only `score_result` would need to change; the filtering
and chance-classification stages are independent of how scoring works.

Pipeline stages:
    1. filter_candidate_rows  - cut the dataset down to rows the student is
       actually eligible for (rank type, institute type, quota/state,
       gender pool) and that aren't mathematically impossible.
    2. classify_chance        - label each surviving row Dream/Competitive/Safe
       based on how the student's rank compares to the row's opening/closing
       band.
    3. score_result            - composite 0-100 score (see scoring.py).
    4. build_guidance          - human-readable reasoning + career match text
       (see guidance.py).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

import pandas as pd

from app.models.enums import Category, Chance, Gender, InstituteType
from app.models.schemas import InsightsSummary, RecommendationResult, StudentProfile
from app.recommendation.guidance import branch_affinity_score, build_career_match, build_reason
from app.recommendation.scoring import score_result
from app.utils.state_mapper import is_home_state

# A row is only considered if the student's rank is within this multiple of
# the closing rank. Anything beyond this is a mathematically near-impossible
# admit and is dropped entirely, per the "ignore impossible options"
# requirement - this keeps the result list from being cluttered with seats
# the student has essentially no chance at.
_MAX_STRETCH_MULTIPLE = 1.15

# A row is also dropped if the student's rank is drastically better than the
# opening rank. To prevent high-rank students (e.g., Rank 1) from having all
# their realistic options filtered, we apply a sliding scale: the student's
# rank must be at least half the opening rank, with an absolute 2,000 rank buffer.
# (i.e. student_rank >= opening_rank * 0.5 - 2000)
_MIN_SAFE_MULTIPLE = 0.5
_MIN_SAFE_BUFFER = 2000

# A row is classified "Dream" if the student's rank falls within this
# fraction of the closing rank above the closing rank itself (a stretch but
# not impossible), OR is at/better than the opening rank in a highly
# sought-after sense (top of the band). See classify_chance for the full
# rule.
_DREAM_STRETCH_MULTIPLE = 1.0  # student_rank <= closing_rank * 1.0 means "within band"

# "Safe" requires the student's rank to be comfortably better than the
# closing rank - i.e. there's real cushion, not just a squeak-in.
_SAFE_MARGIN_RATIO = 0.85  # student_rank <= closing_rank * 0.85


@dataclass
class _CandidateRow:
    """Intermediate representation of one dataset row matched against a student,
    before scoring/guidance text is attached.
    """

    institute: str
    institute_type: str
    branch_raw: str
    branch_display: str
    branch_category: str
    state: str | None
    opening_rank: int
    closing_rank: int
    student_rank: int
    rank_type_used: str
    quota: str
    gender_pool: str


def _eligible_gender_pools(gender: Gender) -> list[str]:
    """Which dataset Gender values a student can be evaluated against.

    Female students can be admitted via either the Gender-Neutral pool or
    the Female-only supernumerary pool (whichever cutoff is more favorable),
    matching real JoSAA seat allocation. Male and Other students are only
    evaluated against Gender-Neutral seats.
    """
    if gender == Gender.FEMALE:
        return ["Gender-Neutral", "Female-only (including Supernumerary)"]
    return ["Gender-Neutral"]


def _select_quota_rows(df: pd.DataFrame, institute: str, home_state: str | None) -> pd.DataFrame:
    """For a given institute's rows, keep only the quota rows the student
    actually qualifies for: AI always applies; HS applies only if the
    institute's state matches the student's home state, otherwise OS
    applies. GO/JK/LA are special-region quotas that only ever appear for
    NIT Goa / NIT Srinagar and are matched the same way HS would be (i.e.
    only kept if the student's home state is that region).
    """
    sub = df[df["Institute"] == institute]
    quotas_present = set(sub["Quota"].unique())

    if quotas_present == {"AI"}:
        return sub[sub["Quota"] == "AI"]

    qualifies_home_state = is_home_state(institute, home_state)
    region_quota_map = {"Goa": "GO", "Jammu and Kashmir": "JK", "Ladakh": "LA"}
    region_quota = region_quota_map.get(home_state) if home_state else None

    keep_quotas = {"OS"}
    if qualifies_home_state:
        keep_quotas = {"HS"}
    if region_quota and region_quota in quotas_present:
        keep_quotas = {region_quota}

    return sub[sub["Quota"].isin(keep_quotas)]


def filter_candidate_rows(
    df: pd.DataFrame,
    profile: StudentProfile,
    institute_types: list[InstituteType] | None = None,
) -> list[_CandidateRow]:
    """Stage 1: cut the full dataset down to eligible, non-impossible rows.

    Returns one _CandidateRow per (institute, branch, quota, gender-pool)
    combination the student could realistically be considered for.
    """
    working = df

    if institute_types:
        allowed = {t.value for t in institute_types}
        working = working[working["institute_type"].isin(allowed)]

    if profile.category != Category.OPEN:
        # The current dataset only has OPEN seats; once a future dataset adds
        # category-specific cutoffs, this filter activates automatically.
        if "Seat Type" in working.columns and (working["Seat Type"] != "OPEN").any():
            working = working[working["Seat Type"] == profile.category.value]

    gender_pools = _eligible_gender_pools(profile.gender)
    working = working[working["Gender"].isin(gender_pools)]

    candidates: list[_CandidateRow] = []

    # Determine which rank applies to which institute types.
    rank_plan: list[tuple[str, int, list[str]]] = []
    if profile.jee_advanced_rank is not None:
        rank_plan.append(("JEE Advanced", profile.jee_advanced_rank, [InstituteType.IIT.value]))
    if profile.jee_main_rank is not None:
        rank_plan.append((
            "JEE Main", profile.jee_main_rank,
            [InstituteType.NIT.value, InstituteType.IIIT.value, InstituteType.GFTI.value],
        ))

    for rank_label, student_rank, applicable_types in rank_plan:
        type_subset = working[working["institute_type"].isin(applicable_types)]
        if type_subset.empty:
            continue

        # Apply per-institute quota selection (home-state vs other-state)
        # rather than a single global filter, since eligibility depends on
        # each institute's own location.
        per_institute_frames = []
        for institute in type_subset["Institute"].unique():
            per_institute_frames.append(
                _select_quota_rows(type_subset, institute, profile.home_state)
            )
        if not per_institute_frames:
            continue
        quota_filtered = pd.concat(per_institute_frames, ignore_index=True)

        # Drop mathematically impossible rows (rank far beyond closing rank)
        # and overly safe rows (rank far better than opening rank, applying sliding scale).
        within_reach = quota_filtered[
            (student_rank <= quota_filtered["Closing Rank"] * _MAX_STRETCH_MULTIPLE) &
            (student_rank >= (quota_filtered["Opening Rank"] * _MIN_SAFE_MULTIPLE) - _MIN_SAFE_BUFFER)
        ]

        for _, row in within_reach.iterrows():
            candidates.append(_CandidateRow(
                institute=row["Institute"],
                institute_type=row["institute_type"],
                branch_raw=row["Academic Program Name"],
                branch_display=row["branch_display"],
                branch_category=row["branch_category"],
                state=row["state"],
                opening_rank=int(row["Opening Rank"]),
                closing_rank=int(row["Closing Rank"]),
                student_rank=student_rank,
                rank_type_used=rank_label,
                quota=row["Quota"],
                gender_pool=row["Gender"],
            ))

    return candidates


def classify_chance(candidate: _CandidateRow) -> Chance:
    """Stage 2: label a candidate Dream / Competitive / Safe.

    Rules (all relative to the candidate's own opening/closing band, since
    a gap of 500 ranks means something very different at rank 1,000 than at
    rank 100,000):

        Safe        - student_rank <= closing_rank * 0.85
                      (comfortable cushion below the closing rank)
        Competitive - 0.85 * closing_rank < student_rank <= closing_rank
                      (realistic chance - this is within the band actual
                      admits fell into last year)
        Dream       - closing_rank < student_rank <= closing_rank * 1.15
                      (beyond last year's closing rank, but close enough
                      that a chance still exists if cutoffs shift)

    Anything beyond the Dream stretch margin is filtered out entirely
    upstream in filter_candidate_rows and never reaches this function.
    """
    if candidate.student_rank <= candidate.closing_rank * _SAFE_MARGIN_RATIO:
        return Chance.SAFE
    if candidate.student_rank <= candidate.closing_rank * _DREAM_STRETCH_MULTIPLE:
        return Chance.COMPETITIVE
    return Chance.DREAM


def _sort_results(results: list[RecommendationResult], sort_by: str = "best_match") -> list[RecommendationResult]:
    """Stage-final sort. 'best_match' (the default) sorts by score, then
    falls back to institute reputation (IIT > NIT > IIIT > GFTI, then
    closing rank as a reputation proxy within a type), branch preference
    (alignment with career goal, encoded in the score), then admission
    probability (Safe > Competitive > Dream) - matching the four-level
    priority the spec calls for.
    """
    type_rank = {"IIT": 0, "NIT": 1, "IIIT": 2, "GFTI": 3}
    chance_rank = {Chance.SAFE: 0, Chance.COMPETITIVE: 1, Chance.DREAM: 2}

    if sort_by == "institute_reputation":
        key = lambda r: (type_rank.get(r.institute_type.value, 9), r.closing_rank)
    elif sort_by == "admission_probability":
        key = lambda r: (chance_rank[r.chance], -r.score)
    elif sort_by == "branch_preference":
        key = lambda r: (-r.affinity_score, -r.score, type_rank.get(r.institute_type.value, 9))
    else:  # best_match (default): score first, then reputation, then probability
        key = lambda r: (-r.score, type_rank.get(r.institute_type.value, 9), chance_rank[r.chance])

    return sorted(results, key=key)


def generate_recommendations(
    df: pd.DataFrame,
    profile: StudentProfile,
    institute_types: list[InstituteType] | None = None,
    limit: int = 200,
    sort_by: str = "best_match",
) -> tuple[list[RecommendationResult], InsightsSummary]:
    """Run the full filter -> classify -> score -> guidance -> sort pipeline.

    Returns (results, insights). An empty `results` list (with insights
    showing all zero counts) is a valid, non-error outcome - the caller
    decides how to message "no matches" to the end user.
    """
    candidates = filter_candidate_rows(df, profile, institute_types)

    results: list[RecommendationResult] = []
    for c in candidates:
        chance = classify_chance(c)
        score = score_result(
            student_rank=c.student_rank,
            opening_rank=c.opening_rank,
            closing_rank=c.closing_rank,
            institute_type=c.institute_type,
            branch_category=c.branch_category,
            career_goal=profile.career_goal,
            interests=profile.interests,
            chance=chance,
        )
        reason = build_reason(c.branch_category, profile.career_goal, profile.interests, chance, c.institute_type)
        career_match = build_career_match(c.branch_category, profile.career_goal)
        affinity = branch_affinity_score(c.branch_category, profile.career_goal, profile.interests)

        results.append(RecommendationResult(
            result_id=str(uuid.uuid4()),
            institute=c.institute,
            institute_type=InstituteType(c.institute_type),
            branch=c.branch_display,
            branch_category=c.branch_category,
            state=c.state,
            opening_rank=c.opening_rank,
            closing_rank=c.closing_rank,
            student_rank=c.student_rank,
            rank_type_used=c.rank_type_used,
            quota=c.quota,
            gender_pool=c.gender_pool,
            chance=chance,
            score=score,
            affinity_score=affinity,
            reason=reason,
            career_match=career_match,
        ))

    results = _sort_results(results, sort_by)
    results = results[:limit]

    insights = build_insights(results)
    return results, insights


def build_insights(results: list[RecommendationResult]) -> InsightsSummary:
    """Stage: aggregate the final result list into the Insights panel data."""
    if not results:
        return InsightsSummary(
            total_options=0, total_iit_options=0, total_nit_options=0,
            total_iiit_options=0, total_gfti_options=0,
        )

    by_type = {"IIT": 0, "NIT": 0, "IIIT": 0, "GFTI": 0}
    for r in results:
        by_type[r.institute_type.value] += 1

    top_institute = max(results, key=lambda r: r.score)
    best_branch = max(results, key=lambda r: r.score)
    safe_options = [r for r in results if r.chance == Chance.SAFE]
    safest = min(safe_options, key=lambda r: r.closing_rank) if safe_options else min(results, key=lambda r: r.closing_rank)
    dream_options = [r for r in results if r.chance == Chance.DREAM]
    most_ambitious = max(dream_options, key=lambda r: r.closing_rank) if dream_options else max(results, key=lambda r: r.closing_rank)

    return InsightsSummary(
        total_options=len(results),
        total_iit_options=by_type["IIT"],
        total_nit_options=by_type["NIT"],
        total_iiit_options=by_type["IIIT"],
        total_gfti_options=by_type["GFTI"],
        top_recommended_institute=f"{top_institute.institute} ({top_institute.branch})",
        best_branch=best_branch.branch,
        safest_option=f"{safest.institute} ({safest.branch})",
        most_ambitious_option=f"{most_ambitious.institute} ({most_ambitious.branch})",
    )
