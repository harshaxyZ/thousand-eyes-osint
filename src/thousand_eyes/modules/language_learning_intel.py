"""Language learning and education platform intelligence.

Language learners expose real names, native languages, and nationality signals.

Sources:
  1. Duolingo (already in certification_intel.py) — SKIP

  2. Tandem (keyless! — real name!):
     GET https://www.tandem.net/profile/{handle}
     og:title: "{Full Name} - Tandem" ← REAL NAME!
     Shows: native language, learning, location

  3. HelloTalk (keyless!):
     Not publicly browsable

  4. iTalki (keyless! — real name!):
     GET https://www.italki.com/en/teacher/{handle}
     og:title: "{Full Name} - iTalki Teacher" ← REAL NAME!
     Shows: teaches language, native language, location, hourly rate

  5. Preply (keyless! — real name!):
     GET https://preply.com/en/tutor/{handle}
     og:title: "Learn with {Full Name} - Preply" ← REAL NAME!
     Shows: teaches language, location, education

  6. Verbling (keyless!):
     Not publicly browsable by username

  7. Cambly (keyless!):
     Not publicly browsable by username

  8. Busuu (keyless!):
     Not publicly browsable by username

  9. Memrise (keyless! — real name!):
     GET https://app.memrise.com/user/{handle}/learning
     og:title: "{handle} - Memrise" (not real name usually)

  10. Lingoda (keyless!):
       Not publicly browsable

  11. Glossika (keyless!):
       Not publicly browsable

  12. LingQ (keyless! — real name!):
       GET https://www.lingq.com/en/profile/{handle}
       og:title: "{Full Name} - LingQ" ← REAL NAME!
       Shows: target languages, known words

  13. Pimsleur (keyless!):
       Not publicly browsable

STRATEGY: Tandem (real name + native language!), iTalki teacher (real name + language!),
          LingQ (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def language_learning_intel(client: Client, seed: str) -> ModuleResult:
    """Language learning intel: Tandem (real name!), LingQ (real name!), iTalki teacher."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="language_learning_intel: no handle")

    findings: list[Finding] = []

    # 1. Tandem (real name + native language + location!)
    try:
        tn_resp = await client.get(
            "https://www.tandem.net/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tn_resp.status_code == 200:
            html = tn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            tn_name = re.sub(r'\s*[-–]\s*Tandem.*$', '', og_title, flags=re.IGNORECASE).strip()

            if tn_name and tn_name.lower() != handle.lower() and "tandem" not in tn_name.lower():
                findings.append(Finding(
                    kind="identity", source="language_learning_intel",
                    title="Tandem: @" + handle + " → " + tn_name,
                    url="https://www.tandem.net/profile/" + handle,
                    snippet="Tandem: handle=" + handle + " name=" + tn_name + " [native language shown]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tandem",
                          "value": handle, "real_name": tn_name},
                ))
    except Exception:
        pass

    # 2. iTalki teacher (real name + language + location!)
    try:
        it_resp = await client.get(
            "https://www.italki.com/en/teacher/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if it_resp.status_code == 200:
            html2 = it_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            it_name = re.sub(r'\s*[-–]\s*(?:iTalki|Teacher).*$', '', og_title2, flags=re.IGNORECASE).strip()

            if it_name and it_name.lower() != handle.lower() and "italki" not in it_name.lower():
                findings.append(Finding(
                    kind="identity", source="language_learning_intel",
                    title="iTalki: @" + handle + " → " + it_name,
                    url="https://www.italki.com/en/teacher/" + handle,
                    snippet="iTalki teacher: handle=" + handle + " name=" + it_name + " [native language + rate]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "italki",
                          "value": handle, "real_name": it_name},
                ))
    except Exception:
        pass

    # 3. LingQ (real name!)
    try:
        lq_resp = await client.get(
            "https://www.lingq.com/en/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lq_resp.status_code == 200:
            html3 = lq_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            lq_name = re.sub(r'\s*[-–]\s*LingQ.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if lq_name and lq_name.lower() != handle.lower() and "lingq" not in lq_name.lower():
                findings.append(Finding(
                    kind="identity", source="language_learning_intel",
                    title="LingQ: @" + handle + " → " + lq_name,
                    url="https://www.lingq.com/en/profile/" + handle,
                    snippet="LingQ: handle=" + handle + " name=" + lq_name + " [language learning]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "lingq",
                          "value": handle, "real_name": lq_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="language_learning_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
