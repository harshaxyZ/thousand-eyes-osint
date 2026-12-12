"""Flickr intelligence — photo sharing profile.

Sources:
  1. flickr.com/people/{handle}/ — og:title: "Name | Flickr" → real name
     og:description → location bio
  2. Flickr REST API (keyless public): flickr.urls.lookupUser → nsid
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str, prop: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']' + re.escape(prop) + r'["\'][^>]+content=["\']([^"\']{1,250})["\']',
        html, re.IGNORECASE)
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']{1,250})["\'][^>]+property=["\']' + re.escape(prop) + r'["\']',
            html, re.IGNORECASE)
    return m.group(1).strip() if m else ""


async def flickr_intel(client: Client, seed: str) -> ModuleResult:
    """Flickr: profile page og:title (real name) + keyless API nsid lookup."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="flickr_intel: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.flickr.com/people/" + handle + "/"

    # 1. Flickr public profile page
    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 404:
            return ModuleResult(error="flickr_intel: @" + handle + " not found")

        if resp.status_code == 200:
            html = resp.text
            og_title = _og(html, "og:title")
            og_desc = _og(html, "og:description")

            real_name = re.sub(r'\s*\|\s*Flickr\s*$', '', og_title, flags=re.IGNORECASE).strip()
            if real_name.lower() == handle.lower() or "flickr" in real_name.lower():
                real_name = ""

            bio = og_desc[:120] if og_desc else ""

            if real_name:
                snippet_parts = ["name=" + real_name]
                if bio:
                    snippet_parts.append("bio=" + bio[:60])

                findings.append(Finding(
                    kind="identity", source="flickr_intel",
                    title="Flickr: @" + handle + " → " + real_name,
                    url=profile_url,
                    snippet="Flickr: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flickr",
                          "value": handle, "real_name": real_name, "bio": bio},
                ))
            else:
                findings.append(Finding(
                    kind="account", source="flickr_intel",
                    title="Flickr: @" + handle + " — account exists",
                    url=profile_url,
                    snippet="Flickr account @" + handle + " found",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "flickr", "value": handle},
                ))
    except Exception:
        pass

    # 2. Flickr keyless REST API — resolve user nsid from URL
    if not any(f.kind == "identity" for f in findings):
        try:
            api_resp = await client.get(
                "https://api.flickr.com/services/rest/",
                params={
                    "method": "flickr.urls.lookupUser",
                    "url": "https://www.flickr.com/people/" + handle,
                    "format": "json",
                    "nojsoncallback": "1",
                },
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if api_resp.status_code == 200:
                data = api_resp.json()
                user = data.get("user") or {}
                nsid = str(user.get("id") or "").strip()
                username_obj = user.get("username") or {}
                username = str(username_obj.get("_content") or "").strip()
                if nsid:
                    findings.append(Finding(
                        kind="account", source="flickr_intel",
                        title="Flickr API: " + (username or handle) + " (nsid=" + nsid + ")",
                        url=profile_url,
                        snippet="Flickr: nsid=" + nsid + " username=" + username,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "flickr",
                              "value": handle, "nsid": nsid, "username": username},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="flickr_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
