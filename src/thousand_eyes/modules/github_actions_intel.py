"""GitHub Actions / CI workflow intelligence — reveals real infrastructure.

GitHub Actions workflows are publicly readable and reveal:
  1. Deployment targets: AWS account IDs, GCP projects, Azure subscriptions
  2. Environment variable names (not values) — tells you what systems they use
  3. Docker Hub username (from docker/login-action with username:)
  4. Registry URLs (ECR, GCR, Artifactory, Nexus)
  5. Slack webhook URLs (sometimes leaked in workflow files!)
  6. Email addresses in maintainer comments
  7. Commit author vs deployer — reveals work structure
  8. Cron schedules → timezone inference (UTC offset)
  9. Self-hosted runner labels → infrastructure hints
  10. External service calls: Terraform Cloud, Vercel, Netlify, Railway

API:
  GET https://api.github.com/repos/{owner}/{repo}/contents/.github/workflows
  Returns: list of workflow files

  GET https://api.github.com/repos/{owner}/{repo}/contents/.github/workflows/{file}
  Returns: base64-encoded workflow content

  GET https://api.github.com/users/{handle}/repos?sort=updated&per_page=10
  Finds repos to analyze

Privacy note: We only read public repositories — entirely passive.
No authentication required for public repos.
"""
from __future__ import annotations

import base64
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def github_actions_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub Actions workflow intelligence: CI/CD infrastructure, services, timezone."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_actions_intel: no handle")

    findings: list[Finding] = []

    # Get top public repos
    try:
        repos_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/repos",
            params={"sort": "updated", "per_page": "10", "type": "public"},
            timeout=5.0,
        )
        if not isinstance(repos_data, list) or not repos_data:
            return ModuleResult(error="github_actions_intel: no repos for: " + handle)
    except Exception:
        return ModuleResult(error="github_actions_intel: GitHub API error")

    all_workflow_text = []
    repos_with_ci = []

    for repo in repos_data[:6]:
        repo_name = repo.get("name") or ""
        if not repo_name:
            continue
        full_name = handle + "/" + repo_name

        try:
            workflows_data = await client.get_json(
                "https://api.github.com/repos/" + full_name + "/contents/.github/workflows",
                timeout=3.0,
            )
            if not isinstance(workflows_data, list) or not workflows_data:
                continue

            for wf_file in workflows_data[:3]:
                wf_name = wf_file.get("name") or ""
                wf_download = wf_file.get("download_url") or ""
                if not wf_name.endswith((".yml", ".yaml")):
                    continue

                try:
                    if wf_download:
                        wf_resp = await client.get(wf_download, timeout=3.0)
                        wf_text = wf_resp.text
                    else:
                        wf_content = await client.get_json(
                            "https://api.github.com/repos/" + full_name + "/contents/.github/workflows/" + wf_name,
                            timeout=3.0,
                        )
                        if isinstance(wf_content, dict) and wf_content.get("content"):
                            wf_text = base64.b64decode(wf_content["content"]).decode("utf-8", errors="replace")
                        else:
                            continue

                    all_workflow_text.append((repo_name, wf_name, wf_text))
                    repos_with_ci.append(repo_name)
                except Exception:
                    continue
        except Exception:
            continue

    if not all_workflow_text:
        return ModuleResult(error="github_actions_intel: no CI workflows found for: " + handle)

    # Analyze all workflow files
    combined = "\n".join(t for _, _, t in all_workflow_text)

    findings.append(Finding(
        kind="signal", source="github_actions_intel",
        title="GitHub CI/CD workflows found: " + str(len(all_workflow_text)) + " workflows in repos: "
              + ", ".join(set(repos_with_ci)[:4]),
        url="https://github.com/" + handle,
        snippet="CI workflows: " + ", ".join(r + "/" + w for r, w, _ in all_workflow_text[:3]),
        evidence="profile_page", tier=2,
        data={"class": "metric", "value": "ci_workflows=" + str(len(all_workflow_text))},
    ))

    # Docker Hub username
    docker_m = re.search(r'username:\s*\$\{\{.*?\}\}|docker[._]username["\s:]+([a-zA-Z0-9_-]{3,30})', combined, re.I)
    docker_name_m = re.search(r'docker\.io/([a-zA-Z0-9_-]+)/', combined)
    if docker_name_m:
        dh_name = docker_name_m.group(1)
        if dh_name.lower() not in ("library", "_", "ubuntu", "node", "python", "alpine"):
            findings.append(Finding(
                kind="account", source="github_actions_intel",
                title="Docker Hub: " + dh_name + " (from GitHub CI)",
                url="https://hub.docker.com/u/" + dh_name,
                snippet="docker.io/" + dh_name + " used in GitHub Actions",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "dockerhub"},
            ))

    # Cloud provider detection
    cloud_signals = []
    if re.search(r'aws-actions|amazonaws\.com|ECR_REGISTRY|AWS_ACCOUNT_ID', combined, re.I):
        cloud_signals.append("AWS")
    if re.search(r'google-github-actions|gcr\.io|gcloud|GCP_PROJECT', combined, re.I):
        cloud_signals.append("GCP")
    if re.search(r'azure/|azurecr\.io|AZURE_CREDENTIALS', combined, re.I):
        cloud_signals.append("Azure")
    if re.search(r'vercel|VERCEL_TOKEN', combined, re.I):
        cloud_signals.append("Vercel")
    if re.search(r'netlify|NETLIFY_AUTH_TOKEN', combined, re.I):
        cloud_signals.append("Netlify")
    if re.search(r'railway|RAILWAY_TOKEN', combined, re.I):
        cloud_signals.append("Railway")
    if re.search(r'terraform\s*cloud|TF_API_TOKEN', combined, re.I):
        cloud_signals.append("Terraform Cloud")

    if cloud_signals:
        findings.append(Finding(
            kind="signal", source="github_actions_intel",
            title="Cloud/deploy infrastructure: " + ", ".join(cloud_signals),
            url="https://github.com/" + handle,
            snippet="Detected from GitHub Actions: " + ", ".join(cloud_signals),
            evidence="profile_page", tier=2,
            data={"class": "infrastructure", "value": ",".join(cloud_signals)},
        ))

    # Self-hosted runner labels → infra hints
    runner_m = re.findall(r'runs-on:\s*\[?([^\n\]]{5,50})\]?', combined)
    for r_label in runner_m[:2]:
        if "ubuntu" not in r_label.lower() and "windows" not in r_label.lower() and "macos" not in r_label.lower():
            findings.append(Finding(
                kind="signal", source="github_actions_intel",
                title="Self-hosted CI runner: " + r_label.strip()[:50],
                url="https://github.com/" + handle,
                snippet="GitHub Actions self-hosted runner: " + r_label.strip(),
                evidence="profile_page", tier=2,
                data={"class": "infrastructure"},
            ))
            break

    # Cron schedule → timezone inference
    cron_m = re.findall(r"cron:\s*'([\d/*,\- ]+)'", combined)
    if cron_m:
        findings.append(Finding(
            kind="signal", source="github_actions_intel",
            title="CI cron schedules: " + "; ".join(cron_m[:2]),
            url="https://github.com/" + handle,
            snippet="GitHub Actions cron (UTC): " + " | ".join(cron_m[:2]),
            evidence="profile_page", tier=2,
            data={"class": "schedule"},
        ))

    # Email addresses in comments
    emails = list(set(re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', combined)))
    for em in emails[:1]:
        em_lower = em.lower()
        if not em_lower.endswith(("@github.com", "@example.com", "@actions.github.com")):
            findings.append(Finding(
                kind="identity", source="github_actions_intel",
                title="Email in GitHub Actions: " + em_lower,
                url="https://github.com/" + handle,
                snippet="Email found in CI workflow: " + em_lower,
                evidence="profile_page", tier=1,
                data={"class": "email", "value": em_lower},
                emit_lead={"kind": "email", "value": em_lower},
            ))

    return ModuleResult(findings=findings)
