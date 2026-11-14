# thousand-eyes — build state

**Status: v1.1 working, pushed. 41 modules, 11/11 tests green.**

## Proven end to end (2026-11-14, operator's own identity)
- email `subject12345@gmail.com` -> **15 confirmed accounts** via user-scanner
  (Instagram, Freelancer, HackerEarth, Wondershare, HackTheBox, Atlassian, HuggingFace,
  HackerRank, GitHub, HackerOne, Figma, Canva, Spotify, Coursera, Pinterest)
  -> identifiability **40.0/100**, ghost control subtracted 2-4 fabricated rows per run.
- fake address -> **0 findings** (honesty gate holds after every change).
- breach depth: `test@example.com` -> **16 breaches with data classes** (xposedornot analytics).
- domain `webuildnow.in` -> RDAP + internetdb + 7/8 modules; SPF single IP, DMARC quarantine.
- `--verify` on the evidence ledger catches a single tampered byte.
- one-command install verified from a clean HOME.


## What exists

| piece | file | state |
|---|---|---|
| reactive banner (operator's) | `src/thousand_eyes/banner.py` | vendored, needs numpy for animation, degrades gracefully |
| CLI + prompt | `src/thousand_eyes/cli.py` | `thousand-eyes` → banner → "input the email ▸" |
| engine + cascade | `src/thousand_eyes/engine.py` | email → handle → name/records, budget + depth caps |
| ghost twin | `engine.ghost_email()` + `_filter_ghost` | synthetic `.invalid` identity walks the same modules |
| evidence ledger | `src/thousand_eyes/ledger.py` | sha256 per finding, append-only jsonl |
| scoring | `src/thousand_eyes/score.py` | identifiability 0-100 + truth score + constellations |
| reports | `src/thousand_eyes/report.py` | terminal / JSON / sealed HTML |
| modules | `src/thousand_eyes/modules/*.py` | 31, all keyless |
| install | `install.sh` | one command, venv, no sudo |

## Verified live (2026-11-14)

- fake email → **0 findings**, fake handle → **0 findings** (honesty gate holds)
- `torvalds` handle → **28 findings**, incl. github.com/torvalds + real name + location + company (positive control)
- `webuildnow.in` domain → **7/7 modules answered**, RDAP dates + internetdb ports + Cloudflare CDN
- operator's own email → 0 findings on these keyless sources (genuinely thin footprint)
- **full 691-site WMN sweep on `subject12345` → 2 real accounts found**:
  `hackerearth: subject12345` and `HackerRank: subject12345`, both `e_code=200` with the site's own
  hit-string present. Truth 0.997, identifiability 25.2/100. This is the first genuine footprint the
  tool has surfaced on the operator's own identity - the sweep works where maigret reported a Dribbble
  hit that returns 404 today.

## Dark web: UNVERIFIED, not shipped as coverage

Tested both paths on 2026-11-14:
- clearnet `ahmia.fi/search/?q=paypal` -> **302, 0 bytes**, twice
- Tor `socks5://127.0.0.1:9050`, redirects followed -> **200 but 4,735 bytes**, final URL `https://ahmia.fi/`,
  **0** occurrences of `class="result"` / `/search/redirect` / `<h4>` / `No results`

Ahmia serves its homepage instead of results to this IP and over Tor. The module now returns an explicit
gap with the byte count and reason. **No dark-web coverage is claimed.** Any future dark-web claim needs
a working index (self-hosted Ahmia, Torch) and the same control query (a term guaranteed to have hits).

## Known gaps (next session)

1. `gdelt` returns 429 from this IP — needs a retry/backoff or a different endpoint.
2. `searx` / `dorks` need `TE_SEARX_URL` (self-hosted SearXNG). Public instances serve HTML — verified.
3. WMN sweep defaults to 150 of 691 sites (`TE_WMN_LIMIT` overrides). Full sweep = `TE_WMN_LIMIT=691`.
4. Not yet built: mask harvesting, circadian fingerprint, scrub map, avatar pHash, review/marketplace arms.
5. `write` tool posts files outside the repo on this rig — **write files through bash heredocs**.

## Reproduce

```bash
git clone https://github.com/harshaxyZ/thousand-eyes-osint
cd thousand-eyes-osint
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q          # 8 passed
.venv/bin/python -m thousand_eyes.cli torvalds --handle --budget 200
```
