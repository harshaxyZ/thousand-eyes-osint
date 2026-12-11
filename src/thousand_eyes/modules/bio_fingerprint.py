"""Bio fingerprinting — use confirmed bio text to find other accounts.

If a person wrote the same bio text on 3 platforms, they wrote it on 100.
Searching for a unique phrase from their bio is more precise than searching
for the username because:
  - The person may use different usernames on different platforms
  - A bio is a unique string they composed themselves
  - Exact phrase matches in search results = account found, not ambiguous

This arm runs on handle seeds that have a confirmed bio (from the graph).
It uses the same search backend as social_dorks.
"""
from __future__ import annotations

import re
import time

from ..http import Client
from ..models import Finding, ModuleResult
from .search_arm import GATE, serp_rows


def _extract_unique_phrase(bio: str) -> str:
    """Find the most unique 4-6 word phrase from a bio."""
    bio = re.sub(r"https?://\S+", "", bio)  # strip URLs
    bio = re.sub(r"[@#]\w+", "", bio)        # strip @handles and #hashtags
    bio = re.sub(r"\s+", " ", bio).strip()

    words = bio.split()
    if len(words) < 4:
        return bio[:100] if len(bio) > 4 else ""

    # Prefer a phrase that doesn't start with common words
    _COMMON = {"i", "my", "the", "a", "an", "and", "or", "but", "is", "am",
               "are", "was", "were", "be", "been", "has", "have", "had",
               "do", "does", "did", "will", "would", "can", "could"}
    best = ""
    for start in range(0, min(len(words) - 4, 10)):
        if words[start].lower() in _COMMON:
            continue
        phrase = " ".join(words[start:start + 5])
        # Score by: has at least one unusual word (capitalized, long, or emoji)
        unusual = sum(1 for w in phrase.split()
                      if len(w) >= 7 or (w[0].isupper() and w.lower() not in _COMMON))
        if unusual >= 2:
            best = phrase
            break
    if not best:
        # fall back to first 5 non-common words
        good = [w for w in words if w.lower() not in _COMMON][:5]
        best = " ".join(good) if good else " ".join(words[:5])
    return best


async def bio_fingerprint(client: Client, seed: str) -> ModuleResult:
    """Search for the confirmed bio text to find other accounts."""
    if not GATE:
        return ModuleResult(skipped="bio_fingerprint: search disabled")

    # Bio text is passed as "handle|bio=<bio text>" by the graph machinery
    # (a future enhancement). For now, we extract from the seed if pipe-delimited.
    if "|bio=" not in seed:
        return ModuleResult(skipped="bio_fingerprint: no bio in seed — awaiting graph expansion")

    handle, bio_text = seed.split("|bio=", 1)
    handle = handle.strip()
    bio_text = bio_text.strip()

    if len(bio_text) < 20:
        return ModuleResult(skipped="bio_fingerprint: bio too short")

    phrase = _extract_unique_phrase(bio_text)
    if not phrase or len(phrase) < 10:
        return ModuleResult(skipped="bio_fingerprint: could not extract unique phrase")

    findings: list[Finding] = []
    seen_urls: set[str] = set()
    query = '"' + phrase + '"'

    try:
        rows, available = await serp_rows(client, query, timeout=10.0)
    except Exception:
        return ModuleResult(error="bio_fingerprint: search failed")

    if not available:
        return ModuleResult(error="bio_fingerprint: search backend unavailable")

    for row in (rows or [])[:10]:
        url = row[0] if isinstance(row, (tuple, list)) and row else ""
        title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
        snippet = row[2] if isinstance(row, (tuple, list)) and len(row) > 2 else ""
        if not url or url in seen_urls:
            continue
        # filter: ignore result from the same platform we seeded with
        if handle.lower() in url.lower():
            continue
        seen_urls.add(url)
        findings.append(Finding(
            kind="exposure",
            source="bio_fingerprint",
            title="Bio text match: " + str(title)[:100],
            url=url,
            snippet=("bio phrase found: " + phrase[:60] + " — " + str(snippet)[:80]),
            evidence="body_named",
            tier=2,
            data={"class": "exposure", "value": "Bio fingerprint: " + url[:120],
                  "field": "history"},
        ))

    return ModuleResult(findings=findings)
