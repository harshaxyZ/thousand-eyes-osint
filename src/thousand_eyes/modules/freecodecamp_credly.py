"""freeCodeCamp + Credly/Acclaim + Pluralsight — certification OSINT.

Professional certifications reveal career trajectory and confirm identity:
  1. freeCodeCamp public API (fully open, no auth):
     GET https://api.freecodecamp.org/api/users/get-public-profile?username={handle}
     Returns: name, completedChallenges, earned certifications, github link
     Certifications = career timeline (when they learned what)
  2. Credly/Acclaim badge profile (open API):
     GET https://api.credly.com/v1/users/{handle}/badges
     Returns: badge_name, issuer, issued_at, expires_at, metadata
     Issuer = verified employer (AWS: "Amazon Web Services")
     → Certificates confirm employment/education claims
  3. Pluralsight skill IQ profile:
     Scrape https://app.pluralsight.com/profile/{handle}
     IQ score + skill areas + completed courses
  4. Linux Foundation (open badges):
     https://openprofile.dev/profile/{handle}

The freeCodeCamp API is especially powerful:
  - Openly returns GitHub username explicitly
  - Certification dates = when they were learning
  - Challenge solutions reveal coding style fingerprint
"""
from __future__ import annotations

import re
from datetime import datetime

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def freecodecamp_credly(client: Client, seed: str) -> ModuleResult:
    """freeCodeCamp + Credly certification OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="freecodecamp_credly: no handle")

    findings: list[Finding] = []

    # 1. freeCodeCamp public API
    try:
        fcc_data = await client.get_json(
            "https://api.freecodecamp.org/api/users/get-public-profile",
            params={"username": handle},
            timeout=5.0,
        )
        if isinstance(fcc_data, dict):
            entities = fcc_data.get("entities") or {}
            user_data = entities.get("user") or {}
            # User data is keyed by username
            user = user_data.get(handle, {}) or list(user_data.values())[0] if user_data else {}

            if isinstance(user, dict) and user.get("username"):
                name = user.get("name") or ""
                github = user.get("githubProfile") or ""
                certifications = []

                # Extract earned certifications
                cert_map = {
                    "isRespWebDesignCert": "Responsive Web Design",
                    "is2018DataVisCert": "Data Visualization",
                    "isFrontEndLibsCert": "Front End Libraries",
                    "isJsAlgoDataStructCert": "JavaScript Algorithms",
                    "isApisMicroservicesCert": "APIs and Microservices",
                    "isQaCertV7": "Quality Assurance",
                    "isSciCompPyCertV7": "Scientific Computing with Python",
                    "isDataAnalysisPyCertV7": "Data Analysis with Python",
                    "isMachineLearningPyCertV7": "Machine Learning with Python",
                    "isRelationalDatabaseCertV8": "Relational Database",
                    "isCollegeAlgebraPyCertV8": "College Algebra with Python",
                }
                for key, cert_name in cert_map.items():
                    if user.get(key):
                        certifications.append(cert_name)

                findings.append(Finding(
                    kind="account", source="freecodecamp_credly",
                    title="freeCodeCamp: @" + handle + (" (" + name + ")" if name else "")
                          + (" — " + str(len(certifications)) + " certs" if certifications else ""),
                    url="https://www.freecodecamp.org/" + handle,
                    snippet="fCC user=" + handle + " certs=" + str(len(certifications)),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "freecodecamp"},
                ))

                if name and name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="freecodecamp_credly",
                        title="freeCodeCamp name: " + name,
                        url="https://www.freecodecamp.org/" + handle,
                        snippet="fCC real name=" + name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": name},
                    ))

                if github:
                    gh_handle = github.rstrip("/").split("/")[-1]
                    if gh_handle:
                        findings.append(Finding(
                            kind="signal", source="freecodecamp_credly",
                            title="freeCodeCamp → GitHub: " + gh_handle,
                            url="https://github.com/" + gh_handle,
                            snippet="fCC explicit GitHub: " + gh_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "github",
                                  "value": gh_handle},
                        ))

                if certifications:
                    findings.append(Finding(
                        kind="signal", source="freecodecamp_credly",
                        title="fCC certifications: " + ", ".join(certifications[:3]),
                        url="https://www.freecodecamp.org/" + handle,
                        snippet="freeCodeCamp earned: " + ", ".join(certifications),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": str(len(certifications)) + " fCC certifications",
                              "field": "tech_stack"},
                    ))
    except Exception:
        pass

    # 2. Credly badge profile
    try:
        credly_data = await client.get_json(
            "https://api.credly.com/v1/users/" + handle + "/badges",
            params={"page": "1", "page_size": "10", "sort": "-state_updated_at"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(credly_data, dict):
            badges = credly_data.get("data") or []
            if badges:
                issuers: list[str] = []
                badge_names: list[str] = []
                for badge in badges[:5]:
                    badge_name = (badge.get("badge_template") or {}).get("name") or ""
                    issuer = (badge.get("issuer") or {}).get("summary") or ""
                    issued_at = badge.get("issued_at") or ""
                    if badge_name:
                        badge_names.append(badge_name)
                    if issuer and issuer not in issuers:
                        issuers.append(issuer)

                findings.append(Finding(
                    kind="signal", source="freecodecamp_credly",
                    title="Credly: " + str(len(badges)) + " badges from "
                          + ", ".join(issuers[:2]),
                    url="https://www.credly.com/users/" + handle + "/badges",
                    snippet="Credly badges: " + ", ".join(badge_names[:3])
                            + " issuers=" + ", ".join(issuers[:3]),
                    evidence="profile_page", tier=1,
                    data={"class": "metric",
                          "value": str(len(badges)) + " verified certs",
                          "field": "tech_stack"},
                ))
                # Major cert issuers = employer verification
                major_issuers = [i for i in issuers if any(
                    x in i for x in ["Amazon", "Google", "Microsoft", "Red Hat",
                                     "CompTIA", "Cisco", "Oracle", "Meta"]
                )]
                for issuer in major_issuers[:2]:
                    findings.append(Finding(
                        kind="identity", source="freecodecamp_credly",
                        title="Credly cert from: " + issuer,
                        url="https://www.credly.com/users/" + handle + "/badges",
                        snippet="Professional certification from: " + issuer,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": issuer},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="freecodecamp_credly: not found on freeCodeCamp or Credly")
    return ModuleResult(findings=findings)
