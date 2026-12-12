"""The canonical fields of the dossier, in the order the brief asks for them.

Two things live here: the field ids every worker writes to, and the minimum
confidence a proved claim needs before it may appear in that field. An account
line only needs the claim to be proved (an account either exists or does not);
an identity fact needs real attribution, so a handle-reuse cluster can never
fill in a name or a date of birth however many sites repeat it.
"""

from __future__ import annotations

FIELDS = [
    ("full_name",        1, "Full name"),
    ("subject_role",     1, "What they are"),
    ("email",            2, "Email"),
    ("phone",            3, "Phone"),
    ("phone_carrier",    3, "Phone carrier"),
    ("gender",           4, "Gender"),
    ("dob",              5, "Date of birth"),
    ("age",              5, "Age"),
    ("occupation",       6, "Role / occupation"),
    ("employer",         6, "Employer"),
    ("education",        6, "School / university"),
    ("tech_stack",       6, "Tech stack"),
    ("social",           7, "Social"),
    ("network",          8, "Professional network"),
    ("account",          9, "Account"),
    ("country",         10, "Country"),
    ("state",           10, "State / region"),
    ("city",            10, "City"),
    ("location",        10, "Location"),
    ("timezone",        10, "Timezone"),
    ("ip",              10, "IP"),
    ("ip_lookup",       10, "IP addresses seen"),
    ("geolocation",     10, "Geolocation data"),
    ("history",         11, "History"),
    ("pgp_key",         12, "PGP/cryptographic keys"),
    ("breach",          12, "Breach"),
    ("breach_data",     12, "Exposed data"),
    ("credential",      12, "Exposed login"),
    ("domain_name",     13, "Registered domains"),
    ("app_install",     13, "App/software accounts"),
    ("paste_mention",   14, "Paste site mentions"),
    ("dark_mention",    14, "Dark web / paste mentions"),
    ("wayback_snapshot", 15, "Archived profiles"),
    ("org_membership",  16, "Organisation memberships"),
    ("interest",        17, "Known interests / communities"),
    ("relationship",    17, "Mentioned connections"),
    ("purchase_data",   18, "Shopping / purchase history"),
    ("vehicle_data",    19, "Vehicle registrations"),
    ("legal_record",    20, "Public records / legal"),
    ("news_mention",    21, "News / media mentions"),
    ("forum_mention",   22, "Forum / community mentions"),
]

FIELD_IDS = [f[0] for f in FIELDS]
SECTION_OF = {f[0]: f[1] for f in FIELDS}
LABEL_OF = {f[0]: f[2] for f in FIELDS}

# Fields that legitimately hold MANY values at once: a person has eighteen accounts, not
# one. Everything else is single-valued, and a tie there means the dossier says nothing.
MULTI_FIELDS = {"account", "social", "network", "breach", "breach_data", "credential",
                "history", "paste_mention", "wayback_snapshot", "org_membership",
                "interest", "relationship", "tech_stack",
                "domain_name", "app_install", "pgp_key", "dark_mention",
                "news_mention", "forum_mention", "ip_lookup"}

IDENTITY_FIELDS = {"full_name", "gender", "dob", "age", "occupation", "employer",
                   "education", "country", "state", "city", "location", "phone", "ip",
                   "tech_stack", "timezone"}
MIN_CONFIDENCE = {f: 0.6 for f in IDENTITY_FIELDS}
DEFAULT_MIN_CONFIDENCE = 0.5

SECTIONS = [
    (1,  "Who they are"),
    (2,  "The email"),
    (3,  "Phone"),
    (4,  "Gender"),
    (5,  "Age and date of birth"),
    (6,  "Work, study and tech stack"),
    (7,  "Social"),
    (8,  "Professional networks"),
    (9,  "Accounts"),
    (10, "Where they are"),
    (11, "History"),
    (12, "Leaks and exposed logins"),
    (13, "Domains and apps"),
    (14, "Dark web / paste mentions"),
    (15, "Archived profiles (Wayback Machine)"),
    (16, "Organisation memberships"),
    (17, "Known interests and communities"),
    (18, "Shopping history"),
    (19, "Vehicle data"),
    (20, "Public records"),
    (21, "News and media"),
    (22, "Forum mentions"),
]


def min_confidence(field: str) -> float:
    return MIN_CONFIDENCE.get(field, DEFAULT_MIN_CONFIDENCE)


def prints(field: str, claim) -> bool:
    """The single gate the dossier uses: proved AND strong enough for this field."""
    if claim is None:
        return False
    if field in ("account", "social", "network") and _profile_page(claim):
        # A page at the right handle proves the account exists. It does NOT prove whose it
        # is: on a real address the owner said he had no account on four of the six sites
        # that answered to his handle. So such a claim prints only when its page ties back
        # to the person - his proved name, his address, or a link to the account the
        # address proved. A false line costs more than a missing one in a self-audit.
        return any(getattr(p, "evidence", "") == "profile_page" for p in claim.independent) \
            and bool(_tied(claim))
    return bool(claim.proved and claim.confidence >= min_confidence(field))


def _profile_page(claim) -> bool:
    return any(getattr(p, "evidence", "") == "profile_page" for p in claim.independent)


def _tied(claim) -> str:
    for p in claim.independent:
        t = getattr(p, "snippet", "") or ""
        if t.startswith("tied: "):
            return t
    return ""
