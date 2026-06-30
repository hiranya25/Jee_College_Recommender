"""Deterministic classification of institute names into JoSAA institute types.

The cutoff dataset has no explicit "institute type" column, so this module
infers it from the institute name using rules that mirror how JoSAA itself
groups counselling participants:

    IIT   - Indian Institutes of Technology (admit via JEE Advanced)
    NIT   - National Institutes of Technology (admit via JEE Main)
    IIIT  - Indian/International Institutes of Information Technology
            (admit via JEE Main)
    GFTI  - Government Funded Technical Institutes: everything else that
            participates in JoSAA counselling via JEE Main (NIELIT centres,
            central universities, BITS-adjacent govt institutes, IIEST,
            School of Planning & Architecture campuses, etc.)

Rules are intentionally explicit and ordered rather than a single fuzzy
match, because real cutoff exports mix casing, punctuation, and naming
conventions (e.g. "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SENAPATI
MANIPUR" vs "Indian Institute of Information Technology, Allahabad").

If a future dataset introduces a name this module can't confidently place,
it falls back to GFTI and logs a warning rather than raising - keeping the
pipeline resilient to new/renamed institutes.
"""
from __future__ import annotations

import logging
import re
from enum import Enum
from functools import lru_cache

logger = logging.getLogger(__name__)


class InstituteType(str, Enum):
    """The four institute categories supported by the recommendation engine."""

    IIT = "IIT"
    NIT = "NIT"
    IIIT = "IIIT"
    GFTI = "GFTI"


# Manual overrides for names that are known to be ambiguous or that the
# pattern rules below would misclassify. Keys are matched case-insensitively
# against the *normalized* institute name (whitespace-collapsed, lowercased).
# Extend this dict if a future cutoff file introduces a tricky name.
_MANUAL_OVERRIDES: dict[str, InstituteType] = {}

# Rank-ordered detection rules. Each rule is (regex, InstituteType).
# Order matters: IIT/IIIT checks must run before the generic NIT/GFTI
# fallbacks because some names contain overlapping substrings
# (e.g. "Institute of Technology" appears in both IIT and NIT names).
_RULES: list[tuple[re.Pattern[str], InstituteType]] = [
    # IIITs use "information technology" - check this before the IIT rule
    # so "Indian Institute of Information Technology" is never mistaken
    # for "Indian Institute of Technology".
    (re.compile(r"\biiit\b"), InstituteType.IIIT),
    (re.compile(r"indian institute of information technology"), InstituteType.IIIT),
    (re.compile(r"international institute of information technology"), InstituteType.IIIT),
    # IITs: "Indian Institute of Technology" without "information".
    (re.compile(r"indian institute of technology"), InstituteType.IIT),
    # NITs: "National Institute of Technology" (with or without comma variants).
    (re.compile(r"national institute of technology"), InstituteType.NIT),
]


def _normalize(name: str) -> str:
    """Lowercase and collapse whitespace for stable matching."""
    return re.sub(r"\s+", " ", name.strip()).lower()


@lru_cache(maxsize=512)
def classify_institute(institute_name: str) -> InstituteType:
    """Classify an institute name into IIT / NIT / IIIT / GFTI.

    Args:
        institute_name: Raw institute name as it appears in the cutoff sheet.

    Returns:
        The matched InstituteType. Defaults to GFTI for any institute that
        doesn't match a more specific rule, since GFTI is by definition the
        catch-all category for JEE Main-admitting government institutes.
    """
    normalized = _normalize(institute_name)

    if normalized in _MANUAL_OVERRIDES:
        return _MANUAL_OVERRIDES[normalized]

    for pattern, inst_type in _RULES:
        if pattern.search(normalized):
            return inst_type

    logger.debug("Institute '%s' did not match IIT/NIT/IIIT rules; defaulting to GFTI", institute_name)
    return InstituteType.GFTI


def classify_many(institute_names: list[str]) -> dict[str, InstituteType]:
    """Classify a batch of institute names, returning a name -> type map."""
    return {name: classify_institute(name) for name in set(institute_names)}
