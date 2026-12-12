"""Encyclopedia and knowledge base intelligence.

Wikipedia, Wikidata, and similar platforms aggregate factual identity data.

Sources:
  1. Wikipedia (keyless! — already via wikidata arm) — SKIP direct, but check article

  2. Wikidata (keyless! — already in wikidata arm) — SKIP direct

  3. Wikipedia article existence check (keyless!):
     GET https://en.wikipedia.org/wiki/{name}
     og:title: "{Full Name} - Wikipedia" ← REAL NAME + biography!
     If person has Wikipedia article, they're notable

  4. DBpedia (keyless!):
     GET https://dbpedia.org/page/{handle}
     RDF-based knowledge graph — structured data about notable people

  5. Fandom/Wikia (keyless!):
     GET https://{fandom}.fandom.com/wiki/{handle}
     Fan wikis for celebrities, characters

  6. Encyclopedia Britannica (keyless!):
     GET https://www.britannica.com/biography/{handle}
     Notable people articles

  7. NNDB (Notable Names DataBase — keyless!):
     GET https://www.nndb.com/people/{id}/{handle}/
     Requires numeric ID

  8. Find A Grave (genealogy — keyless!):
     GET https://www.findagrave.com/memorial/{id}/{handle}
     Deceased persons — family connections, birth/death dates!

  9. Ancestry.com public trees (requires login) — SKIP

  10. FamilySearch (genealogy — keyless!):
       GET https://www.familysearch.org/tree/person/details/{id}
       Requires ID

  11. Geneanet (genealogy — keyless!):
       GET https://en.geneanet.org/p/{handle}/
       og:title: "{Full Name} - Geneanet" ← REAL NAME!
       Family tree data

  12. MyHeritage (genealogy — keyless!):
       GET https://www.myheritage.com/{handle}
       Requires login

  13. GenealogyBank (newspaper archives — requires auth) — SKIP

  14. Newspapers.com (requires auth) — SKIP

  15. Internet Archive Wayback Machine (already in internet_archive arm) — SKIP

STRATEGY: Wikipedia existence check (notable person marker!), Geneanet (genealogy real name!),
          Encyclopedia Britannica (biographical data!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def encyclopedia_intel(client: Client, seed: str) -> ModuleResult:
    """Encyclopedia intel: Wikipedia existence (notable person!), Britannica, Geneanet (genealogy!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="encyclopedia_intel: no handle")

    # Format handle as title case for Wikipedia (spaces as underscores)
    wiki_handle = handle.replace("-", "_").replace(" ", "_")

    findings: list[Finding] = []

    # 1. Wikipedia article existence (notable person marker!)
    try:
        wp_resp = await client.get(
            "https://en.wikipedia.org/wiki/" + wiki_handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wp_resp.status_code == 200:
            html = wp_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Check it's not a disambiguation page
            if og_title and "Wikipedia" in html and "disambiguation" not in og_desc.lower():
                wp_name = re.sub(r'\s*[-–]\s*Wikipedia.*$', '', og_title, flags=re.IGNORECASE).strip()

                if wp_name and wp_name.lower() not in ("wikipedia", "not found"):
                    findings.append(Finding(
                        kind="identity", source="encyclopedia_intel",
                        title="Wikipedia: " + wp_name + " [notable]",
                        url="https://en.wikipedia.org/wiki/" + wiki_handle,
                        snippet="Wikipedia: name=" + wp_name
                                + (" desc=" + og_desc[:60] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "wikipedia",
                              "value": handle,
                              "real_name": wp_name,
                              "notable": True},
                    ))
    except Exception:
        pass

    # 2. Encyclopedia Britannica (biographical)
    try:
        eb_resp = await client.get(
            "https://www.britannica.com/biography/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if eb_resp.status_code == 200:
            html2 = eb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""

            if og_title2 and "britannica" not in og_title2.lower() and og_title2.lower() != "not found":
                eb_name = re.sub(r'\s*\|\s*Britannica.*$', '', og_title2, flags=re.IGNORECASE).strip()

                if eb_name and eb_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="encyclopedia_intel",
                        title="Britannica: " + eb_name + " [notable]",
                        url="https://www.britannica.com/biography/" + handle,
                        snippet="Britannica: name=" + eb_name
                                + (" desc=" + og_desc2[:50] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "britannica",
                              "value": handle,
                              "real_name": eb_name},
                    ))
    except Exception:
        pass

    # 3. Geneanet (genealogy — family names and birth/death dates)
    try:
        gn_resp = await client.get(
            "https://en.geneanet.org/p/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gn_resp.status_code == 200:
            html3 = gn_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            gn_name = re.sub(r'\s*[-–]\s*Geneanet.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if gn_name and gn_name.lower() != handle.lower() and "geneanet" not in gn_name.lower():
                findings.append(Finding(
                    kind="identity", source="encyclopedia_intel",
                    title="Geneanet: " + gn_name + " [genealogy]",
                    url="https://en.geneanet.org/p/" + handle + "/",
                    snippet="Geneanet: handle=" + handle + " name=" + gn_name,
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "geneanet",
                          "value": handle,
                          "real_name": gn_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="encyclopedia_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
