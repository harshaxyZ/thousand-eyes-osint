# What a run costs

Every number here is measured on one real address (a Gmail), on a laptop-sized box, and
each was reproduced at least twice. Nothing in this file is an estimate.

## The pipeline, end to end

| budget asked for | wall clock | arms run | sections | lines |
| --- | --- | --- | --- | --- |
| 90s | 89.8s | 30 | 5 | 22 |
| 100s | 100.4s | 30 | 4 | 18 |

A run lands within a couple of seconds of its budget, because every arm is given a slice of
that budget rather than its own generous timeout. The budget is the wait.

## The three 3029-host sweeps, on the proved handle

| arm | wall clock | candidate profiles | notes |
| --- | --- | --- | --- |
| wmn | 43.2s | 9 | 6 survived verification |
| sherlock | 54.2s | 5 | 3 survived verification |
| maigret | 93s+ | 0 | did not finish inside 95s; dead weight at this size |

So a *full* sweep on one handle is a 95-100 second job. That is why the default run caps
what it spends on sweeps: `SWEEP_GRANT_MAX` is 70 seconds, which funds wmn and most of
sherlock. Raising it escalates a single run; it is a ceiling, not a target.

## Verification

Each surviving candidate costs about a second to fetch and check, and the run reserves 14
seconds for it. Measured the hard way: without the reserve a funded sweep left 0 seconds,
and all nine candidates were thrown away as "budget spent before this candidate" - the run
paid for the sweep and discarded the result.

## Search-backed arms

| arm | wall clock | note |
| --- | --- | --- |
| social_dorks | 9.6s | five site: queries, one per blocked platform; bounded internally at 18s |

It returns candidates, not accounts: measured on a real handle, one Instagram URL survived
the URL-shape filter and was then rejected because Instagram serves a login wall to an
anonymous request. Snapchat's query came back "backend unavailable" and is reported as a
gap with a cause.

## What is cheap

- The ten email arms together: about 25 seconds, of which the registration check
  (`user_scanner`, 3029 hosts) is nearly all of it.
- The seventeen handle arms on a proved handle: about 12 seconds.
- Profile fields (GitHub, GitLab, Keybase, Docker Hub, Lichess): about 2 seconds for two
  handles, and they are the only thing that fills sections 3, 4, 5, 6, 10 and 11.
- A leak check against four sources: under 5 seconds, and it returned zero findings.

## What it does not do

- No headless browser, no rendering, no images. Everything is a plain HTTP request.
- No HIBP: it needs a paid API key, so the strongest breach source is absent by design and
  the dossier says which sources were checked instead.
