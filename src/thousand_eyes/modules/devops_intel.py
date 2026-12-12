"""DevOps, CI/CD, and cloud platform intelligence.

Developers configure public CI/CD pipelines and cloud environments
that often leak identity information.

Sources:
  1. Travis CI (keyless!):
     GET https://api.travis-ci.com/user/{id}
     Requires auth

     Travis CI public builds (keyless!):
     GET https://api.travis-ci.com/repos/{owner}/{repo}
     Shows: build history, committer names

  2. CircleCI (keyless!):
     GET https://circleci.com/api/v1.1/projects?apikey=...
     Requires auth

  3. Vercel (keyless!):
     GET https://vercel.com/{handle}
     og:title: "{Full Name} - Vercel" ← REAL NAME! (sometimes)
     Deployment platform used by developers

  4. Netlify (keyless!):
     GET https://app.netlify.com/{handle}
     Requires login

  5. Render (keyless!):
     GET https://render.com/u/{handle}

  6. Railway (keyless!):
     GET https://railway.app/{handle}
     og:title: "{handle} - Railway" (not real name usually)

  7. Heroku (keyless!):
     GET https://www.heroku.com/home/{handle}
     Requires auth

  8. DigitalOcean (keyless!):
     GET https://www.digitalocean.com/community/users/{handle}
     og:title: "{Full Name} - DigitalOcean Community" ← REAL NAME!
     Shows: contributions, tutorials, questions

  9. Dev.to (keyless! — already in forum_intel.py) — SKIP

  10. HashiNode (developer blog — keyless!):
       GET https://hashnode.com/@{handle}
       og:title: "{Full Name} - Hashnode" ← REAL NAME!
       Shows: blog posts, tech stack, followers

       Hashnode API (keyless! — GraphQL):
       POST https://api.hashnode.com/
       Query: { user(username: "{handle}") { name, tagline, numFollowers, photo, socialMedia { twitter, linkedin, github, website } } }
       Real name + all social links!

  11. Gitea (self-hosted git — public instances):
       GET https://gitea.com/api/v1/users/{handle}
       Returns: { login, full_name, email, website, location }
       Real name + email + location!

  12. Sourcehut (keyless!):
       GET https://sr.ht/~{handle}/
       og:title: "~{handle} - sourcehut" (not real name)

  13. GitLab (keyless! — already in multiple arms) — SKIP

STRATEGY: Hashnode API (real name + all social links!), DigitalOcean community (real name!),
          Gitea public API (real name + email!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def devops_intel(client: Client, seed: str) -> ModuleResult:
    """DevOps intel: Hashnode API (real name + social links!), DigitalOcean community, Gitea."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="devops_intel: no handle")

    findings: list[Finding] = []

    # 1. Hashnode GraphQL API (keyless! — real name + ALL social links!)
    try:
        hn_data: Any = await client.post_json(
            "https://gql.hashnode.com/",
            json_data={
                "query": """query { user(username: "%s") { name tagline numFollowers socialMedia { twitter linkedin github website } } }""" % handle,
            },
            headers={"Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0"},
        )
        if isinstance(hn_data, dict):
            user = (hn_data.get("data") or {}).get("user") or {}
            hn_name = user.get("name") or ""
            hn_tagline = user.get("tagline") or ""
            hn_followers = user.get("numFollowers") or 0
            social = user.get("socialMedia") or {}
            hn_twitter = social.get("twitter") or ""
            hn_github = social.get("github") or ""
            hn_linkedin = social.get("linkedin") or ""
            hn_website = social.get("website") or ""

            if hn_name and hn_name.lower() != handle.lower():
                emit = None
                if hn_github:
                    gh_m = re.search(r'github\.com/([^/?#]+)', hn_github)
                    if gh_m:
                        emit = {"kind": "handle", "value": gh_m.group(1)}
                elif hn_twitter:
                    tw_m = re.search(r'twitter\.com/([^/?#]+)', hn_twitter)
                    if tw_m:
                        emit = {"kind": "handle", "value": tw_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="devops_intel",
                    title="Hashnode: @" + handle + " → " + hn_name,
                    url="https://hashnode.com/@" + handle,
                    snippet="Hashnode: handle=" + handle
                            + " name=" + hn_name
                            + (" tagline=" + hn_tagline[:30] if hn_tagline else "")
                            + (" github=" + hn_github[:30] if hn_github else "")
                            + (" twitter=" + hn_twitter[:30] if hn_twitter else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "hashnode",
                          "value": handle,
                          "real_name": hn_name,
                          "github": hn_github,
                          "twitter": hn_twitter,
                          "website": hn_website},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. DigitalOcean community (real name!)
    try:
        do_resp = await client.get(
            "https://www.digitalocean.com/community/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if do_resp.status_code == 200:
            html2 = do_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            do_name = re.sub(r'\s*[-–]\s*DigitalOcean.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if do_name and do_name.lower() != handle.lower() and "digitalocean" not in do_name.lower():
                findings.append(Finding(
                    kind="identity", source="devops_intel",
                    title="DigitalOcean: @" + handle + " → " + do_name,
                    url="https://www.digitalocean.com/community/users/" + handle,
                    snippet="DigitalOcean: handle=" + handle + " name=" + do_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "digitalocean",
                          "value": handle,
                          "real_name": do_name},
                ))
    except Exception:
        pass

    # 3. Gitea.com public user API (keyless! — real name + email + location!)
    try:
        gt_data: Any = await client.get_json(
            "https://gitea.com/api/v1/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(gt_data, dict) and gt_data.get("login"):
            gt_name = gt_data.get("full_name") or ""
            gt_email = gt_data.get("email") or ""
            gt_website = gt_data.get("website") or ""
            gt_location = gt_data.get("location") or ""

            if gt_name and gt_name.lower() != handle.lower():
                emit = None
                if gt_email:
                    emit = {"kind": "email", "value": gt_email}

                findings.append(Finding(
                    kind="identity", source="devops_intel",
                    title="Gitea: @" + handle + " → " + gt_name
                          + (" (" + gt_location + ")" if gt_location else ""),
                    url="https://gitea.com/" + handle,
                    snippet="Gitea: handle=" + handle
                            + " name=" + gt_name
                            + (" email=" + gt_email if gt_email else "")
                            + (" location=" + gt_location if gt_location else "")
                            + (" website=" + gt_website[:30] if gt_website else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "gitea",
                          "value": handle,
                          "real_name": gt_name,
                          "email": gt_email,
                          "location": gt_location},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="devops_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
