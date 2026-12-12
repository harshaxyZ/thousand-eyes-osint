"""Medical professional platform intelligence.

Doctors, researchers, and healthcare professionals leave searchable trails on
medical directory and academic research platforms.

Sources:
  1.  Doximity — physician network
  2.  Healthgrades — doctor profiles
  3.  Vitals.com — doctor ratings
  4.  RateMDs — doctor reviews
  5.  Practo — India doctor directory
  6.  ZocDoc — appointment booking
  7.  WebMD physician finder
  8.  PubMed — author E-utils API search
  9.  ORCID — researcher ID with publication count
  10. ResearchGate — researcher profile with paper count
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _h(seed: str) -> str:
    s = seed.strip()
    return (s.split("@")[0] if "@" in s else s).lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
        html, re.IGNORECASE,
    )
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
            html, re.IGNORECASE,
        )
    return m.group(1).strip() if m else ""


def _strip(text: str, *suffixes: str) -> str:
    out = text
    for suffix in suffixes:
        if out.lower().endswith(suffix.lower()):
            out = out[: -len(suffix)].strip()
    return re.sub(r'[\s|–-]+$', '', out).strip()


# ---------------------------------------------------------------------------
# Arms
# ---------------------------------------------------------------------------

async def doximity_intel(client: Client, seed: str) -> ModuleResult:
    """Doximity physician network profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="doximity_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.doximity.com/pub/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Doximity", " - Doximity", ", MD | Doximity",
                          ", DO | Doximity", ", NP | Doximity", ", PA | Doximity")
            # Try JSON-LD
            if not name:
                m = re.search(r'"name"\s*:\s*"([^"]{3,80})"', r.text)
                if m:
                    name = m.group(1).strip()
            if name and "doximity" not in name.lower() and len(name) > 3:
                specialty = ""
                m_spec = re.search(r'"jobTitle"\s*:\s*"([^"]+)"', r.text)
                if m_spec:
                    specialty = m_spec.group(1).strip()
                findings.append(Finding(
                    kind="identity", source="doximity_intel",
                    title=f"Doximity physician: {name}",
                    url=url,
                    snippet=f"Doximity profile: {name}" + (f", {specialty}" if specialty else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "doximity",
                          "value": h, "real_name": name,
                          "specialty": specialty, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"doximity_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def healthgrades_intel(client: Client, seed: str) -> ModuleResult:
    """Healthgrades doctor profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="healthgrades_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.healthgrades.com/providers/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Healthgrades", " - Healthgrades",
                          " - Reviews, Contact, Information | Healthgrades")
            if name and "healthgrades" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="healthgrades_intel",
                    title=f"Healthgrades: {name}",
                    url=url,
                    snippet=f"Healthgrades physician profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "healthgrades",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"healthgrades_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def vitals_intel(client: Client, seed: str) -> ModuleResult:
    """Vitals.com doctor profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="vitals_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.vitals.com/doctors/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | Vitals", " - Vitals", " - Vitals.com")
            if name and "vitals" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="vitals_intel",
                    title=f"Vitals.com: {name}",
                    url=url,
                    snippet=f"Vitals.com physician profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vitals",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"vitals_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def ratemds_intel(client: Client, seed: str) -> ModuleResult:
    """RateMDs doctor review profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ratemds_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.ratemds.com/doctor-ratings/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | RateMDs", " - RateMDs", " Doctor Reviews | RateMDs")
            if name and "ratemds" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="ratemds_intel",
                    title=f"RateMDs: {name}",
                    url=url,
                    snippet=f"RateMDs doctor profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ratemds",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"ratemds_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def practo_intel(client: Client, seed: str) -> ModuleResult:
    """Practo India doctor directory profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="practo_intel: no handle")

    findings: list[Finding] = []
    # Try the city-agnostic doctor slug URL
    url = f"https://www.practo.com/doctor/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " - Practo", " | Practo",
                          " - Book Appointment, Consult Online, View Fees",
                          " - Doctor in India")
            if name and "practo" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="practo_intel",
                    title=f"Practo India: {name}",
                    url=url,
                    snippet=f"Practo doctor profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "practo",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    # Also try with a generic city prefix
    if not findings:
        city_url = f"https://www.practo.com/bangalore/doctor/{h}"
        try:
            r2 = await client.get(city_url, headers={"User-Agent": "Mozilla/5.0"})
            if r2.status_code == 200 and len(r2.text) > 500:
                title2 = _og(r2.text)
                name2 = _strip(title2, " - Practo", " | Practo")
                if name2 and "practo" not in name2.lower() and len(name2) > 3:
                    findings.append(Finding(
                        kind="identity", source="practo_intel",
                        title=f"Practo Bangalore: {name2}",
                        url=city_url,
                        snippet=f"Practo doctor profile (Bangalore): {name2}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "practo",
                              "value": h, "real_name": name2, "url": city_url},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"practo_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def zocdoc_intel(client: Client, seed: str) -> ModuleResult:
    """ZocDoc appointment booking doctor profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zocdoc_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.zocdoc.com/doctor/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | ZocDoc", " - ZocDoc",
                          " Reviews, Contact Info, Insurance | Zocdoc")
            if name and "zocdoc" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="zocdoc_intel",
                    title=f"ZocDoc: {name}",
                    url=url,
                    snippet=f"ZocDoc doctor profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zocdoc",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"zocdoc_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def webmd_doctor_intel(client: Client, seed: str) -> ModuleResult:
    """WebMD physician finder profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="webmd_doctor_intel: no handle")

    findings: list[Finding] = []
    url = f"https://doctor.webmd.com/doctor/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | WebMD", " - WebMD",
                          " - Find a Doctor | WebMD")
            if name and "webmd" not in name.lower() and len(name) > 3:
                findings.append(Finding(
                    kind="identity", source="webmd_doctor_intel",
                    title=f"WebMD physician: {name}",
                    url=url,
                    snippet=f"WebMD doctor profile: {name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "webmd",
                          "value": h, "real_name": name, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"webmd_doctor_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def pubmed_researcher_intel(client: Client, seed: str) -> ModuleResult:
    """PubMed author search via NCBI E-utils API."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="pubmed_researcher_intel: no handle")

    findings: list[Finding] = []
    # E-utils search
    search_url = (
        f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        f"?db=pubmed&term={h}[Author]&retmax=5&retmode=json"
    )
    try:
        r = await client.get(search_url, headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
        })
        if r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                data = {}
            id_list = (data.get("esearchresult") or {}).get("idlist") or []
            count = int((data.get("esearchresult") or {}).get("count") or 0)
            if count > 0:
                profile_url = f"https://pubmed.ncbi.nlm.nih.gov/?term={h}[Author]"
                findings.append(Finding(
                    kind="identity", source="pubmed_researcher_intel",
                    title=f"PubMed: {h} has {count} publication(s)",
                    url=profile_url,
                    snippet=f"PubMed author search: {count} articles for '{h}'",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "pubmed",
                          "value": h, "publication_count": count,
                          "sample_ids": id_list[:3], "url": profile_url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"pubmed_researcher_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def orcid_deep_intel(client: Client, seed: str) -> ModuleResult:
    """ORCID researcher profile with publication count (JSON API)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="orcid_deep_intel: no handle")

    findings: list[Finding] = []

    # ORCID IDs look like 0000-0000-0000-0000
    orcid_pattern = re.compile(r'^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$')
    if orcid_pattern.match(h):
        api_url = f"https://pub.orcid.org/v3.0/{h}/person"
        try:
            r = await client.get(api_url, headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
            })
            if r.status_code == 200:
                try:
                    data = r.json()
                except Exception:
                    data = {}
                name_data = data.get("name") or {}
                given = (name_data.get("given-names") or {}).get("value") or ""
                family = (name_data.get("family-name") or {}).get("value") or ""
                full_name = f"{given} {family}".strip()
                if full_name:
                    profile_url = f"https://orcid.org/{h}"
                    findings.append(Finding(
                        kind="identity", source="orcid_deep_intel",
                        title=f"ORCID: {full_name} ({h})",
                        url=profile_url,
                        snippet=f"ORCID researcher profile: {full_name}",
                        evidence="api_keyed", tier=1,
                        data={"class": "identity", "platform": "orcid",
                              "value": h, "real_name": full_name, "url": profile_url},
                    ))
        except Exception:
            pass
    else:
        # Try as a name search via ORCID public API
        search_url = f"https://pub.orcid.org/v3.0/search/?q={h}&rows=5"
        try:
            r = await client.get(search_url, headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
            })
            if r.status_code == 200:
                try:
                    data = r.json()
                except Exception:
                    data = {}
                results = (data.get("result") or [])
                if results:
                    orcid_id = ((results[0].get("orcid-identifier") or {})
                                .get("path") or "")
                    if orcid_id:
                        profile_url = f"https://orcid.org/{orcid_id}"
                        findings.append(Finding(
                            kind="identity", source="orcid_deep_intel",
                            title=f"ORCID researcher: {h} → {orcid_id}",
                            url=profile_url,
                            snippet=f"ORCID: found {len(results)} researcher(s) matching '{h}'",
                            evidence="api_keyed", tier=1,
                            data={"class": "identity", "platform": "orcid",
                                  "value": h, "orcid_id": orcid_id,
                                  "result_count": len(results), "url": profile_url},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"orcid_deep_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def researchgate_deep_intel(client: Client, seed: str) -> ModuleResult:
    """ResearchGate researcher profile with paper count."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="researchgate_deep_intel: no handle")

    findings: list[Finding] = []
    url = f"https://www.researchgate.net/profile/{h}"
    try:
        r = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)",
            "Accept-Language": "en-US,en;q=0.9",
        })
        if r.status_code == 200 and len(r.text) > 500:
            title = _og(r.text)
            name = _strip(title, " | ResearchGate", " - ResearchGate")
            # Extract publication count
            pub_m = re.search(
                r'(\d+)\s+(?:Publication|Research|Article|Paper)',
                r.text, re.IGNORECASE,
            )
            pub_count = int(pub_m.group(1)) if pub_m else 0
            # Extract institution
            inst_m = re.search(
                r'"institution"\s*:\s*"([^"]+)"', r.text
            )
            institution = inst_m.group(1).strip() if inst_m else ""

            if name and "researchgate" not in name.lower() and len(name) > 3:
                snippet = f"ResearchGate: {name}"
                if pub_count:
                    snippet += f", {pub_count} publications"
                if institution:
                    snippet += f", {institution}"
                findings.append(Finding(
                    kind="identity", source="researchgate_deep_intel",
                    title=f"ResearchGate: {name}",
                    url=url,
                    snippet=snippet,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "researchgate",
                          "value": h, "real_name": name,
                          "publication_count": pub_count,
                          "institution": institution, "url": url},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"researchgate_deep_intel: no data for @{h}")
    return ModuleResult(findings=findings)


async def medical_professional_intel(client: Client, seed: str) -> ModuleResult:
    """Medical professional sweep: Doximity, Healthgrades, ORCID, PubMed, ResearchGate, etc."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="medical_professional_intel: no handle")

    findings: list[Finding] = []

    for arm_fn in (
        doximity_intel,
        healthgrades_intel,
        vitals_intel,
        ratemds_intel,
        practo_intel,
        zocdoc_intel,
        webmd_doctor_intel,
        pubmed_researcher_intel,
        orcid_deep_intel,
        researchgate_deep_intel,
    ):
        try:
            result = await arm_fn(client, seed)
            if result.findings:
                findings.extend(result.findings)
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"medical_professional_intel: no data for @{h}")
    return ModuleResult(findings=findings)
