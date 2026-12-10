# v2 — one email in, a proved dossier out

This is the design for the rebuild the brief asks for. The v1 engine (60+ arms, the
finding model, the ghost control) stays: it is the reach. What is new is the layer above
it that decides what may be printed.

## The rule everything hangs on

A line appears in the dossier only when at least **two independent sources** agree on it.
One source is a lead. A lead is never printed; it is used to find more leads. When
nothing is proved for a field, the section is omitted rather than shown empty, and the
words "not found" never appear.

"Independent" is enforced in code, not by convention: two proofs count as one when they
come from the same host, because the same API quoted twice is still one observation.

## Layers

```
  src/thousand_eyes/
    identity/            THE PROOF ENGINE (new)
      claim.py           Proof, Claim: value + sources, independence, proved/lead
      ledger.py          ProofLedger: merge claims, pick a winner, record conflicts
      graph.py           LeadGraph: bounded exponential expansion of confirmed leads
      fields.py          the canonical field ids the dossier is built from
    workers/             THE DOMAIN WORKERS (new)
      base.py            Worker protocol + WorkerContext (client, ledger, graph, deadline)
      personal.py        name, gender, age/DOB, phone  (biodata)
      social.py          Instagram, Facebook, X, Reddit, Snapchat, others
      vocation.py        employer, role, school (job/education)
      network.py         LinkedIn and other professional networks
      accounts.py        the 3000+ platform sweep, one account per line
      exposure.py        breaches and pastes, HIBP-shaped (no plaintext passwords)
      web.py             dorking, search engines, darkweb index - facts only
    pipeline.py          runs the workers in parallel, then expands the graph
    dossier_model.py     the 12 sections, in his order, as data
    tui/                 THE INTERFACE (owned by the UI layer)
      app.py             `thousand-eyes` with no args: prompt, progress + ETA, dossier
      render.py          the luxury presentation of a Dossier
      theme.py
```

The workers do not talk to each other. They write claims into the ledger and leads into
the graph. The pipeline owns the loop:

1. Start every worker whose domain can use the seed (the email), in parallel, bounded.
2. Each worker returns findings; each finding becomes a claim with its proof link, and,
   when it names a new identifier (handle, name, employer, domain, phone), a lead.
3. After the first wave, take every **confirmed** lead, expand it (a confirmed handle
   gets the platform sweep, a confirmed name gets records and dorks, a confirmed domain
   gets infra lookups), bounded by depth and node count.
4. Repeat until the frontier is empty or the budget is spent. This is the part that
   makes it spread: email -> name -> employer -> colleagues -> handles, each hop gated
   on proof, each hop capped.
5. Build the Dossier from the ledger's proved claims only.

## Confidence, and what the numbers mean

Every claim carries the evidence class of the arm that produced it (body_named, pgp_uid,
record, bio_link, co_activity, handle_only). The class sets a ceiling; the independent
source count decides proved vs lead. A handle-reuse match can never be printed as an
identity no matter how many sites it appears on, because it is one class.

## Exposure (the decision already made)

HIBP-shaped only: which breach, when, which data classes, whether passwords were among
them. No plaintext passwords, no dump contents. Every row is a real API response with a
URL; a source that refuses becomes a reported gap, never a row.

## Interface contract (so two agents can work in parallel)

`tui/` consumes exactly two things: `pipeline.run_email(email)` returning a `Dossier`,
and `Dossier.sections` - a list of `Section(number, title, lines)` in the brief's order,
where each `Line` is `(text, proofs)` and `proofs` is a list of urls; `Dossier.flat()`
gives `(number, title, lines)`. Nothing in `tui/` may read the ledger or the graph directly.
