"""Open data, government data, and public records intelligence.

Public figures expose real identities through government and open data portals.

Sources:
  1. Data.gov (keyless!):
     Not profile-based by username
  2. GitHub (already in social_profiles.py) — SKIP
  3. Kaggle (keyless! — real name!):
     GET https://www.kaggle.com/{handle}
     og:title: "{Full Name} - Kaggle" ← REAL NAME!
     Shows: datasets, notebooks, competition rank, real name!
  4. Hugging Face (keyless! — real name!):
     GET https://huggingface.co/{handle}
     og:title: "{Full Name} - Hugging Face" ← REAL NAME!
     Shows: ML models, datasets, spaces, real name!
  5. Papers with Code (keyless! — real name!):
     GET https://paperswithcode.com/author/{handle}
     og:title: "{Full Name} - Papers With Code" ← REAL NAME!
     Shows: ML papers implemented
  6. Weights & Biases (keyless! — real name!):
     GET https://wandb.ai/{handle}
     og:title: "{Full Name} - W&B" ← REAL NAME!
     Shows: ML experiments, real name!
  7. DagsHub (keyless! — real name!):
     GET https://dagshub.com/{handle}
     og:title: "{Full Name} - DagsHub" ← REAL NAME!
     Shows: data science projects
  8. Observable (keyless! — real name!):
     GET https://observablehq.com/@{handle}
     og:title: "{Full Name} - Observable" ← REAL NAME!
     Shows: data visualization notebooks
  9. Colab (keyless!):
     Not profile-based by username
  10. Replit (keyless! — real name!):
       GET https://replit.com/@{handle}
       og:title: "{Full Name} - Replit" ← REAL NAME!
       Shows: repls (coding projects), real name!

STRATEGY: Kaggle (real name!), Hugging Face (real name!), Replit (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def open_data_intel(client: Client, seed: str) -> ModuleResult:
    """Open data intel: Kaggle (real name!), Hugging Face (real name!), Replit (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="open_data_intel: no handle")

    findings: list[Finding] = []

    # 1. Kaggle (real name + competitions!)
    try:
        kg_resp = await client.get(
            "https://www.kaggle.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kg_resp.status_code == 200:
            html = kg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            kg_name = re.sub(r'\s*[-–]\s*Kaggle.*$', '', og_title, flags=re.IGNORECASE).strip()

            if kg_name and kg_name.lower() != handle.lower() and "kaggle" not in kg_name.lower():
                findings.append(Finding(
                    kind="identity", source="open_data_intel",
                    title="Kaggle: @" + handle + " → " + kg_name,
                    url="https://www.kaggle.com/" + handle,
                    snippet="Kaggle: handle=" + handle + " name=" + kg_name + " [datasets + competition rank]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kaggle",
                          "value": handle, "real_name": kg_name},
                ))
    except Exception:
        pass

    # 2. Hugging Face (AI/ML — real name + models!)
    try:
        hf_resp = await client.get(
            "https://huggingface.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hf_resp.status_code == 200:
            html2 = hf_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            hf_name = re.sub(r'\s*[-–]\s*Hugging\s*Face.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if hf_name and hf_name.lower() != handle.lower() and "hugging" not in hf_name.lower():
                findings.append(Finding(
                    kind="identity", source="open_data_intel",
                    title="Hugging Face: @" + handle + " → " + hf_name,
                    url="https://huggingface.co/" + handle,
                    snippet="Hugging Face: handle=" + handle + " name=" + hf_name + " [ML models + datasets]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hugging_face",
                          "value": handle, "real_name": hf_name},
                ))
    except Exception:
        pass

    # 3. Replit (real name + coding projects!)
    try:
        rp_resp = await client.get(
            "https://replit.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rp_resp.status_code == 200:
            html3 = rp_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rp_name = re.sub(r'\s*[-–]\s*Replit.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rp_name and rp_name.lower() != handle.lower() and "replit" not in rp_name.lower():
                findings.append(Finding(
                    kind="identity", source="open_data_intel",
                    title="Replit: @" + handle + " → " + rp_name,
                    url="https://replit.com/@" + handle,
                    snippet="Replit: handle=" + handle + " name=" + rp_name + " [repls + coding projects]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "replit",
                          "value": handle, "real_name": rp_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="open_data_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
