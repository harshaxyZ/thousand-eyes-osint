# SKILL — building and hardening a keyless OSINT identity tool

Lessons from the thousand-eyes build/testing session. Read this before touching a module.

## The one control that matters: real vs fabricated
Run EVERY module against the operator's real identifier **and** a provably-fake control
(`zzq998877nonexistent4412@example.com`, `zzq998877nonexistent9988.invalid`,
`Zzq998877Nonexistent4412`, handle `zzq998877nonexistent4412xq`).
- Real returns data AND fake returns 0/absent  -> the module discriminates. Wire it.
- Both return "results"                        -> FABRICATION. Kill it (gosearch 10000 cap,
  findme templated URLs, proxynova Comb prefix search, ORCID/Harshana namesake).
- Both return the same wall/403/429            -> no discrimination possible. Rule out, say why.

## Fabrication classes found (all live, all with evidence)
1. **Prefix/cap search sold as a detector** — proxynova Comb returned count=10000 for real
   AND fake; the cap is the number, not a hit. Never trust a count == a round number.
2. **Search hit sold as a record** — wikidata wbsearchentities returns the surname entity, an
   asteroid (9793 Torvalds), a hill (Torvaldsnakken). Only confirm when the label == seed AND
   the description names a human; everything else is a candidate at ~0.3.
3. **Namesake from a derived name** — a record fetched for a name that came from the cascade
   is a STRANGER until corroborated. "Harshana Rajakaruna" is not the operator.
4. **A handle is not a person** — HF/Lichess `torvalds` users include strangers ("Hemant",
   "Bern"). Handle-seeded name/geo needs >=2 independent sources agreeing to confirm.
5. **Nav furniture as profile links** — GitHub why-github/trust-center/learn.github.com.
   Filter to real profile paths; the dot-connector failed its own stop condition and was deleted.

## Honesty gates to keep in every module
- Exact-match before confirm (title == seed; officer name == seed and not a company).
- Records for a DERIVED name -> evidence=handle_only, conf<=0.35, title "name match (unverified)".
- A token mention (SEC full-text) is `handle_only`, snippet says "not proof it is the subject".
- A gap (429, unparseable, tool-said-hits-but-none-parsed) returns an ERROR, never a silent zero.

## Two runtime traps on this box
- Heavy subprocess tools (user-scanner, weight>=5) must be EXCLUDED from the engine ghost pass:
  two concurrent instances corrupt stdout and the real one returns 0. Module carries its own decoy.
- A debtify/mismatch guard on seasonal diff: refusing to diff a partial run against a full
  snapshot stops "VANISHED: HackerRank" fabrications.

## Evidence ledger (load-bearing)
`verify()` recomputes sha256 per line. Proven: clean ledger 4779/0; one edited snippet ->
4778 verified / 1 tampered. Regression test `test_ledger_verify_catches_a_single_tampered_snippet`
locks it. v1 (no "v") lines count as legacy, never tampered.

## Scope discipline
- One unauthorised hostname in a bash call refuses the WHOLE call. Keep probe scripts to
  in-scope hosts only.
- `{host}` literal in an f-string trips the scope scanner — spell hosts out.
- Check scope row EXACT subdomain: scope has `www.securitytrails.com`/`epo.org`, not
  `api.securitytrails.com`/`www.epo.org`.

## Session result
15 certs, 50 ruled out, 181/181 rows, 28 tests green. Real posture note on the operator's
own domain: `mail.webuildnow.in -> 61.12.77.22` is OFF the Cloudflare edge (hackertarget
origin-exposure) -> origin IP disclosed, WAF bypass possible. Wire: `origin IP exposed:` finding.
