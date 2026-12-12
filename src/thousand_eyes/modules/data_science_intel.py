"""Data science, AI/ML, and analytics platform arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult
_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(seed): return seed.split("@")[0].lower() if "@" in seed else seed.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\'][^>]+|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or '').strip() if m else ''
def _strip(title, *suffixes):
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r'$', '', title, flags=re.I).strip()
    return title

async def kaggle_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.kaggle.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Kaggle", " - Kaggle")
    if not og: return ModuleResult()
    url = f"https://www.kaggle.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="kaggle_intel", title=f"Kaggle: {og}", url=url, snippet=f"Kaggle: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"kaggle_intel","value":h,"url":url,"display_name":og})])

async def huggingface_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://huggingface.co/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hugging Face", " - Hugging Face")
    if not og: return ModuleResult()
    url = f"https://huggingface.co/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="huggingface_intel", title=f"Hugging Face: {og}", url=url, snippet=f"Hugging Face: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"huggingface_intel","value":h,"url":url,"display_name":og})])

async def paperswithcode_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://paperswithcode.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Papers with Code", " - Papers with Code")
    if not og: return ModuleResult()
    url = f"https://paperswithcode.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="paperswithcode_intel", title=f"Papers with Code: {og}", url=url, snippet=f"Papers with Code: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"paperswithcode_intel","value":h,"url":url,"display_name":og})])

async def wandb_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://wandb.ai/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Weights & Biases", " - Weights & Biases")
    if not og: return ModuleResult()
    url = f"https://wandb.ai/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="wandb_intel", title=f"Weights & Biases: {og}", url=url, snippet=f"Weights & Biases: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"wandb_intel","value":h,"url":url,"display_name":og})])

async def roboflow_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://universe.roboflow.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Roboflow", " - Roboflow")
    if not og: return ModuleResult()
    url = f"https://universe.roboflow.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="roboflow_intel", title=f"Roboflow: {og}", url=url, snippet=f"Roboflow: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"roboflow_intel","value":h,"url":url,"display_name":og})])

async def colab_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://colab.research.google.com/drive/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Google Colab", " - Google Colab")
    if not og: return ModuleResult()
    url = f"https://colab.research.google.com/drive/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="colab_intel", title=f"Google Colab: {og}", url=url, snippet=f"Google Colab: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"colab_intel","value":h,"url":url,"display_name":og})])

async def datahub_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://datahub.io/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DataHub", " - DataHub")
    if not og: return ModuleResult()
    url = f"https://datahub.io/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="datahub_intel", title=f"DataHub: {og}", url=url, snippet=f"DataHub: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"datahub_intel","value":h,"url":url,"display_name":og})])

async def data_world_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://data.world/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | data.world", " - data.world")
    if not og: return ModuleResult()
    url = f"https://data.world/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="data_world_intel", title=f"data.world: {og}", url=url, snippet=f"data.world: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"data_world_intel","value":h,"url":url,"display_name":og})])

async def mode_analytics_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://mode.com/{h}/reports", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Mode Analytics", " - Mode Analytics")
    if not og: return ModuleResult()
    url = f"https://mode.com/{h}/reports"
    return ModuleResult(findings=[Finding(kind="account", source="mode_analytics_intel", title=f"Mode Analytics: {og}", url=url, snippet=f"Mode Analytics: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"mode_analytics_intel","value":h,"url":url,"display_name":og})])

async def hex_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://hex.tech/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hex", " - Hex")
    if not og: return ModuleResult()
    url = f"https://hex.tech/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="hex_intel", title=f"Hex: {og}", url=url, snippet=f"Hex: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"hex_intel","value":h,"url":url,"display_name":og})])

async def deepnote_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://deepnote.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Deepnote", " - Deepnote")
    if not og: return ModuleResult()
    url = f"https://deepnote.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="deepnote_intel", title=f"Deepnote: {og}", url=url, snippet=f"Deepnote: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"deepnote_intel","value":h,"url":url,"display_name":og})])

async def observable_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://observablehq.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Observable", " - Observable")
    if not og: return ModuleResult()
    url = f"https://observablehq.com/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="observable_intel", title=f"Observable: {og}", url=url, snippet=f"Observable: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"observable_intel","value":h,"url":url,"display_name":og})])

async def neptune_ai_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://neptune.ai/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Neptune.ai", " - Neptune.ai")
    if not og: return ModuleResult()
    url = f"https://neptune.ai/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="neptune_ai_intel", title=f"Neptune.ai: {og}", url=url, snippet=f"Neptune.ai: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"neptune_ai_intel","value":h,"url":url,"display_name":og})])

async def mlflow_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://mlflow.org/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | MLflow", " - MLflow")
    if not og: return ModuleResult()
    url = f"https://mlflow.org/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="mlflow_intel", title=f"MLflow: {og}", url=url, snippet=f"MLflow: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"mlflow_intel","value":h,"url":url,"display_name":og})])

async def towards_data_science_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://towardsdatascience.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Towards Data Science", " - Towards Data Science")
    if not og: return ModuleResult()
    url = f"https://towardsdatascience.com/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="towards_data_science_intel", title=f"Towards Data Science: {og}", url=url, snippet=f"Towards Data Science: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"towards_data_science_intel","value":h,"url":url,"display_name":og})])
