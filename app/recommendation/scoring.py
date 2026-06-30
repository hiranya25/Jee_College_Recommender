"""Composite recommendation scoring (0-100).

The score blends five weighted factors, each normalized to 0-100 before
weighting, per the project spec:

    Rank match (35%)       - how favorably the student's rank sits inside
                              the institute's opening/closing band.
    Career match (25%)     - how well the branch aligns with the student's
                              stated career goal and interests.
    Competition (15%)      - how tight the admission band is (a narrow
                              opening-closing gap means more competition
                              for that specific seat, slightly lowering the
                              score even for an otherwise good rank match).
    Institute quality (15%) - a reputation proxy by institute type
                              (IIT > NIT > IIIT > GFTI).
    Branch quality (10%)    - a coarse, defensible proxy for how
                              consistently in-demand a branch family is
                              (CS/AI and core-engineering branches score
                              higher than niche specializations), used only
                              as a tie-breaker - it never overrides a
                              student's actual stated interests/career goal,
                              which live in the career-match factor instead.

This module has no knowledge of Pydantic models or the engine's dataclasses
on purpose - it's a pure function of primitive values, which is what would
let a future ML-based scorer drop in as a replacement without touching the
filtering/classification stages.
"""
from __future__ import annotations

from app.models.enums import CareerGoal, Chance, Interest
from app.recommendation.guidance import branch_affinity_score

_INSTITUTE_QUALITY = {"IIT": 100.0, "NIT": 75.0, "IIIT": 65.0, "GFTI": 50.0}

# Coarse branch-quality proxy, intentionally modest in spread (50-100) since
# this factor is only 10% of the total score and should never dominate a
# student's actual stated preferences.
_BRANCH_QUALITY = {
    "Computer Science & AI": 100.0,
    "Mathematics & Computing": 95.0,
    "Electronics & Communication": 85.0,
    "Electrical Engineering": 80.0,
    "Aerospace & Mechanical": 75.0,
    "Civil Engineering": 65.0,
    "Chemical Engineering": 70.0,
    "Biotechnology & Biosciences": 65.0,
    "Metallurgical & Materials": 60.0,
    "Physics & Engineering Physics": 65.0,
    "Mathematics & Science": 60.0,
    "Economics & Management": 70.0,
    "Design & Architecture": 65.0,
    "Textile & Other Specialized": 50.0,
    "Other": 50.0,
}

_WEIGHTS = {
    "rank_match": 0.35,
    "career_match": 0.25,
    "competition": 0.15,
    "institute_quality": 0.15,
    "branch_quality": 0.10,
}


def _rank_match_score(student_rank: int, opening_rank: int, closing_rank: int) -> float:
    """Higher when the student's rank sits favorably within (or better than)
    the band. A rank at/better than opening scores 100; a rank right at the
    closing rank scores ~70; ranks beyond closing taper down further (but
    such rows are already filtered to a maximum 1.15x stretch upstream).
    """
    if closing_rank <= 0:
        return 50.0
    if student_rank <= opening_rank:
        return 100.0
    if student_rank <= closing_rank:
        # Linear taper from 100 (at opening) to 70 (at closing).
        span = max(closing_rank - opening_rank, 1)
        progress = (student_rank - opening_rank) / span
        return 100.0 - (progress * 30.0)
    # Beyond closing rank but within the allowed stretch margin: taper 70 -> 40.
    overshoot_ratio = min((student_rank - closing_rank) / max(closing_rank, 1), 0.15)
    return max(70.0 - (overshoot_ratio / 0.15) * 30.0, 40.0)


def _competition_score(opening_rank: int, closing_rank: int) -> float:
    """A wider opening-closing gap (relative to closing rank) suggests more
    seats / more movement in the band, which we treat as slightly lower
    "competition pressure" and therefore a marginally higher score.
    """
    if closing_rank <= 0:
        return 50.0
    spread_ratio = (closing_rank - opening_rank) / closing_rank
    spread_ratio = max(0.0, min(spread_ratio, 1.0))
    return 50.0 + (spread_ratio * 50.0)


def _chance_adjustment(chance: Chance) -> float:
    """Small additive nudge so that, all else equal, Safe options rank
    slightly above equally-scored Competitive/Dream ones in ties - reflecting
    that a guaranteed admit is generally the more useful recommendation.
    """
    return {Chance.SAFE: 3.0, Chance.COMPETITIVE: 1.0, Chance.DREAM: -2.0}[chance]


def score_result(
    student_rank: int,
    opening_rank: int,
    closing_rank: int,
    institute_type: str,
    branch_category: str,
    career_goal: CareerGoal,
    interests: list[Interest],
    chance: Chance,
) -> float:
    """Compute the final 0-100 composite recommendation score."""
    rank_match = _rank_match_score(student_rank, opening_rank, closing_rank)
    career_match = branch_affinity_score(branch_category, career_goal, interests)
    competition = _competition_score(opening_rank, closing_rank)
    institute_quality = _INSTITUTE_QUALITY.get(institute_type, 50.0)
    branch_quality = _BRANCH_QUALITY.get(branch_category, 50.0)

    weighted = (
        rank_match * _WEIGHTS["rank_match"]
        + career_match * _WEIGHTS["career_match"]
        + competition * _WEIGHTS["competition"]
        + institute_quality * _WEIGHTS["institute_quality"]
        + branch_quality * _WEIGHTS["branch_quality"]
    )

    final = weighted + _chance_adjustment(chance)
    return round(max(0.0, min(final, 100.0)), 1)
