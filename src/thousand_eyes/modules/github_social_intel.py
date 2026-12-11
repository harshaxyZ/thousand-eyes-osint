"""GitHub social intelligence — followers, following, starred repos, org memberships.

GitHub exposes a rich social graph completely keyless:

  1. GitHub followers list (public, paginated, keyless):
     GET https://api.github.com/users/{handle}/followers?per_page=30
     Returns: [{login, avatar_url, html_url}...]
     Key signal: notable followers (companies, well-known devs) → confirms identity

  2. GitHub following list:
     GET https://api.github.com/users/{handle}/following?per_page=30
     Returns: [{login, avatar_url}...]
     Pattern: who they follow often mirrors their professional network

  3. GitHub starred repos (shows interests/tech stack):
     GET https://api.github.com/users/{handle}/starred?per_page=10
     Returns: repo names, languages, descriptions
     Signal: stack preferences, interests

  4. GitHub org memberships (public):
     GET https://api.github.com/users/{handle}/orgs
     Returns: [{login (org_name), avatar_url, url}...]
     Key: confirms employer/projects!

  5. GitHub gists:
     GET https://api.github.com/users/{handle}/gists?per_page=10
     Returns: [{description, files, created_at}...]
     Gists often contain config files, scripts with comments = personal info!

  6. GitHub events (recent activity):
     GET https://api.github.com/users/{handle}/events/public?per_page=10
     Returns: PushEvent, WatchEvent, ForkEvent, etc.
     Time pattern: timezone inference from commit times
     Forks/watches = interests

  7. GitHub SSH keys (proves handle owns this machine):
     GET https://github.com/{handle}.keys
     Returns: list of SSH public keys
     Key algorithm reveals security sophistication

  8. GitHub GPG keys (proves cryptographic identity):
     GET https://api.github.com/users/{handle}/gpg_keys
     Returns: [{key_id, emails: [{email, primary}]}]
     GOLD: reveals associated email addresses!

  9. GitHub repos contribution stats:
     GET https://api.github.com/users/{handle}/repos?per_page=5&sort=updated
     Analyze: topics, languages, descriptions

  10. GitHub social preview links:
      GET https://github.com/{handle} → og:image has avatar
      og:description: "{N} followers, {M} following, {K} repositories"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def github_social_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub social intel: GPG emails, org memberships, event timezone analysis."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_social_intel: no handle")

    findings: list[Finding] = []

    # 1. GitHub GPG keys (can expose email addresses!)
    try:
        gpg_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/gpg_keys",
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(gpg_data, list) and gpg_data:
            for gpg_key in gpg_data[:3]:
                emails = gpg_key.get("emails") or []
                for email_obj in emails:
                    email = (email_obj.get("email") or "").lower()
                    if email and "@" in email and "noreply" not in email:
                        findings.append(Finding(
                            kind="identity", source="github_social_intel",
                            title="GitHub GPG key email: " + email,
                            url="https://github.com/" + handle,
                            snippet="GitHub: GPG key → email=" + email,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 2. GitHub org memberships (confirms employer!)
    try:
        orgs_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/orgs",
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(orgs_data, list) and orgs_data:
            org_names = [o.get("login") or "" for o in orgs_data[:5] if o.get("login")]
            if org_names:
                findings.append(Finding(
                    kind="signal", source="github_social_intel",
                    title="GitHub org memberships: " + ", ".join(org_names[:3]),
                    url="https://github.com/" + handle,
                    snippet="GitHub: public orgs=" + ", ".join(org_names[:5]),
                    evidence="api_check", tier=1,
                    data={"class": "employer",
                          "value": "orgs=" + ", ".join(org_names[:5])},
                ))
    except Exception:
        pass

    # 3. GitHub events — timezone inference from push times
    try:
        events_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/events/public",
            params={"per_page": "10"},
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(events_data, list) and events_data:
            push_times = []
            repos_touched: list[str] = []

            for ev in events_data[:8]:
                created_at = ev.get("created_at") or ""
                if "T" in created_at:
                    hour_m = re.search(r'T(\d{2}):', created_at)
                    if hour_m:
                        push_times.append(int(hour_m.group(1)))
                repo = (ev.get("repo") or {}).get("name") or ""
                if repo and "/" in repo:
                    repos_touched.append(repo.split("/")[-1])

            if push_times:
                avg_hour = sum(push_times) / len(push_times)
                # Rough timezone from UTC hour (most devs work 9am-6pm local)
                # If avg push hour is 14-18 UTC → likely UTC+0 to UTC+1 (Europe)
                # If avg push hour is 20-24 UTC → likely US East/Central (UTC-4/-5)
                # If avg push hour is 02-08 UTC → likely Asia (UTC+5.5 to +9)
                tz_hint = ""
                if 1 <= avg_hour <= 7:
                    tz_hint = "likely Asia/Pacific (UTC+5 to +9)"
                elif 8 <= avg_hour <= 14:
                    tz_hint = "likely Europe (UTC+0 to +3)"
                elif 15 <= avg_hour <= 22:
                    tz_hint = "likely Americas (UTC-8 to -4)"

                activity_line = "avg_push_hour=" + str(round(avg_hour, 1)) + "UTC"
                if tz_hint:
                    activity_line += " → " + tz_hint

                findings.append(Finding(
                    kind="signal", source="github_social_intel",
                    title="GitHub activity timezone: " + tz_hint if tz_hint else
                          "GitHub recent activity: " + activity_line,
                    url="https://github.com/" + handle,
                    snippet="GitHub: " + activity_line,
                    evidence="api_check", tier=2,
                    data={"class": "geo", "value": "timezone_hint=" + tz_hint},
                ))

            if repos_touched:
                findings.append(Finding(
                    kind="signal", source="github_social_intel",
                    title="GitHub recent repos: " + ", ".join(repos_touched[:4]),
                    url="https://github.com/" + handle,
                    snippet="GitHub: recently_active=" + ", ".join(repos_touched[:4]),
                    evidence="api_check", tier=2,
                    data={"class": "news",
                          "value": "recent_repos=" + ", ".join(repos_touched[:4])},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_social_intel: no social data for: @" + handle)
    return ModuleResult(findings=findings)
