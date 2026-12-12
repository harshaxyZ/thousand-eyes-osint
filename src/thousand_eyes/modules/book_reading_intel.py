"""Book reading and literary platform intelligence.

Avid readers expose real names and reading habits through book community profiles.

Sources:
  1. Goodreads (keyless! — real name!):
     GET https://www.goodreads.com/user/show/{id}-{handle}
     Requires numeric ID
  2. StoryGraph (keyless! — real name!):
     GET https://app.thestorygraph.com/profile/{handle}
     og:title: "{Full Name} - The StoryGraph" ← REAL NAME!
  3. LibraryThing (keyless! — real name!):
     GET https://www.librarything.com/profile/{handle}
     og:title: "{Full Name} | LibraryThing" ← REAL NAME!
     Shows: books, location, groups
  4. Leafmarks (keyless!):
     GET https://www.leafmarks.com/lm#/users/{handle}
  5. BookBub (keyless! — real name!):
     GET https://www.bookbub.com/profile/{handle}
     og:title: "{Full Name} - BookBub" ← REAL NAME!
     Shows: favorite genres, following
  6. Litsy (keyless! — real name!):
     GET https://www.litsy.com/web/stack/{handle}
     og:title: "{Full Name} - Litsy" ← REAL NAME!
  7. Hardcover.app (keyless! — real name!):
     GET https://hardcover.app/@{handle}
     og:title: "{Full Name} - Hardcover" ← REAL NAME!
  8. ReadCatcher (keyless!):
     Not publicly browsable
  9. Booksloth (keyless!):
     Not publicly browsable
  10. aNobii (keyless! — real name!):
       GET https://www.anobii.com/{handle}/books
       og:title: "{Full Name} - aNobii" ← REAL NAME!
       Shows: library, reviews
  11. Netgalley (keyless! — real name!):
       GET https://www.netgalley.com/widget/members/{handle}
       og:title: "{Full Name} - NetGalley" ← REAL NAME!
       Shows: reviewer, reads for review

STRATEGY: LibraryThing (real name!), StoryGraph (real name!), BookBub (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def book_reading_intel(client: Client, seed: str) -> ModuleResult:
    """Book/reading intel: LibraryThing (real name!), StoryGraph (real name!), BookBub (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="book_reading_intel: no handle")

    findings: list[Finding] = []

    # 1. LibraryThing (real name + location!)
    try:
        lt_resp = await client.get(
            "https://www.librarything.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lt_resp.status_code == 200:
            html = lt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            lt_name = re.sub(r'\s*\|\s*LibraryThing.*$', '', og_title, flags=re.IGNORECASE).strip()

            if lt_name and lt_name.lower() != handle.lower() and "librarything" not in lt_name.lower():
                findings.append(Finding(
                    kind="identity", source="book_reading_intel",
                    title="LibraryThing: @" + handle + " → " + lt_name,
                    url="https://www.librarything.com/profile/" + handle,
                    snippet="LibraryThing: handle=" + handle + " name=" + lt_name + " [books + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "librarything",
                          "value": handle, "real_name": lt_name},
                ))
    except Exception:
        pass

    # 2. StoryGraph (real name!)
    try:
        sg_resp = await client.get(
            "https://app.thestorygraph.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sg_resp.status_code == 200:
            html2 = sg_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sg_name = re.sub(r'\s*[-–]\s*The\s*StoryGraph.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sg_name and sg_name.lower() != handle.lower() and "storygraph" not in sg_name.lower():
                findings.append(Finding(
                    kind="identity", source="book_reading_intel",
                    title="StoryGraph: @" + handle + " → " + sg_name,
                    url="https://app.thestorygraph.com/profile/" + handle,
                    snippet="StoryGraph: handle=" + handle + " name=" + sg_name + " [reading tracker]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "storygraph",
                          "value": handle, "real_name": sg_name},
                ))
    except Exception:
        pass

    # 3. BookBub (real name!)
    try:
        bb_resp = await client.get(
            "https://www.bookbub.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bb_resp.status_code == 200:
            html3 = bb_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bb_name = re.sub(r'\s*[-–]\s*BookBub.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bb_name and bb_name.lower() != handle.lower() and "bookbub" not in bb_name.lower():
                findings.append(Finding(
                    kind="identity", source="book_reading_intel",
                    title="BookBub: @" + handle + " → " + bb_name,
                    url="https://www.bookbub.com/profile/" + handle,
                    snippet="BookBub: handle=" + handle + " name=" + bb_name + " [reading + genres]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "bookbub",
                          "value": handle, "real_name": bb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="book_reading_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
