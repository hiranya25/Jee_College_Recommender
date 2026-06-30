"""Tests for app.utils.state_mapper."""
from __future__ import annotations

from app.utils.state_mapper import get_home_state, is_home_state


def test_get_home_state_returns_none_for_iit():
    """IITs have no home-state quota and so are intentionally absent from the map."""
    assert get_home_state("Indian Institute of Technology Bombay") is None


def test_get_home_state_returns_state_for_known_nit():
    assert get_home_state("National Institute of Technology Karnataka, Surathkal") == "Karnataka"


def test_get_home_state_returns_none_for_unknown_institute():
    assert get_home_state("Some Future Institute Not In The Map") is None


def test_is_home_state_true_when_matching():
    assert is_home_state("National Institute of Technology Karnataka, Surathkal", "Karnataka") is True


def test_is_home_state_false_when_not_matching():
    assert is_home_state("National Institute of Technology Karnataka, Surathkal", "Kerala") is False


def test_is_home_state_false_when_student_state_missing():
    assert is_home_state("National Institute of Technology Karnataka, Surathkal", None) is False


def test_is_home_state_case_insensitive():
    assert is_home_state("National Institute of Technology Karnataka, Surathkal", "karnataka") is True


def test_is_home_state_always_false_for_iit():
    """Even if a student's home state happens to match where an IIT is
    located, IITs have no HS quota, so this must always be False."""
    assert is_home_state("Indian Institute of Technology Bombay", "Maharashtra") is False
