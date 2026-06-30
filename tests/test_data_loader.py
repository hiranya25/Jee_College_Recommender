"""Tests for app.services.data_loader."""
from __future__ import annotations

import pandas as pd
import pytest

from app.services.data_loader import REQUIRED_COLUMNS, _enrich, _load_raw, _validate_columns
from app.utils.exceptions import DatasetMissingError, DatasetParsingError


def test_dataset_loads_with_expected_row_count(dataset_df: pd.DataFrame):
    assert len(dataset_df) > 0


def test_dataset_has_all_enrichment_columns(dataset_df: pd.DataFrame):
    for col in ["institute_type", "state", "branch_category", "branch_display"]:
        assert col in dataset_df.columns


def test_all_institute_types_are_valid_enum_values(dataset_df: pd.DataFrame):
    valid = {"IIT", "NIT", "IIIT", "GFTI"}
    assert set(dataset_df["institute_type"].unique()).issubset(valid)


def test_iit_rows_have_no_state(dataset_df: pd.DataFrame):
    iit_rows = dataset_df[dataset_df["institute_type"] == "IIT"]
    assert iit_rows["state"].isnull().all()


def test_non_iit_rows_all_have_a_state(dataset_df: pd.DataFrame):
    non_iit_rows = dataset_df[dataset_df["institute_type"] != "IIT"]
    assert non_iit_rows["state"].notnull().all()


def test_no_branch_category_is_null(dataset_df: pd.DataFrame):
    assert dataset_df["branch_category"].notnull().all()


def test_opening_rank_never_exceeds_closing_rank_after_cleanup(dataset_df: pd.DataFrame):
    # Sanity check on the source data itself - opening should be <= closing.
    violations = dataset_df[dataset_df["Opening Rank"] > dataset_df["Closing Rank"]]
    assert len(violations) == 0, f"Found {len(violations)} rows where opening > closing rank"


def test_validate_columns_raises_on_missing_column():
    df = pd.DataFrame({col: [] for col in REQUIRED_COLUMNS[:-1]})  # drop last required column
    with pytest.raises(DatasetParsingError):
        _validate_columns(df, "fake.xlsx")


def test_validate_columns_passes_with_all_columns():
    df = pd.DataFrame({col: [] for col in REQUIRED_COLUMNS})
    _validate_columns(df, "fake.xlsx")  # should not raise


def test_load_raw_raises_dataset_missing_for_nonexistent_path(tmp_path):
    fake_path = tmp_path / "does_not_exist.xlsx"
    with pytest.raises(DatasetMissingError):
        _load_raw(fake_path)


def test_enrich_drops_rows_with_non_numeric_ranks():
    df = pd.DataFrame({
        "Institute": ["Indian Institute of Technology Bombay", "National Institute of Technology Goa"],
        "Academic Program Name": ["Computer Science and Engineering (4 Years, Bachelor of Technology)"] * 2,
        "Quota": ["AI", "OS"],
        "Seat Type": ["OPEN", "OPEN"],
        "Gender": ["Gender-Neutral", "Gender-Neutral"],
        "Opening Rank": [100, "not-a-number"],
        "Closing Rank": [200, 300],
    })
    enriched = _enrich(df)
    assert len(enriched) == 1
    assert enriched.iloc[0]["Institute"] == "Indian Institute of Technology Bombay"
