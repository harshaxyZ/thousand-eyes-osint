from thousand_eyes.models import Finding
from thousand_eyes.score import correlate, constellation, handle_uniqueness, identifiability


def test_handle_uniqueness_rare_beats_common():
    assert handle_uniqueness(1, 700) > handle_uniqueness(300, 700)
    assert 0.0 <= handle_uniqueness(0, 700) <= 1.0


def test_identifiability_grows_with_evidence():
    bare = identifiability([], 700, 0)
    rich = identifiability(
        [Finding(kind="breach", source="s", title="b", data={"breach": "A"}),
         Finding(kind="breach", source="s", title="b2", data={"breach": "B"})]
        + [Finding(kind="account", source="s", title="a", confidence=0.9)] * 3
        + [Finding(kind="identity", source="s", title="n", confidence=0.9),
           Finding(kind="record", source="s", title="r")], 700, 3)
    assert rich["score"] > bare["score"]
    assert rich["anchors"] >= 3
    assert rich["fixes"]
    assert all(isinstance(p, int) for p, _ in rich["fixes"])


def test_score_is_bounded_and_has_a_verdict():
    out = identifiability([], 0, 0)
    assert 0 <= out["score"] <= 100
    assert "attacker needs" in out["verdict"]


def test_constellation_groups_by_shared_cluster():
    fs = [
        Finding(kind="account", source="s", title="a", evidence="pHash", data={"constellation": ["ch"]}),
        Finding(kind="account", source="s", title="b", evidence="bio_link", data={"constellation": ["ch"]}),
        Finding(kind="account", source="s", title="c", evidence="handle_only", data={"constellation": ["other"]}),
    ]
    cons = constellation(fs)
    assert cons[0]["size"] == 2 and cons[0]["score"] > cons[1]["score"]


def test_correlate_links_shared_handle_across_platforms():
    fs = [
        Finding(kind="account", source="wmn", title="GitHub: subject12345", data={"platform": "github"}),
        Finding(kind="account", source="wmn", title="Reddit: subject12345", data={"platform": "reddit"}),
        Finding(kind="identity", source="github", title="name", data={"class": "name", "value": "Harsha N"}),
        Finding(kind="identity", source="site2", title="name", data={"class": "name", "value": "Harsha N"}),
    ]
    out = correlate(fs)
    assert any(l["type"] == "handle_reuse" for l in out["links"])
    assert any(l["type"] == "shared_name" and l["score"] > 0.9 for l in out["links"])
    assert all("evidence" in l for l in out["links"])


def test_correlate_refuses_to_link_a_single_platform():
    fs = [Finding(kind="account", source="wmn", title="GitHub: solo", data={"platform": "github"})]
    assert correlate(fs)["links"] == []
