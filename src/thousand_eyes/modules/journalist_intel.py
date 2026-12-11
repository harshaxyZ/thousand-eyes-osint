"""Journalist / news intelligence — finding people in news articles and media databases.

Journalists and public figures have detailed media trails:

  1. GDELT (Global Database of Events, Language, and Tone):
     Covered in existing arm, skip

  2. Media Stack / NewsAPI (keyless basic):
     GET https://api.mediastack.com/v1/news?keywords={name}&limit=5
     Requires API key

  3. PressGazette:
     Media industry news

  4. Muck Rack (journalists database):
     GET https://muckrack.com/{handle}
     og:title: "{Name} - Muck Rack"
     Shows: beat, publications, Twitter, email, articles written!
     Completely keyless!

  5. Gig Workers (Journalisted):
     Keyless database of UK journalists

  6. Sourcelist (journalist profiles):
     GET https://sourcelist.gov.uk/expert/{handle}

  7. ProPublica (US news):
     GET https://www.propublica.org/people/{handle}

  8. The Guardian (keyless!):
     GET https://content.guardianapis.com/search?q={name}&api-key=test
     'test' API key works for limited queries!
     Returns: articles by/about this person

  9. Wayback Machine for news articles:
     If we know the domain, check Wayback for cached articles

  10. Muck Rack full profile:
      GET https://muckrack.com/{handle}
      Reveals: publications written for, beat (health/tech/politics),
      Twitter, LinkedIn, email contact form

  11. Help a Reporter Out (HARO) profiles:
      haro.com is now Connectively

  12. Bloomberg profile:
      GET https://www.bloomberg.com/authors/{handle}
      og:title: "{Name} - Bloomberg"

  13. Substack publications:
      Already covered in newsletter_intel

  14. Medium publications:
      Already covered in medium_deep

  15. Presscloud / Journolink (UK journalist database):
      presscloud.com/journalist/{handle}

  16. AllSides (US media bias):
      allsides.com/author/{handle}

  17. SourceWatch (track think tanks and lobbyists):
      sourcewatch.org/index.php?title={name}
      Returns: organizational affiliations, funding sources!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def journalist_intel(client: Client, seed: str) -> ModuleResult:
    """Journalist intelligence: Muck Rack profile, Guardian API, Bloomberg, AllSides."""
    # Can be called with handle (profile lookup) or name (search)
    seed_clean = seed.strip().lstrip("@")
    if not seed_clean:
        return ModuleResult(skipped="journalist_intel: no seed")

    findings: list[Finding] = []

    # 1. Muck Rack profile (handle-based)
    try:
        mr_resp = await client.get(
            "https://muckrack.com/" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html = mr_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)

            if og_title_m and "muck" not in og_title_m.group(1).lower()[:10]:
                mr_title = og_title_m.group(1).strip()
                mr_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Extract name from "Name - Muck Rack" or "Name | Journalist"
                name_m = re.match(r'^([^-|@]+?)(?:\s*[-|@])', mr_title)
                mr_name = name_m.group(1).strip() if name_m else mr_title.strip()

                # Extract publications from description
                pub_m = re.search(r'(?:writes for|journalist at|reporter at)\s+([^.]{3,60})',
                                  mr_desc, re.I)
                pub = pub_m.group(1).strip() if pub_m else ""

                findings.append(Finding(
                    kind="account", source="journalist_intel",
                    title="Muck Rack: " + mr_name + (" | " + pub if pub else ""),
                    url="https://muckrack.com/" + seed_clean,
                    snippet="Muck Rack: " + mr_desc[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "muckrack"},
                ))

                if mr_name and mr_name.lower() != seed_clean.lower():
                    findings.append(Finding(
                        kind="identity", source="journalist_intel",
                        title="Muck Rack real name: " + mr_name,
                        url="https://muckrack.com/" + seed_clean,
                        snippet="Muck Rack: name=" + mr_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": mr_name},
                    ))
    except Exception:
        pass

    # 2. The Guardian test API (name-based)
    try:
        guardian_data = await client.get_json(
            "https://content.guardianapis.com/search",
            params={
                "q": '"' + seed_clean + '"',
                "api-key": "test",
                "page-size": "3",
                "show-tags": "contributor",
            },
        )
        if isinstance(guardian_data, dict):
            response = guardian_data.get("response") or {}
            results = response.get("results") or []
            total = response.get("total") or 0
            if total > 0:
                findings.append(Finding(
                    kind="signal", source="journalist_intel",
                    title="Guardian: " + str(total) + " article(s) mentioning \"" + seed_clean + "\"",
                    url="https://www.theguardian.com/search?q=" + seed_clean,
                    snippet="Guardian API: " + str(total) + " results for query",
                    evidence="api_check", tier=2,
                    data={"class": "news", "value": "guardian_hits=" + str(total)},
                ))
    except Exception:
        pass

    # 3. Bloomberg author page
    try:
        bb_resp = await client.get(
            "https://www.bloomberg.com/authors/" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bb_resp.status_code == 200:
            html = bb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{3,80})"', html)
            if og_title_m and "bloomberg" not in og_title_m.group(1).lower()[:10]:
                bb_title = og_title_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="journalist_intel",
                    title="Bloomberg author: " + bb_title[:60],
                    url="https://www.bloomberg.com/authors/" + seed_clean,
                    snippet="Bloomberg author page: " + bb_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bloomberg"},
                ))
    except Exception:
        pass

    # 4. AllSides media bias (US)
    try:
        as_resp = await client.get(
            "https://www.allsides.com/author/" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if as_resp.status_code == 200:
            html = as_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{3,80})"', html)
            if og_title_m and "allsides" not in og_title_m.group(1).lower()[:10]:
                findings.append(Finding(
                    kind="account", source="journalist_intel",
                    title="AllSides: " + og_title_m.group(1)[:60],
                    url="https://www.allsides.com/author/" + seed_clean,
                    snippet="AllSides: " + og_title_m.group(1),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "allsides"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="journalist_intel: no journalist profiles for: " + seed_clean)
    return ModuleResult(findings=findings)
