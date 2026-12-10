"""Regional search - Naver, keyless.

Measured 2026-11-14 with a negative control:
  query=webuildnow                  -> 200, 152KB, 82 control-string hits, 12 external anchors
  query=zzq998877nonexistent4412xq  -> 200,  75KB, 49 echoed hits,  0 external anchors

The echo is the trap: Naver repeats the query in its own furniture, so "the page contains
the word" proves nothing. Only an external result anchor counts, and the result must carry
the seed itself - the real query produced github.com/subject42 and an article about a
different company called "BuildNow", which the token check rejects.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from ..http import Client, describe
from ..models import Finding, ModuleResult

NAVER = "https://search.naver.com/search.naver"
ANCHOR = re.compile(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.S)
SKIP = ("naver.com", "pstatic.net", "naver.net")


# Naver decorates result anchors with its own "opens in a new window" marker and the
# engine sometimes echoes the query back as the anchor text. Neither is a title.
_NOISE_TAIL = re.compile(
    r"\s*(?:새\s*창\s*열림|새창열림|opens in a new (?:window|tab)|new window|"
    r"\u203a\s*$)", re.I)


def _clean(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t).replace("&amp;", "&").strip()
    return _NOISE_TAIL.sub("", t).strip()


def _skeleton(s: str) -> str:
    """Alphanumeric skeleton with any scheme dropped, so a URL and the breadcrumb Naver
    renders for it compare equal: 'https://github.com/handle' and 'github.com\u203ahandle'
    both -> 'githubcomhandle'."""
    s = re.sub(r"^[a-z]+://", "", str(s or "").strip().lower())
    return re.sub(r"[^a-z0-9]+", "", s)


async def naver(client: Client, seed: str) -> ModuleResult:
    try:
        resp = await client.get(NAVER, params={"query": seed}, cache=False, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="naver: " + describe(exc))
    if resp.status_code in (403, 429):
        return ModuleResult(error="naver: HTTP " + str(resp.status_code) + " (rate limited)")
    if resp.status_code != 200:
        return ModuleResult(error="naver: HTTP " + str(resp.status_code))
    body = resp.text

    # The seed may be a domain ("webuildnow.in") or a handle. A result URL rarely
    # repeats the full dotted form, so match meaningful tokens instead - but keep
    # them >=4 chars so "com" or "www" cannot make an unrelated hit look relevant.
    raw_needle = seed.lower().lstrip("@")
    tokens = [t for t in re.split(r"[^a-z0-9]+", raw_needle) if len(t) >= 4 and t not in ("www", "com", "net", "org")]

    # ATTRIBUTION RULE. A shared common word is not the subject: querying "asha"
    # returned asha Patel MD, Nimmi ashan, a Preply tutor - 24 strangers, all
    # "matching" on the 6-char given name. So a match must be specific:
    #   - >= 2 meaningful tokens (a full name): the blob must contain ALL of them;
    #   - exactly 1 token: it must be DISTINCTIVE (>=8 chars or carries a digit),
    #     so "webuildnow" / "subject42" qualify but a bare "asha" does not.
    def _distinctive(t: str) -> bool:
        return len(t) >= 8 or any(c.isdigit() for c in t)

    def _matched(blob: str) -> bool:
        if len(tokens) >= 2:
            return all(t in blob for t in tokens)
        if len(tokens) == 1:
            return _distinctive(tokens[0]) and tokens[0] in blob
        return False

    attrib_ok = len(tokens) >= 2 or (len(tokens) == 1 and _distinctive(tokens[0]))

    # A third-party mention cannot be hosted on the seed's OWN domain: a query for a domain
    # surfaces that domain's homepage as a "result", which is the subject, not a mention (#30).
    seed_domain = ""
    _sd = seed.strip().lower().replace("https://", "").replace("http://", "").rstrip("/")
    if "@" not in _sd and "." in _sd and "/" not in _sd and " " not in _sd:
        seed_domain = _sd[4:] if _sd.startswith("www.") else _sd
    # A domain seed is a distinctive identifier in its own right: the token heuristic
    # exists to stop a bare given name ("asha") being attributed, but it made
    # "example.com" (a 7-char label) an unattributable gap on a real run.
    if seed_domain:
        attrib_ok = True

    def _mentions(text: str) -> bool:
        blob = text.lower()
        if seed_domain and seed_domain in blob:
            return True
        return _matched(blob)

    # A single-token seed (a handle) coming back as the whole anchor text is the query
    # echoed, not a third party. A multi-token name ("Linus Torvalds") is different: a
    # profile page's own title IS the person's name, so that stays a real result.
    seed_is_handle = " " not in seed.strip()

    ext, out = 0, []
    seen = set()
    for raw, label in ANCHOR.findall(body):
        host = urlparse(raw).netloc.lower()
        if not host or any(s in host for s in SKIP):
            continue
        ext += 1
        title = _clean(label)[:110]
        # NAVIGATION-FURNITURE guard (#30): Naver renders its "did you mean to visit X" shortcut
        # as an <a> whose LABEL is the URL itself. That is the search engine echoing OUR query, not
        # a third party mentioning the seed. Reporting it as a webmention fabricated an exposure
        # finding for a domain that does not exist. Same failure as the deleted dot-connector
        # (GitHub nav furniture reported as accounts): a real result carries a TITLE, not the url.
        _t = title.strip().rstrip("/")
        _r = raw.strip().rstrip("/")
        _host = host[4:] if host.startswith("www.") else host
        # Compare the SKELETON, not the raw strings: Naver renders the shortcut breadcrumbed
        # as 'github.com\u203ahandle', which is neither the URL nor equal to it, so a string
        # comparison let the chip through as a "mention" (#31).
        if (not _t or _skeleton(_t) == _skeleton(_r) or _skeleton(_t) == _skeleton(_host)
                or (seed_is_handle and _skeleton(_t) == _skeleton(seed))
                or (seed_domain and _host == seed_domain)):
            continue
        # ANCHOR-TEXT RULE (#31): the seed has to appear in the anchor TEXT the engine showed,
        # not merely inside the URL it points at. Matching title+URL meant an echoed query
        # ('github.com\u203a<handle>') counted as a third party mentioning the seed - a mention
        # finding with no third party in it, at confidence 1.0.
        if not _mentions(title):
            continue
        if raw in seen:
            continue
        seen.add(raw)
        out.append(Finding(kind="exposure", source="naver",
                           title="mention: " + (title or host[:50]), url=raw,
                           snippet="anchor text: " + title, tier=3,
                           data={"class": "webmention", "engine": "naver"}))
        if len(out) >= 10:
            break

    if ext == 0:
        return ModuleResult(error="naver: page had 0 external result anchors - no results or a "
                                  "challenge page, not a negative")
    if not out:
        if not attrib_ok:
            return ModuleResult(error="naver: seed is a single common token (" + (tokens[0] if tokens else "?") +
                                      ") - results cannot be attributed to a specific person, not a negative")
        return ModuleResult(error="naver: " + str(ext) + " external anchors, none carried the seed - "
                                  "results exist but cannot be attributed, not a negative")
    return ModuleResult(findings=out, checked=max(1, ext))
