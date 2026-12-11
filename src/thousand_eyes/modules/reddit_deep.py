"""Reddit deep intelligence — post history, subreddit analysis, comment keywords.

Reddit is surprisingly rich for OSINT:
  1. Reddit JSON API (completely keyless!):
     GET https://www.reddit.com/user/{handle}/about.json
     Returns: name, id, created_utc (account age!), link_karma, comment_karma,
              has_verified_email, is_gold, is_mod, icon_img

  2. Post history (most informative!):
     GET https://www.reddit.com/user/{handle}/submitted.json?sort=new&limit=100
     Returns: title, subreddit, url, created_utc
     Subreddit pattern: /r/boston → location, /r/webdev → skills

  3. Comment history:
     GET https://www.reddit.com/user/{handle}/comments.json?sort=new&limit=100
     Returns: body (comment text), subreddit, link_id
     Body text: email extraction, self-mentions of name, job, city

  4. Top posts (self-posts = text posts):
     GET https://www.reddit.com/user/{handle}/submitted.json?sort=top&limit=25
     Self posts contain long-form text → more extractable data

  5. Pushshift API (archival comments):
     GET https://api.pushshift.io/reddit/comment/search/?author={handle}&size=10
     Historical comments including deleted ones (ethical note: they deleted them)

  6. Reddit user flair/awards:
     Subreddit-specific flairs reveal membership in location-based subs

OSINT patterns:
  - Posting in /r/{city} → location
  - Posting in /r/{university} → education
  - Posting in /r/{language} or /r/{framework} → tech stack
  - Using same handle across username search (confirmed linkage)
  - "I work at {company}" patterns in comments
  - Self-posts in /r/forhire, /r/freelance → email contact info
"""
from __future__ import annotations

import re
import time

from ..http import Client, describe
from ..models import Finding, ModuleResult


# Subreddit patterns that reveal identity
LOCATION_SUBS = {
    "boston", "nyc", "losangeles", "chicago", "seattle", "london", "toronto",
    "berlin", "india", "bangalore", "mumbai", "delhi", "australia", "canada",
    "unitedkingdom", "france", "germany", "japan", "korea", "china", "russia",
    "brazil", "mexico", "amsterdam", "paris", "hongkong", "singapore",
}
WORK_SUBS = {
    "cscareerquestions", "forhire", "freelance", "remotework", "startups",
    "entrepreneur", "smallbusiness", "consulting", "jobs", "careerguidance",
}
TECH_SUBS = {
    "python", "javascript", "typescript", "golang", "rust", "java", "cpp",
    "learnprogramming", "webdev", "devops", "machinelearning", "datascience",
    "netsec", "cybersecurity", "aws", "kubernetes", "docker",
}
EDU_SUBS = {
    "college", "university", "mit", "stanford", "harvard", "berkeley", "gatech",
    "cmu", "oxforduni", "cambridge", "nyu", "ucla", "columbia",
}


async def reddit_deep(client: Client, seed: str) -> ModuleResult:
    """Reddit deep profile: account age, subreddit analysis, self-mention extraction."""
    handle = seed.strip().lstrip("u/")
    if not handle:
        return ModuleResult(skipped="reddit_deep: no handle")

    findings: list[Finding] = []
    headers = {"User-Agent": "thousand-eyes-osint/1.0"}

    # 1. Account about (keyless JSON API)
    try:
        about = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/about.json",
            headers=headers,
            timeout=5.0,
        )
        if isinstance(about, dict):
            data = about.get("data") or {}
            if data.get("name"):
                created = data.get("created_utc") or 0
                link_k = data.get("link_karma") or 0
                comment_k = data.get("comment_karma") or 0
                is_mod = data.get("is_mod")
                gold = data.get("is_gold")
                account_age = ""
                if created:
                    # Years ago
                    years = (time.time() - float(created)) / (365.25 * 24 * 3600)
                    account_age = str(round(years, 1)) + " yrs"

                findings.append(Finding(
                    kind="account", source="reddit_deep",
                    title="Reddit u/" + handle
                          + (" | " + account_age if account_age else "")
                          + " | karma: " + str(link_k + comment_k)
                          + (" | mod" if is_mod else "")
                          + (" | gold" if gold else ""),
                    url="https://www.reddit.com/user/" + handle,
                    snippet="Reddit: age=" + account_age + " link_karma=" + str(link_k)
                            + " comment_karma=" + str(comment_k) + " is_mod=" + str(is_mod),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "reddit"},
                ))
    except Exception:
        pass

    # 2. Post history analysis
    try:
        posts = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/submitted.json",
            params={"sort": "new", "limit": "50"},
            headers=headers,
            timeout=5.0,
        )
        if isinstance(posts, dict):
            items = (posts.get("data") or {}).get("children") or []
            subreddits = []
            for item in items:
                d = item.get("data") or {}
                sub = (d.get("subreddit") or "").lower()
                if sub:
                    subreddits.append(sub)

            if subreddits:
                # Location signals
                locs = [s for s in subreddits if s in LOCATION_SUBS]
                if locs:
                    top_loc = max(set(locs), key=locs.count)
                    findings.append(Finding(
                        kind="identity", source="reddit_deep",
                        title="Reddit location signal: r/" + top_loc,
                        url="https://www.reddit.com/r/" + top_loc,
                        snippet="Most frequent location subreddit: r/" + top_loc
                                + " (appeared " + str(locs.count(top_loc)) + "x)",
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": top_loc},
                    ))

                # Work/career signals
                work_subs = [s for s in subreddits if s in WORK_SUBS]
                if work_subs:
                    top_work = max(set(work_subs), key=work_subs.count)
                    findings.append(Finding(
                        kind="signal", source="reddit_deep",
                        title="Reddit career activity: r/" + top_work,
                        url="https://www.reddit.com/r/" + top_work,
                        snippet="Career subreddit: r/" + top_work,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "career_sub=" + top_work},
                    ))

                # Tech stack signals
                tech_subs = [s for s in subreddits if s in TECH_SUBS]
                if len(set(tech_subs)) >= 2:
                    tech_set = sorted(set(tech_subs))[:5]
                    findings.append(Finding(
                        kind="signal", source="reddit_deep",
                        title="Reddit tech interests: " + ", ".join(tech_set),
                        url="https://www.reddit.com/user/" + handle,
                        snippet="Tech subreddits: " + ", ".join(tech_set),
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "tech_subs=" + ",".join(tech_set)},
                    ))
    except Exception:
        pass

    # 3. Comment history — text mining
    try:
        comments = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/comments.json",
            params={"sort": "new", "limit": "50"},
            headers=headers,
            timeout=5.0,
        )
        if isinstance(comments, dict):
            items = (comments.get("data") or {}).get("children") or []
            all_text = ""
            for item in items[:25]:
                body = (item.get("data") or {}).get("body") or ""
                all_text += " " + body

            # Email extraction from comments
            emails = re.findall(
                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', all_text)
            for em in emails[:1]:
                em_lower = em.lower()
                if not em_lower.endswith(("@reddit.com", "@example.com")):
                    findings.append(Finding(
                        kind="identity", source="reddit_deep",
                        title="Email in Reddit comments: " + em_lower,
                        url="https://www.reddit.com/user/" + handle + "/comments",
                        snippet="Email extracted from Reddit comment text: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))

            # "I work at X" / "I'm a X at Y" patterns
            work_patterns = re.findall(
                r"I(?:'m| am) (?:a |an )?([a-zA-Z][\w\s]{3,40})(?:at|@|for) ([A-Z][\w\s]{2,40})",
                all_text)
            for role, company in work_patterns[:1]:
                findings.append(Finding(
                    kind="identity", source="reddit_deep",
                    title="Reddit self-mention: " + role.strip() + " at " + company.strip(),
                    url="https://www.reddit.com/user/" + handle + "/comments",
                    snippet="Reddit self-mention: role=" + role.strip()
                            + " company=" + company.strip(),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": company.strip()},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="reddit_deep: no data for u/" + handle)
    return ModuleResult(findings=findings)
