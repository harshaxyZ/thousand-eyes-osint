"""Verdict - the plain-English 'fear from facts' summary.

Every sentence here is built ONLY from a finding that exists in THIS run. No
finding -> no sentence. That is the whole discipline: the reader should feel the
risk, but every scary claim cites something the tool actually observed. If the
evidence is not in the result, the sentence is not in the verdict.
"""

from __future__ import annotations

# Tokens that mean "credentials were in this breach", not just an email address.
_PW_MARKERS = ("password", "hash", "credential", "stealer", "cookie", "combo", "secret", "auth")

# The verdict has to name the seed it actually audited. A handle run used to open
# with "One email address exposed N account(s)" - copy from the email arm that
# was simply never told which arm was running (#33).
_SEED_NOUN = {"email": "email address", "handle": "handle", "domain": "domain",
              "name": "name", "phone": "phone number", "password": "password"}

_ACCOUNT_COPY = {
    "email": "One email address exposed {n} account(s) you likely own - including {plat}.",
    "handle": "One handle matched {n} account(s) that appear to be yours - including {plat}.",
    "domain": "One domain matched {n} account(s) - including {plat}.",
    "name": "One name matched {n} account(s) - including {plat}.",
    "phone": "One phone number matched {n} account(s) - including {plat}.",
}


def _noun(result) -> str:
    return _SEED_NOUN.get(str(getattr(result, "seed_type", "") or "").strip().lower(),
                          "identifier")


def _blob(f) -> str:
    d = f.data or {}
    parts = [d.get("data_classes"), d.get("class"), d.get("breach"), getattr(f, "title", "")]
    return " ".join(str(p or "") for p in parts).lower()


def breach_has_password(f) -> bool:
    # Explicit flag (leakcheck/xposedornot set has_password from the API's field list) is
    # authoritative; the keyword scan is the fallback for modules that only carry free text.
    if (f.data or {}).get("has_password") is True:
        return True
    if (f.data or {}).get("has_password") is False:
        return False
    return any(m in _blob(f) for m in _PW_MARKERS)


def _is_stealer(f) -> bool:
    d = f.data or {}
    return "stealer" in (str(d.get("class") or "") + " " + str(d.get("breach") or "")).lower()


def _confirmed_names(findings) -> list:
    seen = []
    for f in findings:
        if (f.data or {}).get("class") == "name" and f.confidence >= 0.8:
            v = str((f.data or {}).get("value") or "").strip()
            if v and v.lower() not in [s.lower() for s in seen]:
                seen.append(v)
    return seen


def _accounts(findings) -> list:
    return [f for f in findings if f.kind == "account" and f.confidence >= 0.6]


def _platform_list(accs, cap=6) -> list:
    out = []
    for f in accs:
        p = (f.data or {}).get("platform") or (f.title or "").split(":")[0]
        p = str(p).strip()
        if p and p.lower() not in [o.lower() for o in out]:
            out.append(p)
    return out[:cap]


def _breach_names(bs, cap=4) -> list:
    out = []
    for b in bs:
        n = str((b.data or {}).get("breach") or b.title or "").replace("Breach:", "").strip()
        if n and n.lower() not in [o.lower() for o in out]:
            out.append(n)
    return out[:cap]


def build(result) -> dict:
    """Return {paragraph, attack[], top3[(pts,fix)]} built from real findings only."""
    findings = result.findings
    accs = _accounts(findings)
    platforms = _platform_list(accs)
    breaches = [f for f in findings if f.kind == "breach"]
    pw = [b for b in breaches if breach_has_password(b)]
    stealers = [b for b in breaches if _is_stealer(b)]
    names = _confirmed_names(findings)
    records = [f for f in findings if f.kind == "record" and f.confidence >= 0.8]
    n_acc = len(accs)

    para, attack, top3 = [], [], []

    if n_acc:
        plat = ", ".join(platforms) if platforms else "several platforms"
        st = str(getattr(result, "seed_type", "") or "").strip().lower()
        para.append(_ACCOUNT_COPY.get(
            st, "One identifier matched {n} account(s) - including {plat}."
        ).format(n=n_acc, plat=plat))
    if pw:
        # split: breaches that specifically said passwords vs the rest
        pw_sites = [b for b in pw if (b.data or {}).get("has_password") is True or "password" in _blob(b)]
        named = pw_sites or pw
        bn = ", ".join(_breach_names(named))
        para.append(f"The same {_noun(result)} sits in {len(pw)} breach record(s) that exposed passwords or credentials"
                    + (f" ({bn})" if bn else "") + ".")
    if stealers:
        para.append(f"{len(stealers)} infostealer log(s) reference this email - that means browser-saved "
                    "passwords and live session cookies, not just a stale leak.")
    if names:
        para.append(f"Confirmed name: {', '.join(names[:3])}.")
    if records:
        para.append(f"{len(records)} corroborated public-record hit(s) tie this identity to real-world records.")
    if not para:
        para.append("This run found no confirmed exposure for this identity - which is itself the good outcome.")

    if pw and n_acc:
        attack.append(f"Because your {n_acc} accounts are confirmed to exist and your email appears in a breach "
                      "exposing passwords, those accounts are one credential-stuffing run away from takeover.")
    elif pw and stealers:
        attack.append("An attacker with the stealer log need not crack anything - the saved passwords and session "
                      "cookies can be replayed directly.")
    elif pw:
        attack.append("With a breached password for this email, an attacker can try it against your confirmed "
                      "accounts in seconds; reuse across even two sites is enough.")
    # Only call enumeration an "attacker path" once it is a real footprint (>=3 accounts).
    # One stray account is not a target list - claiming otherwise is the exaggeration the
    # fear-from-facts rule forbids.
    if n_acc >= 3 and not pw:
        attack.append(f"Even without a breached password, all {n_acc} accounts are enumerable from this one "
                      f"{_noun(result)}, giving an attacker the exact target list for phishing or "
                      "password-reset abuse.")
    if names and records:
        attack.append("With your name and public records in hand, an attacker can answer the kind of security "
                      "questions many accounts still use as a fallback (address history, relatives, employer).")

    if stealers:
        top3.append((-100, "Change the password on every account tied to this email TODAY and sign out all "
                           "sessions - an infostealer log means those sessions are already compromised."))
    if pw:
        top3.append((-40, "Rotate the password on every confirmed account, starting with email and finance; never "
                          "reuse the one that appears in the breach."))
    if n_acc:
        top3.append((-25, "Turn on two-factor authentication (app-based, not SMS) on the confirmed accounts."))
    if names or records:
        top3.append((-10, "Freeze your credit and opt out of the major data brokers - these records are already out."))
    if not top3:
        top3.append((-5, "Nothing critical found. Keep unique passwords per site and 2FA on to stay that way."))

    top3.sort(key=lambda t: t[0])
    return {"paragraph": " ".join(para),
            "attack": attack,
            "top3": [("+" + str(-p), msg) for p, msg in top3[:3]]}
