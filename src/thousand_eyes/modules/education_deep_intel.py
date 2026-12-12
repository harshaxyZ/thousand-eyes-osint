"""Education, online learning, and certification platform intelligence.

Learners and instructors on education platforms often use real names.

Sources:
  1. Udemy instructor profile (keyless!)
  2. Coursera learner/instructor profile (keyless!)
  3. edX learner profile (keyless!)
  4. Pluralsight author profile (keyless!)
  5. Skillshare teacher profile (keyless!)
  6. Khan Academy community profile (keyless!)
  7. Codecademy learner profile (keyless!)
  8. Treehouse student profile (keyless!)
  9. freeCodeCamp news author (keyless!)
  10. SoloLearn coder profile (keyless!)
  11. Brilliant.org learner profile (keyless!)
  12. Quizlet flashcard creator (keyless!)
  13. Open University profile (keyless!)
  14. FutureLearn learner profile (keyless!)
  15. Credly digital badge profile (keyless!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def udemy_intel(client: Client, seed: str) -> ModuleResult:
    """Udemy instructor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="udemy_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.udemy.com/user/{h}/", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Udemy")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.udemy.com/user/{h}/",
                    snippet=f"Udemy instructor: {title}",
                    confidence=0.70,
                    source="udemy_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def coursera_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Coursera learner/instructor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="coursera_intel_deep: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.coursera.org/instructor/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Coursera")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.coursera.org/instructor/{h}",
                    snippet=f"Coursera instructor: {title}",
                    confidence=0.68,
                    source="coursera_intel_deep",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def edx_intel(client: Client, seed: str) -> ModuleResult:
    """edX learner profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="edx_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://courses.edx.org/u/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://courses.edx.org/u/{h}",
                    snippet=f"edX learner: {title}",
                    confidence=0.65,
                    source="edx_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def pluralsight_intel(client: Client, seed: str) -> ModuleResult:
    """Pluralsight author profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="pluralsight_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.pluralsight.com/authors/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Pluralsight")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.pluralsight.com/authors/{h}",
                    snippet=f"Pluralsight author: {title}",
                    confidence=0.70,
                    source="pluralsight_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def skillshare_intel(client: Client, seed: str) -> ModuleResult:
    """Skillshare teacher profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="skillshare_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.skillshare.com/en/profile/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Skillshare")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.skillshare.com/en/profile/{h}",
                    snippet=f"Skillshare teacher: {title}",
                    confidence=0.67,
                    source="skillshare_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def khan_academy_intel(client: Client, seed: str) -> ModuleResult:
    """Khan Academy community profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="khan_academy_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.khanacademy.org/profile/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.khanacademy.org/profile/{h}",
                    snippet=f"Khan Academy learner: {title}",
                    confidence=0.65,
                    source="khan_academy_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def codecademy_intel(client: Client, seed: str) -> ModuleResult:
    """Codecademy learner profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="codecademy_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.codecademy.com/profiles/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Codecademy")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.codecademy.com/profiles/{h}",
                    snippet=f"Codecademy learner: {title}",
                    confidence=0.65,
                    source="codecademy_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def treehouse_intel(client: Client, seed: str) -> ModuleResult:
    """Treehouse student profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="treehouse_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://teamtreehouse.com/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " - Treehouse")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://teamtreehouse.com/{h}",
                    snippet=f"Treehouse student: {title}",
                    confidence=0.67,
                    source="treehouse_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def freeCodeCamp_intel(client: Client, seed: str) -> ModuleResult:
    """freeCodeCamp news author profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="freeCodeCamp_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.freecodecamp.org/news/author/{h}/", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " - freeCodeCamp")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.freecodecamp.org/news/author/{h}/",
                    snippet=f"freeCodeCamp author: {title}",
                    confidence=0.68,
                    source="freeCodeCamp_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def sololearn_intel(client: Client, seed: str) -> ModuleResult:
    """SoloLearn coder profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="sololearn_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.sololearn.com/profile/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | SoloLearn")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.sololearn.com/profile/{h}",
                    snippet=f"SoloLearn coder: {title}",
                    confidence=0.65,
                    source="sololearn_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def brilliant_intel(client: Client, seed: str) -> ModuleResult:
    """Brilliant.org learner profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="brilliant_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://brilliant.org/profile/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://brilliant.org/profile/{h}",
                    snippet=f"Brilliant.org learner: {title}",
                    confidence=0.65,
                    source="brilliant_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def quizlet_intel(client: Client, seed: str) -> ModuleResult:
    """Quizlet flashcard creator profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="quizlet_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://quizlet.com/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), "| Quizlet", " | Quizlet")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://quizlet.com/{h}",
                    snippet=f"Quizlet creator: {title}",
                    confidence=0.67,
                    source="quizlet_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def open_university_intel(client: Client, seed: str) -> ModuleResult:
    """Open University profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="open_university_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://learn.open.ac.uk/user/view.php?id={h}", headers=_UA
        )
        if r and r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://learn.open.ac.uk/user/view.php?id={h}",
                    snippet=f"Open University learner: {title}",
                    confidence=0.65,
                    source="open_university_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def futurelearn_intel(client: Client, seed: str) -> ModuleResult:
    """FutureLearn learner profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="futurelearn_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.futurelearn.com/{h}", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | FutureLearn")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.futurelearn.com/{h}",
                    snippet=f"FutureLearn learner: {title}",
                    confidence=0.65,
                    source="futurelearn_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def credly_intel(client: Client, seed: str) -> ModuleResult:
    """Credly digital badge profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="credly_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://www.credly.com/users/{h}/badges", headers=_UA)
        if r and r.status_code == 200:
            title = _strip(_og(r.text), " | Credly")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account",
                    label=title,
                    url=f"https://www.credly.com/users/{h}/badges",
                    snippet=f"Credly badge profile: {title}",
                    confidence=0.72,
                    source="credly_intel",
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)
