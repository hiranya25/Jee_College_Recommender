"""Career-goal and interest-driven guidance: branch affinity scoring and
human-readable reasoning text.

This module encodes the mapping described in the project spec - e.g.
"Coding" interest favors CSE/AI/Data Science branches, "Research" favors
Physics/Mathematics/EE, "MBA" goal favors higher-brand institutes and
Economics/Industrial Engineering, "Startup" favors institutes known for
strong alumni/startup ecosystems, "Undecided" favors flexible branches.

Kept separate from scoring.py so the "why" (guidance text) and the "how
much" (numeric score) can be reasoned about independently, even though they
both read from the same affinity tables below.
"""
from __future__ import annotations

from app.models.enums import CareerGoal, Chance, Interest

# Branch categories most aligned with each interest tag. Order doesn't
# matter here (it's a set), but the list is kept ordered for readable diffs.
_INTEREST_BRANCH_AFFINITY: dict[Interest, list[str]] = {
    Interest.CODING: ["Computer Science & AI", "Mathematics & Computing"],
    Interest.MATHEMATICS: ["Mathematics & Computing", "Mathematics & Science", "Computer Science & AI"],
    Interest.ELECTRONICS: ["Electronics & Communication", "Electrical Engineering"],
    Interest.MECHANICAL: ["Aerospace & Mechanical", "Metallurgical & Materials", "Civil Engineering"],
    Interest.RESEARCH: ["Physics & Engineering Physics", "Mathematics & Science", "Electrical Engineering"],
    Interest.MANAGEMENT: ["Economics & Management", "Aerospace & Mechanical"],
    Interest.ENTREPRENEURIAL: ["Computer Science & AI", "Economics & Management", "Design & Architecture"],
}

# Branch categories most aligned with each career goal.
_CAREER_BRANCH_AFFINITY: dict[CareerGoal, list[str]] = {
    CareerGoal.SOFTWARE_ENGINEER: ["Computer Science & AI", "Mathematics & Computing", "Electronics & Communication"],
    CareerGoal.AI_ML: ["Computer Science & AI", "Mathematics & Computing"],
    CareerGoal.RESEARCH: ["Physics & Engineering Physics", "Mathematics & Science", "Electrical Engineering", "Biotechnology & Biosciences"],
    CareerGoal.HIGHER_STUDIES: ["Physics & Engineering Physics", "Mathematics & Science", "Mathematics & Computing", "Electrical Engineering"],
    CareerGoal.MBA: ["Economics & Management", "Aerospace & Mechanical", "Electrical Engineering"],
    CareerGoal.GOVERNMENT_JOBS: ["Civil Engineering", "Electrical Engineering", "Aerospace & Mechanical"],
    CareerGoal.STARTUP_FOUNDER: ["Computer Science & AI", "Design & Architecture", "Economics & Management"],
    CareerGoal.UNDECIDED: [
        "Computer Science & AI", "Mathematics & Computing", "Electronics & Communication",
        "Electrical Engineering", "Aerospace & Mechanical",
    ],  # flexible, broadly-applicable branches
}

# Institutes whose IIT/NIT-tier reputation and alumni network are widely
# recognized as especially strong for startup founders / MBA-track students.
# Used only to add a sentence of color to guidance text, never to gate
# eligibility - every institute is still scored and shown on its own merits.
_STRONG_STARTUP_ECOSYSTEM_KEYWORDS = [
    "Indian Institute of Technology Bombay",
    "Indian Institute of Technology Delhi",
    "Indian Institute of Technology Kanpur",
    "Indian Institute of Technology Madras",
    "Indian Institute of Technology Kharagpur",
]


def branch_affinity_score(branch_category: str, career_goal: CareerGoal, interests: list[Interest]) -> float:
    """Score 0-100: how well a branch category matches a student's stated
    interests and career goal. Career goal carries slightly more weight
    than any single interest tag, since it's the more deliberate signal.
    """
    score = 40.0  # baseline so an unrelated branch isn't scored at zero

    career_branches = _CAREER_BRANCH_AFFINITY.get(career_goal, [])
    if branch_category in career_branches:
        # Earlier in the list = stronger match.
        position = career_branches.index(branch_category)
        score += 35.0 - (position * 5.0)

    if interests:
        matches = 0
        for interest in interests:
            interest_branches = _INTEREST_BRANCH_AFFINITY.get(interest, [])
            if branch_category in interest_branches:
                matches += 1
        if matches:
            score += min(matches * 25.0, 45.0)

    return round(max(0.0, min(score, 100.0)), 1)


def build_career_match(branch_category: str, career_goal: CareerGoal) -> str:
    """One-line description of how this branch aligns with the career goal."""
    career_branches = _CAREER_BRANCH_AFFINITY.get(career_goal, [])
    article = "an" if career_goal.value[0].upper() in "AEIOU" else "a"
    if branch_category in career_branches:
        return f"Strong fit for {article} {career_goal.value} path."
    return f"A reasonable, flexible option even outside the typical {career_goal.value} track."


def build_reason(
    branch_category: str,
    career_goal: CareerGoal,
    interests: list[Interest],
    chance: Chance,
    institute_type: str,
) -> str:
    """Compose a short, specific, human-readable reason for this recommendation."""
    parts: list[str] = []

    matched_interests = [
        i for i in interests
        if branch_category in _INTEREST_BRANCH_AFFINITY.get(i, [])
    ]
    if matched_interests:
        labels = ", ".join(i.value.lower() for i in matched_interests)
        parts.append(f"Matches your interest in {labels}")

    career_branches = _CAREER_BRANCH_AFFINITY.get(career_goal, [])
    if branch_category in career_branches:
        if career_goal == CareerGoal.MBA:
            parts.append(
                "a strong-brand institute or a management-adjacent branch can be a smart "
                "stepping stone toward an MBA"
            )
        elif career_goal == CareerGoal.STARTUP_FOUNDER:
            parts.append(
                "this institute/branch combination is well-suited to students aiming to "
                "build something of their own, with relevant technical grounding and network access"
            )
        elif career_goal == CareerGoal.UNDECIDED:
            parts.append("this is a flexible branch that keeps many career paths open")
        else:
            article = "an" if career_goal.value[0].upper() in "AEIOU" else "a"
            parts.append(f"directly aligned with {article} {career_goal.value} career path")

    if not parts:
        parts.append(f"a solid {institute_type} option worth considering alongside your top picks")

    chance_note = {
        Chance.SAFE: "you have a strong, comfortable chance of admission here",
        Chance.COMPETITIVE: "you have a realistic, competitive chance of admission here",
        Chance.DREAM: "this is an ambitious reach option based on last year's cutoffs",
    }[chance]

    full_text = "; ".join(parts) + f". Admission outlook: {chance_note}."
    return full_text[0].upper() + full_text[1:]
