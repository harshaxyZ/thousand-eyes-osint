# thousand-eyes

**One seed in. Your whole public footprint out.**

An OSINT self-audit that behaves like an investigator: every confirmed fact becomes a new
lead, every lead is chased, and every line carries the source, the URL and the snippet that
justifies it. No API keys. No accounts. No Docker.

```bash
curl -fsSL https://raw.githubusercontent.com/harshaxyZ/thousand-eyes-osint/main/install.sh | bash
thousand-eyes
```

## Why this isn't another username checker

**1. A ghost twin.** Every run invents an identity that cannot exist
(`ghost-xxxx@ghost-xxxx.invalid`) and walks it through the *same* modules. Anything the
ghost also finds is subtracted. Measured on 2026 tools: `gosearch` returned 36 "sites" for
a real email and **34 for an impossible one**; `findme` 46 vs **43**. They were formatting
URLs, not detecting accounts. thousand-eyes refuses to report what its own control reports.

**2. Evidence, never inference.** A finding exists only if a response body said so, and it
carries `source · evidence_url · snippet · sha256`. Missing keys and blocked sources render
as `skipped` / `failed` with the reason — never as "not found".

**3. An honest coverage line.** If 13 of 17 modules answered, the report says so and lists
why each one failed.

## What it audits

| arm | answers | sources |
|---|---|---|
| email | registered? breached? keyed? | gravatar, openpgp, hudsonrock, xposedornot, leakcheck, pwned-passwords |
| posture | can your domain be spoofed? | SPF / DMARC / MX over DNS-over-HTTPS |
| handle | where does this name exist? | **WhatsMyName 691-site sweep**, github, keybase, bluesky, mastodon, hackernews, stackexchange, telegram, reddit, npm |
| domain | what does your infra expose? | crt.sh, RDAP, urlscan, internetdb |
| records | are you in a registry? | wikidata, opensanctions, GLEIF, ORCID, GDELT, CourtListener |
| ambient | what is said about you? | wayback, ahmia (dark-web index), SearXNG, dorks |

The cascade: `email → derived handle → 691-site sweep → names/employers → records`.

The report ends with an identifiability score and fixes ranked by points recovered.

## Usage

```bash
thousand-eyes                          # banner, then prompts for the email
thousand-eyes you@example.com
thousand-eyes you@example.com --deep   # 900s budget
thousand-eyes subject1218 --handle
thousand-eyes webuildnow.in --domain
thousand-eyes "Jane Doe" --name
thousand-eyes --password 'hunter2'     # k-anonymity, never uploaded
thousand-eyes you@example.com --json r.json --html r.html --url-log urls.log
```

| flag | meaning |
|---|---|
| `--quick` / `--deep` / `--budget N` | 45s / 900s / custom |
| `--only gravatar,github` | subset |
| `--tor socks5://127.0.0.1:9050` | route through Tor |
| `--no-ghost` | disable the control (not recommended) |
| `TE_WMN_LIMIT=691` | full sweep instead of the default 150 |
| `TE_SEARX_URL=...` | enables web search + dorking |

## Rules, enforced in code

1. No snippet, no finding.
2. No password-reset POSTs, no credential probing, no login walls.
3. No dump pulls. Passwords only via k-anonymity.
4. Onions are cited from an index, never contacted (unless `--tor`).
5. Politeness: 2 concurrent per host, 64 global.

## Development

```bash
git clone https://github.com/harshaxyZ/thousand-eyes-osint
cd thousand-eyes-osint
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q    # 8 passed
```

MIT.
