"""Pydantic request and response models for the recommendation API.

Keeping these separate from the enums and the recommendation engine means
the engine's internal data structures can evolve independently of what the
API contractually promises to clients.
"""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import (
    BranchCategory,
    CareerGoal,
    Category,
    Chance,
    Gender,
    Interest,
    InstituteType,
    SortOption,
)


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class StudentProfile(BaseModel):
    """Everything collected on the student form."""

    jee_advanced_rank: int | None = Field(
        default=None, ge=1, le=200_000,
        description="Student's JEE Advanced category rank. Omit if not applicable.",
    )
    jee_main_rank: int | None = Field(
        default=None, ge=1, le=2_000_000,
        description="Student's JEE Main category rank. Omit if not applicable.",
    )
    gender: Gender = Field(description="Student's gender, used to apply Female-only quota rows where favorable.")
    home_state: str | None = Field(
        default=None, max_length=100,
        description="Student's home state, used to apply HS (home-state) quota cutoffs at NIT/IIIT/GFTI seats.",
    )
    category: Category = Field(
        default=Category.OPEN,
        description="Reservation category. Only OPEN is populated in the current dataset.",
    )
    career_goal: CareerGoal = Field(default=CareerGoal.UNDECIDED)
    interests: list[Interest] = Field(default_factory=list, description="Multi-select interest tags.")

    @model_validator(mode="after")
    def _require_at_least_one_rank(self) -> "StudentProfile":
        if self.jee_advanced_rank is None and self.jee_main_rank is None:
            raise ValueError("Provide at least one of jee_advanced_rank or jee_main_rank.")
        return self

    @field_validator("home_state")
    @classmethod
    def _normalize_state(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        return v or None


class RecommendationRequest(BaseModel):
    """POST body for /api/recommendations."""

    profile: StudentProfile
    institute_types: list[InstituteType] | None = Field(
        default=None,
        description="Optional filter to restrict recommendations to specific institute types.",
    )
    limit: int = Field(default=200, ge=1, le=1000)


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------

class RecommendationResult(BaseModel):
    """A single institute+branch recommendation row."""

    result_id: str = Field(description="Stable identifier for this result.")
    institute: str
    institute_type: InstituteType
    branch: str
    branch_category: BranchCategory
    state: str | None = None
    opening_rank: int
    closing_rank: int
    student_rank: int
    rank_type_used: str = Field(description="'JEE Advanced' or 'JEE Main', whichever rank applied to this row.")
    quota: str = Field(description="Quota code applied for this row: AI, HS, OS, GO, JK, or LA.")
    gender_pool: str = Field(description="Gender-Neutral or Female-only - whichever cutoff produced this row.")
    chance: Chance
    score: float = Field(ge=0, le=100, description="Composite recommendation score out of 100.")
    affinity_score: float = Field(default=0.0, description="Raw branch affinity score based on career goal and interests.")
    reason: str = Field(description="Human-readable explanation for why this was recommended.")
    career_match: str = Field(description="How this branch aligns with the student's stated career goal.")


class InsightsSummary(BaseModel):
    """Aggregate stats shown on the results page."""

    total_options: int
    total_iit_options: int
    total_nit_options: int
    total_iiit_options: int
    total_gfti_options: int
    top_recommended_institute: str | None = None
    best_branch: str | None = None
    safest_option: str | None = None
    most_ambitious_option: str | None = None


class RecommendationResponse(BaseModel):
    """Full response for /api/recommendations."""

    results: list[RecommendationResult]
    insights: InsightsSummary
    sort_applied: SortOption = SortOption.BEST_MATCH


class InstituteInfo(BaseModel):
    """Summary info for a single institute, used by /api/institutes."""

    name: str
    institute_type: InstituteType
    state: str | None = None
    branch_count: int


class BranchInfo(BaseModel):
    """Summary info for a single branch/program, used by /api/branches."""

    name: str
    category: BranchCategory
    institute_count: int


class SearchResult(BaseModel):
    """A single row returned by /api/search."""

    institute: str
    institute_type: InstituteType
    branch: str
    state: str | None = None
    opening_rank: int
    closing_rank: int


class SearchResponse(BaseModel):
    results: list[SearchResult]
    total_matches: int


class ErrorResponse(BaseModel):
    """Standard error envelope returned by all API error handlers."""

    error: str
    detail: str | None = None
