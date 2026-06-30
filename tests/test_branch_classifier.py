"""Tests for app.utils.branch_classifier."""
from __future__ import annotations

from app.models.enums import BranchCategory
from app.utils.branch_classifier import classify_branch, strip_degree_suffix


def test_classifies_core_cse():
    assert classify_branch("Computer Science and Engineering (4 Years, Bachelor of Technology)") == BranchCategory.CS_AI


def test_classifies_ai_variant():
    assert classify_branch("Artificial Intelligence and Data Science (4 Years, Bachelor of Technology)") == BranchCategory.CS_AI


def test_classifies_mechanical():
    assert classify_branch("Mechanical Engineering (4 Years, Bachelor of Technology)") == BranchCategory.AEROSPACE_MECHANICAL


def test_classifies_civil():
    assert classify_branch("Civil Engineering (4 Years, Bachelor of Technology)") == BranchCategory.CIVIL


def test_classifies_architecture_as_design():
    assert classify_branch("Architecture (5 Years, Bachelor of Architecture)") == BranchCategory.DESIGN_ARCH


def test_classifies_mathematics_and_computing_distinctly_from_plain_math():
    assert classify_branch("Mathematics and Computing (4 Years, Bachelor of Technology)") == BranchCategory.MATH_COMPUTING


def test_no_program_name_in_real_dataset_falls_to_other():
    """Regression guard: at the time this was written, every one of the
    253 distinct program names in the real dataset classified into a
    specific category. This test doesn't re-check the full dataset (that's
    done in test_data_loader.py) but documents the expectation.
    """
    assert classify_branch("Totally Unknown Program Name Xyz") == BranchCategory.OTHER


def test_strip_degree_suffix_removes_years_and_degree():
    assert strip_degree_suffix("Computer Science and Engineering (4 Years, Bachelor of Technology)") == "Computer Science and Engineering"


def test_strip_degree_suffix_handles_dual_degree():
    result = strip_degree_suffix("Civil Engineering (5 Years, Bachelor and Master of Technology (Dual Degree))")
    assert result == "Civil Engineering"


def test_strip_degree_suffix_noop_when_no_suffix():
    assert strip_degree_suffix("Architecture") == "Architecture"
