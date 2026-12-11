"""Deep web intelligence — public paste sites, forum indexers, text archives.

IMPORTANT: This module NEVER touches .onion or I2P addresses per rules.
Instead, it covers:
  - Public paste sites (open indexing)
  - Public forum archives (not dark web)
  - Text search engines that index public content
  - Internet Archive text collections

Sources:
  1. Pastebin search:
     GET https://pastebin.com/search?q={email|handle}
     Returns: public pastes (sometimes contain leaked creds/data)
     NOTE: Search is rate limited but public

  2. Paste.ee:
     GET https://paste.ee/

  3. Ghostbin:
     Defunct

  4. GitHub Gist search (keyless! via GitHub API):
     GET https://api.github.com/gists?since=2010-01-01
     Not useful for search

  5. Pastie.org (defunct)

  6. ControlC:
     GET https://controlc.com/

  7. PasteFS / RaftBin:
     Various paste services

  8. Public leak monitoring without actual data:
     Just metadata from public indexes

  9. GREP.APP (code search):
     GET https://grep.app/search?q={email}&filter[repo][0]={handle}
     Searches GitHub repos for code containing email/handle
     Keyless!

  10. Sourcegraph:
      GET https://sourcegraph.com/search?q={handle}&patternType=literal
      Code search across public repos
      Keyless!

  11. CSearcher / PublicWWW:
      GET https://publicwww.com/websites/{handle}/
      Finds websites with handle in source code
      Partial keyless

  12. SearchFTPs (FTP indexing):
      Not modern enough

  13. opendir scraper — Google search for open directories:
      Useful for finding unprotected files but not automated

  14. Grep.app (code search, keyless!):
      GET https://grep.app/api/search?q={email}&size=5
      Returns: GitHub repos containing the email!

  15. DeHashed (requires auth — skip)

  16. IntelligenceX paste search:
      Requires subscription

  17. Text archive — Internet Archive Wayback Machine text search:
      GET https://archive.org/search?q={name}&output=json&fl[]=identifier&rows=5
      Finds items in internet archive mentioning the name

STRATEGY: Grep.app code search (email in repos!), Archive.org text search, Pastebin
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def deepweb_intel(client: Client, seed: str) -> ModuleResult:
    """Deep web intel: Grep.app code search (email in repos!), Internet Archive."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="deepweb_intel: no seed")

    findings: list[Finding] = []
    is_email = "@" in seed and "." in seed.split("@")[-1]

    # 1. Grep.app — code search across public GitHub repos
    # Find repos containing this email/handle
    try:
        grep_resp = await client.get_json(
            "https://grep.app/api/search?q=" + quote_plus(seed) + "&size=3",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(grep_resp, dict):
            hits = grep_resp.get("hits") or {}
            total = hits.get("total") or {}
            count = total.get("value") or 0
            items = hits.get("hits") or []

            if count > 0:
                findings.append(Finding(
                    kind="signal", source="deepweb_intel",
                    title="Grep.app: " + str(count) + " public repos contain: " + seed[:40],
                    url="https://grep.app/search?q=" + quote_plus(seed),
                    snippet="Grep.app: query=" + seed[:40] + " count=" + str(count),
                    evidence="api_check", tier=1,
                    data={"class": "exposure",
                          "value": "grep_code_hits=" + str(count) + " seed=" + seed[:40]},
                ))

                # Mine individual results for more context
                for item in items[:2]:
                    repo = item.get("_source") or {}
                    repo_name = repo.get("repo") or {}.get("raw") or ""
                    file_path = repo.get("path") or {}
                    path = file_path.get("raw") if isinstance(file_path, dict) else str(file_path)
                    content = repo.get("content") or {}
                    snippet_text = content.get("snippet") if isinstance(content, dict) else str(content)

                    if isinstance(snippet_text, str) and len(snippet_text) > 10:
                        # Look for interesting data in snippet
                        snippet_clean = re.sub(r'<[^>]+>', '', str(snippet_text))[:100]
                        if isinstance(repo_name, dict):
                            repo_name = repo_name.get("raw") or ""

                        if repo_name:
                            findings.append(Finding(
                                kind="signal", source="deepweb_intel",
                                title="Grep.app repo: " + str(repo_name) + " → " + str(path)[:30],
                                url="https://grep.app/search?q=" + quote_plus(seed),
                                snippet="Grep.app: repo=" + str(repo_name) + " snippet=" + snippet_clean[:60],
                                evidence="api_check", tier=2,
                                data={"class": "exposure",
                                      "value": "code_repo=" + str(repo_name)},
                            ))
    except Exception:
        pass

    # 2. Internet Archive text search
    try:
        ia_resp = await client.get_json(
            "https://archive.org/advancedsearch.php?q=" + quote_plus('"' + seed + '"')
            + "&fl[]=identifier,title,creator,year&rows=5&output=json",
        )
        if isinstance(ia_resp, dict):
            docs = (ia_resp.get("response") or {}).get("docs") or []
            if docs:
                findings.append(Finding(
                    kind="signal", source="deepweb_intel",
                    title="Internet Archive: " + str(len(docs)) + " items mention: " + seed[:40],
                    url="https://archive.org/search?q=" + quote_plus('"' + seed + '"'),
                    snippet="Archive.org: " + str(len(docs)) + " items found for: " + seed[:40],
                    evidence="api_check", tier=2,
                    data={"class": "news",
                          "value": "archive_hits=" + str(len(docs)) + " seed=" + seed[:40]},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="deepweb_intel: no code/archive hits for: " + seed)
    return ModuleResult(findings=findings)
