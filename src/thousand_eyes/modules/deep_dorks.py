"""Deep dorking engine — systematically hunts for the seed across document types,
paste sites, exposed configs, breach data mentions, CV/resume repos, and profile pages.

Hacker mindset: a leaked config file with the email is proof of access. A resume is proof
of employer. A paste with a password hash is a credential lead. These don't show up in
"site:instagram.com" dorks — they show up in filetype:sql, filetype:csv, intext: combos.

Each dork template focuses on one specific intel type, so matches are targeted, not noise.
The arm skips if no Brave Search API key or SearX URL is configured.
"""
from __future__ import annotations

import re
import time
from urllib.parse import urlparse

import os

from ..http import Client
from ..models import Finding, ModuleResult
from .search_arm import GATE, serp_rows

# ---------------------------------------------------------------------------
# Dork templates — {0} = seed (email or username)
# ---------------------------------------------------------------------------

# Email-seed dorks: documents, pastes, configs, HR data
EMAIL_DORKS: list[tuple[str, str, str]] = [
    # (template, intel-type, evidence-class)
    ('site:pastebin.com "{0}"',                          "paste",     "breach"),
    ('site:rentry.co "{0}"',                             "paste",     "breach"),
    ('site:justpaste.it "{0}"',                          "paste",     "breach"),
    ('site:hastebin.com "{0}"',                          "paste",     "breach"),
    ('filetype:pdf "{0}"',                               "document",  "exposure"),
    ('filetype:doc "{0}"',                               "document",  "exposure"),
    ('filetype:docx "{0}"',                              "document",  "exposure"),
    ('filetype:csv "{0}"',                               "data",      "breach"),
    ('filetype:sql "{0}"',                               "data",      "breach"),
    ('filetype:log "{0}"',                               "data",      "breach"),
    ('filetype:txt "{0}"',                               "data",      "breach"),
    ('site:github.com "{0}"',                            "code",      "exposure"),
    ('site:gitlab.com "{0}"',                            "code",      "exposure"),
    ('site:gist.github.com "{0}"',                       "code",      "exposure"),
    ('{0} resume filetype:pdf',                          "resume",    "exposure"),
    ('{0} CV filetype:pdf',                              "resume",    "exposure"),
    ('"mailto:{0}"',                                     "web",       "exposure"),
    ('"{0}" password OR passwd OR hash',                 "cred",      "breach"),
    ('"{0}" "phone" OR "mobile" OR "address"',           "pii",       "exposure"),
    ('"{0}" site:linkedin.com',                          "social",    "exposure"),
    ('"{0}" site:facebook.com',                          "social",    "exposure"),
    ('"{0}" inurl:profile',                              "profile",   "exposure"),
    ('"{0}" inurl:about',                                "profile",   "exposure"),
    ('{0} site:scribd.com',                              "document",  "exposure"),
    ('{0} site:issuu.com',                               "document",  "exposure"),
    ('{0} site:slideshare.net',                          "document",  "exposure"),
]

# Handle-seed dorks: profile pages, mentions, tech forums, gaming
HANDLE_DORKS: list[tuple[str, str, str]] = [
    ('site:pastebin.com "{0}"',                          "paste",     "breach"),
    ('site:rentry.co "{0}"',                             "paste",     "breach"),
    ('"author:{0}"',                                     "code",      "exposure"),
    ('"username:{0}"',                                   "profile",   "exposure"),
    ('"@{0}" site:twitter.com OR site:x.com',            "social",    "exposure"),
    ('"{0}" site:reddit.com',                            "social",    "exposure"),
    ('"{0}" site:hackernews.com OR site:news.ycombinator.com', "social", "exposure"),
    ('"{0}" site:github.com',                            "code",      "exposure"),
    ('"{0}" site:stackoverflow.com',                     "tech",      "exposure"),
    ('"{0}" site:dev.to',                                "tech",      "exposure"),
    ('"{0}" site:medium.com',                            "blog",      "exposure"),
    ('"{0}" site:about.me',                              "profile",   "exposure"),
    ('"{0}" filetype:pdf',                               "document",  "exposure"),
    ('"{0}" password OR passwd',                         "cred",      "breach"),
    ('"discord.gg" "{0}"',                               "social",    "exposure"),
    ('"steam.com" "{0}"',                                "gaming",    "exposure"),
    ('"{0}" site:twitch.tv',                             "gaming",    "exposure"),
    ('"{0}" site:itch.io',                               "gaming",    "exposure"),
    ('"{0}" site:keybase.io',                            "identity",  "exposure"),
    ('"{0}" site:gravatar.com',                          "identity",  "exposure"),
    ('"{0}" "born" OR "birthday" OR "age"',              "pii",       "exposure"),
    ('"{0}" "location" OR "city" OR "lives in"',         "geo",       "exposure"),
    ('"{0}" "employer" OR "works at" OR "working at"',   "work",      "exposure"),
    ('"{0}" site:linkedin.com/in/',                      "work",      "exposure"),
]


def _classify_field(intel_type: str, evidence_class: str) -> tuple[str, str]:
    """(field, evidence) for a dork result."""
    if evidence_class == "breach":
        return "paste_mention", "body_named"
    if intel_type == "resume":
        return "occupation", "body_named"
    if intel_type == "pii":
        return "history", "body_named"
    if intel_type == "geo":
        return "location", "body_named"
    if intel_type == "work":
        return "employer", "body_named"
    if intel_type == "identity":
        return "account", "body_named"
    return "history", "body_named"


async def deep_dorks(client: Client, seed: str) -> ModuleResult:
    """Deep dork sweep for email or handle seeds."""
    if not GATE:
        return ModuleResult(skipped="deep_dorks: search disabled by TE_NO_SEARCH=1")
    is_email = "@" in seed
    templates = EMAIL_DORKS if is_email else HANDLE_DORKS

    findings: list[Finding] = []
    errors: list[str] = []
    stop = time.monotonic() + 90.0  # generous budget; many queries
    seen_urls: set[str] = set()

    for tpl, intel_type, evidence_class in templates:
        if time.monotonic() >= stop:
            break
        query = tpl.format(seed)
        try:
            rows, available = await serp_rows(client, query, timeout=8.0)
        except Exception as exc:
            errors.append(str(exc)[:60])
            continue
        if not available:
            continue
        for row in (rows or [])[:5]:
            url = row[0] if isinstance(row, (tuple, list)) and row else ""
            title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
            snippet = row[2] if isinstance(row, (tuple, list)) and len(row) > 2 else ""
            if not url or url in seen_urls:
                continue
            # filter: the page must actually contain the seed
            if seed.lower() not in str(title + " " + snippet).lower():
                continue
            seen_urls.add(url)
            field, evidence = _classify_field(intel_type, evidence_class)
            findings.append(Finding(
                kind="exposure",
                source="deep_dorks",
                title=str(title)[:120],
                url=url,
                snippet=("dork[%s]: %s" % (intel_type, query))[:200],
                evidence=evidence,
                tier=3,
                data={
                    "class": evidence_class,
                    "value": str(title)[:120],
                    "dork_type": intel_type,
                    "field": field,
                },
            ))

    if not findings and errors:
        return ModuleResult(error="deep_dorks: " + "; ".join(errors[:3]))
    return ModuleResult(findings=findings, error="; ".join(errors[:3]) if errors else None)
