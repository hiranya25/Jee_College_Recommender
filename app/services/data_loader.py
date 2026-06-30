"""Loads, validates, and enriches the JEE cutoff dataset.

This is the single place in the application that touches the Excel file.
Every other module (the recommendation engine, the lookup/search service,
the API routes) consumes the enriched, in-memory DataFrame produced here -
they never read the spreadsheet directly. That indirection is what makes
"drop in a new cutoff file, change zero code" actually true: as long as the
replacement file has the same 7 columns (Institute, Academic Program Name,
Quota, Seat Type, Gender, Opening Rank, Closing Rank), everything downstream
keeps working unchanged.

The loader is cached as a module-level singleton (see get_dataset) so the
~2,400-row Excel file is parsed once per process, not on every request.
"""
from __future__ import annotations

import logging
import threading

import pandas as pd

from app.config import settings
from app.utils.branch_classifier import classify_branch, strip_degree_suffix
from app.utils.exceptions import DatasetMissingError, DatasetParsingError
from app.utils.institute_classifier import classify_institute
from app.utils.state_mapper import get_home_state

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = [
    "Institute",
    "Academic Program Name",
    "Quota",
    "Seat Type",
    "Gender",
    "Opening Rank",
    "Closing Rank",
]


class CutoffDataset:
    """Wraps the enriched cutoff DataFrame and exposes typed accessors.

    Enrichment adds four derived columns on top of the raw sheet:
        institute_type  - IIT / NIT / IIIT / GFTI (via institute_classifier)
        state            - the institute's home state, or None for IITs
        branch_category  - broad subject grouping (via branch_classifier)
        branch_display   - the program name with its degree/year suffix stripped
    """

    def __init__(self, df: pd.DataFrame) -> None:
        self._df = df

    @property
    def df(self) -> pd.DataFrame:
        return self._df

    def __len__(self) -> int:
        return len(self._df)


def _validate_columns(df: pd.DataFrame, source: str) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DatasetParsingError(
            f"Cutoff file '{source}' is missing required column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        )


def _load_raw(path) -> pd.DataFrame:
    if not path.exists():
        raise DatasetMissingError(
            f"Cutoff dataset not found at '{path}'. Place a cutoff Excel file at this "
            f"path, or set CUTOFF_FILE in your .env to point at a different filename "
            f"inside the data directory."
        )
    try:
        df = pd.read_excel(path)
    except Exception as exc:  # noqa: BLE001 - we deliberately re-wrap any parse failure
        raise DatasetParsingError(
            f"Failed to parse cutoff file '{path}': {exc}"
        ) from exc

    _validate_columns(df, str(path))
    return df


def _enrich(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived columns needed by the recommendation engine and API layer."""
    df = df.copy()

    # Defensive cleanup: strip whitespace from string columns and coerce
    # rank columns to numeric, dropping rows that don't have valid ranks
    # (a malformed export row is better silently skipped than allowed to
    # crash every downstream computation).
    for col in ["Institute", "Academic Program Name", "Quota", "Seat Type", "Gender"]:
        df[col] = df[col].astype(str).str.strip()

    df["Opening Rank"] = pd.to_numeric(df["Opening Rank"], errors="coerce")
    df["Closing Rank"] = pd.to_numeric(df["Closing Rank"], errors="coerce")
    before = len(df)
    df = df.dropna(subset=["Opening Rank", "Closing Rank"])
    dropped = before - len(df)
    if dropped:
        logger.warning("Dropped %d row(s) with non-numeric Opening/Closing Rank.", dropped)

    df["Opening Rank"] = df["Opening Rank"].astype(int)
    df["Closing Rank"] = df["Closing Rank"].astype(int)

    df["institute_type"] = df["Institute"].apply(lambda x: classify_institute(x).value)
    df["state"] = df["Institute"].apply(get_home_state)
    df["branch_category"] = df["Academic Program Name"].apply(lambda x: classify_branch(x).value)
    df["branch_display"] = df["Academic Program Name"].apply(strip_degree_suffix)

    return df.reset_index(drop=True)


_dataset: CutoffDataset | None = None
_dataset_lock = threading.Lock()


def get_dataset(force_reload: bool = False) -> CutoffDataset:
    """Return the process-wide enriched dataset, loading it on first call.

    Thread-safe: concurrent requests during a cold start will not trigger
    duplicate loads. Pass force_reload=True (e.g. from an admin/reload
    endpoint) to re-read the Excel file - useful if the cutoff file is
    swapped out without restarting the server.
    """
    global _dataset
    if _dataset is not None and not force_reload:
        return _dataset

    with _dataset_lock:
        if _dataset is not None and not force_reload:
            return _dataset
        logger.info("Loading cutoff dataset from %s", settings.cutoff_path)
        raw = _load_raw(settings.cutoff_path)
        enriched = _enrich(raw)
        logger.info("Loaded %d cutoff rows across %d institutes.",
                    len(enriched), enriched["Institute"].nunique())
        _dataset = CutoffDataset(enriched)
        return _dataset
