"""Read a dossier back from its own json.

`Dossier.to_dict()` is how a run leaves the pipeline, so the interface needs the
way back: the same document, loaded through the same renderer, without a second
definition of what a dossier is. Only the fields the model defines are read; a
field that is missing stays at its default rather than being guessed.
"""

from __future__ import annotations


def dossier_from_dict(data: dict):
    """Dossier from `Dossier.to_dict()` output. Missing pieces default, never invented."""
    from ..dossier_model import Dossier, Line, Section

    if not isinstance(data, dict):
        raise TypeError("a dossier json must be an object")

    sections = []
    for raw in data.get("sections") or []:
        if not isinstance(raw, dict):
            continue
        lines = []
        for item in raw.get("lines") or []:
            if not isinstance(item, dict):
                continue
            lines.append(Line(text=str(item.get("text") or ""),
                              proofs=[str(p) for p in (item.get("proofs") or [])],
                              note=str(item.get("note") or "")))
        section = Section(number=int(raw.get("number") or 0),
                          title=str(raw.get("title") or ""), lines=lines)
        note = str(raw.get("note") or "").strip()
        if note:
            # A section's own summary of itself. The model has no field for it, so
            # it rides on the section rather than being silently dropped: on the
            # real dossier this is the only place that says the account list came
            # from a registration check keyed on the address.
            section.note = note
        sections.append(section)

    counts = data.get("counts") or {}
    meta = data.get("meta") or {}
    # `conflicts` on the model is a list of conflicting values. The counts block
    # carries a number and meta.ledger carries field NAMES; neither is that list,
    # so nothing is reconstructed from them - an empty list renders nothing, which
    # is the honest outcome when the dossier did not ship the values.
    conflicts = data.get("conflicts")
    return Dossier(seed_email=str(data.get("seed_email") or ""),
                   sections=sections,
                   meta=dict(meta) if isinstance(meta, dict) else {},
                   leads_held=int(counts.get("leads_held") or 0),
                   conflicts=list(conflicts) if isinstance(conflicts, list) else [])
