"""Read-only lookup/query service backing the institutes, branches, search,
and compare API endpoints.

Unlike the recommendation engine (which reasons about a specific student
profile), everything in this module operates on the raw enriched dataset
directly - no rank matching, no scoring, just structured queries.
"""
from __future__ import annotations

import pandas as pd

from app.models.enums import InstituteType
from app.models.schemas import BranchInfo, InstituteInfo, SearchResult


def list_institutes(df: pd.DataFrame, institute_type: InstituteType | None = None) -> list[InstituteInfo]:
    """Distinct institutes, optionally filtered by type, with branch counts."""
    working = df
    if institute_type is not None:
        working = working[working["institute_type"] == institute_type.value]

    grouped = working.groupby("Institute").agg(
        institute_type=("institute_type", "first"),
        state=("state", "first"),
        branch_count=("Academic Program Name", "nunique"),
    ).reset_index()

    return [
        InstituteInfo(
            name=row["Institute"],
            institute_type=InstituteType(row["institute_type"]),
            state=row["state"] if pd.notna(row["state"]) else None,
            branch_count=int(row["branch_count"]),
        )
        for _, row in grouped.sort_values("Institute").iterrows()
    ]


def list_branches(df: pd.DataFrame, category: str | None = None) -> list[BranchInfo]:
    """Distinct branch/program names, optionally filtered by branch category,
    with a count of how many institutes offer each.
    """
    working = df
    if category is not None:
        working = working[working["branch_category"] == category]

    grouped = working.groupby("branch_display").agg(
        category=("branch_category", "first"),
        institute_count=("Institute", "nunique"),
    ).reset_index()

    return [
        BranchInfo(
            name=row["branch_display"],
            category=row["category"],
            institute_count=int(row["institute_count"]),
        )
        for _, row in grouped.sort_values("branch_display").iterrows()
    ]


def search_cutoffs(
    df: pd.DataFrame,
    query: str | None = None,
    institute_type: InstituteType | None = None,
    state: str | None = None,
    branch: str | None = None,
    limit: int = 100,
) -> tuple[list[SearchResult], int]:
    """Free-text + structured search across institute, branch, state, and
    institute type. `query` matches against both institute and branch name
    (case-insensitive substring match).
    """
    working = df

    if institute_type is not None:
        working = working[working["institute_type"] == institute_type.value]
    if state:
        working = working[working["state"].fillna("").str.lower() == state.lower()]
    if branch:
        working = working[working["branch_display"].str.lower().str.contains(branch.lower(), na=False)]
    if query:
        q = query.lower()
        mask = (
            working["Institute"].str.lower().str.contains(q, na=False)
            | working["branch_display"].str.lower().str.contains(q, na=False)
        )
        working = working[mask]

    total = len(working)
    working = working.drop_duplicates(subset=["Institute", "Academic Program Name"]).head(limit)

    results = [
        SearchResult(
            institute=row["Institute"],
            institute_type=InstituteType(row["institute_type"]),
            branch=row["branch_display"],
            state=row["state"] if pd.notna(row["state"]) else None,
            opening_rank=int(row["Opening Rank"]),
            closing_rank=int(row["Closing Rank"]),
        )
        for _, row in working.iterrows()
    ]
    return results, total
