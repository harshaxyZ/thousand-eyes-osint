"""Mental health platform intelligence.

Therapists and mental health support community members leave discoverable
profiles on these public platforms.

Sources:
  1.  Talkspace therapist directory
  2.  BetterHelp therapist directory
  3.  Psychology Today therapist finder
  4.  7 Cups peer support community
  5.  MentalHealth.net forum
  6.  Mind.org community
  7.  ReachOut community (Australia)
  8.  NAMI community (bonus)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _h(seed: str) -> str:
    s = seed.strip()
    return (s.split("@")[0] if "@" in s else s).lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
        html, re.IGNORECASE,
    )
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
            html, re.IGNORECASE,
        )
    return m.group(1).strip() if m else ""


def _strip(text: str, *suffixes: str) -> str:
    out = text
    for suffix in suffixes:
        if out.lower().endswith(suffix.lower()):
            out = out[: -len(suffix)].strip()
    return re.sub(r'[\s|–-]+$', '', out).strip()


# ---------------------------------------------------------------------------
# Arms
# ---------------------------------------------------------------------------

async def talkspace_intel(client: Client, seed: str) -> ModuleResult:
    """Talkspace therapist directory profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="talkspace_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.talkspace.com/therapists/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Talkspace", " - Talkspace",
                          " Therapist | Talkspace", " Counselor | Talkspace")
            if not name:
                m = re.search(r'"name"\s*:\s*"([^"]{3,80})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name and "talkspace" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="talkspace_intel",
                    title=f"Talkspace therapist: {name}",
                    url=url,
                    snippet=f"Talkspace therapist profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "talkspace",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"talkspace_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def betterhelp_intel(client: Client, seed: str) -> ModuleResult:
    """BetterHelp therapist directory profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="betterhelp_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.betterhelp.com/counselor/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | BetterHelp", " - BetterHelp",
                          " Online Therapist | BetterHelp", " Counselor | BetterHelp")
            if not name:
                m = re.search(r'"name"\s*:\s*"([^"]{3,80})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name and "betterhelp" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="betterhelp_intel",
                    title=f"BetterHelp therapist: {name}",
                    url=url,
                    snippet=f"BetterHelp therapist profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "betterhelp",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"betterhelp_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def psychology_today_intel(client: Client, seed: str) -> ModuleResult:
    """Psychology Today therapist finder profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="psychology_today_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.psychologytoday.com/us/therapists/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Psychology Today", " - Psychology Today",
                          " Therapist | Psychology Today")
            # Try JSON-LD extraction
            if not name:
                m = re.search(r'"name"\s*:\s*"([^"]{3,80})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name and "psychology today" not in name.lower() and len(name) > 3:
                # Try to extract specialty/location
                spec_m = re.search(r'"jobTitle"\s*:\s*"([^"]+)"', r.text)
                specialty = spec_m.group(1).strip() if spec_m else ""
                loc_m = re.search(r'"addressLocality"\s*:\s*"([^"]+)"', r.text)
                location = loc_m.group(1).strip() if loc_m else ""

                snippet = f"Psychology Today therapist: {name}"
                if specialty:
                    snippet += f", {specialty}"
                if location:
                    snippet += f" in {location}"

                findings.append(Finding(
                    kind="identity", source="psychology_today_intel",
                    title=f"Psychology Today: {name}",
                    url=url,
                    snippet=snippet,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "psychology_today",
                          "value": h, "real_name": name,
                          "specialty": specialty, "location": location, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"psychology_today_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def sevencups_intel(client: Client, seed: str) -> ModuleResult:
    """7 Cups peer support community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="sevencups_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.7cups.com/@{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | 7 Cups", " - 7 Cups",
                          "'s Profile | 7 Cups", " on 7 Cups")
            name = re.sub(r"'s Profile$", "", name, flags=re.IGNORECASE).strip()
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | 7 Cups", " - 7 Cups")
            if name and "7 cups" not in name.lower() and h.lower() in r.text.lower():
                findings.append(Finding(
                    kind="account", source="sevencups_intel",
                    title=f"7 Cups: @{h}",
                    url=url,
                    snippet=f"7 Cups peer support community: {name or h}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "7cups",
                          "value": h, "display_name": name or h, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"sevencups_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def forums_mentalhealth_intel(client: Client, seed: str) -> ModuleResult:
    """MentalHealth.net forums member profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="forums_mentalhealth_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.mentalhealth.net/members/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | MentalHealth.net", " - MentalHealth.net",
                          "'s Profile", " Forum")
            name = re.sub(r"'s Profile$", "", name, flags=re.IGNORECASE).strip()
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | MentalHealth.net",
                                  " - MentalHealth.net")
            if name and "mentalhealth" not in name.lower():
                findings.append(Finding(
                    kind="account", source="forums_mentalhealth_intel",
                    title=f"MentalHealth.net: @{h}",
                    url=url,
                    snippet=f"MentalHealth.net forum member: {name or h}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "mentalhealth_net",
                          "value": h, "display_name": name or h, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"forums_mentalhealth_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def mind_org_intel(client: Client, seed: str) -> ModuleResult:
    """Mind.org UK mental health community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mind_org_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.mind.org.uk/member/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Mind", " - Mind", " - Mind, the mental health charity")
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | Mind", " - Mind")
            if name and "mind" not in name.lower() and h in r.text.lower():
                findings.append(Finding(
                    kind="account", source="mind_org_intel",
                    title=f"Mind.org: @{h}",
                    url=url,
                    snippet=f"Mind.org community: {name or h}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "mind_org",
                          "value": h, "display_name": name or h, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"mind_org_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def reachout_intel(client: Client, seed: str) -> ModuleResult:
    """ReachOut Australia mental health community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="reachout_intel: no handle")

    findings: list[Finding] = []
    url = f"https://au.reachout.com/members/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | ReachOut Australia", " - ReachOut Australia",
                          " | ReachOut", " - ReachOut")
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | ReachOut", " - ReachOut")
            if name and "reachout" not in name.lower():
                findings.append(Finding(
                    kind="account", source="reachout_intel",
                    title=f"ReachOut AU: @{h}",
                    url=url,
                    snippet=f"ReachOut Australia community: {name or h}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "reachout",
                          "value": h, "display_name": name or h, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"reachout_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def nami_community_intel(client: Client, seed: str) -> ModuleResult:
    """NAMI (National Alliance on Mental Illness) community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="nami_community_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.nami.org/members/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | NAMI", " - NAMI",
                          " - National Alliance on Mental Illness")
            if not name:
                m = re.search(r'<title>([^<]+)</title>', r.text, re.IGNORECASE)
                if m:
                    name = _strip(m.group(1).strip(), " | NAMI", " - NAMI")
            if name and "nami" not in name.lower() and h in r.text.lower():
                findings.append(Finding(
                    kind="account", source="nami_community_intel",
                    title=f"NAMI community: @{h}",
                    url=url,
                    snippet=f"NAMI mental health community: {name or h}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "nami",
                          "value": h, "display_name": name or h, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"nami_community_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def mental_health_intel(client: Client, seed: str) -> ModuleResult:
    """Mental health platform sweep: therapist directories + community forums."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mental_health_intel: no handle")

    findings: list[Finding] = []

    for arm_fn in (
        talkspace_intel,
        betterhelp_intel,
        psychology_today_intel,
        sevencups_intel,
        forums_mentalhealth_intel,
        mind_org_intel,
        reachout_intel,
        nami_community_intel,
    ):
        try:
            result = await arm_fn(client, seed)
            if result.findings:
                findings.extend(result.findings)
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"mental_health_intel: no data for @{h}")
    return ModuleResult(findings=findings)
