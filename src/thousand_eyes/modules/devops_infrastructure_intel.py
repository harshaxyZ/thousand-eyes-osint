"""DevOps, infrastructure, and cloud developer community arms."""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def docker_hub_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Docker Hub user profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://hub.docker.com/v2/users/{h}/",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        full_name = d.get("full_name") or h
        username = d.get("username") or h
        bio = (d.get("company") or d.get("location") or "")[:100]
        # Get public repos count
        r2 = await client.get(
            f"https://hub.docker.com/v2/repositories/{h}/?page_size=1",
            headers={"Accept": "application/json", **_UA}
        )
        repo_count = 0
        if r2.status_code == 200:
            d2 = r2.json() or {}
            repo_count = d2.get("count") or 0
        url = f"https://hub.docker.com/u/{username}"
        snippet = f"Docker Hub: {full_name or username}"
        if repo_count:
            snippet += f" — {repo_count} repositories"
        if bio:
            snippet += f" / {bio}"
        return ModuleResult(findings=[Finding(
            kind="account", source="docker_hub_intel",
            title=f"Docker Hub: {full_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "docker_hub", "value": h,
                  "url": url, "display_name": username, "real_name": full_name,
                  "repos": repo_count, "bio": bio},
        )])
    except Exception:
        return ModuleResult()

async def hashicorp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """HashiCorp Discuss community profile (Discourse JSON)."""
        h = _h(seed)
        r = await client.get(
            f"https://discuss.hashicorp.com/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        trust_level = user.get("trust_level") or 0
        url = f"https://discuss.hashicorp.com/u/{username}"
        snippet = f"HashiCorp Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="hashicorp_intel",
            title=f"HashiCorp: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hashicorp", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def kubernetes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kubernetes community Discourse profile."""
        h = _h(seed)
        r = await client.get(
            f"https://discuss.kubernetes.io/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://discuss.kubernetes.io/u/{username}"
        snippet = f"Kubernetes Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="kubernetes_intel",
            title=f"Kubernetes: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kubernetes", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def grafana_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Grafana community Discourse profile."""
        h = _h(seed)
        r = await client.get(
            f"https://community.grafana.com/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://community.grafana.com/u/{username}"
        snippet = f"Grafana Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="grafana_intel",
            title=f"Grafana: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "grafana", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def jenkins_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Jenkins CI community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://community.jenkins.io/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://community.jenkins.io/u/{username}"
        snippet = f"Jenkins Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="jenkins_intel",
            title=f"Jenkins: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jenkins", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def elastic_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Elastic (Elasticsearch) community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://discuss.elastic.co/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://discuss.elastic.co/u/{username}"
        snippet = f"Elastic Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="elastic_intel",
            title=f"Elastic: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "elastic", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def atlassian_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Atlassian (Jira/Confluence) community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://community.atlassian.com/t5/user/viewprofilepage/user-id/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Atlassian Community", " - Atlassian")
        if not og:
            return ModuleResult()
        url = f"https://community.atlassian.com/t5/user/viewprofilepage/user-id/{h}"
        snippet = f"Atlassian Community: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="atlassian_intel",
            title=f"Atlassian: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "atlassian", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def jfrog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """JFrog DevOps community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://jfrog.com/community/member/{h}/",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | JFrog Community", " - JFrog")
        if not og:
            return ModuleResult()
        snippet = f"JFrog: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="jfrog_intel",
            title=f"JFrog: {og}",
            url=f"https://jfrog.com/community/member/{h}/",
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "jfrog", "value": h,
                  "url": f"https://jfrog.com/community/member/{h}/", "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def cloudflare_community_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cloudflare community Discourse profile."""
        h = _h(seed)
        r = await client.get(
            f"https://community.cloudflare.com/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://community.cloudflare.com/u/{username}"
        snippet = f"Cloudflare Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="cloudflare_community_deep_intel",
            title=f"Cloudflare: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cloudflare", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def mongo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MongoDB community Discourse profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.mongodb.com/community/forums/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://www.mongodb.com/community/forums/u/{username}"
        snippet = f"MongoDB Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="mongo_intel",
            title=f"MongoDB: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mongodb", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def redis_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Redis community Discourse profile."""
        h = _h(seed)
        r = await client.get(
            f"https://forum.redis.com/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://forum.redis.com/u/{username}"
        snippet = f"Redis Forum: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="redis_intel",
            title=f"Redis: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redis", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def cypress_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cypress.io testing community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://github.com/{h}",
            headers={"Accept": "application/json", **_UA}
        )
        # Try the cypress community forum instead
        r = await client.get(
            f"https://www.cypress.io/blog/author/{h}/",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Cypress Blog", " - Cypress.io")
        if not og:
            return ModuleResult()
        snippet = f"Cypress: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="cypress_intel",
            title=f"Cypress: {og}",
            url=f"https://www.cypress.io/blog/author/{h}/",
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "cypress", "value": h,
                  "url": f"https://www.cypress.io/blog/author/{h}/", "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def sentry_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sentry.io error monitoring community."""
        h = _h(seed)
        r = await client.get(
            f"https://sentry.io/answers/author/{h}/",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Sentry", " - Sentry")
        if not og:
            return ModuleResult()
        snippet = f"Sentry: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="sentry_intel",
            title=f"Sentry: {og}",
            url=f"https://sentry.io/answers/author/{h}/",
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "sentry", "value": h,
                  "url": f"https://sentry.io/answers/author/{h}/", "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def postman_community_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Postman API community profile."""
        h = _h(seed)
        r = await client.get(
            f"https://community.postman.com/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://community.postman.com/u/{username}"
        snippet = f"Postman Community: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="postman_community_intel",
            title=f"Postman: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "postman", "value": h,
                  "url": url, "display_name": name or username,
                  "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

