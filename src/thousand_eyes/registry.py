"""The registry - one place that declares every free, keyless source."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from .http import Client
from .models import ModuleResult

ModuleFn = Callable[[Client, str], Awaitable[ModuleResult]]


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    seeds: tuple
    fn: ModuleFn
    kind: str
    weight: int = 1


def _load():
    from .modules import (
        gravatar, pgp_keys, mail_posture, hudson_rock, xposedornot, xposedornot_analytics, leakcheck,
        pwned_password, crtsh, rdap_domain, github_user, keybase, bluesky,
        mastodon, hackernews, stackexchange, telegram, reddit_arctic,
        ahmia, urlscan, internetdb, hackertarget, wayback, searx, dorks, wikidata, wikipedia, companies_house, sec_fulltext,
        opensanctions, gleif, orcid, gdelt, courtlistener, npm_user, wmn_sweep,
        sherlock_sweep,
        maigret_sweep,
        phone_meta, recovery_probe, bio_dorks,
        chess_com, lichess, codeberg, devto, steam, namemc, user_scanner, ransomware, circadian,
        github_commits, openalex, huggingface, semantic_scholar, brave, brave_dorks,
        yandex_reverse, naver, ubuntu_keyserver, bluesky_name, mastodon_search,
        # new v19 modules
        duolingo, gravatar_extended, spotify_user, github_email,
        protonmail_check, pastebin_user, roblox_user, archive_org, telegram_username,
        cashapp_user, tiktok_user, pinterest_user, handle_metadata,
        linktree_user, beacons_user, instagram_user, youtube_user,
        snapchat_user, discord_lookup, twitter_user,
        reddit_user, tumblr_user, github_search_email,
        hashnode_user, medium_user, leetcode_user, codechef_user,
        stackoverflow_user, quora_user, vimeo_user, replit_user,
        hackerrank_user, codeforces_user, kaggle_user, goodreads_user,
        strava_user, producthunt_user, deviantart_user, huggingface_user,
        wakatime_user,
    )
    return [
        ModuleSpec("user_scanner", ("email",), user_scanner, "account", weight=5),
        ModuleSpec("github_commits", ("email",), github_commits, "account", weight=2),
        ModuleSpec("github_email", ("email",), github_email, "account", weight=1),
        ModuleSpec("gravatar", ("email",), gravatar, "identity"),
        ModuleSpec("gravatar_ext", ("email",), gravatar_extended, "identity"),
        ModuleSpec("duolingo", ("email",), duolingo, "account"),
        ModuleSpec("spotify", ("email", "handle"), spotify_user, "account"),
        ModuleSpec("protonmail", ("email",), protonmail_check, "account"),
        ModuleSpec("pastebin", ("email", "handle"), pastebin_user, "account"),
        ModuleSpec("roblox", ("email", "handle"), roblox_user, "account"),
        ModuleSpec("archive_org", ("email", "handle"), archive_org, "account"),
        ModuleSpec("telegram_check", ("email", "handle"), telegram_username, "account"),
        ModuleSpec("cashapp", ("email", "handle"), cashapp_user, "account"),
        ModuleSpec("tiktok", ("email", "handle"), tiktok_user, "account"),
        ModuleSpec("pinterest", ("email", "handle"), pinterest_user, "account"),
        ModuleSpec("handle_meta", ("email",), handle_metadata, "identity"),
        ModuleSpec("linktree", ("email", "handle"), linktree_user, "account"),
        ModuleSpec("beacons", ("email", "handle"), beacons_user, "account"),
        ModuleSpec("instagram", ("email", "handle"), instagram_user, "account"),
        ModuleSpec("youtube", ("email", "handle"), youtube_user, "account"),
        ModuleSpec("snapchat", ("email", "handle"), snapchat_user, "account"),
        ModuleSpec("discord", ("email", "handle"), discord_lookup, "account"),
        ModuleSpec("twitter_direct", ("email", "handle"), twitter_user, "account"),
        ModuleSpec("reddit_direct", ("email", "handle"), reddit_user, "account"),
        ModuleSpec("tumblr_direct", ("email", "handle"), tumblr_user, "account"),
        ModuleSpec("github_search", ("email",), github_search_email, "exposure"),
        ModuleSpec("hashnode", ("email", "handle"), hashnode_user, "account"),
        ModuleSpec("medium", ("email", "handle"), medium_user, "account"),
        ModuleSpec("leetcode", ("email", "handle"), leetcode_user, "account"),
        ModuleSpec("codechef", ("email", "handle"), codechef_user, "account"),
        ModuleSpec("stackoverflow_direct", ("email", "handle"), stackoverflow_user, "account"),
        ModuleSpec("quora", ("email", "handle"), quora_user, "account"),
        ModuleSpec("vimeo", ("email", "handle"), vimeo_user, "account"),
        ModuleSpec("replit_direct", ("email", "handle"), replit_user, "account"),
        ModuleSpec("hackerrank", ("email", "handle"), hackerrank_user, "account"),
        ModuleSpec("codeforces", ("email", "handle"), codeforces_user, "account"),
        ModuleSpec("kaggle_direct", ("email", "handle"), kaggle_user, "account"),
        ModuleSpec("goodreads", ("email", "handle"), goodreads_user, "account"),
        ModuleSpec("strava", ("email", "handle"), strava_user, "account"),
        ModuleSpec("producthunt", ("email", "handle"), producthunt_user, "account"),
        ModuleSpec("deviantart", ("email", "handle"), deviantart_user, "account"),
        ModuleSpec("huggingface_direct", ("email", "handle"), huggingface_user, "account"),
        ModuleSpec("wakatime", ("email", "handle"), wakatime_user, "account"),
        ModuleSpec("pgp", ("email",), pgp_keys, "key"),
        ModuleSpec("keyserver", ("email",), ubuntu_keyserver, "key"),
        ModuleSpec("mail_posture", ("email", "domain"), mail_posture, "signal"),
        ModuleSpec("hudsonrock", ("email",), hudson_rock, "breach"),
        ModuleSpec("xposedornot", ("email",), xposedornot, "breach"),
        ModuleSpec("xposedornot_analytics", ("email",), xposedornot_analytics, "breach"),
        ModuleSpec("leakcheck", ("email",), leakcheck, "breach"),
        ModuleSpec("pwned_password", ("password",), pwned_password, "breach"),
        ModuleSpec("github", ("handle", "email"), github_user, "account"),
        ModuleSpec("keybase", ("handle", "email"), keybase, "account"),
        ModuleSpec("bluesky", ("handle",), bluesky, "account"),
        ModuleSpec("mastodon", ("handle",), mastodon, "account"),
        ModuleSpec("mastodon_search", ("name",), mastodon_search, "account"),
        ModuleSpec("hackernews", ("handle",), hackernews, "account"),
        ModuleSpec("stackexchange", ("handle",), stackexchange, "account"),
        ModuleSpec("telegram", ("handle",), telegram, "account"),
        ModuleSpec("reddit", ("handle",), reddit_arctic, "account"),
        ModuleSpec("circadian", ("handle",), circadian, "geo"),
        ModuleSpec("npm", ("handle", "email"), npm_user, "account"),
        ModuleSpec("wmn", ("handle",), wmn_sweep, "account", weight=5),
        ModuleSpec("sherlock", ("handle",), sherlock_sweep.sweep, "account", weight=5),
        ModuleSpec("maigret", ("handle",), maigret_sweep.sweep, "account", weight=5),
        ModuleSpec("phone_meta", ("phone",), phone_meta, "identity"),
        ModuleSpec("recovery_probe", ("email",), recovery_probe, "exposure", weight=3),
        ModuleSpec("bio_dorks", ("name",), bio_dorks, "exposure", weight=2),
        ModuleSpec("chess_com", ("handle",), chess_com, "account"),
        ModuleSpec("lichess", ("handle",), lichess, "account"),
        ModuleSpec("codeberg", ("handle",), codeberg, "account"),
        ModuleSpec("devto", ("handle",), devto, "account"),
        ModuleSpec("steam", ("handle",), steam, "account"),
        ModuleSpec("namemc", ("handle",), namemc, "account"),
        ModuleSpec("ransomware", ("domain", "name"), ransomware, "breach"),
        ModuleSpec("crtsh", ("domain",), crtsh, "signal"),
        ModuleSpec("rdap", ("domain",), rdap_domain, "signal"),
        ModuleSpec("urlscan", ("domain",), urlscan, "signal"),
        ModuleSpec("internetdb", ("domain",), internetdb, "signal"),
        ModuleSpec("hackertarget", ("domain",), hackertarget, "signal"),
        ModuleSpec("wayback", ("domain", "handle", "email"), wayback, "exposure"),
        ModuleSpec("ahmia", ("email", "handle"), ahmia, "exposure"),
        ModuleSpec("naver", ("email", "handle", "domain", "name"), naver, "exposure", weight=2),
        ModuleSpec("brave", ("email", "handle", "domain", "name"), brave, "exposure", weight=2),
        ModuleSpec("yandex_reverse", ("image",), yandex_reverse, "exposure", weight=3),
        ModuleSpec("brave_dorks", ("email", "handle"), brave_dorks, "exposure", weight=3),
        ModuleSpec("searx", ("email", "handle"), searx, "exposure"),
        ModuleSpec("dorks", ("email", "handle"), dorks, "exposure"),
        ModuleSpec("wikidata", ("name", "handle"), wikidata, "record"),
        ModuleSpec("wikipedia", ("name", "handle"), wikipedia, "record"),
        ModuleSpec("companies_house", ("name",), companies_house, "record"),
        ModuleSpec("sec_fulltext", ("name",), sec_fulltext, "exposure", weight=2),
        ModuleSpec("opensanctions", ("name",), opensanctions, "record"),
        ModuleSpec("gleif", ("name", "domain"), gleif, "record"),
        ModuleSpec("orcid", ("name",), orcid, "record"),
        ModuleSpec("openalex", ("name",), openalex, "record"),
        ModuleSpec("semantic_scholar", ("name",), semantic_scholar, "record"),
        ModuleSpec("huggingface", ("handle", "email"), huggingface, "account"),
        ModuleSpec("gdelt", ("name", "handle"), gdelt, "exposure"),
        ModuleSpec("courtlistener", ("name",), courtlistener, "record"),
    ]


MODULES = _load()
SEED_TYPES = ("email", "handle", "domain", "name", "password", "url", "image", "phone")
BY_NAME = {m.name: m for m in MODULES}
