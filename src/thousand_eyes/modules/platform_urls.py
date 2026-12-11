"""Platform URL resolver - maps platform names to profile URL patterns.

When user-scanner finds "Instagram: Registered" for handle "harsha210108",
this module turns it into "https://www.instagram.com/harsha210108/" - a real
clickable link. No HTTP request needed; just string interpolation.

The map is ordered: common social platforms first, then niche ones.
"""

from __future__ import annotations

_MAP = {
    # --- Social ---
    "instagram": "https://www.instagram.com/{h}/",
    "facebook": "https://www.facebook.com/{h}",
    "twitter": "https://twitter.com/{h}",
    "x": "https://x.com/{h}",
    "tiktok": "https://www.tiktok.com/@{h}",
    "snapchat": "https://www.snapchat.com/add/{h}",
    "reddit": "https://www.reddit.com/user/{h}",
    "youtube": "https://www.youtube.com/@{h}",
    "twitch": "https://www.twitch.tv/{h}",
    "telegram": "https://t.me/{h}",
    "discord": "https://discord.com/users/{h}",
    "threads": "https://www.threads.net/@{h}",
    "bluesky": "https://bsky.app/profile/{h}.bsky.social",
    "mastodon": "https://mastodon.social/@{h}",
    "pinterest": "https://www.pinterest.com/{h}/",
    "tumblr": "https://{h}.tumblr.com/",
    "quora": "https://www.quora.com/profile/{h}",
    "vk": "https://vk.com/{h}",
    "ok.ru": "https://ok.ru/{h}",
    "weibo": "https://weibo.com/{h}",
    "9gag": "https://9gag.com/u/{h}",
    "ifunny": "https://ifunny.co/user/{h}",
    "imgur": "https://imgur.com/user/{h}",
    "mewe": "https://mewe.com/i/{h}",
    "minds": "https://www.minds.com/{h}",
    "gab": "https://gab.com/{h}",
    "parler": "https://parler.com/{h}",
    "gettr": "https://gettr.com/user/{h}",
    "truth social": "https://truthsocial.com/@{h}",
    "clubhouse": "https://www.joinclubhouse.com/@{h}",
    "periscope": "https://www.pscp.tv/{h}",
    "dailymotion": "https://www.dailymotion.com/{h}",
    "vimeo": "https://vimeo.com/{h}",
    "flickr": "https://www.flickr.com/people/{h}",
    "vsco": "https://vsco.co/{h}/gallery",
    # --- Professional / Dev ---
    "github": "https://github.com/{h}",
    "gitlab": "https://gitlab.com/{h}",
    "codeberg": "https://codeberg.org/{h}",
    "bitbucket": "https://bitbucket.org/{h}",
    "linkedin": "https://www.linkedin.com/in/{h}",
    "stackoverflow": "https://stackoverflow.com/users/{h}",
    "stackexchange": "https://stackexchange.com/users/{h}",
    "hackernews": "https://news.ycombinator.com/user?id={h}",
    "dev.to": "https://dev.to/{h}",
    "medium": "https://medium.com/@{h}",
    "substack": "https://{h}.substack.com",
    "hashnode": "https://hashnode.com/@{h}",
    "npm": "https://www.npmjs.com/~{h}",
    "pypi": "https://pypi.org/user/{h}",
    "dockerhub": "https://hub.docker.com/u/{h}",
    "huggingface": "https://huggingface.co/{h}",
    "kaggle": "https://www.kaggle.com/{h}",
    "leetcode": "https://leetcode.com/{h}",
    "codeforces": "https://codeforces.com/profile/{h}",
    "hackerrank": "https://www.hackerrank.com/{h}",
    "hackerearth": "https://www.hackerearth.com/@{h}",
    "codechef": "https://www.codechef.com/users/{h}",
    "topcoder": "https://www.topcoder.com/members/{h}",
    "replit": "https://replit.com/@{h}",
    "keybase": "https://keybase.io/{h}",
    "about.me": "https://about.me/{h}",
    "angel.co": "https://angel.co/u/{h}",
    "producthunt": "https://www.producthunt.com/@{h}",
    "crunchbase": "https://www.crunchbase.com/person/{h}",
    "xing": "https://www.xing.com/profile/{h}",
    "academia.edu": "https://independent.academia.edu/{h}",
    "researchgate": "https://www.researchgate.net/profile/{h}",
    "orcid": "https://orcid.org/0000-0000-0000-{h}",
    "pastebin": "https://pastebin.com/u/{h}",
    # --- Music / Creative ---
    "spotify": "https://open.spotify.com/user/{h}",
    "soundcloud": "https://soundcloud.com/{h}",
    "bandcamp": "https://{h}.bandcamp.com",
    "last.fm": "https://www.last.fm/user/{h}",
    "mixcloud": "https://www.mixcloud.com/{h}/",
    "audiomack": "https://audiomack.com/{h}",
    "reverbnation": "https://www.reverbnation.com/{h}",
    "behance": "https://www.behance.net/{h}",
    "dribbble": "https://dribbble.com/{h}",
    "artstation": "https://www.artstation.com/{h}",
    "deviantart": "https://www.deviantart.com/{h}",
    "pixiv": "https://www.pixiv.net/en/users/{h}",
    "500px": "https://500px.com/p/{h}",
    "unsplash": "https://unsplash.com/@{h}",
    "sketchfab": "https://sketchfab.com/{h}",
    "thingiverse": "https://www.thingiverse.com/{h}",
    "ko-fi": "https://ko-fi.com/{h}",
    "patreon": "https://www.patreon.com/{h}",
    "buymeacoffee": "https://www.buymeacoffee.com/{h}",
    "linktree": "https://linktr.ee/{h}",
    # --- Gaming ---
    "steam": "https://steamcommunity.com/id/{h}",
    "psn": "https://psnprofiles.com/{h}",
    "xbox": "https://xboxgamertag.com/{h}",
    "minecraft": "https://namemc.com/profile/{h}",
    "roblox": "https://www.roblox.com/user.aspx?username={h}",
    "epicgames": "https://fortnitetracker.com/profile/all/{h}",
    "battlenet": "https://playoverwatch.com/en-us/career/{h}/",
    "itch.io": "https://{h}.itch.io/",
    "speedrun": "https://www.speedrun.com/users/{h}",
    "chess.com": "https://www.chess.com/member/{h}",
    "lichess": "https://lichess.org/@/{h}",
    "myanimelist": "https://myanimelist.net/profile/{h}",
    "anilist": "https://anilist.co/user/{h}",
    "kitsu": "https://kitsu.app/users/{h}",
    # --- Entertainment / Content ---
    "letterboxd": "https://letterboxd.com/{h}/",
    "goodreads": "https://www.goodreads.com/user/show/{h}",
    "wattpad": "https://www.wattpad.com/user/{h}",
    "archiveofourown": "https://archiveofourown.org/users/{h}",
    "imdb": "https://www.imdb.com/user/{h}",
    "disqus": "https://disqus.com/by/{h}/",
    "furaffinity": "https://www.furaffinity.net/user/{h}",
    "newgrounds": "https://{h}.newgrounds.com",
    "kongregate": "https://www.kongregate.com/accounts/{h}",
    # --- Shopping / Freelance ---
    "etsy": "https://www.etsy.com/shop/{h}",
    "ebay": "https://www.ebay.com/usr/{h}",
    "fiverr": "https://www.fiverr.com/{h}",
    "redbubble": "https://www.redbubble.com/people/{h}",
    "society6": "https://society6.com/{h}",
    "poshmark": "https://poshmark.com/closet/{h}",
    "depop": "https://www.depop.com/{h}/",
    # --- Fitness ---
    "strava": "https://www.strava.com/athletes/{h}",
    "garmin": "https://connect.garmin.com/modern/profile/{h}",
    "nike": "https://www.nike.com/member/profile/{h}",
    # --- Finance / Commerce ---
    "cashapp": "https://cash.app/${h}",
    "venmo": "https://account.venmo.com/{h}",
    "paypal.me": "https://paypal.me/{h}",
    "revolut": "https://revolut.me/{h}",
    # --- Travel / Lifestyle ---
    "couchsurfing": "https://www.couchsurfing.com/people/{h}",
    "tripadvisor": "https://www.tripadvisor.com/members/{h}",
    "untappd": "https://untappd.com/user/{h}",
    "vivino": "https://www.vivino.com/users/{h}",
    # --- Education ---
    "duolingo": "https://www.duolingo.com/profile/{h}",
    "codecademy": "https://www.codecademy.com/profiles/{h}",
    "khanacademy": "https://www.khanacademy.org/profile/{h}",
    "coursera": "https://www.coursera.org/user/{h}",
    "udemy": "https://www.udemy.com/user/{h}",
    # --- Generic catch-alls ---
    "myspace": "https://myspace.com/{h}",
    "gravatar": "https://gravatar.com/{h}",
    "wikipedia": "https://en.wikipedia.org/wiki/User:{h}",
    "wikidot": "https://www.wikidot.com/user:info/{h}",
    "naverme": "https://me.naver.com/{h}",
    "osu": "https://osu.ppy.sh/users/{h}",
    "gitlab (self)": "https://gitlab.com/{h}",
    "gitea": "https://gitea.com/{h}",
    "npm (mirror)": "https://www.npmjs.com/~{h}",
    "github gist": "https://gist.github.com/{h}",
    "twitter (old)": "https://twitter.com/{h}",
    # --- Content ---
    "linktree": "https://linktr.ee/{h}",
    "carrd": "https://{h}.carrd.co",
    "bento": "https://bento.me/{h}",
    "who.is": "https://who.is/whois/{h}",
    "archive.org": "https://archive.org/search?query=uploader:({h})",
    "internet archive": "https://archive.org/search?query=uploader:({h})",
}

# Normalize platform name to URL pattern
_LOWER_MAP = {k.lower(): v for k, v in _MAP.items()}

# Common platform name aliases used by user-scanner
_ALIASES = {
    "twitter (old)": "twitter",
    "x (twitter)": "x",
    "instagram (private)": "instagram",
    "steam community": "steam",
    "stackoverflow (meta)": "stackoverflow",
    "github gist": "github",
    "ask.fm": "ask",
    "ask": "https://ask.fm/{h}",
    "tumblr (blog)": "tumblr",
    "wordpress": "https://{h}.wordpress.com",
    "blogspot": "https://{h}.blogspot.com",
    "livejournal": "https://www.livejournal.com/profile?user={h}",
    "dreamwidth": "https://www.dreamwidth.org/profile?user={h}",
    "cohost": "https://cohost.org/{h}",
    "cara": "https://cara.app/{h}",
    "boosty": "https://boosty.to/{h}",
    "gitlab pages": "https://{h}.gitlab.io",
    "codepen": "https://codepen.io/{h}",
    "jsfiddle": "https://jsfiddle.net/user/{h}/",
    "glitch": "https://glitch.com/@{h}",
    "repl.it": "https://replit.com/@{h}",
    "heroku": "https://www.heroku.com",
    "netlify": "https://app.netlify.com",
    "vercel": "https://vercel.com/{h}",
    "npm (scoped)": "https://www.npmjs.com/~{h}",
    "giphy": "https://giphy.com/{h}",
    "tenor": "https://tenor.com/users/{h}",
    "imgur (gallery)": "https://imgur.com/user/{h}",
    "reddit (old)": "https://old.reddit.com/user/{h}",
    "linktr.ee": "https://linktr.ee/{h}",
    "carrd": "https://{h}.carrd.co",
}

# Merge aliases into lower map
for _alias_key, _alias_val in _ALIASES.items():
    if isinstance(_alias_val, str) and _alias_val in _LOWER_MAP:
        _LOWER_MAP[_alias_key.lower()] = _LOWER_MAP[_alias_val]
    elif isinstance(_alias_val, str) and "{h}" in _alias_val:
        _LOWER_MAP[_alias_key.lower()] = _alias_val


def resolve(platform: str, handle: str) -> str:
    """Return a profile URL for a platform+handle pair, or '' if unknown.

    Tries exact match, then case-insensitive, then partial match on platform
    name substrings. Returns '' only when no pattern is found.
    """
    if not platform or not handle:
        return ""
    # Strip common prefixes user-scanner adds
    p = platform.lower().strip()
    for pref in ("registered: ", "account: ", "[✔] ", ""):
        if p.startswith(pref):
            p = p[len(pref):]
    p = p.strip()
    # 1. Exact match
    pat = _LOWER_MAP.get(p)
    if pat:
        return pat.replace("{h}", handle)
    # 2. Substring match (platform name contains map key)
    for key, url_pat in _LOWER_MAP.items():
        if key in p or p in key:
            return url_pat.replace("{h}", handle)
    return ""


def enrich_findings(findings: list, seed: str) -> list:
    """Walk a list of findings and fill in missing URLs using the resolver."""
    handle = seed.split("@")[0] if "@" in seed else seed
    for f in findings:
        if f.kind == "account" and not (f.url or "").startswith("http"):
            platform = str((f.data or {}).get("platform") or "").strip()
            if not platform and ":" in (f.title or ""):
                platform = f.title.split(":", 1)[0].strip()
            url = resolve(platform, handle)
            if url:
                f.url = url
                if f.data:
                    f.data.pop("url_resolved", None)
                    f.data["handle"] = handle
    return findings
