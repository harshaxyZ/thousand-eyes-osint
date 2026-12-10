# thousand-eyes

<p align="center">
  <img src="docs/banner.png" alt="thousand-eyes — one seed in, your whole public footprint out" width="100%">
</p>

**One seed in. Your whole public footprint out.**

An OSINT self-audit that behaves like an investigator: every confirmed fact becomes a new
lead, every lead is chased, and every line carries the source, the URL and the snippet that
justifies it. No API keys. No accounts. No Docker.

## Install (one command, any device)

Linux / macOS:

```bash
git clone -b instinct https://github.com/harshaxyZ/thousand-eyes-osint && cd thousand-eyes-osint && ./install.sh
```

Windows (PowerShell, no admin rights, no manual Python setup - the installer fetches a
private Python if the machine has none):

```powershell
git clone -b instinct https://github.com/harshaxyZ/thousand-eyes-osint; cd thousand-eyes-osint; powershell -ExecutionPolicy Bypass -File .\install.ps1
```

WSL: same as Linux (`wsl bash ./install.sh` from inside the clone). Running the bash
installer from cmd or PowerShell prints one sentence telling you to use `install.ps1`
instead of a wall of shell errors.

Android/Termux: **not tested.** It may work (`pkg install python git`, then `./install.sh`);
nothing here claims it does.

Once this branch is merged to `main` and the repo is public, the same install is a single
pipe with no clone:

```bash
curl -fsSL https://raw.githubusercontent.com/harshaxyZ/thousand-eyes-osint/main/install.sh | bash
```

Whichever platform you use, the installer installs every arm this file advertises -
`phonenumbers` (phone), `ddgs` (web search / dorking), `sherlock-project` + `maigret` (the
other two username datasets), `numpy` (banner) and `user-scanner` (email registration
vectors) - prints which arms are live and how many verified username rules the sweep has,
and ends with the exact next command to run. Nothing is left as a dead arm on a fresh
install, and no step needs a second manual pip command.

## What is verified working, and what is not

Measured on 2026-11-14 against the operator's own identity and a provably-fake control.
This table is the product's honesty claim; nothing below is aspirational.

| arm | status | evidence |
|---|---|---|
| email → accounts (~210 vectors) | **working** | real address → 16 accounts; fake address → 0 |
| email → GitHub identity | **working** | commit-email search → `github.com/your-handle`, real name, repos |
| email → breach existence | **working** | XposedOrNot / LeakCheck / Hudson Rock, all keyless |
| email → breach **data classes** | **working** | `test@example.com` → 16 breaches with fields (emails, phones, addresses) |
| email → OpenPGP key | **working** | keys.openpgp.org, 404 for no key |
| mail posture (SPF/DMARC/MX) | **working** | DoH; found SPF single-IP + DMARC `quarantine` on the operator's domain |
| handle → 3029-host sweep (wmn 663 + sherlock 445 + maigret 2543, dedup'd) | **working** | `yourhandle` → HackerEarth + HackerRank; `torvalds` → 36 verified hits (decoy-calibrated) |
| handle → GitHub/HN/SO/Keybase/Bluesky/Mastodon/Telegram/Reddit/npm/chess/lichess/codeberg/dev.to/Steam | **working** | each keyless, each returns only body-confirmed facts |
| domain → RDAP/CT/urlscan/internetdb | **working** | `your-domain` → dates, 2 IPs, open ports |
| name → public records | **working** | ORCID, OpenAlex, GLEIF, OpenSanctions, CourtListener, GDELT |
| **dark web (Ahmia)** | **NOT working** | clearnet 302/0B, Tor 200 but 4.7KB homepage, 0 result rows. Reported as a gap |
| **web search / dorking** | **working keyless via ddgs** | DuckDuckGo HTML, one retry on timeout; quoted dorks land, relevance-gated (a row must carry the seed). `TE_SEARX_URL` optional for JSON SearXNG |
| **timezone inference** | **NOT working** | inferred UTC-10 for a Berlin handle (truth +1/+2). Gated off |
| **one-hop profile crawling** | **removed** | reported site furniture (why-github, trust-center) as accounts |
| crates.io / pypi handle lookup | **removed** | keyword matches only, cannot tie an artefact to a person |

## Why this isn't another username checker

**1. A ghost twin.** Every run invents an identity that cannot exist
(`ghost-xxxx@ghost-xxxx.invalid`) and walks it through the *same* modules. Anything the
ghost also finds is subtracted. Measured on 2026 tools: `gosearch` returned 36 "sites" for
a real email and **34 for an impossible one**; `findme` 46 vs **43**. They were formatting
URLs, not detecting accounts. thousand-eyes refuses to report what its own control reports.

**2. Evidence, never inference.** A finding exists only if a response body said so, and it
carries `source · evidence_url · snippet · sha256`. Missing keys and blocked sources render
as `skipped` / `failed` with the reason — never as "not found".

**3. An honest coverage line.** The report states how many modules answered and lists why
each one failed - measured run: 129 modules, 86 ok, 29 failed (each with its reason),
13 skipped. A failed search arm reports "unavailable", never "no results".

## What it audits

| arm | answers | sources |
|---|---|---|
| email | registered? breached? keyed? | gravatar, openpgp, hudsonrock, xposedornot, leakcheck, pwned-passwords |
| posture | can your domain be spoofed? | SPF / DMARC / MX over DNS-over-HTTPS |
| handle | where does this name exist? | **3029-host sweep** (WhatsMyName 663 + Sherlock 445 + Maigret 2543, dedup'd), github, keybase, bluesky, mastodon, hackernews, stackexchange, telegram, reddit, npm |
| domain | what does your infra expose? | crt.sh, RDAP, urlscan, internetdb |
| records | are you in a registry? | wikidata, opensanctions, GLEIF, ORCID, GDELT, CourtListener |
| ambient | what is said about you? | wayback, ahmia (dark-web index), SearXNG, dorks |

The cascade: `email → derived handle → 3029-host sweep → names/employers → records`. Sub-0.6 hits render under CANDIDATE ACCOUNTS, never folded into confirmed; every run diffs against the last comparable snapshot (same module set) so HISTORY says what appeared/vanished, or honestly resets when the sets differ.

The report ends with an identifiability score and fixes ranked by points recovered.

## Usage

```bash
thousand-eyes                          # banner, then prompts for the email
thousand-eyes you@example.com
thousand-eyes you@example.com --deep   # 900s budget
thousand-eyes yourhandle --handle
thousand-eyes your-domain --domain
thousand-eyes "Jane Doe" --name
thousand-eyes --password               # hidden prompt, k-anonymity, never uploaded
thousand-eyes you@example.com --json r.json --html r.html --url-log urls.log
```

| flag | meaning |
|---|---|
| `--quick` / `--deep` / `--budget N` | 45s / 900s / custom |
| `--only gravatar,github` | subset |
| `--tor socks5://127.0.0.1:9050` | route through Tor |
| `--no-ghost` | disable the control (not recommended) |
| `TE_WMN_LIMIT` | cap the WhatsMyName sweep; default 0 = whole usable dataset (663 hosts) |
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
python -m venv .venv && .venv/bin/pip install -e ".[dev,full]"   # full = the arms install.sh installs
.venv/bin/python -m pytest -q    # 94 passed
```

MIT.
