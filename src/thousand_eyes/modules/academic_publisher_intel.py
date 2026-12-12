"""Academic publisher, research database, and scholarly network intelligence.

Fifteen arms spanning preprint servers, open-access repositories, reference managers,
grant databases, and major journal publishers — all keyless.

  1.  ssrn_intel           — SSRN preprints (econ/law/finance)
  2.  zenodo_intel         — Zenodo open-access repository (JSON API)
  3.  figshare_intel       — Figshare data/figure sharing
  4.  dryad_intel          — Dryad data repository search
  5.  osf_io_intel         — Open Science Framework profile
  6.  academia_edu_intel   — Academia.edu researcher search
  7.  mendeley_intel       — Mendeley reference manager profile
  8.  zotero_intel         — Zotero public library/user
  9.  pubpeer_intel        — PubPeer post-publication peer review
  10. researchgate_deep_intel — ResearchGate researcher profile
  11. loop_frontiers_intel — Loop (Frontiers journal) author page
  12. nih_reporter_intel   — NIH grants / funded project search
  13. springer_intel       — SpringerLink author article search
  14. wiley_intel          — Wiley Online Library author search
  15. plos_intel           — PLOS ONE author article search
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    s = seed.strip().lstrip("@")
    return s.split("@")[0].lower() if "@" in s else s.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip(" |–-")
    return title.strip()


# ---------------------------------------------------------------------------
# 1. SSRN — Social Science Research Network
# ---------------------------------------------------------------------------

async def ssrn_intel(client: Client, seed: str) -> ModuleResult:
    """SSRN preprint server: profile lookup by SSRN author handle/ID."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ssrn_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "SSRN", ":: SSRN", "| SSRN")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="ssrn_intel",
                    title="SSRN: " + title[:80],
                    url="https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=" + quote_plus(h),
                    snippet="SSRN author page: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ssrn", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="ssrn_intel: no SSRN profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 2. Zenodo — open-access repository (JSON API)
# ---------------------------------------------------------------------------

async def zenodo_intel(client: Client, seed: str) -> ModuleResult:
    """Zenodo open-access repository: profile via REST API."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zenodo_intel: no seed")
    findings: list[Finding] = []
    try:
        data = await client.get_json(
            "https://zenodo.org/api/accounts/profiles/" + quote_plus(h),
        )
        if isinstance(data, dict):
            username = data.get("username") or data.get("id") or ""
            full_name = data.get("full_name") or ""
            if username or full_name:
                display = full_name or username
                findings.append(Finding(
                    kind="account", source="zenodo_intel",
                    title="Zenodo: " + str(display)[:80],
                    url="https://zenodo.org/search?page=1&size=25&q=" + quote_plus(h),
                    snippet="Zenodo: username=" + str(username) + (
                        " full_name=" + str(full_name) if full_name else ""),
                    evidence="public_record", tier=1,
                    data={"class": "account", "platform": "zenodo",
                          "value": str(username), "real_name": str(full_name)},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="zenodo_intel: no Zenodo profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 3. Figshare — data and figure sharing
# ---------------------------------------------------------------------------

async def figshare_intel(client: Client, seed: str) -> ModuleResult:
    """Figshare data sharing platform: author profile page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="figshare_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://figshare.com/authors/" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Figshare", "Figshare")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="figshare_intel",
                    title="Figshare: " + title[:80],
                    url="https://figshare.com/authors/" + quote_plus(h),
                    snippet="Figshare author: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "figshare", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="figshare_intel: no Figshare profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 4. Dryad — data repository search
# ---------------------------------------------------------------------------

async def dryad_intel(client: Client, seed: str) -> ModuleResult:
    """Dryad data repository: author/submitter search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="dryad_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://datadryad.org/stash/search?q=" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Dryad", "Dryad")
            # Check for result count to confirm real hits
            count_m = re.search(r'(\d+)\s+(?:result|dataset)', resp.text, re.I)
            count = int(count_m.group(1)) if count_m else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="dryad_intel",
                    title="Dryad: " + str(count) + " dataset(s) for \"" + h + "\"",
                    url="https://datadryad.org/stash/search?q=" + quote_plus(h),
                    snippet="Dryad search: " + str(count) + " datasets matching " + h,
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "dryad",
                          "value": "dryad_datasets=" + str(count)},
                ))
            elif title and len(title) > 3 and h[:4].lower() not in title.lower()[:20]:
                findings.append(Finding(
                    kind="signal", source="dryad_intel",
                    title="Dryad search: " + title[:60],
                    url="https://datadryad.org/stash/search?q=" + quote_plus(h),
                    snippet="Dryad: " + title[:100],
                    evidence="public_record", tier=3,
                    data={"class": "signal", "platform": "dryad", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="dryad_intel: no Dryad data for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 5. OSF — Open Science Framework
# ---------------------------------------------------------------------------

async def osf_io_intel(client: Client, seed: str) -> ModuleResult:
    """OSF (Open Science Framework): researcher profile page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="osf_io_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://osf.io/" + quote_plus(h) + "/",
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, " | OSF", "| OSF", "OSF")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="osf_io_intel",
                    title="OSF: " + title[:80],
                    url="https://osf.io/" + h + "/",
                    snippet="OSF researcher profile: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "osf", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="osf_io_intel: no OSF profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 6. Academia.edu — researcher profiles
# ---------------------------------------------------------------------------

async def academia_edu_intel(client: Client, seed: str) -> ModuleResult:
    """Academia.edu: researcher search and profile lookup."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="academia_edu_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://www.academia.edu/search?q=" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Academia.edu", "Academia.edu")
            # Look for result count
            count_m = re.search(r'(\d[\d,]+)\s+(?:People|Result|Author)', resp.text, re.I)
            count_str = count_m.group(1).replace(",", "") if count_m else ""
            count = int(count_str) if count_str.isdigit() else 0
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="academia_edu_intel",
                    title="Academia.edu: " + title[:60]
                          + (" (" + str(count) + " profiles)" if count > 0 else ""),
                    url="https://www.academia.edu/search?q=" + quote_plus(h),
                    snippet="Academia.edu search for " + h + ": " + title[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "signal", "platform": "academia_edu", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="academia_edu_intel: no Academia.edu results for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 7. Mendeley — reference manager profiles
# ---------------------------------------------------------------------------

async def mendeley_intel(client: Client, seed: str) -> ModuleResult:
    """Mendeley reference manager: researcher profile page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mendeley_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://www.mendeley.com/profiles/" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Mendeley", "Mendeley")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="mendeley_intel",
                    title="Mendeley: " + title[:80],
                    url="https://www.mendeley.com/profiles/" + h,
                    snippet="Mendeley profile: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "mendeley", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="mendeley_intel: no Mendeley profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 8. Zotero — public library / user
# ---------------------------------------------------------------------------

async def zotero_intel(client: Client, seed: str) -> ModuleResult:
    """Zotero public research library and user profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zotero_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://www.zotero.org/" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Zotero", "Zotero")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="zotero_intel",
                    title="Zotero: " + title[:80],
                    url="https://www.zotero.org/" + h,
                    snippet="Zotero public library: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "zotero", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="zotero_intel: no Zotero profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 9. PubPeer — post-publication peer review
# ---------------------------------------------------------------------------

async def pubpeer_intel(client: Client, seed: str) -> ModuleResult:
    """PubPeer: post-publication peer review search for researcher name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="pubpeer_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://pubpeer.com/search?q=" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| PubPeer", "PubPeer")
            # Look for paper count
            count_m = re.search(r'(\d+)\s+(?:comment|paper|publication)', resp.text, re.I)
            count = int(count_m.group(1)) if count_m else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="pubpeer_intel",
                    title="PubPeer: " + str(count) + " paper(s) reviewed for \"" + h + "\"",
                    url="https://pubpeer.com/search?q=" + quote_plus(h),
                    snippet="PubPeer post-publication reviews: " + str(count) + " for " + h,
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "pubpeer",
                          "value": "pubpeer_papers=" + str(count)},
                ))
            elif title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="pubpeer_intel",
                    title="PubPeer: " + title[:60],
                    url="https://pubpeer.com/search?q=" + quote_plus(h),
                    snippet="PubPeer: " + title[:100],
                    evidence="public_record", tier=3,
                    data={"class": "signal", "platform": "pubpeer", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="pubpeer_intel: no PubPeer data for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 10. ResearchGate deep profile
# ---------------------------------------------------------------------------

async def researchgate_deep_intel(client: Client, seed: str) -> ModuleResult:
    """ResearchGate researcher profile: name, institution, publications."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="researchgate_deep_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://www.researchgate.net/profile/" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| ResearchGate", "ResearchGate")
            if title and len(title) > 3:
                # Try to extract institution from "Name - Institution" pattern
                parts = title.split(" - ", 1)
                name_part = parts[0].strip()
                inst_part = parts[1].strip() if len(parts) > 1 else ""
                display = name_part + (" @ " + inst_part[:40] if inst_part else "")
                findings.append(Finding(
                    kind="account", source="researchgate_deep_intel",
                    title="ResearchGate: " + display[:80],
                    url="https://www.researchgate.net/profile/" + h,
                    snippet="ResearchGate profile: name=" + name_part
                            + (" institution=" + inst_part[:50] if inst_part else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "researchgate",
                          "value": h, "real_name": name_part,
                          "institution": inst_part},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="researchgate_deep_intel: no ResearchGate profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 11. Loop (Frontiers) author page
# ---------------------------------------------------------------------------

async def loop_frontiers_intel(client: Client, seed: str) -> ModuleResult:
    """Loop (Frontiers journal network): author profile page."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="loop_frontiers_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://loop.frontiersin.org/people/" + quote_plus(h) + "/overview",
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Loop", "Loop")
            if title and len(title) > 3:
                findings.append(Finding(
                    kind="account", source="loop_frontiers_intel",
                    title="Loop (Frontiers): " + title[:80],
                    url="https://loop.frontiersin.org/people/" + h + "/overview",
                    snippet="Loop Frontiers author: " + title[:100],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "loop_frontiers", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="loop_frontiers_intel: no Loop profile for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 12. NIH Reporter — funded grants search
# ---------------------------------------------------------------------------

async def nih_reporter_intel(client: Client, seed: str) -> ModuleResult:
    """NIH Reporter: funded research grants search by PI last name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="nih_reporter_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://reporter.nih.gov/search/" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| NIH Reporter", "NIH Reporter", "NIH Research Portfolio")
            count_m = re.search(r'(\d[\d,]+)\s+(?:project|grant|result)', resp.text, re.I)
            count_str = (count_m.group(1) or "").replace(",", "") if count_m else ""
            count = int(count_str) if count_str.isdigit() else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="nih_reporter_intel",
                    title="NIH Reporter: " + str(count) + " grant(s) for \"" + h + "\"",
                    url="https://reporter.nih.gov/search/" + quote_plus(h),
                    snippet="NIH Reporter: " + str(count) + " funded projects matching " + h,
                    evidence="public_record", tier=1,
                    data={"class": "signal", "platform": "nih_reporter",
                          "value": "nih_grants=" + str(count)},
                ))
            elif title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="nih_reporter_intel",
                    title="NIH Reporter: " + title[:60],
                    url="https://reporter.nih.gov/search/" + quote_plus(h),
                    snippet="NIH Reporter: " + title[:100],
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "nih_reporter", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="nih_reporter_intel: no NIH grants for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 13. SpringerLink — article author search
# ---------------------------------------------------------------------------

async def springer_intel(client: Client, seed: str) -> ModuleResult:
    """SpringerLink: article search by author name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="springer_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://link.springer.com/search?query=" + quote_plus(h)
            + "&search-within=AllContent&facet-content-type=Article",
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| SpringerLink", "SpringerLink", "Springer")
            count_m = re.search(r'(\d[\d,]+)\s+(?:result|article|item)', resp.text, re.I)
            count_str = (count_m.group(1) or "").replace(",", "") if count_m else ""
            count = int(count_str) if count_str.isdigit() else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="springer_intel",
                    title="SpringerLink: " + str(count) + " article(s) for \"" + h + "\"",
                    url="https://link.springer.com/search?query=" + quote_plus(h),
                    snippet="SpringerLink articles: " + str(count) + " matching " + h,
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "springer",
                          "value": "springer_articles=" + str(count)},
                ))
            elif title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="springer_intel",
                    title="SpringerLink: " + title[:60],
                    url="https://link.springer.com/search?query=" + quote_plus(h),
                    snippet="SpringerLink: " + title[:100],
                    evidence="public_record", tier=3,
                    data={"class": "signal", "platform": "springer", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="springer_intel: no SpringerLink results for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 14. Wiley Online Library — author search
# ---------------------------------------------------------------------------

async def wiley_intel(client: Client, seed: str) -> ModuleResult:
    """Wiley Online Library: article search by author name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wiley_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://onlinelibrary.wiley.com/action/doSearch?query=" + quote_plus(h)
            + "&field1=author",
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| Wiley Online Library", "Wiley Online Library", "Wiley")
            count_m = re.search(r'(\d[\d,]+)\s+(?:result|article|item)', resp.text, re.I)
            count_str = (count_m.group(1) or "").replace(",", "") if count_m else ""
            count = int(count_str) if count_str.isdigit() else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="wiley_intel",
                    title="Wiley: " + str(count) + " article(s) by \"" + h + "\"",
                    url="https://onlinelibrary.wiley.com/action/doSearch?query="
                        + quote_plus(h) + "&field1=author",
                    snippet="Wiley Online Library: " + str(count) + " articles by " + h,
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "wiley",
                          "value": "wiley_articles=" + str(count)},
                ))
            elif title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="wiley_intel",
                    title="Wiley: " + title[:60],
                    url="https://onlinelibrary.wiley.com/action/doSearch?query="
                        + quote_plus(h) + "&field1=author",
                    snippet="Wiley: " + title[:100],
                    evidence="public_record", tier=3,
                    data={"class": "signal", "platform": "wiley", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="wiley_intel: no Wiley results for: " + h)
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 15. PLOS ONE — open-access journal author search
# ---------------------------------------------------------------------------

async def plos_intel(client: Client, seed: str) -> ModuleResult:
    """PLOS ONE open-access journal: author article search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="plos_intel: no seed")
    findings: list[Finding] = []
    try:
        resp = await client.get(
            "https://journals.plos.org/plosone/search?q=" + quote_plus(h)
            + "&filterAuthors=" + quote_plus(h),
            headers=_UA,
        )
        if resp.status_code == 200:
            title = _og(resp.text)
            title = _strip(title, "| PLOS ONE", "PLOS ONE", "PLOS")
            count_m = re.search(r'(\d[\d,]+)\s+(?:result|article|item)', resp.text, re.I)
            count_str = (count_m.group(1) or "").replace(",", "") if count_m else ""
            count = int(count_str) if count_str.isdigit() else 0
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="plos_intel",
                    title="PLOS ONE: " + str(count) + " article(s) by \"" + h + "\"",
                    url="https://journals.plos.org/plosone/search?q=" + quote_plus(h)
                        + "&filterAuthors=" + quote_plus(h),
                    snippet="PLOS ONE articles: " + str(count) + " by " + h,
                    evidence="public_record", tier=2,
                    data={"class": "signal", "platform": "plos",
                          "value": "plos_articles=" + str(count)},
                ))
            elif title and len(title) > 3:
                findings.append(Finding(
                    kind="signal", source="plos_intel",
                    title="PLOS ONE: " + title[:60],
                    url="https://journals.plos.org/plosone/search?q=" + quote_plus(h),
                    snippet="PLOS ONE: " + title[:100],
                    evidence="public_record", tier=3,
                    data={"class": "signal", "platform": "plos", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="plos_intel: no PLOS ONE results for: " + h)
    return ModuleResult(findings=findings)
