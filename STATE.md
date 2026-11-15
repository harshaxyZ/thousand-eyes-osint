# thousand-eyes — build state

**Status: hardened. HEAD `cbf28b1`, live-measured 81 passed, **56 modules**, 47 tracked files
(assert these by RUNNING, not by trusting this line: `pytest -q | tail -1` and
`python -c 'from thousand_eyes.registry import MODULES; print(len(MODULES))'`).**

Evidence-only OSINT self-audit. One seed in, your PUBLIC footprint out — or a
measured gap saying what could not be checked. Two rules above all others:
**it never fabricates** (an identity that cannot exist yields zero findings) and
**it never lies by omission** (a rate-limit / 403 is a "gap", never "absent").

## Acceptance gates (re-run after every change; both must pass)
- **Fake identity → 0 person-findings.** `zzq998877nonexistent4412@gmail.com` (and the
  fake name / handle / domain) must yield **no record/account/identity at ≥0.6**. This is
  the honesty gate; it caught every fabrication regression this session.
- **Real identity → signal intact, no over-suppression.** `subject12345@gmail.com` →
  ~18 confirmed accounts, `identifiability.score ≈ 38` (a bare-name seed correctly stays
  all-candidates at 0.30–0.35, zero confirmed persons — a name is not an identity).


## PHASE 2 — breach intelligence + reporting (this build)
Shipped features (all with regression tests, 81 green):
- **Verdict engine** (`verdict.py`): plain-English verdict + "what an attacker could do" + top-3 fixes,
  built ONLY from findings that exist in the run ("fear from facts", never vibe).
- **Clean findings-only summary** (`print_summary`): verdict + verified footprint as clickable lines +
  top-3. Excludes gap chatter and scrub-map temporal-diff meta-signals (124->48 real footprint).
- **OSC-8 clickable handles**: `Instagram : subject1218_` — the handle is a real hyperlink; only
  http/https/mailto are ever linked (javascript: can never become a live link).
- **Hidden password prompt**: `--password` reads via getpass, never argv (no shell history leak).
- **Breach depth**: leakcheck/xposedornot carry year + data-classes + an explicit `has_password` flag;
  stealer logs (hudsonrock) flag has_password and drive the loudest fix ("sign out all sessions").
- **HTML dossier** carries the same verdict/attacker/top-3 header (XSS-safe `_safe_href`).
- **Upscale**: wmn (689 usable) + sherlock (451 verified rules, decoy-calibrated) merged -> more sites,
  each with a two-signal + decoy guard so a "200-for-everyone" page can NEVER fabricate an account.
- **Speed**: per-module timeout clamped to remaining budget (fixed --quick 45s->57s overrun);
  adaptive wmn sweep uses the full dataset with a self-deadline.

## The 33 defects found + fixed this session (each has a regression test)
Every one below was proven (often with the fake-identity control) before the patch, and
each maps to a named test in tests/test_core.py — that file is the living fix ledger.

**Fabrication (false-positive) class**
1. Namesake fabrication in the record arm — ordered name matcher; a name-only hit is never a confirmed identity.
2. Name-seed engine invariant — record/account/identity/exposure/phone-address all capped at handle_only/0.35 on a bare name.
3. `truth_score` inflated N copies of one weak signal — noisy-OR over the SET of evidence classes, not the multiset.
4. `record_exposure` counted namesake candidates toward the score — only ≥0.6 records count.
5. Dot-connector used a mail domain (`gmail.com`) as a shared handle — rejected public mail domains.
6. Handle-seed guard too narrow — widened to employer/url/bio too.
7. `derive_next` promoted a 0.35 "different person" name to a trusted seed — low confidence ⇒ speculative.
8. Dossier labelled guesses "confirmed" — accounts list now splits confirmed vs handle-reuse candidates.
9. `correlate()` re-promoted two 0.35 name-candidates into a 0.95 identity link — shared-name strength = weakest contributor.
10. `internetdb` misattributed Cloudflare anycast edge IPs as the target's own exposure — now labelled "CDN edge, not the origin".
11. `rdap` presented the REGISTRAR as the registrant — registrar ≠ registrant; redacted names are not records.
12. `mail_posture` reported a public provider's (gmail.com) posture as the subject's own — public providers skipped.

**False-negative (lie-by-omission) class**
13. Ghost/decoy filter deleted REAL findings on a constant endpoint (URL half) — a ghost URL key must be decoy-specific.
14. Ghost title-key deleted a real "SPF missing" warning — title keys are decoy-specific, existence-kinds only, never absence-signals.
15. `social_arm` treated a 429/403/500 as "no account" — 404 = absent, other non-200 = gap.
16. Sibling swallow sites (rdap/bluesky/mastodon) — same 429/5xx = gap rule.
17. 403 reconciled everywhere — Forbidden is a gap, not absent.

**Output-contract / privacy / robustness class**
18. `--json` crashed on nearly every run (`_skipped_pairs` unpack) — normalized all skipped shapes.
19. Seed concatenated raw into fetch URLs — URL-encode at fetch sites (no path/query injection).
20. `--password` run wrote the PLAINTEXT password into JSON/HTML/terminal — masked as "<password redacted>".
21. Capstone cross-seed honesty-boundary guard added.
22. Name-seed invariant also caps kind="exposure" (an SEC/search "mention" is a token match, not identity).
23. Name-seed invariant also caps phone/address CLASS (they feed contact_exposure in the score).
24. Ghost title-key is decoy-specific AND existence-kinds-only — a constant "SPF missing" absence-signal is never a key (it deleted a real posture warning); existence fabrication is still caught.
25. Terminal escape injection: C0/C1 control bytes in ingested strings (ESC/BEL/OSC) are stripped at the print boundary in print_report + cli._say (OSC-52 clipboard hijack guard).
26. Same guard on the live progress line (Tracker.update / render) — `last` carries an attacker-derived seed.
27. HTML dossier href scheme allowlist — a scraped url="javascript:/data:..." no longer becomes a stored-XSS link when the dossier is shared.
28. HTML dossier BODY text kept C0/C1 control bytes (html.escape strips markup but not ESC/BEL/OSC) — the whole assembled document now runs through report._safe() at write time, so the escape-injection guard (#25/#26) also covers the HTML output boundary.
29. `mail_posture` fabricated "SPF missing - domain spoofable" / "DMARC missing" (tier 1) for a domain that does NOT exist — NXDOMAIN (DoH Status 3) and a failed lookup both have an empty Answer, which the module misread as "exists but misconfigured". Now checks DoH Status: NXDOMAIN/lookup-failure is an honest GAP, never a spoofable finding (same mislabel family as #11 CDN-edge and #12 registrar).
30. `naver` reported its OWN "did you mean to visit <url>" navigation chip AND the seed's own domain homepage as a `webmention`/exposure finding — the search engine echoing our query, not a third party mentioning the seed (fabricated exposure for a domain that does not exist). Now rejects label==url nav chips and self-domain links: a real mention is a third party with a title, not the URL as its own text.

## Measured surface facts (2026-11, this IP)
- Keyless HTTP 200: hudsonrock, xposedornot, crt.sh, urlscan, internetdb, keybase, gravatar, arctic-shift.
- Brave search works keyless (dorks return real hits); exact-phrase path reports a gap, not a mention.
- gdelt returns 429 from this IP; brave/gdelt rate-limit is surfaced as a gap, never a negative.
- user-scanner is the highest-recall email tool: real → ~17 accounts, fake → 0.

## Known gaps (next session)
1. `gdelt` 429s from this IP — needs backoff / alternate endpoint.
2. `searx`/`dorks` need `TE_SEARX_URL` (self-hosted SearXNG); public instances are HTML-only.
3. circadian timezone is WRONG (UTC-10 for a Berlin handle) — gated behind `TE_CIRCADIAN`; do not enable until calibrated.
4. Packaging: i686-only setup hangs; packaging gate now skips those. Source installs never touch pyproject.toml.

## Reproduce
```bash
git clone https://github.com/harshaxyZ/thousand-eyes-osint
cd thousand-eyes-osint
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q          # 81 passed
.venv/bin/python -m thousand_eyes.cli subject12345@gmail.com --budget 200
```
