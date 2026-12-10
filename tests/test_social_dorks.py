"""The dork arm, tested against the rows a real search actually returned."""
import asyncio

import pytest

import importlib

# the package re-exports a same-named function, so resolve the module itself
SD = importlib.import_module("thousand_eyes.modules.social_dorks")

# measured: site:linkedin.com "harshaxyZ" and site:instagram.com "harshaxyZ"
LINKEDIN_ROWS = [
    ("https://www.linkedin.com/", "Log In or Sign Up | LinkedIn", ""),
    ("https://www.linkedin.com/login/", "LinkedIn Login, Sign in | LinkedIn", ""),
    ("https://in.linkedin.com/company/linkedin", "LinkedIn | LinkedIn", ""),
    ("https://ph.linkedin.com/in/janeen-kay-camarce-rpm-chra-0259b5299", "Janeen Kay", ""),
]
INSTAGRAM_ROWS = [
    ("https://www.instagram.com/harshaxyz/", "_1227_ (@harshaxyz)", ""),
    ("https://www.instagram.com/subjectxyz_091004/", "(@subjectxyz_091004)", ""),
    ("https://lookaside.instagram.com/seo/google_widget/crawler/?media_id=1", "x", ""),
]


def test_a_login_page_and_a_company_page_are_not_profiles():
    for url, _, _ in LINKEDIN_ROWS:
        assert not SD.profile_url("linkedin.com", url, "harshaxyZ")


def test_a_handle_that_merely_contains_the_handle_is_a_different_person():
    assert SD.profile_url("instagram.com", "https://www.instagram.com/harshaxyz/", "harshaxyZ")
    assert not SD.profile_url("instagram.com",
                              "https://www.instagram.com/subjectxyz_091004/", "harshaxyZ")


def test_the_arm_keeps_only_the_exact_profile(monkeypatch):
    async def fake_rows(client, q, timeout=25.0):
        return (INSTAGRAM_ROWS if "instagram" in q else LINKEDIN_ROWS), True

    monkeypatch.setattr(SD, "serp_rows", fake_rows)
    res = asyncio.run(SD.social_dorks(None, "harshaxyZ"))
    urls = [f.url for f in res.findings]
    assert urls == ["https://www.instagram.com/harshaxyz/"]
    # and it is a candidate, not a claim: handle_only, never body_named
    assert res.findings[0].evidence == "handle_only"


def test_an_unavailable_backend_is_a_gap_not_an_absence(monkeypatch):
    async def fake_rows(client, q, timeout=25.0):
        return [], False

    monkeypatch.setattr(SD, "serp_rows", fake_rows)
    res = asyncio.run(SD.social_dorks(None, "harshaxyZ"))
    assert res.findings == [] and res.error and "unavailable" in res.error
