"""TripAdvisor member profile OSINT — real name, location, review count.

TripAdvisor public member profiles at tripadvisor.com/members/{handle} expose:
  - og:title: "TripAdvisor Profile - {Name}" or "{Name} | TripAdvisor"
  - Review count, photo count, helpful vote count
  - Location (home city/country)
  - Member since date
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def tripadvisor_intel(client: Client, seed: str) -> ModuleResult:
    """TripAdvisor member profile: real name, location, review count."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tripadvisor_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://www.tripadvisor.com/members/{handle}"

    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        if resp.status_code == 200:
            html = resp.text

            # og:title: "TripAdvisor Profile - {Name}" or "{Name} | TripAdvisor"
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            name = ""
            # Pattern 1: "TripAdvisor Profile - {Name}"
            ta_m = re.match(r'TripAdvisor\s+Profile\s*[-–]\s*(.+)$', og_title, re.IGNORECASE)
            if ta_m:
                name = ta_m.group(1).strip()
            else:
                # Pattern 2: "{Name} | TripAdvisor"
                name = re.sub(r'\s*\|\s*TripAdvisor\s*$', '', og_title, flags=re.IGNORECASE).strip()
                if "tripadvisor" in name.lower():
                    name = ""

            # og:description for additional context
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if name and len(name) > 1:
                findings.append(Finding(
                    kind="account", source="tripadvisor_intel",
                    title=f"TripAdvisor: @{handle} → {name}",
                    url=profile_url,
                    snippet=f"TripAdvisor: name={name}" + (f" | {og_desc[:60]}" if og_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "tripadvisor", "value": handle, "real_name": name},
                ))

                if name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="tripadvisor_intel",
                        title=f"TripAdvisor real name: {name}",
                        url=profile_url,
                        snippet=f"TripAdvisor og:title real name: {name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "value": name},
                    ))

            # Location
            loc_m = re.search(r'"hometown"[^>]*>[^<]*<[^>]*>([^<]+)', html, re.IGNORECASE)
            if not loc_m:
                loc_m = re.search(r'class="[^"]*hometown[^"]*"[^>]*>[^<]*<[^>]*>([^<]+)', html, re.IGNORECASE)
            if not loc_m:
                loc_m = re.search(r'"location"\s*:\s*"([^"]+)"', html)
            if loc_m:
                location = loc_m.group(1).strip()
                if location and len(location) > 1 and "tripadvisor" not in location.lower():
                    findings.append(Finding(
                        kind="identity", source="tripadvisor_intel",
                        title=f"TripAdvisor location: {location}",
                        url=profile_url,
                        snippet=f"TripAdvisor member hometown={location}",
                        evidence="page_check", tier=2,
                        data={"class": "geo", "value": location},
                    ))

            # Review count
            reviews_m = re.search(r'(\d+)\s+(?:Reviews?|Contributions?)', html, re.IGNORECASE)
            if reviews_m:
                review_count = reviews_m.group(1)
                findings.append(Finding(
                    kind="signal", source="tripadvisor_intel",
                    title=f"TripAdvisor reviews: {review_count}",
                    url=profile_url,
                    snippet=f"TripAdvisor contributions={review_count}",
                    evidence="page_check", tier=3,
                    data={"class": "metric", "value": f"reviews={review_count}"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"tripadvisor_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
