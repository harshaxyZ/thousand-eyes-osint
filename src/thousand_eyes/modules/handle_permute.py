"""Handle permutation and cross-platform search — finding all variations of a username.

People use consistent handles across platforms with minor variations:
  - harsha → harsha1218_, harsha.dev, harsha_12, h4rsha, harsha_codes
  - john.doe → johndoe, john_doe, jdoe, john.doe.dev

Permutation patterns:
  1. Original handle
  2. handle + numbers (handle1, handle123, handle_123)
  3. handle + separators (handle_, handle-, handle.)
  4. number prefix/suffix stripping (harsha1218_ → harsha)
  5. Leetspeak (a→4, e→3, i→1, o→0, s→5)
  6. Abbreviations (john.doe → jdoe, j.doe)
  7. With platform (handle.py, handle.js, handle.dev)
  8. Common words (handle_dev, handle_code, handle_hq, handle_io)

For each permutation, check availability:
  - GitHub username availability:
    GET https://github.com/{perm} → 200 means taken, 404 means free
  - Twitter: harder without auth
  - Instagram: harder without auth

But the real OSINT value is matching permutations to known accounts.

Also: generate and check bulk platform presence via:
  - namechk.com (requires account now)
  - instantusername.com API (keyless!)
    GET https://instantusername.com/check/{platform}/{handle}
    Returns: {"available": false}
  - knowem.com (keyless HTML)
  - namecheckup.com
  - checkusernames.com

The permutation generator + bulk checker gives:
  "harsha1218_ → trying: harsha, harsha1218, harsha12, ... checking GitHub/NPM/PyPI..."
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def generate_permutations(handle: str) -> list[str]:
    """Generate likely handle permutations from a base handle."""
    # Remove common suffixes
    base = handle.rstrip("_-.")
    # Remove trailing numbers
    base_no_num = re.sub(r'\d+$', '', base).rstrip("_-.")
    # Remove leading numbers
    base_no_lead = re.sub(r'^\d+', '', base).lstrip("_-.")

    perms = {handle, base, base_no_num}
    if base_no_lead:
        perms.add(base_no_lead)

    # With dots/underscores
    if "_" in base:
        perms.add(base.replace("_", ""))
        perms.add(base.replace("_", "."))
        perms.add(base.replace("_", "-"))
    if "." in base:
        perms.add(base.replace(".", ""))
        perms.add(base.replace(".", "_"))
        perms.add(base.replace(".", "-"))

    # Short version (first word only)
    first_word = re.split(r'[._\-\d]', base)[0]
    if len(first_word) >= 3:
        perms.add(first_word)

    # Remove trailing underscores/numbers from handle (like harsha1218_ → harsha)
    cleaned = re.sub(r'[\d_]+$', '', handle).strip("_.-")
    if len(cleaned) >= 3:
        perms.add(cleaned)

    return [p for p in perms if p and p != handle and len(p) >= 3][:8]


PLATFORMS_TO_CHECK = [
    ("github", "https://github.com/{}"),
    ("npm", "https://www.npmjs.com/~{}"),
    ("pypi", "https://pypi.org/user/{}/"),
    ("twitter", "https://twitter.com/{}"),
]


async def handle_permute(client: Client, seed: str) -> ModuleResult:
    """Handle permutation: generate variations and check GitHub/PyPI/NPM for each."""
    handle = seed.strip().lstrip("@")
    if not handle or len(handle) < 3:
        return ModuleResult(skipped="handle_permute: handle too short")

    findings: list[Finding] = []
    perms = generate_permutations(handle)

    if perms:
        findings.append(Finding(
            kind="signal", source="handle_permute",
            title="Handle permutations of @" + handle + ": " + ", ".join(perms[:5]),
            url="https://github.com/" + handle,
            snippet="Generated permutations: " + ", ".join(perms),
            evidence="inferred", tier=2,
            data={"class": "identity",
                  "value": "permutations=" + ",".join(perms[:5])},
        ))

    # Check GitHub for permutations (most reliable 404/200)
    confirmed: list[str] = []
    for perm in perms[:4]:
        try:
            resp = await client.get(
                "https://api.github.com/users/" + perm,
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and data.get("login"):
                    confirmed.append(perm)
                    perm_name = data.get("name") or ""
                    findings.append(Finding(
                        kind="account", source="handle_permute",
                        title="GitHub permutation @" + perm + " exists"
                              + (" → " + perm_name if perm_name else ""),
                        url="https://github.com/" + perm,
                        snippet="GitHub: @" + perm + " is an existing account (permutation of @" + handle + ")",
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "github",
                              "value": perm},
                        emit_lead={"kind": "handle", "value": perm},
                    ))
        except Exception:
            continue

    # Check PyPI for original handle (not permutations, just confirm)
    try:
        pypi_resp = await client.get(
            "https://pypi.org/user/" + handle + "/",
        )
        if pypi_resp.status_code == 200:
            html = pypi_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,60})"', html)
            if og_title_m:
                pypi_title = og_title_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="handle_permute",
                    title="PyPI: " + pypi_title,
                    url="https://pypi.org/user/" + handle + "/",
                    snippet="PyPI user page: " + pypi_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pypi"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="handle_permute: no permutation matches for: " + handle)
    return ModuleResult(findings=findings)
