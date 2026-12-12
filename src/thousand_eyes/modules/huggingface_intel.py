"""HuggingFace OSINT — profile page + keyless APIs.

HIGH SIGNAL for AI researchers and ML practitioners.

Exposes via public APIs (no key):
  - User API: fullname, name, followers, following, orgs
  - Models API: list of published models with downloads/likes
  - Datasets API: published datasets count
  - Profile page og:title for confirmation

No API key required.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def huggingface_intel(client: Client, seed: str) -> ModuleResult:
    """HuggingFace profile + models + datasets: AI researcher identification."""
    handle = seed.strip().lstrip("@").split("/")[0]
    if not handle:
        return ModuleResult(skipped="huggingface_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://huggingface.co/{handle}"

    # 1. HuggingFace user API (keyless)
    try:
        api_resp = await client.get(
            f"https://huggingface.co/api/users/{handle}",
            headers={"Accept": "application/json"},
        )
        if api_resp.status_code == 200:
            data = api_resp.json() or {}
            full_name = (data.get("fullname") or "").strip()
            user_name = (data.get("name") or handle).strip()
            followers = data.get("numFollowers") or 0
            following = data.get("numFollowing") or 0
            is_org = data.get("type") == "org"

            findings.append(Finding(
                kind="account", source="huggingface_intel",
                title=f"HuggingFace: {user_name}" + (f" ({full_name})" if full_name and full_name != user_name else ""),
                url=profile_url,
                snippet=f"followers={followers} following={following}",
                evidence="handle_only", tier=2,
                data={"class": "account", "platform": "huggingface", "value": handle},
            ))

            if full_name and full_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="huggingface_intel",
                    title=f"HuggingFace real name: {full_name}",
                    url=profile_url,
                    snippet=f"HuggingFace API: fullname={full_name}",
                    evidence="body_named", tier=1,
                    data={"class": "name", "value": full_name, "platform": "huggingface"},
                ))

            if followers > 0:
                findings.append(Finding(
                    kind="signal", source="huggingface_intel",
                    title=f"HuggingFace followers: {followers:,}",
                    url=profile_url,
                    snippet=f"HuggingFace: {followers} followers",
                    evidence="handle_only", tier=3,
                    data={"class": "metric", "value": f"followers={followers}", "platform": "huggingface"},
                ))
    except Exception:
        pass

    # 2. HuggingFace models by this author
    try:
        models_resp = await client.get(
            f"https://huggingface.co/api/models",
            params={"author": handle, "limit": "5"},
            headers={"Accept": "application/json"},
        )
        if models_resp.status_code == 200:
            models = models_resp.json() or []
            if isinstance(models, list) and models:
                model_names = [m.get("modelId") or m.get("id") or "" for m in models[:5]]
                model_names = [n for n in model_names if n]
                findings.append(Finding(
                    kind="signal", source="huggingface_intel",
                    title=f"HuggingFace models: {len(models)} published",
                    url=f"https://huggingface.co/{handle}?type=model",
                    snippet="Models: " + ", ".join(model_names[:3]),
                    evidence="handle_only", tier=2,
                    data={
                        "class": "metric",
                        "value": f"model_count={len(models)}",
                        "platform": "huggingface",
                        "models": model_names[:5],
                    },
                ))
    except Exception:
        pass

    # 3. HuggingFace datasets by this author
    try:
        ds_resp = await client.get(
            f"https://huggingface.co/api/datasets",
            params={"author": handle, "limit": "3"},
            headers={"Accept": "application/json"},
        )
        if ds_resp.status_code == 200:
            datasets = ds_resp.json() or []
            if isinstance(datasets, list) and datasets:
                findings.append(Finding(
                    kind="signal", source="huggingface_intel",
                    title=f"HuggingFace datasets: {len(datasets)} published",
                    url=f"https://huggingface.co/{handle}?type=dataset",
                    snippet=f"Datasets published on HuggingFace by @{handle}",
                    evidence="handle_only", tier=2,
                    data={"class": "metric", "value": f"dataset_count={len(datasets)}", "platform": "huggingface"},
                ))
    except Exception:
        pass

    # 4. Profile page og:title for name confirmation
    if not any(f.data.get("class") == "name" for f in findings):
        try:
            page_resp = await client.get(
                profile_url,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if page_resp.status_code == 200:
                html = page_resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    og = m.group(1).strip()
                    # Format: "Name (handle) - Hugging Face"
                    name_part = re.sub(r'\s*[-–]\s*Hugging Face.*$', '', og, flags=re.IGNORECASE).strip()
                    # Strip the handle in parens if present
                    name_part = re.sub(r'\s*\([^)]+\)\s*$', '', name_part).strip()
                    if name_part and name_part.lower() not in (handle.lower(), "hugging face"):
                        findings.append(Finding(
                            kind="identity", source="huggingface_intel",
                            title=f"HuggingFace name: {name_part}",
                            url=profile_url,
                            snippet=f"HuggingFace og:title → {name_part}",
                            evidence="body_named", tier=1,
                            data={"class": "name", "value": name_part, "platform": "huggingface"},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"huggingface_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
