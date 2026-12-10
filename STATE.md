# thousand-eyes — build state

**Status: hardened. HEAD `77921af` (branch `instinct`), live-measured 104 passed, **62 modules**, 67 tracked files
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
- **Real identity → signal intact, no over-suppression.** `subject42@example.com` →
  ~18 confirmed accounts, `identifiability.score ≈ 38` (a bare-name seed correctly stays
  all-candidates at 0.30–0.35, zero confirmed persons — a name is not an identity).


## PHASE 2 — breach intelligence + reporting (this build)
Shipped features (all with regression tests, 99 green):
- **Verdict engine** (`verdict.py`): plain-English verdict + "what an attacker could do" + top-3 fixes,
  built ONLY from findings that exist in the run ("fear from facts", never vibe).
- **Clean findings-only summary** (`print_summary`): verdict + verified footprint as clickable lines +
  top-3. Excludes gap chatter and scrub-map temporal-diff meta-signals (124->48 real footprint).
- **OSC-8 clickable handles**: `Instagram : subject43_` — the handle is a real hyperlink; only
  http/https/mailto are ever linked (javascript: can never become a live link).
- **Hidden password prompt**: `--password` reads via getpass, never argv (no shell history leak).
- **Breach depth**: leakcheck/xposedornot carry year + data-classes + an explicit `has_password` flag;
  stealer logs (hudsonrock) flag has_password and drive the loudest fix ("sign out all sessions").
- **HTML dossier** carries the same verdict/attacker/top-3 header (XSS-safe `_safe_href`).
- **Upscale**: wmn (689 usable) + sherlock (451 verified rules, decoy-calibrated) merged -> more sites,
  each with a two-signal + decoy guard so a "200-for-everyone" page can NEVER fabricate an account.
- **Speed**: per-module timeout clamped to remaining budget (fixed --quick 45s->57s overrun);
  adaptive wmn sweep uses the full dataset with a self-deadline.

## v19 — the honesty pass that re-checked the ledger (Dec 2026, branch `instinct`)

Every claim below was re-tested against HEAD `a2dc174`, not against this file.
Four of them were FALSE at HEAD, which is the point: a defect ledger nobody re-runs
becomes fiction.

**#30 was not fixed at HEAD.** `naver` still emitted `mention: github.com›<handle>` at
confidence 1.0 with the snippet `Naver result for the query` — the nav chip compared
unequal to its URL because Naver breadcrumbs it with `›`. Two rules now hold:

31. `naver` compares the alphanumeric SKELETON of anchor text against the URL (so a
    breadcrumbed chip is furniture) AND requires the seed to appear in the anchor TEXT,
    not merely in the href. Snippet is now the anchor text that was read. Test:
    `test_naver_breadcrumb_chip_is_not_a_mention`.
32. `scrub_map` only diffs COMPARABLE runs: same module set and no smaller a budget
    (`BUDGET_FLOOR_RATIO`). A `--quick` run after a `--deep` run used to report
    `VANISHED since last run` for accounts that still exist, because the short run never
    reached those hosts. Incomparable or older-format snapshots are re-baselined
    SILENTLY — a removal claim needs coverage in BOTH runs. Tests:
    `test_scrub_map_rebaselines_when_budget_shrinks`,
    `test_scrub_map_still_reports_vanished_on_comparable_runs`.
33. `verdict` copy named the seed: a handle seed opened with "One email address exposed
    N account(s)" — the email arm's copy, in a run that never touched an email. The
    verdict now says handle / domain / name / phone, and the breach + enumeration lines
    follow it. Test: `test_verdict_copy_names_the_seed_type`.
34. `dossier` printed a handle as a FULL NAME. Platforms with no display name return the
    login as the display name (GitHub's `p-name` fallback, Bluesky `displayName`,
    Mastodon `display_name`), and that rendered as a person's name. A value that is a
    handle this run actually saw now renders in a HANDLE section, never under FULL NAME.
    Test: `test_dossier_shows_a_handle_as_a_handle_not_a_name`.
35. `install.sh` installed only httpx + rich, so on a fresh install the phone arm, the
    search/dork arms and two of the three username datasets were dead and the host sweep
    ran at WhatsMyName's ~663 hosts instead of the advertised width. It now installs
    phonenumbers, ddgs, sherlock-project, maigret, numpy and user-scanner, prints each
    arm's state, counts the verified rules from the installed packages, and ends by
    printing the exact next command. Same specs live in `pyproject.toml` extras
    (`sweep`, `search`, `full`).
36. Docs said 65 tests / 81 tests and 56 modules at a HEAD that no longer existed. Both
    files now state what the branch measures: 94 tests, 60 modules, 66 tracked files.
38. `naver` applied the given-name attribution guard to a DOMAIN seed, so
    `example.com` returned "seed is a single common token (example) - cannot be
    attributed" instead of results. A domain is its own distinctive needle.
    Test: `test_naver_attributes_a_domain_seed`.
39. `brave_dorks` walked all seven dorks against a backend already answering 429,
    retrying each until the module timed out. One dead SERP now ends the arm, an
    active cooldown skips it with no request, and the gap names the cause.
    Test: `test_dorks_stop_when_the_search_backend_is_dead`.
40. `courtlistener` answers 401 to anonymous callers and reported a bare status.
    It now says the API refused an anonymous query, that a free
    `COURTLISTENER_TOKEN` enables the arm, and sends the token when set.
41. `hudsonrock` reported "empty response" for a refusal; the message now says
    refused or throttled, not a clean negative.
42. Budget accounting: a timeout caused by the budget now says so and names the
    flag to raise. The heavy-arm holdback was a flat 45s - the whole of a --quick
    run - which starved `user_scanner` (weight 5, highest recall) to a 20s
    timeout; it is now proportional, and an arm given under 60s is recorded as
    needing `--budget 180+` instead of silently timing out.

43. `urlscan` reported pages that are not the subject: its `domain:` filter matches a
    domain anywhere in a scan's REDIRECT CHAIN, so a run for example.com listed
    "scan: https://www.yahoo.com/" and "scan: https://weather.com/". Only a page whose
    host is the seed domain or a subdomain is a finding now; the rest is a reported gap.
44. Module counts were inflated: a cascading handle run printed "101 modules" for a tool
    that has 60, because every derived seed re-runs the same module. Stats now carry
    unique modules and answered-modules beside the run count, and the coverage
    percentage uses unique modules (a panel's first question, answered by the output).
45. `--password` with stdin redirected died on `termios.error` with a traceback. A piped
    password is read from stdin (never argv, so it stays out of shell history); no input
    prints one plain sentence.
46. A bare "status 403/429/401/5xx" read like a fact about the subject. One engine-level
    helper now names the cause on every module's error ("blocked this network - a gap,
    not a negative"), proven network-side: namemc, chess.com and codeberg all answer 403
    to plain curl with the same UA.

Left as reported gaps, never as negatives: brave 429, ahmia's blocked page,
gdelt timeouts, courtlistener 401, namemc/chess.com/codeberg 403 and hudsonrock's
empty body from this network.

37. Privacy: the email and handles were still in 15+ tracked files,
    `docs/sample-dossier.html` (the address 16 times) and nine `evidence/seed_*.json`
    runs. Scrubbed to `subject42@example.com` / `subject42`; LICENSE keeps the real
    copyright line.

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
30. `naver` reported its OWN "did you mean to visit <url>" navigation chip AND the seed's own domain homepage as a `webmention`/exposure finding — the search engine echoing our query, not a third party mentioning the seed (fabricated exposure for a domain that does not exist). Now rejects label==url nav chips and self-domain links: a real mention is a third party with a title, not the URL as its own text. **NOTE (v19): this fix was INCOMPLETE at HEAD** — it compared the label to the URL as strings, and Naver breadcrumbs the chip (`github.com›<handle>`), so the chip still got through. See #31.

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
.venv/bin/python -m pytest -q          # 104 passed
.venv/bin/python -m thousand_eyes.cli subject42@example.com --budget 200
```
