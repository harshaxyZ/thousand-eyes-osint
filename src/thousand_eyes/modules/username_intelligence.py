"""Username intelligence — extract real names from og:title across 20+ platforms."""
from __future__ import annotations
import asyncio
import re

from ..http import Client
from ..models import Finding, ModuleResult

# Platforms: (display_name, url_template, og_title_regex)
# The regex captures the real name from the og:title value.
_PLATFORMS: list[tuple[str, str, str]] = [
    # Explicitly named in task spec
    ("Keybase", "https://keybase.io/{handle}", r'^(.+?)\s+on Keybase\s*$'),
    ("About.me", "https://about.me/{handle}", r'^(.+?)\s*[|]\s*About\.me\s*$'),
    ("Gravatar", "https://gravatar.com/{handle}", r"^(.+?)'s\s+(?:Profile|Gravatar\s+Profile)\s*$"),
    ("ProductHunt", "https://www.producthunt.com/@{handle}", r'^(.+?)\s*[-–]\s*Product Hunt\s*$'),
    ("Crunchbase", "https://www.crunchbase.com/person/{handle}", r'^(.+?)\s*[-–]\s*Crunchbase\s*'),
    ("Wellfound", "https://wellfound.com/u/{handle}", r'^(.+?)\s*[|]\s*Wellfound\s*$'),
    ("Behance", "https://www.behance.net/{handle}", r'^(.+?)\s*[|]\s*Behance\s*$'),
    ("Dribbble", "https://dribbble.com/{handle}", r'^(.+?)\s*[-–]\s*Dribbble\s*$'),
    ("Vimeo", "https://vimeo.com/{handle}", r'^(.+?)\s+on Vimeo\s*$'),
    ("Flickr", "https://www.flickr.com/photos/{handle}/", r'^(.+?)\s*[|]\s*Flickr\s*$'),
    ("SoundCloud", "https://soundcloud.com/{handle}", r'^(.+?)\s*[|]\s*Free Listening on SoundCloud\s*$'),
    # Additional platforms (brings total to 22)
    ("Peerlist", "https://peerlist.io/{handle}", r'^(.+?)\s*[|]\s*Peerlist\s*$'),
    ("IndieHackers", "https://www.indiehackers.com/{handle}", r'^(.+?)\s*[-–]\s*Indie Hackers\s*$'),
    ("Letterboxd", "https://letterboxd.com/{handle}/", r'^(.+?)\s*[|]\s*Letterboxd\s*$'),
    ("Replit", "https://replit.com/@{handle}", r'^(.+?)\s+on Replit\s*$'),
    ("CodePen", "https://codepen.io/{handle}", r'^(.+?)\s+on CodePen\s*$'),
    ("Patreon", "https://www.patreon.com/{handle}", r'^(.+?)\s*[|]\s*Patreon\s*$'),
    ("Dev.to", "https://dev.to/{handle}", r'^(.+?)\s*[-–]\s*DEV Community'),
    ("SpeakerDeck", "https://speakerdeck.com/{handle}", r'^(.+?)\s+on Speaker Deck\s*$'),
    ("Lanyrd", "https://lanyrd.com/profile/{handle}/", r'^(.+?)\s*[|]\s*Lanyrd\s*$'),
    ("Substack", "https://{handle}.substack.com/", r"^(.+?)'s\s+(?:Newsletter|Substack)\s*$"),
    ("Twitch", "https://www.twitch.tv/{handle}", r'^(.+?)\s*[-–]\s*Twitch\s*$'),
]

# Strings that indicate a failed / generic page rather than a real user
_NOISE_NAMES = frozenset({
    "sign in", "log in", "login", "home", "profile", "user", "page",
    "not found", "error", "404", "access denied",
})

# Email domains / patterns to skip from page-email extraction
_SKIP_EMAIL_RE = re.compile(
    r'(example|domain|noreply|no-reply|support|help|cdn|logo|icon|'
    r'\.png|\.jpg|\.svg|\.gif|\.woff|schema\.org)',
    re.IGNORECASE,
)


def _extract_og_title(html: str) -> str:
    """Return og:title value, handling both attribute orderings."""
    m = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
        html, re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    m = re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
        html, re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    return ""


async def username_intelligence(client: Client, seed: str) -> ModuleResult:
    """Username → real names by scraping og:title from 20+ identity platforms."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="username_intelligence: no handle")

    findings: list[Finding] = []
    seen_names: set[str] = set()

    async def _check(platform_name: str, url_tpl: str, og_pattern: str) -> None:
        url = url_tpl.format(handle=handle)
        try:
            resp = await client.get(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                },
            )
            if resp.status_code not in (200, 999):
                return

            html = resp.text
            og_title = _extract_og_title(html)
            if not og_title:
                return

            m = re.match(og_pattern, og_title, re.IGNORECASE)
            if not m:
                return

            real_name = m.group(1).strip()
            if not real_name:
                return
            if real_name.lower() == handle.lower():
                return
            if real_name.lower() in _NOISE_NAMES:
                return
            # Skip if name is just a URL or handle-like token
            if re.match(r'^[@/]', real_name) or len(real_name) < 2:
                return

            name_key = real_name.lower()
            if name_key in seen_names:
                return
            seen_names.add(name_key)

            findings.append(Finding(
                kind="identity", source="username_intelligence",
                title=f"{platform_name}: @{handle} → {real_name}",
                url=url,
                snippet=f"{platform_name}: username={handle} real_name={real_name}",
                evidence="page_check", tier=1,
                data={
                    "class": "identity",
                    "platform": platform_name.lower().replace(".", "_"),
                    "value": handle,
                    "real_name": real_name,
                },
            ))

            # Opportunistic: pick up any email addresses visible in the page head
            page_head = html[:8000]
            emails_found = re.findall(
                r'[a-zA-Z0-9_.+-]{2,}@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}',
                page_head,
            )
            seen_emails: set[str] = set()
            for em in emails_found[:5]:
                em_low = em.lower()
                if em_low in seen_emails:
                    continue
                if _SKIP_EMAIL_RE.search(em_low):
                    continue
                seen_emails.add(em_low)
                findings.append(Finding(
                    kind="identity", source="username_intelligence",
                    title=f"Email on {platform_name}: {em_low}",
                    url=url,
                    snippet=f"{platform_name} page for @{handle} contains email: {em_low}",
                    evidence="page_check", tier=2,
                    data={"class": "email", "value": em_low},
                    emit_lead={"kind": "email", "value": em_low},
                ))
        except Exception:
            pass

    # Fire all platform checks concurrently
    await asyncio.gather(*[_check(n, u, p) for n, u, p in _PLATFORMS])

    if not findings:
        return ModuleResult(error=f"username_intelligence: no profiles found for @{handle}")
    return ModuleResult(findings=findings)
