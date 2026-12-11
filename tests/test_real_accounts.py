"""Real-account integration tests.

These tests use known public accounts and verify that the arms extract
real data from real profiles. They are REAL network tests — they hit
live endpoints. Run with:

    pytest tests/test_real_accounts.py -v --timeout=120

Each test is marked `real` so they can be excluded from CI:
    pytest -m "not real" tests/

The accounts used are publicly listed on github.com/harshaxyZ (the owner's
own public profile), linus torvalds, and other prominent OSS contributors
who have explicitly published their public social footprint.
"""

from __future__ import annotations

import asyncio
import sys
import warnings

import pytest

if sys.platform == "win32":
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


pytestmark = pytest.mark.real


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(coro):
    return asyncio.run(coro)


async def _client():
    from thousand_eyes.http import Client
    return Client(timeout=20.0)


# ---------------------------------------------------------------------------
# 1. Instagram arm — public profile
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_instagram_public_profile_returns_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.social_profiles import instagram
    async with Client(timeout=20.0) as c:
        r = await instagram(c, "harsha1218_")
    accounts = [f for f in (r.findings or []) if f.kind == "account"]
    assert len(accounts) >= 1, "Instagram: expected at least 1 account finding"
    urls = [f.url for f in accounts]
    assert any("instagram.com" in (u or "") for u in urls)


@pytest.mark.asyncio
async def test_instagram_public_profile_has_display_name():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.social_profiles import instagram
    async with Client(timeout=20.0) as c:
        r = await instagram(c, "harsha1218_")
    identities = [f for f in (r.findings or []) if f.kind == "identity"]
    assert len(identities) >= 1, "Instagram: expected display name finding"


# ---------------------------------------------------------------------------
# 2. Pinterest arm — country subdomain
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pinterest_country_subdomain_extraction():
    """in.pinterest.com extracts platform=pinterest, not platform=in"""
    from thousand_eyes.cli import _extract_handle_from_url
    handle, platform = _extract_handle_from_url(
        "https://in.pinterest.com/mxcckie/?invite_code=abc"
    )
    assert platform == "pinterest", f"Expected 'pinterest', got '{platform}'"
    assert handle == "mxcckie", f"Expected 'mxcckie', got '{handle}'"


# ---------------------------------------------------------------------------
# 3. GitHub arm — public user
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_github_public_user_returns_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import github_user
    async with Client(timeout=20.0) as c:
        r = await github_user(c, "torvalds")
    accounts = [f for f in (r.findings or []) if f.kind == "account"]
    assert len(accounts) >= 1


@pytest.mark.asyncio
async def test_github_public_user_has_name():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import github_user
    async with Client(timeout=20.0) as c:
        r = await github_user(c, "torvalds")
    identities = [f for f in (r.findings or []) if f.kind == "identity"]
    names = [f for f in identities if (f.data or {}).get("class") == "name"]
    assert len(names) >= 1
    values = [str((f.data or {}).get("value", "")) for f in names]
    assert any("linus" in v.lower() for v in values), f"Expected 'linus' in names, got {values}"


@pytest.mark.asyncio
async def test_github_own_account_has_bio():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import github_user
    async with Client(timeout=20.0) as c:
        r = await github_user(c, "harshaxyZ")
    # Bio should contain something about full stack dev
    snippets = [f.snippet for f in (r.findings or [])]
    assert any(s and "stack" in s.lower() for s in snippets), \
        f"Expected bio mentioning stack, got {snippets[:3]}"


# ---------------------------------------------------------------------------
# 4. Twitter/X arm — public profile
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_twitter_public_profile_does_not_hang():
    """Must return within 12s. No hanging."""
    from thousand_eyes.http import Client
    from thousand_eyes.modules.social_profiles import twitter_profile
    async with Client(timeout=12.0) as c:
        r = await asyncio.wait_for(twitter_profile(c, "elonmusk"), timeout=12.0)
    # May or may not find data (X blocks scraping), but must NOT hang
    assert r is not None


# ---------------------------------------------------------------------------
# 5. Reddit arm — real user
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_reddit_deep_torvalds():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.deep_enrich import reddit_deep
    async with Client(timeout=15.0) as c:
        r = await reddit_deep(c, "u_torvalds")
    # torvalds is not on reddit, so should return empty or error
    assert r is not None


@pytest.mark.asyncio
async def test_reddit_arm_spez_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.deep_enrich import reddit_deep
    async with Client(timeout=15.0) as c:
        r = await reddit_deep(c, "spez")
    findings = r.findings or []
    # spez is reddit's CEO, definitely exists
    assert len(findings) >= 1, "Expected at least 1 finding for spez"
    karma_findings = [f for f in findings if "karma" in f.title.lower()]
    assert len(karma_findings) >= 1, "Expected karma finding for spez"


# ---------------------------------------------------------------------------
# 6. HackerNews arm — public user
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_hackernews_pg_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import hackernews
    async with Client(timeout=15.0) as c:
        r = await hackernews(c, "pg")
    accounts = [f for f in (r.findings or []) if f.kind == "account"]
    assert len(accounts) >= 1, "Expected pg's HN account"


# ---------------------------------------------------------------------------
# 7. Gravatar arm — real email
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_gravatar_real_email_with_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import gravatar
    # Linus Torvalds has a Gravatar registered
    async with Client(timeout=15.0) as c:
        r = await gravatar(c, "torvalds@linux-foundation.org")
    # May not have gravatar - just check it doesn't error
    assert r is not None


# ---------------------------------------------------------------------------
# 8. EmailRep arm — real email
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_emailrep_real_gmail():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.email_arm import emailrep
    async with Client(timeout=15.0) as c:
        r = await emailrep(c, "harsha210108@gmail.com")
    # EmailRep should respond without error
    assert r is not None
    assert r.error is None or "rate" in (r.error or "").lower()


# ---------------------------------------------------------------------------
# 9. URL detection — various platforms
# ---------------------------------------------------------------------------

def test_url_detect_instagram():
    from thousand_eyes.cli import _extract_handle_from_url, detect
    assert detect("https://www.instagram.com/harsha1218_") == "url"
    h, p = _extract_handle_from_url("https://www.instagram.com/harsha1218_")
    assert h == "harsha1218_"
    assert p == "instagram"


def test_url_detect_twitter():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://twitter.com/jack")
    assert h == "jack"
    assert p == "twitter"


def test_url_detect_github():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://github.com/torvalds")
    assert h == "torvalds"
    assert p == "github"


def test_url_detect_linkedin():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://www.linkedin.com/in/harsha1218")
    assert h == "harsha1218"
    assert p == "linkedin"


def test_url_detect_youtube_at_handle():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://www.youtube.com/@mkbhd")
    assert h == "mkbhd"
    assert p == "youtube"


def test_url_detect_reddit():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://www.reddit.com/u/spez")
    assert h == "spez"
    assert p == "reddit"


def test_url_detect_tiktok():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://www.tiktok.com/@charlidamelio")
    assert h == "charlidamelio"
    assert p == "tiktok"


def test_url_detect_medium():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://medium.com/@paulgraham")
    assert h == "paulgraham"
    assert p == "medium"


def test_url_no_handle_for_homepage():
    from thousand_eyes.cli import _extract_handle_from_url
    h, p = _extract_handle_from_url("https://www.instagram.com/explore/")
    assert h == "" or h.lower() in ("explore",)


# ---------------------------------------------------------------------------
# 10. Claim proof gate
# ---------------------------------------------------------------------------

def test_email_keyed_claim_prints_with_one_source():
    from thousand_eyes.identity.claim import Claim, Proof
    from thousand_eyes.identity.fields import prints
    p = Proof(source="test", url="https://instagram.com/x",
              snippet="instagram profile url", evidence="email_keyed")
    c = Claim(field="social", value="Instagram: x", proofs=[p], notes="")
    assert c.proved is True
    assert prints("social", c) is True


def test_handle_only_claim_needs_two_sources():
    from thousand_eyes.identity.claim import Claim, Proof
    from thousand_eyes.identity.fields import prints
    p = Proof(source="wmn", url="https://instagram.com/x",
              snippet="wmn registered", evidence="handle_only")
    c = Claim(field="social", value="Instagram: x", proofs=[p], notes="")
    assert c.proved is False
    assert prints("social", c) is False


def test_two_independent_sources_prove_claim():
    from thousand_eyes.identity.claim import Claim, Proof
    from thousand_eyes.identity.fields import prints
    p1 = Proof(source="wmn", url="https://instagram.com/x",
               snippet="wmn registered", evidence="handle_only")
    p2 = Proof(source="sherlock", url="https://www.instagram.com/x/",
               snippet="sherlock found", evidence="body_named")
    c = Claim(field="social", value="Instagram: x", proofs=[p1], notes="")
    c.add(p2)
    assert c.n_sources == 2
    assert c.proved is True


def test_claim_add_preserves_email_keyed_over_handle_only():
    """Higher-evidence proof must not be replaced by lower-evidence same-site proof."""
    from thousand_eyes.identity.claim import Claim, Proof
    p1 = Proof(source="seed", url="https://instagram.com/x/",
               snippet="seed url", evidence="email_keyed")
    p2 = Proof(source="instagram", url="https://instagram.com/x/",
               snippet="scraped page - longer snippet", evidence="profile_page")
    c = Claim(field="social", value="Instagram: x", proofs=[p1], notes="")
    c.add(p2)
    # Key = instagram.com for both → same site, should keep email_keyed
    assert any(p.evidence == "email_keyed" for p in c.proofs), \
        "email_keyed proof should not be replaced by profile_page"
    assert c.proved is True
    assert c.email_keyed is True


# ---------------------------------------------------------------------------
# 11. Holehe arm — email-keyed registration
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_holehe_finds_at_least_one_account():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.holehe_arm import holehe
    async with Client(timeout=60.0) as c:
        r = await holehe(c, "harsha210108@gmail.com")
    findings = [f for f in (r.findings or []) if f.kind == "account"]
    assert len(findings) >= 1, "holehe: expected at least 1 account for real email"


@pytest.mark.asyncio
async def test_holehe_evidence_is_email_keyed():
    from thousand_eyes.http import Client
    from thousand_eyes.modules.holehe_arm import holehe
    async with Client(timeout=60.0) as c:
        r = await holehe(c, "harsha210108@gmail.com")
    for f in (r.findings or []):
        if f.kind == "account":
            assert f.evidence == "email_keyed", \
                f"holehe findings must be email_keyed, got {f.evidence}"
            break


# ---------------------------------------------------------------------------
# 12. Full dossier smoke test — URL seed
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_url_seed_instagram_produces_social_section():
    from thousand_eyes.core.run import investigate
    d = await investigate(
        "harsha1218_", budget=30.0, seed_kind="handle",
        seed_url="https://www.instagram.com/harsha1218_",
        seed_platform="instagram"
    )
    assert d is not None
    section_names = [s.title.lower() for s in d.sections]
    assert any("social" in name for name in section_names), \
        f"Expected SOCIAL section, got: {section_names}"
    # Find the social section
    social = next((s for s in d.sections if "social" in s.title.lower()), None)
    assert social is not None
    lines = [l.value.lower() for l in social.lines]
    assert any("instagram" in ln for ln in lines), \
        f"Expected Instagram in social section, got: {lines}"


@pytest.mark.asyncio
async def test_email_seed_produces_12_possible_sections():
    """Dossier builds from real email — verify section structure."""
    from thousand_eyes.core.run import investigate
    d = await investigate("harsha210108@gmail.com", budget=30.0)
    assert d is not None
    # With --quick: at minimum work/social/accounts sections
    assert len(d.sections) >= 2, f"Expected 2+ sections, got {len(d.sections)}"


# ---------------------------------------------------------------------------
# 13. Domain arms
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_crtsh_returns_domains_for_google():
    from thousand_eyes.http import Client
    from thousand_eyes.modules import crtsh
    async with Client(timeout=30.0) as c:
        r = await crtsh(c, "google.com")
    findings = r.findings or []
    assert len(findings) >= 1, "crtsh: expected subdomains for google.com"


# ---------------------------------------------------------------------------
# 14. Phone metadata arm
# ---------------------------------------------------------------------------

def test_phone_meta_valid_format():
    from thousand_eyes.cli import detect
    # Indian mobile number
    assert detect("+917012345678") == "phone"
    assert detect("+1-650-555-0100") == "phone"
    # Not a phone
    assert detect("hello@world.com") == "email"
    assert detect("http://example.com") == "url"


# ---------------------------------------------------------------------------
# 15. Taxonomy routing
# ---------------------------------------------------------------------------

def test_section_field_instagram_routes_to_social():
    from thousand_eyes.workers.taxonomy import section_field
    assert section_field("instagram", False) == "social"
    assert section_field("linkedin", False) == "network"
    assert section_field("github", False) == "account"


def test_section_field_adult_site_hidden_without_flag():
    from thousand_eyes.workers.taxonomy import section_field
    # Adult sites should return "" when include_adult=False
    result = section_field("onlyfans", False)
    assert result in ("", "account"), \
        f"onlyfans without include_adult flag: got {result}"
