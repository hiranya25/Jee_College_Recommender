"""Tests for app.utils.institute_classifier."""
from __future__ import annotations

from app.models.enums import InstituteType
from app.utils.institute_classifier import classify_institute


def test_classifies_standard_iit_name():
    assert classify_institute("Indian Institute of Technology Bombay") == InstituteType.IIT


def test_classifies_iit_with_no_comma():
    assert classify_institute("Indian Institute of Technology Bhubaneswar") == InstituteType.IIT


def test_does_not_misclassify_iiit_as_iit():
    """'Information' must prevent the IIT rule from matching IIIT names."""
    assert classify_institute("Indian Institute of Information Technology, Allahabad") == InstituteType.IIIT


def test_classifies_nit_with_comma_variant():
    assert classify_institute("National Institute of Technology, Srinagar") == InstituteType.NIT


def test_classifies_nit_without_comma():
    assert classify_institute("National Institute of Technology Goa") == InstituteType.NIT


def test_classifies_iiit_abbreviation_form():
    assert classify_institute("Indian Institute of Information Technology(IIIT) Dharwad") == InstituteType.IIIT


def test_classifies_international_iiit():
    assert classify_institute("International Institute of Information Technology, Naya Raipur") == InstituteType.IIIT


def test_classifies_uppercase_name_correctly():
    assert classify_institute("INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SENAPATI MANIPUR") == InstituteType.IIIT


def test_unrecognized_name_defaults_to_gfti():
    assert classify_institute("Birla Institute of Technology, Mesra, Ranchi") == InstituteType.GFTI


def test_classify_is_case_insensitive():
    assert classify_institute("indian institute of technology bombay") == InstituteType.IIT


def test_classify_many_returns_dict_for_all_inputs():
    from app.utils.institute_classifier import classify_many

    names = ["Indian Institute of Technology Bombay", "National Institute of Technology Goa"]
    result = classify_many(names)
    assert result["Indian Institute of Technology Bombay"] == InstituteType.IIT
    assert result["National Institute of Technology Goa"] == InstituteType.NIT
