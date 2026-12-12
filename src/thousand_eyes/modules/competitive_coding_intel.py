"""Competitive programming and coding platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def competitive_coding_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="competitive_coding_intel: no handle")
    findings: list[Finding] = []

    # LeetCode
    try:
        r = await client.get("https://leetcode.com/" + handle + "/", headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*LeetCode.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "leetcode" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="competitive_coding_intel",
                    title="LeetCode: @" + handle + " → " + name,
                    url="https://leetcode.com/" + handle + "/",
                    snippet="LeetCode: handle=" + handle + " name=" + name + " [problems solved + rank]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "leetcode", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Codeforces — also try to extract country
    try:
        r = await client.get("https://codeforces.com/profile/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            html = r.text
            name = re.sub(r"\s*-\s*Codeforces.*$", "", _og(html), flags=re.I).strip()
            country_m = re.search(r'<span[^>]+codeforces-title-with-country[^>]*>.*?<img[^>]+title="([^"]+)"', html, re.I | re.S)
            country = country_m.group(1) if country_m else ""
            if name and name.lower() != handle.lower() and "codeforces" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="competitive_coding_intel",
                    title="Codeforces: @" + handle + " → " + name,
                    url="https://codeforces.com/profile/" + handle,
                    snippet="Codeforces: handle=" + handle + " name=" + name + (" country=" + country if country else "") + " [rating + rank]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codeforces", "value": handle, "real_name": name, "country": country},
                ))
    except Exception:
        pass

    # CodePen
    try:
        r = await client.get("https://codepen.io/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*CodePen.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "codepen" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="competitive_coding_intel",
                    title="CodePen: @" + handle + " → " + name,
                    url="https://codepen.io/" + handle,
                    snippet="CodePen: handle=" + handle + " name=" + name + " [frontend demos + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codepen", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # AtCoder
    try:
        r = await client.get("https://atcoder.jp/users/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*AtCoder.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "atcoder" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="competitive_coding_intel",
                    title="AtCoder: @" + handle + " → " + name,
                    url="https://atcoder.jp/users/" + handle,
                    snippet="AtCoder: handle=" + handle + " name=" + name + " [competitive programming rating]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "atcoder", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="competitive_coding_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
