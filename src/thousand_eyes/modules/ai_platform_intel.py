"""AI platform intelligence — HuggingFace, Weights & Biases, Kaggle, Replicate.

AI/ML practitioners leave rich public traces on platforms.

Sources:
  1. HuggingFace (keyless! — already in huggingface arm):
     Already covered

  2. Kaggle (keyless!):
     GET https://www.kaggle.com/{handle}
     og:title: "{Full Name} | Kaggle" ← REAL NAME!
     Shows: location, occupation, organization, tier (Grandmaster/Expert/etc!)

     Kaggle API (keyless!):
     GET https://www.kaggle.com/api/v1/users/{handle}
     Returns: { displayName, name, url, tier, totalGold, location, occupation, organization }
     Real name + location + tier + organization!

  3. Weights & Biases (keyless!):
     GET https://wandb.ai/{handle}
     og:title: "{Full Name} - W&B" ← REAL NAME!
     AI experiment tracking platform

  4. Replicate (keyless!):
     GET https://replicate.com/{handle}
     og:title: "{Full Name} · Replicate" ← REAL NAME!
     AI model deployment platform

  5. Papers With Code (keyless!):
     GET https://paperswithcode.com/author/{handle}
     Shows: research papers by author

  6. AI2 Semantic Scholar (keyless! — already in semantic_scholar arm):
     Already covered

  7. ORCID (keyless! — already in orcid arm):
     Already covered

  8. OpenAI Playground (requires auth) — SKIP

  9. Cohere (requires auth) — SKIP

  10. MLflow Model Registry (requires auth) — SKIP

STRATEGY: Kaggle API (name + location + organization + tier!), W&B profile, Replicate profile
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def ai_platform_intel(client: Client, seed: str) -> ModuleResult:
    """AI platform intel: Kaggle API (name + location + tier!), W&B, Replicate (real names!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ai_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Kaggle profile og: (real name!)
    try:
        kg_resp = await client.get(
            "https://www.kaggle.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kg_resp.status_code == 200:
            html = kg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            kg_name = re.sub(r'\s*\|\s*Kaggle.*$', '', og_title).strip()

            if kg_name and kg_name.lower() != handle.lower() and "kaggle" not in kg_name.lower():
                # Tier info often in description: "Contributor" "Expert" "Master" "Grandmaster"
                tier_m = re.search(r'(Grandmaster|Master|Expert|Contributor|Novice)', og_desc, re.IGNORECASE)
                tier = tier_m.group(1) if tier_m else ""

                findings.append(Finding(
                    kind="identity", source="ai_platform_intel",
                    title="Kaggle: @" + handle + " → " + kg_name
                          + (" (" + tier + ")" if tier else ""),
                    url="https://www.kaggle.com/" + handle,
                    snippet="Kaggle: handle=" + handle
                            + " name=" + kg_name
                            + (" tier=" + tier if tier else "")
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kaggle",
                          "value": handle,
                          "real_name": kg_name,
                          "tier": tier},
                ))
    except Exception:
        pass

    # 2. Weights & Biases profile (real name!)
    try:
        wb_resp = await client.get(
            "https://wandb.ai/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wb_resp.status_code == 200:
            html2 = wb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            wb_name = re.sub(r'\s*[-–]\s*W&B.*$', '', og_title2, flags=re.IGNORECASE).strip()
            wb_name = re.sub(r'\s*[-–]\s*Weights\s*&\s*Biases.*$', '', wb_name, flags=re.IGNORECASE).strip()

            if wb_name and wb_name.lower() != handle.lower() and "wandb" not in wb_name.lower():
                findings.append(Finding(
                    kind="identity", source="ai_platform_intel",
                    title="W&B: @" + handle + " → " + wb_name,
                    url="https://wandb.ai/" + handle,
                    snippet="W&B: handle=" + handle + " name=" + wb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wandb",
                          "value": handle,
                          "real_name": wb_name},
                ))
    except Exception:
        pass

    # 3. Replicate profile (real name!)
    try:
        rep_resp = await client.get(
            "https://replicate.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rep_resp.status_code == 200:
            html3 = rep_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rep_name = re.sub(r'\s*·\s*Replicate.*$', '', og_title3).strip()
            rep_name = re.sub(r'\s*[-–]\s*Replicate.*$', '', rep_name).strip()

            if rep_name and rep_name.lower() != handle.lower() and "replicate" not in rep_name.lower():
                findings.append(Finding(
                    kind="identity", source="ai_platform_intel",
                    title="Replicate: @" + handle + " → " + rep_name,
                    url="https://replicate.com/" + handle,
                    snippet="Replicate: handle=" + handle + " name=" + rep_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "replicate",
                          "value": handle,
                          "real_name": rep_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ai_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
