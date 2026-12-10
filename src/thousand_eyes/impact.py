"""What the exposure enables.

A list of accounts is not a finding. The finding is what someone can do with what is on the
page, and this turns each proved line into the sentence a reader actually needs: not a
score, not advice, not invented risk - what this fact lets a stranger do.

Three rules, and they are the same rules as everywhere else:
  1. An impact line exists only if its evidence is already printed above it.
  2. It states what the exposure enables and stops. No "you should", no severity numbers.
  3. It is ranked by how much it enables, not by how many facts it mentions.

The evidence classes are ordered deliberately so this works for someone whose only asset is
an address: a breach dump is worth more to an attacker than a public job title, and a public
job title is worth more than a handle. Code and commit metadata is one class among these,
never the spine - most people have no repositories.
"""

from __future__ import annotations

from .dossier_model import Line


def _by_section(dossier) -> dict:
    return {s.number: s for s in dossier.sections}


def impact_lines(dossier) -> list:
    """Ranked impact lines, each derived from a section that already printed."""
    secs = _by_section(dossier)
    out = []

    breaches = secs.get(12)
    if breaches and breaches.lines:
        n = len(breaches.lines)
        out.append((10, Line(
            text="This address appears in %d breach record%s: whoever holds that dump can "
                 "attempt a login on every account keyed to it, offline and without touching "
                 "your inbox." % (n, "" if n == 1 else "s"),
            proofs=breaches.lines[0].proofs)))

    accounts = secs.get(9)
    if accounts and len(accounts.lines) >= 3:
        n = len(accounts.lines)
        # No link: the evidence is the account list above it, and pointing this line at one
        # profile would claim that profile proves the count. A wrong proof is worse than a
        # pointer to the section that produced it.
        out.append((9, Line(
            text="%d accounts answer a password reset for this address: one compromised "
                 "inbox becomes all %d, and the list itself is a menu of where to try." % (n, n),
            note="derived from the %d accounts listed in section 9" % n)))

    phone = secs.get(3)
    if phone and phone.lines:
        out.append((8, Line(
            text="A phone number is publicly tied to this person: a call or a text carries "
                 "the same pretext as an email, with a much higher answer rate.",
            proofs=phone.lines[0].proofs)))

    work = secs.get(6)
    if work and work.lines:
        out.append((6, Line(
            text="Employer or role is public: a message that names the right project, team or "
                 "stack reads as internal and is far more likely to be opened.",
            proofs=[u for ln in work.lines for u in ln.proofs][:1])))

    where = secs.get(10)
    if where and where.lines:
        out.append((5, Line(
            text="City or country is public: it dates and localises a pretext - a delivery, "
                 "an office, a local service - which is what makes a first message believable.",
            proofs=[u for ln in where.lines for u in ln.proofs][:1])))

    social = secs.get(7) or secs.get(8)
    if social and social.lines:
        out.append((4, Line(
            text="A real name sits on a public profile against the handle: name and handle "
                 "are joinable by anyone reading, which is what turns a username into a person.",
            proofs=[u for ln in social.lines for u in ln.proofs][:1])))

    # Commit metadata: only when a printed line's own proof is a commit or author search,
    # so a subject with no repositories never sees this. It is the strongest single query
    # of the lot when it exists, because it returns name, address, handle and stack at once.
    commit_proofs = [u for s in dossier.sections for ln in s.lines for u in ln.proofs
                     if "author-email" in u or "type=commits" in u or "/commits" in u]
    if commit_proofs:
        out.append((9, Line(
            text="This address appears in public commit metadata: one search returns a real "
                 "name, the address, a handle and the stack in use, which is everything a "
                 "message needs to look like it came from inside the project.",
            proofs=[commit_proofs[0]])))

    history = secs.get(11)
    if history and history.lines:
        out.append((3, Line(
            text="Account age and handle are public: they let someone walk the rest of the "
                 "footprint in the order it was created and guess what else exists.",
            proofs=[u for ln in history.lines for u in ln.proofs][:1])))

    out.sort(key=lambda pair: -pair[0])
    return [line for _, line in out]
