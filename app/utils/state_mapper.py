"""Maps institutes to their home state, for JoSAA home-state (HS) vs
other-state (OS) quota matching.

JoSAA reserves a fraction of seats at NITs, IIITs, and GFTIs for students
whose home state matches the institute's state (the "HS" quota); all other
students compete under "OS" (other state) cutoffs, which are generally
tighter. IITs have no home-state quota at all - every IIT seat is filled
under the "AI" (all-India) quota, so IITs are intentionally absent from
this map.

State names cannot be reliably parsed from institute names alone (e.g.
"Surathkal" -> Karnataka, "Jalandhar" -> Punjab are not inferable by regex),
so this module ships an explicit, hand-verified lookup table instead. If a
future cutoff file introduces a new non-IIT institute, `get_home_state`
returns None for it, and the recommendation engine falls back to treating
the student as "other state" for that institute (the safer assumption,
since it never over-grants a quota the student may not be entitled to).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


# Institute name (as it appears in the cutoff sheet) -> home state.
# Union territories are mapped to their own "state" entry for matching
# purposes (e.g. Puducherry, Delhi, Chandigarh) since JoSAA treats UT
# residency the same way as state residency for HS/OS purposes.
INSTITUTE_STATE_MAP: dict[str, str] = {
    # --- NITs ---
    "Dr. B R Ambedkar National Institute of Technology, Jalandhar": "Punjab",
    "Malaviya National Institute of Technology Jaipur": "Rajasthan",
    "Maulana Azad National Institute of Technology Bhopal": "Madhya Pradesh",
    "Motilal Nehru National Institute of Technology Allahabad": "Uttar Pradesh",
    "National Institute of Technology Agartala": "Tripura",
    "National Institute of Technology Arunachal Pradesh": "Arunachal Pradesh",
    "National Institute of Technology Calicut": "Kerala",
    "National Institute of Technology Delhi": "Delhi",
    "National Institute of Technology Durgapur": "West Bengal",
    "National Institute of Technology Goa": "Goa",
    "National Institute of Technology Hamirpur": "Himachal Pradesh",
    "National Institute of Technology Karnataka, Surathkal": "Karnataka",
    "National Institute of Technology Meghalaya": "Meghalaya",
    "National Institute of Technology Nagaland": "Nagaland",
    "National Institute of Technology Patna": "Bihar",
    "National Institute of Technology Puducherry": "Puducherry",
    "National Institute of Technology Raipur": "Chhattisgarh",
    "National Institute of Technology Sikkim": "Sikkim",
    "National Institute of Technology, Andhra Pradesh": "Andhra Pradesh",
    "National Institute of Technology, Jamshedpur": "Jharkhand",
    "National Institute of Technology, Kurukshetra": "Haryana",
    "National Institute of Technology, Manipur": "Manipur",
    "National Institute of Technology, Mizoram": "Mizoram",
    "National Institute of Technology, Rourkela": "Odisha",
    "National Institute of Technology, Silchar": "Assam",
    "National Institute of Technology, Srinagar": "Jammu and Kashmir",
    "National Institute of Technology, Tiruchirappalli": "Tamil Nadu",
    "National Institute of Technology, Uttarakhand": "Uttarakhand",
    "National Institute of Technology, Warangal": "Telangana",
    "Sardar Vallabhbhai National Institute of Technology, Surat": "Gujarat",
    "Visvesvaraya National Institute of Technology, Nagpur": "Maharashtra",

    # --- IIITs ---
    "Atal Bihari Vajpayee Indian Institute of Information Technology & Management Gwalior": "Madhya Pradesh",
    "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SENAPATI MANIPUR": "Manipur",
    "Indian Institute of Information Technology (IIIT) Nagpur": "Maharashtra",
    "Indian Institute of Information Technology (IIIT) Pune": "Maharashtra",
    "Indian Institute of Information Technology (IIIT) Ranchi": "Jharkhand",
    "Indian Institute of Information Technology (IIIT), Sri City, Chittoor": "Andhra Pradesh",
    "Indian Institute of Information Technology (IIIT)Kota, Rajasthan": "Rajasthan",
    "Indian Institute of Information Technology Bhagalpur": "Bihar",
    "Indian Institute of Information Technology Bhopal": "Madhya Pradesh",
    "Indian Institute of Information Technology Design & Manufacturing Kurnool, Andhra Pradesh": "Andhra Pradesh",
    "Indian Institute of Information Technology Guwahati": "Assam",
    "Indian Institute of Information Technology Lucknow": "Uttar Pradesh",
    "Indian Institute of Information Technology Surat": "Gujarat",
    "Indian Institute of Information Technology Tiruchirappalli": "Tamil Nadu",
    "Indian Institute of Information Technology(IIIT) Dharwad": "Karnataka",
    "Indian Institute of Information Technology(IIIT) Kalyani, West Bengal": "West Bengal",
    "Indian Institute of Information Technology(IIIT) Kilohrad, Sonepat, Haryana": "Haryana",
    "Indian Institute of Information Technology(IIIT) Kottayam": "Kerala",
    "Indian Institute of Information Technology(IIIT) Una, Himachal Pradesh": "Himachal Pradesh",
    "Indian Institute of Information Technology(IIIT), Vadodara, Gujrat": "Gujarat",
    "Indian Institute of Information Technology, Agartala": "Tripura",
    "Indian Institute of Information Technology, Allahabad": "Uttar Pradesh",
    "Indian Institute of Information Technology, Design & Manufacturing, Kancheepuram": "Tamil Nadu",
    "Indian Institute of Information Technology, Vadodara International Campus Diu (IIITVICD)": "Daman and Diu",
    "Indian institute of information technology, Raichur, Karnataka": "Karnataka",
    "International Institute of Information Technology, Bhubaneswar": "Odisha",
    "International Institute of Information Technology, Naya Raipur": "Chhattisgarh",
    "Pt. Dwarka Prasad Mishra Indian Institute of Information Technology, Design & Manufacture Jabalpur": "Madhya Pradesh",

    # --- GFTIs (other govt-funded technical institutes in JoSAA) ---
    "Assam University, Silchar": "Assam",
    "Birla Institute of Technology, Deoghar Off-Campus": "Jharkhand",
    "Birla Institute of Technology, Mesra, Ranchi": "Jharkhand",
    "Birla Institute of Technology, Patna Off-Campus": "Bihar",
    "CU Jharkhand": "Jharkhand",
    "Central University of Haryana": "Haryana",
    "Central University of Jammu": "Jammu and Kashmir",
    "Central University of Rajasthan, Rajasthan": "Rajasthan",
    "Central institute of Technology Kokrajar, Assam": "Assam",
    "Chhattisgarh Swami Vivekanada Technical University, Bhilai (CSVTU Bhilai)": "Chhattisgarh",
    "Gati Shakti Vishwavidyalaya, Vadodara": "Gujarat",
    "Ghani Khan Choudhary Institute of Engineering and Technology, Malda, West Bengal": "West Bengal",
    "Gurukula Kangri Vishwavidyalaya, Haridwar": "Uttarakhand",
    "Indian Institute of Carpet Technology, Bhadohi": "Uttar Pradesh",
    "Indian Institute of Engineering Science and Technology, Shibpur": "West Bengal",
    "Indian Institute of Handloom Technology(IIHT), Varanasi": "Uttar Pradesh",
    "Indian Institute of Handloom Technology, Salem": "Tamil Nadu",
    "Institute of Chemical Technology, Mumbai: Indian Oil Odisha Campus, Bhubaneswar": "Odisha",
    "Institute of Engineering and Technology, Dr. H. S. Gour University. Sagar (A Central University)": "Madhya Pradesh",
    "Institute of Infrastructure, Technology, Research and Management-Ahmedabad": "Gujarat",
    "Islamic University of Science and Technology Kashmir": "Jammu and Kashmir",
    "J.K. Institute of Applied Physics & Technology, Department of Electronics & Communication, University of Allahabad- Allahabad": "Uttar Pradesh",
    "Jawaharlal Nehru University, Delhi": "Delhi",
    "Mizoram University, Aizawl": "Mizoram",
    "National Institute of Advanced Manufacturing Technology, Ranchi": "Jharkhand",
    "National Institute of Electronics and Information Technology, Ajmer (Rajasthan)": "Rajasthan",
    "National Institute of Electronics and Information Technology, Aurangabad (Maharashtra)": "Maharashtra",
    "National Institute of Electronics and Information Technology, Gorakhpur (UP)": "Uttar Pradesh",
    "National Institute of Electronics and Information Technology, Patna (Bihar)": "Bihar",
    "National Institute of Electronics and Information Technology, Ropar (Punjab)": "Punjab",
    "National Institute of Food Technology Entrepreneurship and Management, Kundli": "Haryana",
    "National Institute of Food Technology Entrepreneurship and Management, Thanjavur": "Tamil Nadu",
    "North Eastern Regional Institute of Science and Technology, Nirjuli-791109 (Itanagar),Arunachal Pradesh": "Arunachal Pradesh",
    "North-Eastern Hill University, Shillong": "Meghalaya",
    "Puducherry Technological University, Puducherry": "Puducherry",
    "Punjab Engineering College, Chandigarh": "Chandigarh",
    "Rajiv Gandhi National Aviation University, Fursatganj, Amethi (UP)": "Uttar Pradesh",
    "Sant Longowal Institute of Engineering and Technology": "Punjab",
    "School of Engineering, Tezpur University, Napaam, Tezpur": "Assam",
    "School of Planning & Architecture, Bhopal": "Madhya Pradesh",
    "School of Planning & Architecture, New Delhi": "Delhi",
    "School of Planning & Architecture: Vijayawada": "Andhra Pradesh",
    "School of Studies of Engineering and Technology, Guru Ghasidas Vishwavidyalaya, Bilaspur": "Chhattisgarh",
    "Shri G. S. Institute of Technology and Science Indore": "Madhya Pradesh",
    "Shri Mata Vaishno Devi University, Katra, Jammu & Kashmir": "Jammu and Kashmir",
    "University of Hyderabad": "Telangana",
}

# All Indian states + UTs recognized by the application, used to populate
# the home-state dropdown on the student form. Kept separate from the map
# above because the dropdown should list every state a student could be
# from, regardless of whether an institute happens to be located there.
ALL_STATES: list[str] = sorted(
    {
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
        "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
        "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
        "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim",
        "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
        "West Bengal", "Andaman and Nicobar Islands", "Chandigarh",
        "Dadra and Nagar Haveli and Daman and Diu", "Daman and Diu", "Delhi",
        "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
    }
)


def get_home_state(institute_name: str) -> str | None:
    """Return the state an institute is located in, or None if unmapped.

    IITs deliberately return None since they have no home-state quota -
    every seat there is filled under the all-India (AI) quota.
    """
    return INSTITUTE_STATE_MAP.get(institute_name)


def is_home_state(institute_name: str, student_state: str | None) -> bool:
    """Determine whether a student qualifies for the HS (home state) quota
    at a given institute.

    Returns False whenever either the institute has no mapped state (e.g.
    IITs, or an unrecognized future institute) or the student didn't supply
    a home state - the safer default, since under-claiming HS eligibility
    only means the student is shown OS cutoffs (which are a subset of what
    they could actually get), never the reverse.
    """
    if not student_state:
        return False
    institute_state = get_home_state(institute_name)
    if institute_state is None:
        return False
    return institute_state.strip().lower() == student_state.strip().lower()
