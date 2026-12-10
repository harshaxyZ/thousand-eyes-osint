"""The verifier, tested against the pages a real run actually served."""
import pytest

from thousand_eyes.workers.verify import is_probe, names_handle, page_titles, ties_back


def test_a_real_profile_page_names_the_handle():
    # measured: https://www.snapchat.com/@harshaxyZ
    assert names_handle("Härshä (@harshaxyz) | Snapchat Stories, Spotlight & Lenses",
                        "Härshä on Snapchat", "harshaxyZ")
    assert names_handle("Telegram: Contact @harshaxyZ", "Harsh", "harshaxyZ")
    assert names_handle("harshaxyz - Roblox", "harshaxyz's Profile", "harshaxyZ")


def test_a_page_that_answers_for_anything_is_not_a_profile():
    # measured: https://www.twitch.tv/harshaxyZ -> 200, title "Twitch"
    assert not names_handle("Twitch", "Twitch", "harshaxyZ")
    assert not names_handle("Just a moment...", "", "harshaxyZ")


def test_a_404_that_echoes_the_url_is_not_a_profile():
    # measured: rockettube served a 404 whose body contains the handle; the status check
    # rejects it before the title ever matters, and the title is the site's own name.
    title, og = page_titles("<title>Live Gay Video Chat: Meet Men & Chat Online Now on "
                            "RocketTube</title>")
    assert not names_handle(title, og, "harshaxyZ")


def test_username_availability_endpoints_are_never_profiles():
    # measured: both of these came back from a sweep looking like accounts
    assert is_probe("https://auth.roblox.com/v1/usernames/validate?username=harshaxyZ")
    assert is_probe("https://api.x.com/i/users/username_available.json?username=harshaxyZ")
    assert not is_probe("https://www.snapchat.com/@harshaxyZ")


def test_titles_are_read_from_title_or_og_title():
    html = ('<html><head><title>  Harsha  Ramamurthy | Substack </title>'
            '<meta property="og:title" content="Harsha Ramamurthy | Substack"></head>')
    title, og = page_titles(html)
    assert title == "Harsha Ramamurthy | Substack" and og == "Harsha Ramamurthy | Substack"


def test_only_a_page_that_points_back_at_him_counts_as_tied_to_him():
    html = "<html><body>Harsha N · <a href='https://github.com/harshaxyZ'>github</a></body>"
    assert ties_back(html, "harshaxyZ", ["Harsha N"], "") == "the profile names Harsha N"
    assert ties_back("<html>nothing here</html>", "harshaxyZ", ["Harsha N"], "") == ""
    assert "links to github.com/harshaxyZ" in ties_back(
        "<html><a href='https://github.com/harshaxyZ'>gh</a></html>", "harshaxyZ", [], "")
    assert "prints this address" in ties_back(
        "<html>mail: subject12345@gmail.com</html>", "harshaxyZ", [],
        "subject12345@gmail.com")


def test_a_handle_in_the_sites_own_subdomain_counts():
    # measured: harshaxyz.substack.com serves "Harsha Ramamurthy | Substack"
    import asyncio

    from thousand_eyes.workers import verify as V

    class R:
        status_code = 200
        text = "<title>Harsha Ramamurthy | Substack</title>"

    class C:
        async def get(self, url, headers=None):
            return R()

    class Ctx:
        client = C()
        deadline = 1e18

        def remaining(self):
            return 100.0

    res = asyncio.run(V.verify(Ctx(), "https://harshaxyZ.substack.com/", "harshaxyZ"))
    assert res["ok"], res["reason"]


def test_the_positive_path_from_page_to_printed_line():
    """A fixture page, never shipped: the positive path is proven here and not yet on a
    live subject, because nobody's real profile has tied back in a run so far."""
    import asyncio

    from thousand_eyes.identity.claim import Proof
    from thousand_eyes.identity.ledger import ProofLedger
    from thousand_eyes.dossier_model import Dossier
    from thousand_eyes.workers import verify as V

    page = ("<html><head><title>Harsha N (@harshaxyz) - Instagram</title></head>"
            "<body>Harsha N · <a href='https://github.com/harshaxyZ'>github</a></body></html>")

    class R:
        status_code = 200
        text = page

    class C:
        async def get(self, url, headers=None):
            return R()

    class Ctx:
        client = C()
        deadline = 1e18

        def remaining(self):
            return 100.0

    url = "https://www.instagram.com/harshaxyz/"
    res = asyncio.run(V.verify(Ctx(), url, "harshaxyZ"))
    assert res["ok"]
    tied = V.ties_back(res["html"], "harshaxyZ", ["Harsha N"], "subject12345@gmail.com")
    assert tied == "the profile names Harsha N"

    led = ProofLedger()
    led.add("social", "instagram: harshaxyZ",
            Proof(source="instagram", url=url, snippet="tied: " + tied,
                  evidence="profile_page"))
    d = Dossier.from_ledger(led, seed_email="subject12345@gmail.com")
    sec = [s for s in d.sections if s.number == 7][0]
    assert sec.lines[0].text == "Instagram: harshaxyZ"
    assert sec.lines[0].proofs == [url]
