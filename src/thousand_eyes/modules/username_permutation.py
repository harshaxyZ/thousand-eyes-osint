"""Username permutation — derive handle candidates from email or name.

When we have an email like harsha1218@gmail.com, the person likely uses:
  - harsha1218 (email prefix)
  - harsha (prefix without numbers)
  - harsha12 (prefix with partial numbers)
  - h_arsha / h.arsha (with separator)
  - 1218harsha (reversed)

When we have a name like "Harsha Sharma":
  - harsha_sharma, harshasharma
  - h_sharma, hsharma
  - harsha.s, h.sharma

This arm generates top 5 candidates and emits them as new 'handle' leads
for the graph to expand. The wildfire mechanism then runs all handle arms
on each candidate.

This is HIGH VALUE because:
  - Many people use the same username across all platforms
  - Even slight variations link back to the same person
  - Discovering one alternative username can unlock 50+ new accounts
"""
from __future__ import annotations

import re

from ..models import Finding, ModuleResult


def _email_permutations(email: str) -> list[str]:
    """Generate username candidates from an email address."""
    local = email.split("@")[0].lower()
    candidates = []

    # Base: the email prefix itself
    candidates.append(local)

    # Strip trailing numbers
    no_nums = re.sub(r"\d+$", "", local)
    if no_nums and no_nums != local:
        candidates.append(no_nums)

    # Strip leading numbers
    no_lead_nums = re.sub(r"^\d+", "", local)
    if no_lead_nums and no_lead_nums not in candidates:
        candidates.append(no_lead_nums)

    # Strip all numbers
    no_all_nums = re.sub(r"\d+", "", local)
    if no_all_nums and len(no_all_nums) >= 3 and no_all_nums not in candidates:
        candidates.append(no_all_nums)

    # Replace separators: dots and underscores
    if "." in local:
        candidates.append(local.replace(".", ""))
        candidates.append(local.replace(".", "_"))
    if "_" in local:
        candidates.append(local.replace("_", ""))
        candidates.append(local.replace("_", "."))

    # Add year variants (remove birth year if present)
    year_match = re.search(r"(19[7-9]\d|20[0-1]\d)", local)
    if year_match:
        no_year = local.replace(year_match.group(), "")
        no_year = re.sub(r"[_.\-]+$", "", no_year)
        if no_year and len(no_year) >= 3 and no_year not in candidates:
            candidates.append(no_year)

    # Deduplicate, preserve order, min length 3
    seen = set()
    result = []
    for c in candidates:
        c = c.strip("._-")
        if len(c) >= 3 and c not in seen:
            seen.add(c)
            result.append(c)
    return result[:8]  # top 8 candidates


def _name_permutations(name: str) -> list[str]:
    """Generate username candidates from a full name."""
    name = name.lower().strip()
    parts = re.split(r"[\s_.\-]+", name)
    parts = [p for p in parts if len(p) >= 2]
    if not parts:
        return []

    candidates = []
    if len(parts) >= 2:
        first, last = parts[0], parts[-1]
        candidates.extend([
            first + last,          # johnsmith
            first + "_" + last,    # john_smith
            first + "." + last,    # john.smith
            first[0] + last,       # jsmith
            first[0] + "_" + last, # j_smith
            first,                 # john
            last,                  # smith
        ])
    elif len(parts) == 1:
        candidates.append(parts[0])

    # Deduplicate, min length 3
    seen = set()
    result = []
    for c in candidates:
        c = c.strip("._-")
        if len(c) >= 3 and c not in seen:
            seen.add(c)
            result.append(c)
    return result[:6]


async def username_permutation(client, seed: str) -> ModuleResult:
    """Generate username permutations and emit as handle leads."""
    seed = seed.strip()
    is_email = "@" in seed
    findings: list[Finding] = []

    if is_email:
        candidates = _email_permutations(seed)
        source = "email"
    else:
        # Name: "FirstName LastName" format
        candidates = _name_permutations(seed)
        source = "name"

    if not candidates:
        return ModuleResult(skipped="username_permutation: could not generate candidates")

    # Emit candidates as handle leads (the graph will expand these)
    for candidate in candidates[:6]:
        findings.append(Finding(
            kind="signal", source="username_permutation",
            title="Username candidate: " + candidate,
            url="https://github.com/" + candidate,  # illustrative — not an actual check
            snippet=("Derived from " + source + ": " + seed[:40]
                     + " → username candidate: " + candidate),
            evidence="email_keyed" if is_email else "handle_only",
            tier=3,
            data={"class": "handle", "value": candidate, "field": "history",
                  "emit_lead": {"kind": "handle", "value": candidate}},
        ))

    return ModuleResult(findings=findings)
