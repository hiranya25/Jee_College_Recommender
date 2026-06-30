"""Classifies raw academic program names into broad BranchCategory groups.

The cutoff dataset contains 250+ distinct program name strings because each
institute phrases similar programs differently (e.g. "Computer Science and
Engineering", "CSE (Data Science & Analytics)", "B.Tech in CSE (AI and ML)"
are all, fundamentally, computer-science-family branches). The guidance
engine needs to reason at the level of "does this branch suit a student who
loves coding", which means grouping these into a small set of categories
rather than working with 250+ raw strings.

Classification uses ordered keyword matching: each category has a list of
substrings, and the first category whose keyword appears in the
(lowercased) program name wins. Order matters - more specific categories
are checked first so that, e.g., "Mathematics and Computing" is bucketed
separately from generic "Mathematics" before the broader CS/Math rules can
claim it.
"""
from __future__ import annotations

import re
from functools import lru_cache

from app.models.enums import BranchCategory

# (category, keywords) - evaluated in order, first match wins.
_CATEGORY_RULES: list[tuple[BranchCategory, list[str]]] = [
    (BranchCategory.CS_AI, [
        "artificial intelligence", "computer science", "computer engineering",
        "data science", "data engineering", "data analytics", "machine learning",
        "cse", "robotics", "computational and data science",
        "human computer", "cyber security", "cyber physical",
        "computer science and business", "block chain", "industrial internet of things",
        "internet of things",
    ]),
    (BranchCategory.MATH_COMPUTING, [
        "mathematics and computing", "mathematics & computing",
        "computational mathematics", "mathematics and data science",
        "quantitative economics", "statistics and data science",
        "mathematics and scientific computing",
    ]),
    (BranchCategory.ELECTRONICS_COMM, [
        "electronics and communication", "electronics & communication",
        "electronic engineering", "electronics engineering", "vlsi",
        "electronics and telecommunication", "electronics and electrical communication",
        "integrated circuit design", "microelectronics", "avionics",
        "electronics and instrumentation", "instrumentation engineering",
        "instrumentation and control", "instrumentation and biomedical",
        "electronics and vlsi",
    ]),
    (BranchCategory.ELECTRICAL, [
        "electrical engineering", "electrical and electronics",
        "electronics and electrical engineering", "energy and electrical vehicle",
        "energy engineering", "eee", "sustainable energy",
    ]),
    (BranchCategory.AEROSPACE_MECHANICAL, [
        "mechanical engineering", "mechatronics", "manufacturing science",
        "design and manufacturing", "smart manufacturing", "production engineering",
        "production and industrial", "industrial and production", "industrial engineering",
        "industrial and systems", "aeronautical", "aerospace", "aviation engineering",
        "computational engineering", "computational mechanics", "engineering and computational",
    ]),
    (BranchCategory.CIVIL, [
        "civil engineering", "civil and environmental", "civil and infrastructure",
        "construction technology", "planning", "naval architecture", "ocean engineering",
        "geotechnical", "structural engineering", "environmental engineering",
        "environmental science and engineering",
    ]),
    (BranchCategory.CHEMICAL, [
        "chemical engineering", "chemical science", "chemical technology",
        "petroleum engineering", "biochemical engineering", "industrial chemistry",
        "pharmaceutical engineering",
    ]),
    (BranchCategory.BIOTECH, [
        "bio technology", "biotechnology", "bioengineering", "bio engineering",
        "biomedical", "bio medical", "biological", "biosciences", "digital agriculture",
    ]),
    (BranchCategory.METALLURGY_MATERIALS, [
        "metallurg", "materials engineering", "materials science", "material science",
        "ceramic engineering", "mining engineering", "mining machinery",
        "mineral and metallurgical",
    ]),
    (BranchCategory.PHYSICS, [
        "engineering physics", "physics", "applied geophysics", "exploration geophysics",
        "geophysical technology", "space science",
    ]),
    (BranchCategory.MATH_SCIENCE, [
        "mathematics", "bs in mathematics", "chemistry", "earth sciences",
        "applied geology", "geological technology", "interdisciplinary sciences",
        "life science", "physical science",
    ]),
    (BranchCategory.ECONOMICS_MGMT, [
        "economics", "mba", "business informatics",
    ]),
    (BranchCategory.DESIGN_ARCH, [
        "architecture", "design", "animation and vfx", "bachelor of design",
    ]),
    (BranchCategory.SPECIALIZED, [
        "textile", "carpet", "handloom", "food technology", "food engineering",
        "food process", "dairy engineering", "agricultural", "printing and packaging",
        "fashion and apparel", "general engineering", "engineering science",
        "information technology",
    ]),
]

# Matches a standalone "IT" token (e.g. "B. Tech.(IT)") without false-
# positives on words like "Digital" - handled separately since "it" as a
# plain substring is too short and noisy to live in the keyword lists above.
_STANDALONE_IT_PATTERN = re.compile(r"\(it\)|\bit\b", re.IGNORECASE)


@lru_cache(maxsize=512)
def classify_branch(program_name: str) -> BranchCategory:
    """Classify a raw academic program name into a BranchCategory.

    Args:
        program_name: Raw "Academic Program Name" value from the cutoff sheet.

    Returns:
        The best-matching BranchCategory, or BranchCategory.OTHER if no
        rule matches.
    """
    normalized = program_name.lower()

    for category, keywords in _CATEGORY_RULES:
        for keyword in keywords:
            if keyword in normalized:
                return category

    if _STANDALONE_IT_PATTERN.search(normalized):
        return BranchCategory.CS_AI

    return BranchCategory.OTHER


def strip_degree_suffix(program_name: str) -> str:
    """Strip the trailing "(N Years, Degree Type)" suffix from a program
    name for cleaner display, e.g.
    "Computer Science and Engineering (4 Years, Bachelor of Technology)"
    -> "Computer Science and Engineering".

    Handles one level of nested parentheses inside the suffix itself (e.g.
    "(5 Years, Bachelor and Master of Technology (Dual Degree))").
    """
    # Match a trailing parenthesized group that contains the word "Year"
    # anywhere inside it, allowing one level of nested parens within.
    match = re.search(r"\s*\((?:[^()]|\([^()]*\))*Year(?:[^()]|\([^()]*\))*\)\s*$", program_name, flags=re.IGNORECASE)
    if match:
        return program_name[: match.start()].strip()
    return program_name.strip()
