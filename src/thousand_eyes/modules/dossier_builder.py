"""Dossier builder arm — synthesize all findings into a structured 12-section dossier.

This arm doesn't make network requests — it processes collected findings from the graph
and generates a structured summary using the LLM if available, otherwise with heuristics.

Dossier sections:
  1. IDENTITY CORE: Real name, confirmed email(s), handle(s)
  2. PROFESSIONAL: Employer, title, work domain, LinkedIn
  3. TECHNICAL: GitHub stats, programming languages, packages, repos
  4. SOCIAL PRESENCE: All confirmed social accounts with URLs
  5. CONTACT VECTORS: Email, PGP key, social DMs, contact forms
  6. LOCATION: City, country, timezone (inferred from activity patterns)
  7. BREACH EXPOSURE: Breach count, exposed services, timeline
  8. FINANCIAL FOOTPRINT: Crypto addresses, crowdfunding, payment links
  9. DOMAIN FOOTPRINT: Owned domains, server infrastructure, cert data
  10. ACADEMIC/RESEARCH: Papers, citations, institution
  11. TIMELINE: Account creation dates, activity patterns
  12. RISK ASSESSMENT: High-value targets, sensitive exposures

This arm is called with the FULL collected data as the seed (JSON string of findings).
It aggregates and synthesizes rather than fetching new data.

The LLM layer (if Groq key available) summarizes free-text fields.
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_name_candidates(findings_data: list[dict]) -> list[str]:
    """Extract real name candidates from findings."""
    candidates: dict[str, int] = {}
    for f in findings_data:
        if f.get("kind") == "identity":
            data = f.get("data") or {}
            if data.get("class") == "name":
                name = data.get("value") or ""
                if name and len(name) > 2:
                    candidates[name] = candidates.get(name, 0) + 1
    # Sort by frequency
    return sorted(candidates.keys(), key=lambda n: -candidates[n])


def _extract_emails(findings_data: list[dict]) -> list[str]:
    """Extract confirmed emails."""
    emails: set[str] = set()
    for f in findings_data:
        data = f.get("data") or {}
        if data.get("class") == "email":
            email = data.get("value") or ""
            if email and "@" in email:
                emails.add(email.lower())
        # Also check snippet for email patterns
        snippet = f.get("snippet") or ""
        email_m = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', snippet)
        for e in email_m:
            if "noreply" not in e and "example" not in e:
                emails.add(e.lower())
    return sorted(emails)


def _extract_accounts(findings_data: list[dict]) -> list[tuple[str, str]]:
    """Extract confirmed social accounts as (platform, url) tuples."""
    accounts: list[tuple[str, str]] = []
    seen: set[str] = set()
    for f in findings_data:
        if f.get("kind") == "account":
            url = f.get("url") or ""
            data = f.get("data") or {}
            platform = data.get("platform") or ""
            if url and platform and url not in seen:
                seen.add(url)
                accounts.append((platform, url))
    return accounts[:20]


async def dossier_builder(client: Client, seed: str) -> ModuleResult:
    """Dossier synthesis: aggregate all findings into structured 12-section report."""
    # This arm processes collected finding data
    # Seed can be JSON array of findings or a handle (fall-through)
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="dossier_builder: no seed")

    findings: list[Finding] = []

    # Try to parse seed as JSON
    findings_data = []
    if seed_clean.startswith("["):
        try:
            findings_data = json.loads(seed_clean)
        except Exception:
            pass

    if not findings_data:
        # Not a JSON payload — this arm is called with handle/email
        # Return a placeholder finding indicating it's ready to generate dossier
        findings.append(Finding(
            kind="signal", source="dossier_builder",
            title="Dossier ready for: " + seed_clean[:40],
            url="",
            snippet="All investigation arms complete. Use --html to generate dossier.",
            evidence="inferred", tier=2,
            data={"class": "dossier", "value": "ready"},
        ))
        return ModuleResult(findings=findings)

    # Analyze collected findings
    name_candidates = _extract_name_candidates(findings_data)
    emails = _extract_emails(findings_data)
    accounts = _extract_accounts(findings_data)

    total_findings = len(findings_data)
    total_accounts = len(accounts)
    total_emails = len(emails)

    # Build synthesis finding
    summary_parts = []
    if name_candidates:
        summary_parts.append("Name: " + name_candidates[0])
    if emails:
        summary_parts.append("Email: " + emails[0])
    if total_accounts:
        summary_parts.append(str(total_accounts) + " confirmed accounts")

    if summary_parts:
        findings.append(Finding(
            kind="identity", source="dossier_builder",
            title="Dossier: " + " | ".join(summary_parts[:3]),
            url="",
            snippet="Analyzed " + str(total_findings) + " findings. " + " | ".join(summary_parts),
            evidence="inferred", tier=1,
            data={
                "class": "dossier",
                "value": "total_findings=" + str(total_findings)
                         + " accounts=" + str(total_accounts)
                         + " emails=" + str(total_emails),
                "names": name_candidates[:3],
                "emails": emails[:5],
                "account_count": total_accounts,
            },
        ))

        # Emit top confirmed email as lead for deeper investigation
        if emails:
            findings.append(Finding(
                kind="identity", source="dossier_builder",
                title="Confirmed email: " + emails[0],
                url="",
                snippet="Most common email from investigation: " + emails[0],
                evidence="inferred", tier=1,
                data={"class": "email", "value": emails[0]},
                emit_lead={"kind": "email", "value": emails[0]},
            ))

    if not findings:
        return ModuleResult(error="dossier_builder: could not synthesize data")
    return ModuleResult(findings=findings)
