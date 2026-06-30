"""Tests for app.recommendation.scoring."""
from __future__ import annotations

from app.models.enums import CareerGoal, Chance, Interest
from app.recommendation.scoring import score_result


def test_score_is_within_bounds():
    score = score_result(
        student_rank=500, opening_rank=100, closing_rank=1000,
        institute_type="IIT", branch_category="Computer Science & AI",
        career_goal=CareerGoal.AI_ML, interests=[Interest.CODING], chance=Chance.SAFE,
    )
    assert 0 <= score <= 100


def test_better_rank_match_scores_higher_all_else_equal():
    good_match = score_result(
        student_rank=200, opening_rank=100, closing_rank=1000,
        institute_type="NIT", branch_category="Civil Engineering",
        career_goal=CareerGoal.UNDECIDED, interests=[], chance=Chance.SAFE,
    )
    poor_match = score_result(
        student_rank=950, opening_rank=100, closing_rank=1000,
        institute_type="NIT", branch_category="Civil Engineering",
        career_goal=CareerGoal.UNDECIDED, interests=[], chance=Chance.COMPETITIVE,
    )
    assert good_match > poor_match


def test_career_aligned_branch_scores_higher_than_unaligned():
    aligned = score_result(
        student_rank=500, opening_rank=100, closing_rank=1000,
        institute_type="NIT", branch_category="Computer Science & AI",
        career_goal=CareerGoal.AI_ML, interests=[Interest.CODING], chance=Chance.SAFE,
    )
    unaligned = score_result(
        student_rank=500, opening_rank=100, closing_rank=1000,
        institute_type="NIT", branch_category="Textile & Other Specialized",
        career_goal=CareerGoal.AI_ML, interests=[Interest.CODING], chance=Chance.SAFE,
    )
    assert aligned > unaligned


def test_iit_scores_higher_institute_quality_than_gfti_all_else_equal():
    iit_score = score_result(
        student_rank=500, opening_rank=100, closing_rank=1000,
        institute_type="IIT", branch_category="Civil Engineering",
        career_goal=CareerGoal.UNDECIDED, interests=[], chance=Chance.SAFE,
    )
    gfti_score = score_result(
        student_rank=500, opening_rank=100, closing_rank=1000,
        institute_type="GFTI", branch_category="Civil Engineering",
        career_goal=CareerGoal.UNDECIDED, interests=[], chance=Chance.SAFE,
    )
    assert iit_score > gfti_score
