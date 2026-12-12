"""Education and MOOC platform intelligence — Coursera, edX, Codeforces, LeetCode, etc.

Competitive programmers and lifelong learners often share real names, locations,
and skill levels on these platforms.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def coursera_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Coursera learner profile — og:title extraction."""
        h = _h(seed)
        url = f"https://www.coursera.org/user/i/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Coursera", " on Coursera")
        if not title or "coursera" in title.lower():
            return ModuleResult()
        snippet = f"Coursera learner: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="coursera_deep_intel",
            title=f"Coursera: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coursera", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def edx_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """edX learner profile — og:title extraction."""
        h = _h(seed)
        url = f"https://courses.edx.org/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | edX", " — edX")
        if not title or "edx" in title.lower():
            return ModuleResult()
        snippet = f"edX learner: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="edx_intel",
            title=f"edX: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "edx", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def udemy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Udemy instructor profile — og:title + course count."""
        h = _h(seed)
        url = f"https://www.udemy.com/user/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Udemy", " – Udemy")
        if not title or "udemy" in title.lower():
            return ModuleResult()
        snippet = f"Udemy instructor: {title}"
        courses_m = re.search(r'([\d,]+)\s+courses?', r.text, re.I)
        if courses_m:
            snippet += f" — {courses_m.group(1)} courses"
        return ModuleResult(findings=[Finding(
            kind="account", source="udemy_intel",
            title=f"Udemy: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "udemy", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def khan_academy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Khan Academy learner profile — og:title extraction."""
        h = _h(seed)
        url = f"https://www.khanacademy.org/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Khan Academy", " — Khan Academy")
        if not title or "khan academy" in title.lower():
            return ModuleResult()
        snippet = f"Khan Academy learner: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="khan_academy_intel",
            title=f"Khan Academy: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "khanacademy", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def codecademy_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Codecademy learner profile — og:title extraction."""
        h = _h(seed)
        url = f"https://www.codecademy.com/profiles/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Codecademy", " – Codecademy")
        if not title or "codecademy" in title.lower():
            return ModuleResult()
        snippet = f"Codecademy learner: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="codecademy_deep_intel",
            title=f"Codecademy: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codecademy", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def pluralsight_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pluralsight author profile — og:title extraction."""
        h = _h(seed)
        url = f"https://app.pluralsight.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Pluralsight", " – Pluralsight")
        if not title or "pluralsight" in title.lower():
            return ModuleResult()
        snippet = f"Pluralsight profile: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pluralsight_intel",
            title=f"Pluralsight: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pluralsight", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def linkedin_learning_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LinkedIn Learning instructor lookup — og:title extraction."""
        h = _h(seed)
        url = f"https://www.linkedin.com/learning/instructors/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| LinkedIn Learning", "– LinkedIn Learning",
                       " | LinkedIn")
        if not title or "linkedin" in title.lower():
            return ModuleResult()
        snippet = f"LinkedIn Learning instructor: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="linkedin_learning_intel",
            title=f"LinkedIn Learning: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "linkedin_learning", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def skillshare_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Skillshare teacher profile — og:title + class count."""
        h = _h(seed)
        url = f"https://www.skillshare.com/en/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Skillshare", " – Skillshare")
        if not title or "skillshare" in title.lower():
            return ModuleResult()
        snippet = f"Skillshare teacher: {title}"
        classes_m = re.search(r'([\d,]+)\s+classes?', r.text, re.I)
        if classes_m:
            snippet += f" — {classes_m.group(1)} classes"
        return ModuleResult(findings=[Finding(
            kind="account", source="skillshare_intel",
            title=f"Skillshare: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "skillshare", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def teachable_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Teachable instructor lookup — og:title extraction."""
        h = _h(seed)
        url = f"https://teachable.com/instructors/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Teachable", " – Teachable")
        if not title or "teachable" in title.lower():
            return ModuleResult()
        snippet = f"Teachable instructor: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="teachable_deep_intel",
            title=f"Teachable: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "teachable", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def udacity_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Udacity course or profile lookup — og:title extraction."""
        h = _h(seed)
        url = f"https://www.udacity.com/course/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Udacity", "– Udacity", " | Udacity", " – Udacity")
        if not title or "udacity" in title.lower():
            return ModuleResult()
        snippet = f"Udacity: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="udacity_intel",
            title=f"Udacity: {title}",
            url=url,
            snippet=snippet,
            evidence="page_check", tier=2,
            data={"class": "account", "platform": "udacity", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def brilliant_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Brilliant.org profile — og:title extraction."""
        h = _h(seed)
        url = f"https://brilliant.org/profile/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Brilliant", " – Brilliant")
        if not title or "brilliant" in title.lower():
            return ModuleResult()
        snippet = f"Brilliant.org profile: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="brilliant_intel",
            title=f"Brilliant.org: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "brilliant", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def datacamp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DataCamp learner profile — og:title extraction."""
        h = _h(seed)
        url = f"https://www.datacamp.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | DataCamp", " – DataCamp", " on DataCamp")
        if not title or "datacamp" in title.lower():
            return ModuleResult()
        snippet = f"DataCamp learner: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="datacamp_intel",
            title=f"DataCamp: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "datacamp", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def leetcode_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LeetCode profile — JSON API: contest rating, real name, company."""
        h = _h(seed)
        url = f"https://leetcode.com/{h}/"
        # Try JSON API
        api_url = f"https://leetcode.com/graphql"
        query = (
            '{"query":"{ matchedUser(username: \\"%s\\") { username profile { '
            'realName company school countryName ranking } submitStats { totalSubmissionNum '
            '{ difficulty count } } } }"}'
        ) % h
        r = await client.get(url, headers=_UA)
        if r.status_code == 404:
            return ModuleResult()
        # Try og:title from profile page
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " - LeetCode", "| LeetCode", " | LeetCode")
            if title and "leetcode" not in title.lower():
                # Try to extract contest rating from page JSON
                rating_m = re.search(r'"contestRating"\s*:\s*([\d.]+)', r.text)
                snippet = f"LeetCode: {title}"
                if rating_m:
                    snippet += f" — contest rating {rating_m.group(1)}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="leetcode_deep_intel",
                    title=f"LeetCode: {h}",
                    url=url,
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "leetcode", "value": h,
                          "url": url, "display_name": title},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def hackerrank_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """HackerRank profile — badge count + display name."""
        h = _h(seed)
        url = f"https://www.hackerrank.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | HackerRank", " – HackerRank")
        if not title or "hackerrank" in title.lower():
            return ModuleResult()
        snippet = f"HackerRank: {title}"
        # Try to count badges
        badges_m = re.search(r'"badges_count"\s*:\s*(\d+)', r.text)
        if not badges_m:
            badges_m = re.search(r'([\d]+)\s+Badges?', r.text, re.I)
        if badges_m:
            snippet += f" — {badges_m.group(1)} badges"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackerrank_deep_intel",
            title=f"HackerRank: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackerrank", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def codeforces_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Codeforces JSON API — real rating, rank, country, name."""
    h = _h(seed)
    r = await client.get(
        f"https://codeforces.com/api/user.info?handles={h}",
        headers={"Accept": "application/json"}
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    if d.get("status") != "OK":
        return ModuleResult()
    result = d.get("result", [{}])[0]
    handle = result.get("handle") or h
    rating = result.get("rating") or 0
    max_rating = result.get("maxRating") or 0
    rank = result.get("rank") or ""
    max_rank = result.get("maxRank") or ""
    country = result.get("country") or ""
    name = f'{result.get("firstName", "")} {result.get("lastName", "")}'.strip()
    url = f"https://codeforces.com/profile/{handle}"
    snippet = f"Codeforces: {handle}"
    if rating:
        snippet += f" — rating {rating} ({rank})"
    if country:
        snippet += f" / {country}"
    return ModuleResult(findings=[Finding(
        kind="account", source="codeforces_deep_intel",
        title=f"Codeforces: {handle}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "codeforces", "value": handle,
              "url": url, "display_name": handle,
              "real_name": name if name else ""},
    )])

