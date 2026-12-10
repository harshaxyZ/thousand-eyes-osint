# thousand-eyes

<p align="center">
  <img src="docs/banner.png" alt="thousand-eyes — one seed in, your whole public footprint out" width="100%">
</p>

**One seed in. Your whole public footprint out.**

An OSINT self-audit that behaves like an investigator: every confirmed fact becomes a new
lead, every lead is chased, and every line carries the source, the URL and the snippet that
justifies it. No API keys. No accounts. No Docker.

## Install

Linux / macOS - **tested from a clean directory with no venv and no prior state on
2026-12-10**:

```bash
git clone -b instinct https://github.com/harshaxyZ/thousand-eyes-osint && cd thousand-eyes-osint && ./install.sh
```

Windows PowerShell - **reviewed and syntax-checked, not yet executed on Windows**. It needs
no admin rights: if the machine has no Python 3.10+, it downloads a per-user python.org
build into your profile rather than touching system Python.

```powershell
git clone -b instinct https://github.com/harshaxyZ/thousand-eyes-osint; cd thousand-eyes-osint; powershell -ExecutionPolicy Bypass -File .\install.ps1
```

WSL: the same bash path (`wsl bash ./install.sh` from inside the clone). Running the bash
installer from cmd or PowerShell prints one sentence pointing at `install.ps1` or WSL
instead of a wall of shell errors.

Android/Termux: **not tested.** It may work (`pkg install python git`, then `./install.sh`);
nothing here claims it does.

Once this branch is merged to `main` and the repository is public, the install is a single
pipe with no clone:

```bash
curl -fsSL https://raw.githubusercontent.com/harshaxyZ/thousand-eyes-osint/main/install.sh | bash
```

On the tested POSIX path the installer installs every arm this file advertises -
`phonenumbers` (phone), `ddgs` (web search / dorking), `sherlock-project` + `maigret` (the
other two username datasets), `socksio` (Tor), `numpy` (banner) and `user-scanner` (email
registration vectors) - prints each arm's state and how many verified username rules the
sweep has, and ends with the exact next command to run. No dead arms, no second manual pip
step.

## What is verified working, and what is not

Measured against a real identity and a provably-fake control (2026-11-14, re-measured
where marked on 2026-12-10). This table is the product's honesty claim; nothing below is
aspirational, and anything not re-measured says so.

| arm | status | evidence |
|---|---|---|
| email → accounts (~210 vectors) | **working** | real address → 16 accounts; fake address → 0 |
| email → GitHub identity | **working** | commit-email search → `github.com/your-handle`, real name, repos |
| email → breach existence | **working** | XposedOrNot / LeakCheck / Hudson Rock, all keyless |
| email → breach **data classes** | **working** | `test@example.com` → 16 breaches with fields (emails, phones, addresses) |
| email → OpenPGP key | **working** | keys.openpgp.org, 404 for no key |
| mail posture (SPF/DMARC/MX) | **working** | DoH; found SPF single-IP + DMARC `quarantine` on the operator's domain |
| handle → 3029-host sweep (WhatsMyName 663 + Sherlock 445 + Maigret 2543 hosts, dedup'd from 3052 rules) | **working, re-measured 2026-12-10** | `torvalds` → 11 verified accounts in 56s at a 45s budget, decoy-calibrated; the count needs the two datasets, which the installer now installs |
| handle → GitHub/HN/SO/Keybase/Bluesky/Mastodon/Telegram/Reddit/npm/chess/lichess/codeberg/dev.to/Steam | **working** | each keyless, each returns only body-confirmed facts |
| domain → RDAP/CT/urlscan/internetdb | **working** | `your-domain` → dates, 2 IPs, open ports |
| name → public records | **working** | ORCID, OpenAlex, GLEIF, OpenSanctions, CourtListener. GDELT is queried but rate-limits this network to 429 - it reports a gap, never "no records" |
| **dark web (Ahmia)** | **NOT working** | clearnet 302/0B, Tor 200 but 4.7KB homepage, 0 result rows. Reported as a gap |
| **web search / dorking** | **working keyless via ddgs** (measured 2026-11-14, not re-verified 2026-12-10) | Brave HTML first, ddgs (DuckDuckGo HTML) as the fallback, one retry on timeout; every row is relevance-gated (it must carry the seed). `TE_SEARX_URL` optionally points at a self-hosted SearXNG |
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
each one failed - a measured November run: 129 module instances, 86 ok, 29 failed (each
with its reason), 13 skipped. A failed search arm reports "unavailable", never "no
results".

## What it audits

| arm | answers | sources |
|---|---|---|
| email | registered? breached? keyed? | gravatar, openpgp, hudsonrock, xposedornot, leakcheck, pwned-passwords |
| posture | can your domain be spoofed? | SPF / DMARC / MX over DNS-over-HTTPS |
| handle | where does this name exist? | **3029-host sweep** (WhatsMyName 663 + Sherlock 445 + Maigret 2543, dedup'd), github, keybase, bluesky, mastodon, hackernews, stackexchange, telegram, reddit, npm, gitlab, dockerhub |
| domain | what does your infra expose? | crt.sh, RDAP, urlscan, internetdb |
| records | are you in a registry? | wikidata, opensanctions, GLEIF, ORCID, CourtListener (GDELT queried; 429s on some networks and reports a gap) |
| ambient | what is said about you? | wayback, ahmia (dark-web index), SearXNG, dorks |

The cascade: `email → derived handle → 3029-host sweep → names/employers → records`. Sub-0.6 hits render under CANDIDATE ACCOUNTS, never folded into confirmed; every run diffs against the last COMPARABLE snapshot (same module set, no smaller a budget) so HISTORY says what appeared or vanished, and re-baselines silently when the two runs are not comparable - a shorter run that missed a host is not an account that vanished.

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
| `--tor socks5://127.0.0.1:9050` | route through Tor (needs a local Tor SOCKS proxy; the installer now installs `socksio`) |
| `--no-ghost` | disable the control (not recommended) |
| `TE_WMN_LIMIT` | cap the WhatsMyName sweep; default 0 = whole usable dataset (663 hosts) |
| `TE_SEARX_URL=...` | use a self-hosted SearXNG for JSON search instead of the keyless HTML engines |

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
.venv/bin/python -m pytest -q    # 104 passed
```

MIT.

## Two tiers of line, and why

A line prints when it is proved. For a fact about a person that means two independent
sources, or one source keyed to the email itself, and the line says which. That rule is
what stops the tool telling someone a stranger is them.

Accounts reached through a handle work differently, because the handle is a proved fact.
When a commit authored by the address names the handle, an account at that handle is worth
looking at. So a profile whose own page names the handle prints as:

    Snapchat: harshaxyZ (at this handle; not confirmed his)   proof: https://www.snapchat.com/@harshaxyZ

The caveat is in the line's own words, never a footnote, and such a line is never counted
as a proved fact about the person. A display name read off a profile like that never fills
a name field, however many profiles agree: on a real run the display names of profiles
sharing one handle disagreed with each other.

What promotes a line from the second tier to the first: the profile printing the address,
the profile carrying the proved name, or the profile linking back to the account the
address proved. Any one of those turns "an account at his handle" into "his account", and
`ties_back()` in `workers/verify.py` is where that check lives.

## What a local registration check is

Some platforms answer "does this address have an account here" without publishing anything
about the account. Those lines carry no URL because there is nothing public to link to, and
the section says once how many came from that kind of check. They are facts about the
address, not about the person's identity.

## Adult platforms

Adult platforms are excluded by default. An unconfirmed line about an adult site is the
cheapest thing on the page to leave out and the most expensive to get wrong, and this tool
is meant to be run on other people's addresses too. `--include-adult` reports them. The
verifier is untouched by this: the account may well be real, the tool simply does not
report that category unless asked.

## Known limits

- The tie-back check - the rule that a profile only prints when its own page carries the
  person's name, their address, or a link to the account their address proved - is proved
  against a test fixture, not yet against a live subject: no address run so far has had a
  social profile that points back at it. The negative side (login walls, company pages,
  usernames that merely contain the handle) is proved on live search results.
- Phone, gender and date of birth are not printed at all unless a source keyed to the person
  publishes them. No source keyed to an email address publishes any of the three, so on a
  private address those sections stay absent rather than guessed.
- HIBP is not wired: it needs a paid API key. The dossier says which leak sources were
  actually checked, so a clean page is distinguishable from a skipped check.
