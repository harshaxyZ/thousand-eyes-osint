"""Japanese tech and creative platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def japanese_platform_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="japanese_platform_intel: no handle")
    findings: list[Finding] = []

    # Qiita — "{Full Name} - Qiita"
    try:
        r = await client.get("https://qiita.com/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*Qiita.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "qiita" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="japanese_platform_intel",
                    title="Qiita: @" + handle + " → " + name,
                    url="https://qiita.com/" + handle,
                    snippet="Qiita: handle=" + handle + " name=" + name + " [Japanese tech articles + contributions]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "qiita", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Zenn — "{Full Name} - Zenn"
    try:
        r = await client.get("https://zenn.dev/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*Zenn.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "zenn" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="japanese_platform_intel",
                    title="Zenn: @" + handle + " → " + name,
                    url="https://zenn.dev/" + handle,
                    snippet="Zenn: handle=" + handle + " name=" + name + " [Japanese tech blog]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zenn", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Note.com — "{Full Name}|note"
    try:
        r = await client.get("https://note.com/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            raw = _og(r.text)
            name = re.sub(r"\s*\|.*$", "", raw).strip()
            if name and name.lower() != handle.lower() and "note" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="japanese_platform_intel",
                    title="Note.com: @" + handle + " → " + name,
                    url="https://note.com/" + handle,
                    snippet="Note.com: handle=" + handle + " name=" + name + " [Japanese blog + articles]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "note_com", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # BOOTH (Japanese creative marketplace) — subdomain
    try:
        r = await client.get("https://" + handle + ".booth.pm", headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*BOOTH.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "booth" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="japanese_platform_intel",
                    title="BOOTH: @" + handle + " → " + name,
                    url="https://" + handle + ".booth.pm",
                    snippet="BOOTH: handle=" + handle + " name=" + name + " [Japanese creative marketplace]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "booth", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="japanese_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
