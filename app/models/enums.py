"""Shared enumerations used across schemas, services, and the recommendation engine."""
from __future__ import annotations

from enum import Enum


class InstituteType(str, Enum):
    """The four JoSAA institute categories this portal supports."""

    IIT = "IIT"
    NIT = "NIT"
    IIIT = "IIIT"
    GFTI = "GFTI"


class Gender(str, Enum):
    """Gender as collected on the student form.

    Maps onto the dataset's two Gender values: "Gender-Neutral" cutoffs are
    open to all applicants, while "Female-only" cutoffs are a supernumerary
    quota reserved for female applicants. Male and Other students are
    evaluated only against Gender-Neutral cutoffs; female students get
    BOTH Gender-Neutral and Female-only cutoffs (whichever is more
    favorable for a given seat), matching real JoSAA behaviour.
    """

    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"


class Category(str, Enum):
    """Reservation category. The current dataset only contains OPEN seats,
    but this is wired through the full pipeline (schemas, filters, scoring)
    so that a future cutoff file with GEN-EWS/OBC-NCL/SC/ST/PwD columns can
    be supported without changing any application code - only the Excel
    data needs to change.
    """

    OPEN = "OPEN"
    EWS = "EWS"
    OBC_NCL = "OBC-NCL"
    SC = "SC"
    ST = "ST"
    PWD = "PwD"


class CareerGoal(str, Enum):
    """Career goals offered on the student form."""

    SOFTWARE_ENGINEER = "Software Engineer"
    AI_ML = "AI/ML"
    RESEARCH = "Research"
    HIGHER_STUDIES = "Higher Studies"
    MBA = "MBA"
    GOVERNMENT_JOBS = "Government Jobs"
    STARTUP_FOUNDER = "Startup Founder"
    UNDECIDED = "Undecided"


class Interest(str, Enum):
    """Multi-select interest tags offered on the student form."""

    CODING = "Love coding"
    MATHEMATICS = "Prefer mathematics"
    ELECTRONICS = "Interested in electronics"
    MECHANICAL = "Interested in mechanical systems"
    RESEARCH = "Like research"
    MANAGEMENT = "Prefer management"
    ENTREPRENEURIAL = "Entrepreneurial mindset"


class Chance(str, Enum):
    """Admission-likelihood classification for a recommendation."""

    DREAM = "Dream"
    COMPETITIVE = "Competitive"
    SAFE = "Safe"


class BranchCategory(str, Enum):
    """Broad subject-area grouping used by the guidance engine to connect
    a student's interests/career goals to relevant branches, independent
    of how a college happens to spell its program name.
    """

    CS_AI = "Computer Science & AI"
    MATH_COMPUTING = "Mathematics & Computing"
    ELECTRONICS_COMM = "Electronics & Communication"
    ELECTRICAL = "Electrical Engineering"
    AEROSPACE_MECHANICAL = "Aerospace & Mechanical"
    CIVIL = "Civil Engineering"
    CHEMICAL = "Chemical Engineering"
    BIOTECH = "Biotechnology & Biosciences"
    METALLURGY_MATERIALS = "Metallurgical & Materials"
    PHYSICS = "Physics & Engineering Physics"
    MATH_SCIENCE = "Mathematics & Science"
    ECONOMICS_MGMT = "Economics & Management"
    DESIGN_ARCH = "Design & Architecture"
    SPECIALIZED = "Textile & Other Specialized"
    OTHER = "Other"


class SortOption(str, Enum):
    """Result sort strategies, applied in this priority order when 'best_match'."""

    BEST_MATCH = "best_match"
    INSTITUTE_REPUTATION = "institute_reputation"
    BRANCH_PREFERENCE = "branch_preference"
    ADMISSION_PROBABILITY = "admission_probability"
