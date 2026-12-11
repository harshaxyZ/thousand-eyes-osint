"""Page fields: what a profile page states, and nothing it does not."""

import asyncio

from thousand_eyes.workers.pagefields import fields_from_html, LABELS, extract


PAGE = """<html><head>
<title>Asha R (@asha) - Example</title>
<meta property="og:title" content="Asha R (@asha)">
<meta property="og:description" content="Backend engineer. Writes about databases.">
<script type="application/ld+json">
{"@type":"Person","name":"Asha R","description":"Backend engineer.",
 "address":{"addressLocality":"Bengaluru","addressCountry":"IN"}}
</script>
</head><body>
<h1>asha</h1>
<p>Joined March 2019</p>
<p>1,234 followers</p>
<a href="https://github.com/asha">github</a>
<a href="https://example.com/about">about</a>
</body></html>"""


def test_reads_the_fields_the_page_states():
    f = fields_from_html(PAGE, "asha", "https://example.com/asha")
    assert f["display_name"] == "Asha R"
    assert "Backend engineer" in f["bio"]
    assert f["joined"] == "March 2019"
    assert f["followers"] == "1.2k"
    assert f["location"] == "Bengaluru, IN"
    assert f["links"] == "https://github.com/asha"


def test_a_page_that_never_names_the_handle_yields_nothing():
    # A lookalike page, or a site that answers 200 for anything: no field may come off it.
    assert fields_from_html(PAGE, "someone_else", "https://example.com/someone_else") == {}


def test_a_page_with_nothing_but_the_handle_invents_no_fields():
    # The handle is there, so the page is this person's, but it states nothing.
    assert fields_from_html("<html><body>asha</body></html>", "asha", "https://x/asha") == {}


def test_labels_are_the_words_the_dossier_prints():
    assert LABELS["display_name"] == "display name"
    assert LABELS["followers"] == "followers"


def test_extract_attaches_the_page_url_as_the_proof():
    class Resp:
        status_code = 200
        text = PAGE

    class Client:
        async def get(self, url, **kw):
            return Resp()

    got = asyncio.run(extract(Client(), "https://example.com/asha", "asha"))
    assert got["display name"] == ("Asha R", "https://example.com/asha")
    assert all(url == "https://example.com/asha" for _v, url in got.values())


def test_extract_is_silent_on_a_refused_page():
    class Resp:
        status_code = 403
        text = PAGE

    class Client:
        async def get(self, url, **kw):
            return Resp()

    assert asyncio.run(extract(Client(), "https://example.com/asha", "asha")) == {}


def test_a_page_title_is_not_a_display_name():
    # "asha - Overview" is the browser tab, not what the person is called.
    html = ('<html><head><title>x</title>'
            '<meta property="og:title" content="asha - Overview"></head><body>asha</body></html>')
    assert "display_name" not in fields_from_html(html, "asha", "https://example.com/asha")


def test_the_sites_own_links_are_not_the_persons_links():
    # docs.example.com is the site talking to itself; github.com/asha is his.
    html = ('<html><body>asha <a href="https://docs.example.com/x">docs</a>'
            ' <a href="https://github.com/asha">gh</a></body></html>')
    f = fields_from_html(html, "asha", "https://example.com/asha")
    assert f.get("links") == "https://github.com/asha"


def test_a_bio_that_names_the_handle_is_the_site_talking():
    # Measured on Telegram: "You can contact @handle right away." That is not a bio.
    html = ('<html><head><meta property="og:description" '
            'content="You can contact @asha right away."></head><body>asha</body></html>')
    assert "bio" not in fields_from_html(html, "asha", "https://example.com/asha")
