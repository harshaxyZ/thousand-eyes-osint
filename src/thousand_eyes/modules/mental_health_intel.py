"""Mental health, mindfulness, therapy, and self-improvement platform arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult
_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(seed): return seed.split("@")[0].lower() if "@" in seed else seed.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""
def _strip(title, *suffixes):
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title

async def betterhelp_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.betterhelp.com/therapist/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | BetterHelp", " - BetterHelp")
    if not og: return ModuleResult()
    url = f"https://www.betterhelp.com/therapist/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="betterhelp_intel", title=f"BetterHelp: {og}", url=url, snippet=f"BetterHelp therapist: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "betterhelp_intel", "value": h, "url": url, "display_name": og})])

async def talkspace_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.talkspace.com/therapy/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Talkspace", " - Talkspace")
    if not og: return ModuleResult()
    url = f"https://www.talkspace.com/therapy/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="talkspace_intel", title=f"Talkspace: {og}", url=url, snippet=f"Talkspace therapist: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "talkspace_intel", "value": h, "url": url, "display_name": og})])

async def psychologytoday_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.psychologytoday.com/us/therapists/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Psychology Today", " - Psychology Today")
    if not og: return ModuleResult()
    url = f"https://www.psychologytoday.com/us/therapists/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="psychologytoday_intel", title=f"Psychology Today: {og}", url=url, snippet=f"Psychology Today therapist: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "psychologytoday_intel", "value": h, "url": url, "display_name": og})])

async def therapist_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.therapist.com/therapist/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Therapist.com", " - Therapist.com")
    if not og: return ModuleResult()
    url = f"https://www.therapist.com/therapist/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="therapist_intel", title=f"Therapist.com: {og}", url=url, snippet=f"Therapist.com profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "therapist_intel", "value": h, "url": url, "display_name": og})])

async def goodtherapy_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.goodtherapy.org/therapists/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | GoodTherapy", " - GoodTherapy")
    if not og: return ModuleResult()
    url = f"https://www.goodtherapy.org/therapists/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="goodtherapy_intel", title=f"GoodTherapy: {og}", url=url, snippet=f"GoodTherapy therapist: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "goodtherapy_intel", "value": h, "url": url, "display_name": og})])

async def calm_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.calm.com/blog/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Calm Blog", " - Calm Blog", " | Calm", " - Calm")
    if not og: return ModuleResult()
    url = f"https://www.calm.com/blog/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="calm_intel", title=f"Calm: {og}", url=url, snippet=f"Calm content author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "calm_intel", "value": h, "url": url, "display_name": og})])

async def headspace_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.headspace.com/blog/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Headspace Blog", " - Headspace Blog", " | Headspace", " - Headspace")
    if not og: return ModuleResult()
    url = f"https://www.headspace.com/blog/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="headspace_intel", title=f"Headspace: {og}", url=url, snippet=f"Headspace blog author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "headspace_intel", "value": h, "url": url, "display_name": og})])

async def happify_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.happify.com/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Happify", " - Happify")
    if not og: return ModuleResult()
    url = f"https://www.happify.com/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="happify_intel", title=f"Happify: {og}", url=url, snippet=f"Happify activity author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "happify_intel", "value": h, "url": url, "display_name": og})])

async def moodfit_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.getmoodfit.com/app/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Moodfit", " - Moodfit")
    if not og: return ModuleResult()
    url = f"https://www.getmoodfit.com/app/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="moodfit_intel", title=f"Moodfit: {og}", url=url, snippet=f"Moodfit community: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "moodfit_intel", "value": h, "url": url, "display_name": og})])

async def sanvello_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.sanvello.com/community/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Sanvello", " - Sanvello")
    if not og: return ModuleResult()
    url = f"https://www.sanvello.com/community/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="sanvello_intel", title=f"Sanvello: {og}", url=url, snippet=f"Sanvello community: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "sanvello_intel", "value": h, "url": url, "display_name": og})])

async def youper_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.youper.ai/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Youper", " - Youper")
    if not og: return ModuleResult()
    url = f"https://www.youper.ai/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="youper_intel", title=f"Youper: {og}", url=url, snippet=f"Youper AI therapist author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "youper_intel", "value": h, "url": url, "display_name": og})])

async def woebot_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://woebothealth.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Woebot Health", " - Woebot Health", " | Woebot", " - Woebot")
    if not og: return ModuleResult()
    url = f"https://woebothealth.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="woebot_intel", title=f"Woebot: {og}", url=url, snippet=f"Woebot blog author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "woebot_intel", "value": h, "url": url, "display_name": og})])

async def resilience_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.resilience.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Resilience", " - Resilience")
    if not og: return ModuleResult()
    url = f"https://www.resilience.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="resilience_intel", title=f"Resilience: {og}", url=url, snippet=f"Resilience.com blog author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "resilience_intel", "value": h, "url": url, "display_name": og})])

async def nami_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.nami.org/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | NAMI", " - NAMI")
    if not og: return ModuleResult()
    url = f"https://www.nami.org/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="nami_intel", title=f"NAMI: {og}", url=url, snippet=f"NAMI (National Alliance on Mental Illness) author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "nami_intel", "value": h, "url": url, "display_name": og})])

async def verywellmind_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.verywellmind.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Verywell Mind", " | Verywell Mind")
    if not og: return ModuleResult()
    url = f"https://www.verywellmind.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="verywellmind_intel", title=f"Verywell Mind: {og}", url=url, snippet=f"Verywell Mind author: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "verywellmind_intel", "value": h, "url": url, "display_name": og})])
