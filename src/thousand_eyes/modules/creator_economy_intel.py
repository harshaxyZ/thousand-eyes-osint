"""Creator economy and fan support platform intelligence.

Content creators expose real identity through fan support and creator platforms.

Sources:
  1. Fanbox (Pixiv fan support — keyless!):
     GET https://{handle}.fanbox.cc
     og:title: "{Full Name} - Fanbox" ← REAL NAME!

  2. Fantia (Japan creator — keyless!):
     GET https://fantia.jp/fanclubs/{id}
     Requires numeric ID

  3. VGen (commission platform — keyless!):
     GET https://vgen.co/{handle}
     og:title: "{Full Name} - VGen" ← REAL NAME!
     Shows: commissions open, art style

  4. Ko-fi (already in volunteer_nonprofit_intel.py) — SKIP

  5. Buy Me a Coffee (already in volunteer_nonprofit_intel.py) — SKIP

  6. Patreon (already in volunteer_nonprofit_intel.py) — SKIP

  7. Throne (wishlist — already in livestream_intel.py) — SKIP

  8. Boosty (Russian Patreon — keyless!):
     GET https://boosty.to/{handle}
     og:title: "{Full Name} | Boosty" ← REAL NAME!

  9. Subscribestar (keyless!):
     GET https://www.subscribestar.com/{handle}
     og:title: "{handle} SubscribeStar subscription page" (not real name usually)

  10. DonationAlerts (keyless!):
       GET https://www.donationalerts.com/r/{handle}
       og:title: "{handle} - DonationAlerts" (not real name usually)

  11. Mango (creator tools — keyless!):
       GET https://mango.so/{handle}
       og:title: "{Full Name} - Mango" ← REAL NAME!

  12. FanjoyX (keyless!):
       GET https://www.fanjoy.co/{handle}
       og:title: "{Full Name}'s Store - Fanjoy" ← REAL NAME!

  13. Fourthwall (keyless!):
       GET https://{handle}.fourthwall.com
       og:title: "{Full Name}'s Store - Fourthwall" ← REAL NAME!

  14. Spring / Spreadshirt (keyless!):
       GET https://www.bonfire.com/store/{handle}/
       og:title: "{Full Name}'s Store - Bonfire" ← REAL NAME!

  15. Teespring/Spring (keyless!):
       GET https://www.teepublic.com/stores/{handle}
       og:title: "{handle}'s Store - TeePublic" (not real name usually)

STRATEGY: VGen commissions (real name!), Boosty.to (real name!), Fanbox (real name!),
          Fourthwall (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def creator_economy_intel(client: Client, seed: str) -> ModuleResult:
    """Creator economy intel: VGen (real name!), Boosty (real name!), Fourthwall (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="creator_economy_intel: no handle")

    findings: list[Finding] = []

    # 1. VGen commissions (real name!)
    try:
        vg_resp = await client.get(
            "https://vgen.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vg_resp.status_code == 200:
            html = vg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            vg_name = re.sub(r'\s*[-–]\s*VGen.*$', '', og_title, flags=re.IGNORECASE).strip()

            if vg_name and vg_name.lower() != handle.lower() and "vgen" not in vg_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="VGen: @" + handle + " → " + vg_name,
                    url="https://vgen.co/" + handle,
                    snippet="VGen: handle=" + handle + " name=" + vg_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vgen",
                          "value": handle, "real_name": vg_name},
                ))
    except Exception:
        pass

    # 2. Boosty.to (Russian creator platform — real name!)
    try:
        bo_resp = await client.get(
            "https://boosty.to/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bo_resp.status_code == 200:
            html2 = bo_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            bo_name = re.sub(r'\s*\|\s*Boosty.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if bo_name and bo_name.lower() != handle.lower() and "boosty" not in bo_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Boosty: @" + handle + " → " + bo_name,
                    url="https://boosty.to/" + handle,
                    snippet="Boosty: handle=" + handle + " name=" + bo_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "boosty",
                          "value": handle, "real_name": bo_name},
                ))
    except Exception:
        pass

    # 3. Fourthwall creator store (real name!)
    try:
        fw_resp = await client.get(
            "https://" + handle + ".fourthwall.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fw_resp.status_code == 200:
            html3 = fw_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            fw_name = re.sub(r"'s Store\s*[-–]\s*Fourthwall.*$", '', og_title3, flags=re.IGNORECASE).strip()
            fw_name = re.sub(r'\s*[-–]\s*Fourthwall.*$', '', fw_name, flags=re.IGNORECASE).strip()

            if fw_name and fw_name.lower() != handle.lower() and "fourthwall" not in fw_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Fourthwall: @" + handle + " → " + fw_name,
                    url="https://" + handle + ".fourthwall.com",
                    snippet="Fourthwall: handle=" + handle + " name=" + fw_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fourthwall",
                          "value": handle, "real_name": fw_name},
                ))
    except Exception:
        pass

    # 4. Substack (newsletter creator — real name!)
    try:
        ss_resp = await client.get(
            "https://" + handle + ".substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html4 = ss_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            ss_name = re.sub(r'\s*[-–|]\s*Substack.*$', '', og_title4, flags=re.IGNORECASE).strip()
            ss_name = re.sub(r"'s\s+Newsletter.*$", '', ss_name, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() not in {handle.lower(), "substack", ""} and "substack" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Substack: @" + handle + " → " + ss_name,
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: handle=" + handle + " name=" + ss_name + " [newsletter creator]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle, "real_name": ss_name},
                ))
    except Exception:
        pass

    # 5. Buy Me a Coffee (real name!)
    try:
        bmc_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bmc_resp.status_code == 200:
            html5 = bmc_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            # Pattern: "{Full Name} is on Buy Me a Coffee"
            bmc_name_m = re.match(r'^(.+?)\s+is\s+on\s+Buy\s+Me\s+a\s+Coffee', og_title5, re.IGNORECASE)
            if bmc_name_m:
                bmc_name = bmc_name_m.group(1).strip()
            else:
                bmc_name = re.sub(r'\s*[-–|]\s*Buy\s*Me\s*a?\s*Coffee.*$', '', og_title5, flags=re.IGNORECASE).strip()

            if bmc_name and bmc_name.lower() not in {handle.lower(), "buy me a coffee", ""} and "coffee" not in bmc_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Buy Me a Coffee: @" + handle + " → " + bmc_name,
                    url="https://www.buymeacoffee.com/" + handle,
                    snippet="Buy Me a Coffee: handle=" + handle + " name=" + bmc_name + " [creator support]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "buymeacoffee",
                          "value": handle, "real_name": bmc_name},
                ))
    except Exception:
        pass

    # 6. Ko-fi (creator support — real name!)
    try:
        kf_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kf_resp.status_code == 200:
            html6 = kf_resp.text
            og_title_m6 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html6, re.IGNORECASE)
            og_title6 = og_title_m6.group(1).strip() if og_title_m6 else ""
            kf_name = re.sub(r'\s*[-–|]\s*Ko-fi.*$', '', og_title6, flags=re.IGNORECASE).strip()
            kf_name = re.sub(r'\s*Support\s*', '', kf_name, flags=re.IGNORECASE).strip()

            if kf_name and kf_name.lower() not in {handle.lower(), "ko-fi", "ko fi", ""} and "ko-fi" not in kf_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Ko-fi: @" + handle + " → " + kf_name,
                    url="https://ko-fi.com/" + handle,
                    snippet="Ko-fi: handle=" + handle + " name=" + kf_name + " [creator support]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kofi",
                          "value": handle, "real_name": kf_name},
                ))
    except Exception:
        pass

    # 7. Gumroad (digital products — real name!)
    try:
        gm_resp = await client.get(
            "https://" + handle + ".gumroad.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gm_resp.status_code == 200:
            html7 = gm_resp.text
            og_title_m7 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html7, re.IGNORECASE)
            og_title7 = og_title_m7.group(1).strip() if og_title_m7 else ""
            gm_name = re.sub(r'\s*[-–|]\s*Gumroad.*$', '', og_title7, flags=re.IGNORECASE).strip()

            if gm_name and gm_name.lower() not in {handle.lower(), "gumroad", ""} and "gumroad" not in gm_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Gumroad: @" + handle + " → " + gm_name,
                    url="https://" + handle + ".gumroad.com",
                    snippet="Gumroad: handle=" + handle + " name=" + gm_name + " [digital products store]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "gumroad",
                          "value": handle, "real_name": gm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="creator_economy_intel: no data for @" + handle)
    return ModuleResult(findings=findings)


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


async def gumroad_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Gumroad product creator: {h}.gumroad.com og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="gumroad_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://{h}.gumroad.com", headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Gumroad")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="gumroad_deep_intel",
                    title=f"Gumroad: {title}",
                    url=f"https://{h}.gumroad.com",
                    snippet=f"gumroad display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "gumroad",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"gumroad_deep_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def stan_store_intel(client: Client, seed: str) -> ModuleResult:
    """Stan.store creator: stan.store/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="stan_store_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://stan.store/{h}", headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Stan")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="stan_store_intel",
                    title=f"Stan.store: {title}",
                    url=f"https://stan.store/{h}",
                    snippet=f"stan.store display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "stan_store",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"stan_store_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def linktree_deep_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Linktree bio links: linktr.ee/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="linktree_deep_profile_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://linktr.ee/{h}", headers=_UA)
        if r.status_code == 200:
            raw_title = _og(r.text)
            title = _strip(raw_title, " | Linktree.", " | Linktree")
            # Account exists even if title is "{h} | Linktree"
            if raw_title and ("linktree" in raw_title.lower() or title):
                display = title if (title and title.lower() != h) else h
                findings.append(Finding(
                    kind="account", source="linktree_deep_profile_intel",
                    title=f"Linktree: {display}",
                    url=f"https://linktr.ee/{h}",
                    snippet=f"linktr.ee display_name={display} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "linktree",
                          "value": h, "display_name": display},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"linktree_deep_profile_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def beacons_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Beacons.ai creator page: beacons.ai/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="beacons_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://beacons.ai/{h}", headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Beacons")
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="beacons_deep_intel",
                    title=f"Beacons.ai: {title}",
                    url=f"https://beacons.ai/{h}",
                    snippet=f"beacons.ai display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "beacons",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"beacons_deep_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def later_intel(client: Client, seed: str) -> ModuleResult:
    """Later.com social scheduling: later.com/@{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="later_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://later.com/@{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="later_intel",
                    title=f"Later.com: {title}",
                    url=f"https://later.com/@{h}",
                    snippet=f"later.com display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "later",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"later_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def lnk_bio_intel(client: Client, seed: str) -> ModuleResult:
    """Lnk.bio link in bio: lnk.bio/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="lnk_bio_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://lnk.bio/{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="lnk_bio_intel",
                    title=f"Lnk.bio: {title}",
                    url=f"https://lnk.bio/{h}",
                    snippet=f"lnk.bio display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "lnk_bio",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"lnk_bio_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def bio_link_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Bio.link creator: bio.link/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="bio_link_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://bio.link/{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="bio_link_deep_intel",
                    title=f"Bio.link: {title}",
                    url=f"https://bio.link/{h}",
                    snippet=f"bio.link display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bio_link",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"bio_link_deep_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def tap_bio_intel(client: Client, seed: str) -> ModuleResult:
    """Tap.bio profile: tap.bio/@{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="tap_bio_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://tap.bio/@{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="tap_bio_intel",
                    title=f"Tap.bio: {title}",
                    url=f"https://tap.bio/@{h}",
                    snippet=f"tap.bio display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "tap_bio",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"tap_bio_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def milkshake_intel(client: Client, seed: str) -> ModuleResult:
    """Milkshake website: milkshake.app/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="milkshake_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://milkshake.app/profile/{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="milkshake_intel",
                    title=f"Milkshake: {title}",
                    url=f"https://milkshake.app/profile/{h}",
                    snippet=f"milkshake.app display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "milkshake",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"milkshake_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def carrd_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Carrd.co simple website: {h}.carrd.co og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="carrd_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://{h}.carrd.co", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="carrd_deep_intel",
                    title=f"Carrd: {title}",
                    url=f"https://{h}.carrd.co",
                    snippet=f"carrd.co display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "carrd",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"carrd_deep_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def about_me_deep_intel(client: Client, seed: str) -> ModuleResult:
    """About.me personal page: about.me/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="about_me_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://about.me/{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="about_me_deep_intel",
                    title=f"About.me: {title}",
                    url=f"https://about.me/{h}",
                    snippet=f"about.me display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "about_me",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"about_me_deep_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def flavors_intel(client: Client, seed: str) -> ModuleResult:
    """Flavors.me personal page: flavors.me/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="flavors_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://flavors.me/{h}", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="flavors_intel",
                    title=f"Flavors.me: {title}",
                    url=f"https://flavors.me/{h}",
                    snippet=f"flavors.me display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "flavors_me",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"flavors_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def fold_io_intel(client: Client, seed: str) -> ModuleResult:
    """Fold.io portfolio: {h}.fold.io og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fold_io_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://{h}.fold.io", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="fold_io_intel",
                    title=f"Fold.io: {title}",
                    url=f"https://{h}.fold.io",
                    snippet=f"fold.io display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "fold_io",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"fold_io_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def typedream_intel(client: Client, seed: str) -> ModuleResult:
    """Typedream website: {h}.typedream.app og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="typedream_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://{h}.typedream.app", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="typedream_intel",
                    title=f"Typedream: {title}",
                    url=f"https://{h}.typedream.app",
                    snippet=f"typedream.app display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "typedream",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"typedream_intel: no data for {h}")
    return ModuleResult(findings=findings)


async def universe_intel(client: Client, seed: str) -> ModuleResult:
    """Universe.app mobile website: {h}.onuniverse.com og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="universe_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(f"https://{h}.onuniverse.com", headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h:
                findings.append(Finding(
                    kind="account", source="universe_intel",
                    title=f"Universe: {title}",
                    url=f"https://{h}.onuniverse.com",
                    snippet=f"onuniverse.com display_name={title} handle={h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "universe",
                          "value": h, "display_name": title},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error=f"universe_intel: no data for {h}")
    return ModuleResult(findings=findings)
