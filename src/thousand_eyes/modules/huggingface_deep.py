"""HuggingFace deep profile OSINT — AI/ML researcher identity.

HuggingFace has an open API for public profiles:
  - Full name, bio, company, website, Twitter, GitHub
  - Models created: model names, tasks, downloads
  - Datasets published
  - Spaces (apps): deployed AI demos
  - Organizations joined (org name → employer)
  - Papers linked

HuggingFace users are:
  - ML researchers (cutting edge AI)
  - Data scientists
  - AI engineers at top companies (Google, Meta, OpenAI, etc.)
  - PhD students

The 'fullname' and 'company' fields are explicitly set.
Twitter/GitHub are explicitly linked accounts.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_HF = "https://huggingface.co"
_HF_API = "https://huggingface.co/api"


async def huggingface_deep(client: Client, seed: str) -> ModuleResult:
    """Deep HuggingFace ML community OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="huggingface_deep: no handle")

    findings: list[Finding] = []
    profile_url = _HF + "/" + handle

    try:
        user_data = await client.get_json(
            _HF_API + "/users/" + handle,
            timeout=5.0,
        )
        if not isinstance(user_data, dict) or user_data.get("error"):
            return ModuleResult(error="huggingface_deep: not found on HuggingFace")

        full_name = user_data.get("fullname") or ""
        bio = user_data.get("details") or ""
        company = user_data.get("company") or ""
        website = user_data.get("websiteUrl") or ""
        twitter = user_data.get("twitterUsername") or ""
        github = user_data.get("githubUrl") or ""  # may be full URL
        avatar = user_data.get("avatarUrl") or ""
        is_pro = user_data.get("isPro") or False
        num_models = user_data.get("numModels") or 0
        num_datasets = user_data.get("numDatasets") or 0
        num_spaces = user_data.get("numSpaces") or 0
        orgs = user_data.get("orgs") or []

        findings.append(Finding(
            kind="account", source="huggingface_deep",
            title="HuggingFace: " + (full_name or handle)
                  + (" [Pro]" if is_pro else ""),
            url=profile_url,
            snippet="name=" + full_name + " models=" + str(num_models)
                    + " company=" + (company or ""),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "huggingface"},
        ))

        if full_name and full_name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="huggingface_deep",
                title="HuggingFace name: " + full_name,
                url=profile_url,
                snippet="HuggingFace fullname=" + full_name,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": full_name},
            ))

        if company:
            findings.append(Finding(
                kind="identity", source="huggingface_deep",
                title="HuggingFace company: " + company[:60],
                url=profile_url,
                snippet="company=" + company,
                evidence="profile_page", tier=1,
                data={"class": "employer", "value": company},
            ))

        if bio:
            findings.append(Finding(
                kind="identity", source="huggingface_deep",
                title="HuggingFace bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="huggingface_deep",
                title="HuggingFace website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if twitter:
            findings.append(Finding(
                kind="signal", source="huggingface_deep",
                title="HuggingFace → Twitter: @" + twitter,
                url="https://twitter.com/" + twitter,
                snippet="HuggingFace explicit Twitter: @" + twitter,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "twitter", "value": twitter},
            ))

        if github:
            # github might be full URL or just handle
            gh_handle = github.rstrip("/").split("/")[-1] if "/" in github else github
            if gh_handle:
                findings.append(Finding(
                    kind="signal", source="huggingface_deep",
                    title="HuggingFace → GitHub: @" + gh_handle,
                    url="https://github.com/" + gh_handle,
                    snippet="HuggingFace explicit GitHub: @" + gh_handle,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "github", "value": gh_handle},
                ))

        # Organizations
        for org in (orgs or [])[:3]:
            org_name = org.get("name") or org.get("id") or ""
            org_full = org.get("fullname") or ""
            if org_name:
                findings.append(Finding(
                    kind="signal", source="huggingface_deep",
                    title="HuggingFace org: " + (org_full or org_name),
                    url=_HF + "/" + org_name,
                    snippet="HuggingFace org membership: " + (org_full or org_name),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": org_full or org_name},
                ))

        if num_models > 0:
            findings.append(Finding(
                kind="signal", source="huggingface_deep",
                title="HuggingFace: " + str(num_models) + " models + " + str(num_spaces) + " Spaces",
                url=profile_url + "?sort=trending",
                snippet="ML output: " + str(num_models) + " models, " + str(num_datasets)
                        + " datasets, " + str(num_spaces) + " spaces",
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": str(num_models) + " HF models",
                      "field": "tech_stack"},
            ))

    except Exception as exc:
        return ModuleResult(error="huggingface_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="huggingface_deep: no data for @" + handle)
    return ModuleResult(findings=findings)
