"""Which section an account belongs in.

The brief asks for socials and professional networks as their own sections, not buried in
a list of three thousand. An account's section is a property of the platform, so it lives
here rather than in the dossier, and anything unrecognised stays in the general list where
it cannot mislead.

Adult platforms are excluded by default: an unconfirmed line about an adult site is the
cheapest thing on the page to leave out and the most expensive to get wrong, and a tool
that reports it without being asked is a tool people stop trusting. The rule is a scope
choice, not a claim about the account, so the verifier is untouched - the category is
simply not reported unless the run asks for it.
"""

import re

SOCIAL = {
    "instagram", "facebook", "x", "twitter", "reddit", "snapchat", "telegram",
    "pinterest", "tiktok", "youtube", "youtubeuser", "clubhouse",
    "bluesky", "mastodon", "threads", "discord", "tumblr", "flickr", "vk", "twitch",
    "lastfm", "soundcloud", "bandcamp", "patreon", "strava", "quora", "askfm",
    "goodreads", "substack",
}

NETWORK = {
    "linkedin", "wellfound", "angel", "angellist", "xing", "orcid", "researchgate",
    "stackoverflow", "stackexchange", "devto", "medium", "behance", "dribbble", "kaggle",
    "hackernews", "producthunt", "aboutme",
    "codeforces", "leetcode", "hackerrank", "atcoder", "topcoder", "codepen", "replit",
    "figma", "crunchbase", "huggingface", "academia", "hackerearth", "kickstarter",
    "etsy", "gumroad", "vk", "instructables", "pypi", "npmkg",
}

ADULT = {
    "xhamster", "pornhub", "xvideos", "xnxx", "redtube", "youporn", "chaturbate",
    "onlyfans", "fansly", "stripchat", "bongacams", "livejasmin", "cam4", "spankbang",
    "eporner", "hqporner", "motherless", "fetlife", "adultfriendfinder", "ashleymadison",
}


def section_field(platform: str, include_adult: bool = False) -> str:
    """The claim field this platform's account belongs to, or "" when not reported."""
    # Arms name the same site differently: "YouTube User", "youtube_user2", "youtube".
    # Normalise to letters and digits, then drop a trailing counter.
    p = re.sub(r"[^a-z0-9]", "", str(platform or "").lower())
    p = re.sub(r"\d+$", "", p)
    if p in ADULT:
        return "account" if include_adult else ""
    if p in SOCIAL:
        return "social"
    if p in NETWORK:
        return "network"
    return "account"
