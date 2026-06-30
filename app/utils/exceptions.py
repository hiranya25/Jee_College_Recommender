"""Custom exception types used across the data and recommendation layers.

Centralizing these lets api/ route handlers translate them into consistent
HTTP error responses without each route needing to know the internals of
the data-loading or recommendation pipeline.
"""
from __future__ import annotations


class DatasetError(Exception):
    """Base class for any error related to loading or parsing the cutoff dataset."""


class DatasetMissingError(DatasetError):
    """Raised when the configured cutoff Excel file does not exist on disk."""


class DatasetParsingError(DatasetError):
    """Raised when the cutoff Excel file exists but can't be parsed as expected
    (e.g. missing required columns, corrupted file, unreadable format).
    """


class InvalidRankError(ValueError):
    """Raised when a supplied JEE rank is missing, non-numeric, or out of range."""


class NoMatchingResultsError(Exception):
    """Raised when the recommendation engine finds zero viable options for a
    student profile. Not necessarily an error condition for the caller (the
    API translates this into a 200 response with an empty result set and a
    helpful message), but it's useful to model explicitly so the engine and
    the API layer agree on what "no results" means.
    """
