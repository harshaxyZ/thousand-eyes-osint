"""Developer/ML platforms - HuggingFace and Semantic Scholar (keyless).

Both answer the question a footprint audit cares about: does this handle or name
own published artefacts that carry a real name, a date and an affiliation?
"""

from __future__ import annotations

from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult

HF_API = "https://huggingface.co/api"
S2 = "https://api.semanticscholar.org/graph/v1/author/search"


def _h(seed: str) -> str:
    return seed.split("@")[0] if "@" in seed else seed


async def huggingface(client: Client, seed: str) -> ModuleResult:
    handle = _h(seed)
    try:
        models = await client.get_json(HF_API + "/models", params={"author": handle, "limit": 5}, timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="huggingface: " + describe(exc))
    if isinstance(models, list) and models:
        names = ", ".join(str(m.get("modelId") or m.get("id")) for m in models[:3])
        return ModuleResult(findings=[Finding(
            kind="account", source="huggingface", title="huggingface.co/" + handle,
            url="https://huggingface.co/" + handle,
            snippet="published models: " + names[:150], tier=2,
            data={"platform": "huggingface", "constellation": ["huggingface"]})])
    try:
        user = await client.get_json(HF_API + "/users/" + handle + "/overview", timeout=20.0)
    except Exception:
        user = None
    if not isinstance(user, dict):
        return ModuleResult()
    u = str(user.get("user") or "")
    # The users endpoint answers with a JSON object for ANY handle. Without a
    # corroborating field this is not a profile - reporting it would be the
    # templated-URL lie that gosearch and findme were killed for.
    corp = [user.get(k) for k in ("fullname", "name", "bio", "numModels", "numDatasets")]
    if not u or u.lower() != handle.lower() or not any(corp):
        return ModuleResult()
    out = [Finding(kind="account", source="huggingface", title="huggingface.co/" + u,
                   url="https://huggingface.co/" + u,
                   snippet="profile corroborated: fullname=" + str(user.get("fullname"))[:50] +
                           " models=" + str(user.get("numModels")),
                   tier=2, data={"platform": "huggingface", "constellation": ["huggingface"]})]
    if len(str(user.get("fullname") or "")) > 2:
        out.append(Finding(kind="identity", source="huggingface", title="HuggingFace full name",
                           url="https://huggingface.co/" + u,
                           snippet="fullname=" + str(user["fullname"])[:80], tier=1,
                           data={"value": str(user["fullname"]), "class": "name"}))
    return ModuleResult(findings=out)


async def semantic_scholar(client: Client, seed: str) -> ModuleResult:
    if "@" in seed or len(seed) < 5:
        return ModuleResult(skipped="semantic_scholar: needs a person's name")
    try:
        data = await client.get_json(S2, params={"query": seed,
                                                 "fields": "name,affiliations,paperCount,hIndex"},
                                     timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="semantic_scholar: " + describe(exc))
    rows = (data or {}).get("data") or []
    tokens = [t for t in seed.lower().split() if len(t) >= 3]
    out = []
    for a in rows[:5]:
        name = str(a.get("name") or "")
        if tokens and not any(t in name.lower() for t in tokens):
            continue
        affs = ", ".join(a.get("affiliations") or [])[:80]
        out.append(Finding(
            kind="record", source="semantic_scholar",
            title="name match (unverified): " + name[:70],
            url=S2 + "?query=" + quote(seed.replace(" ", "+")),
            snippet="papers=" + str(a.get("paperCount")) + " h-index=" + str(a.get("hIndex")) +
                    " affiliations=" + affs + " | same name, same person NOT established",
            evidence="handle_only", confidence=0.35, tier=3,
            data={"class": "academic", "value": name, "attribution": "namesake-possible"}))
    return ModuleResult(findings=out, checked=max(1, len(rows)))
