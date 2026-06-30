"""Tests for app.recommendation.engine."""
from __future__ import annotations

import pandas as pd

from app.models.enums import CareerGoal, Chance, Gender, InstituteType
from app.models.schemas import StudentProfile
from app.recommendation.engine import classify_chance, generate_recommendations


def test_advanced_only_returns_only_iit_results(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_advanced_rank=3000, gender=Gender.MALE)
    results, _ = generate_recommendations(dataset_df, profile, limit=50)
    assert all(r.institute_type == InstituteType.IIT for r in results)
    assert len(results) > 0


def test_main_only_returns_no_iit_results(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=20000, gender=Gender.MALE)
    results, _ = generate_recommendations(dataset_df, profile, limit=200)
    assert all(r.institute_type != InstituteType.IIT for r in results)
    assert len(results) > 0


def test_both_ranks_returns_unified_list_across_types(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_advanced_rank=8000, jee_main_rank=8000, gender=Gender.MALE)
    results, _ = generate_recommendations(dataset_df, profile, limit=500)
    types_seen = {r.institute_type for r in results}
    # At a strong rank like 8000, all four types should have viable options.
    assert InstituteType.IIT in types_seen
    assert InstituteType.NIT in types_seen


def test_extreme_rank_returns_no_iit_options(dataset_df: pd.DataFrame):
    """A rank far beyond any IIT closing rank should yield zero results,
    not garbage/impossible matches."""
    profile = StudentProfile(jee_advanced_rank=199_000, gender=Gender.MALE)
    results, _ = generate_recommendations(dataset_df, profile, limit=50)
    assert len(results) == 0


def test_female_student_sees_female_only_quota_rows(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=10000, gender=Gender.FEMALE, home_state="Tamil Nadu")
    results, _ = generate_recommendations(dataset_df, profile, limit=500)
    pools = {r.gender_pool for r in results}
    assert "Female-only (including Supernumerary)" in pools


def test_male_student_never_sees_female_only_quota_rows(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=10000, gender=Gender.MALE, home_state="Tamil Nadu")
    results, _ = generate_recommendations(dataset_df, profile, limit=500)
    pools = {r.gender_pool for r in results}
    assert "Female-only (including Supernumerary)" not in pools


def test_institute_type_filter_restricts_results(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=20000, gender=Gender.MALE)
    results, _ = generate_recommendations(
        dataset_df, profile, institute_types=[InstituteType.NIT], limit=200,
    )
    assert all(r.institute_type == InstituteType.NIT for r in results)


def test_all_scores_within_valid_range(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=15000, gender=Gender.MALE, career_goal=CareerGoal.AI_ML)
    results, _ = generate_recommendations(dataset_df, profile, limit=100)
    assert all(0 <= r.score <= 100 for r in results)


def test_results_sorted_descending_by_score_for_best_match(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_main_rank=15000, gender=Gender.MALE)
    results, _ = generate_recommendations(dataset_df, profile, limit=100, sort_by="best_match")
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_classify_chance_safe_when_well_below_closing():
    class FakeCandidate:
        student_rank = 800
        closing_rank = 1000
    assert classify_chance(FakeCandidate()) == Chance.SAFE


def test_classify_chance_competitive_within_band():
    class FakeCandidate:
        student_rank = 980
        closing_rank = 1000
    assert classify_chance(FakeCandidate()) == Chance.COMPETITIVE


def test_classify_chance_dream_beyond_closing():
    class FakeCandidate:
        student_rank = 1080
        closing_rank = 1000
    assert classify_chance(FakeCandidate()) == Chance.DREAM


def test_no_results_for_impossible_profile_returns_empty_insights(dataset_df: pd.DataFrame):
    profile = StudentProfile(jee_advanced_rank=199_999, gender=Gender.MALE)
    results, insights = generate_recommendations(dataset_df, profile, limit=50)
    assert results == []
    assert insights.total_options == 0
