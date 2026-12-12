# thousand-eyes

<p align="center">
  <img src="docs/banner.png" alt="thousand-eyes — one seed in, your whole public footprint out" width="100%">
</p>

**One email in. Your entire digital footprint out.**

An OSINT self-audit engine that behaves like an investigator: every confirmed fact becomes a
new lead, every lead is chased, and every line carries the source, the URL, and the snippet
that justifies it. No API keys. No accounts. No Docker.

```bash
curl -fsSL https://raw.githubusercontent.com/harshaxyZ/thousand-eyes-osint/main/install.sh | bash
thousand-eyes you@example.com
```

## v19 — what's new

| stat | value |
|---|---|
| direct API / scrape modules | **300** |
| platform sweep (WMN + Sherlock + Maigret) | **12,400+** |
| total platform coverage | **12,700+** |
| cascade depth | 3 hops, max 15 leads |
| scan budget (normal) | 7 min |
| identity facts extracted | name · employer · location · DOB · bio · email · phone |

## Usage

```bash
# Install (one-time)
curl -fsSL https://raw.githubusercontent.com/harshaxyZ/thousand-eyes-osint/main/install.sh | bash

# Run — the most common invocation
thousand-eyes you@example.com

# Deeper scan (20-minute budget)
thousand-eyes you@example.com --deep

# Quick scan (60s)
thousand-eyes you@example.com --quick

# Save full report
thousand-eyes you@example.com --json report.json --html report.html

# Handle-only seed (no email)
thousand-eyes yourhandle --handle

# Domain audit
thousand-eyes your-domain.com --domain

# Password exposure (k-anonymity, never uploaded)
thousand-eyes --password 'hunter2'
```

| flag | meaning |
|---|---|
| `--quick` / `--deep` / `--budget N` | 60s / 1200s / custom seconds |
| `--only gravatar,github` | run a subset of modules |
| `--no-ghost` | disable ghost-twin calibration (not recommended) |
| `--json FILE` | write JSON findings to file |
| `--html FILE` | write HTML report to file |
| `--url-log FILE` | log every URL probed |
| `TE_WMN_MAX=N` | cap WhatsMyName sweep (default 7000) |
| `TE_SHERLOCK_MAX=N` | cap Sherlock sweep (default 1200) |
| `TE_MAIGRET_MAX=N` | cap Maigret sweep (default 4000) |
| `TE_SEARX_URL=...` | enable SearXNG web search + dorking |

## What it finds

### Identity facts (extracted automatically)
Real name · employer / company · location / city · date of birth · bio text ·
public email addresses · phone numbers · LinkedIn URL · Twitter/X handle

### Accounts found (300 direct checks + 12,400+ sweep)
Social: Instagram · Twitter/X (5 parallel probes) · Facebook · TikTok · Snapchat ·
YouTube (@handle + /c/ + channel) · Threads · BlueSky · Mastodon · Telegram · Reddit ·
Pinterest · LinkedIn · Quora

Developer: GitHub (REST API: name+company+location+email+twitter in one call) ·
GitLab (API: org+twitter+linkedin+bio) · Bitbucket · Codeberg/Forgejo · Gitea ·
SourceHut · Docker Hub · npm · PyPI · DEV.to (API) · HuggingFace (API) ·
Stack Overflow · Stack Exchange Network · LeetCode (GraphQL: name+country+company+school) ·
CodeChef · HackerRank · Codeforces · AtCoder · GeeksForGeeks · InterviewBit · Code360 ·
HackTheBox · TryHackMe · Exercism · WakaTime · CodePen · JSFiddle · CodeSandbox · Replit

Academic: Google Scholar · ResearchGate · Academia.edu · SlideShare · ORCID

Professional: LinkedIn · Wellfound (AngelList) · Naukri · Internshala · XING ·
Product Hunt · Indie Hackers · Keybase (proof chain: Twitter+GitHub+Reddit linked)

Creative: Behance (Adobe: location+company) · Dribbble · ArtStation (full name API) ·
DeviantArt · Pixiv · VSCO · Flickr · Vimeo · Tumblr · SoundCloud · Bandcamp ·
Spotify · Apple Music · Twitch · Strava (athlete name) · Goodreads · Letterboxd

Blogging: Medium · Substack · Hashnode (GraphQL) · Ghost · Beehiiv · Patreon

Gaming: Steam · Roblox · Minecraft · Lichess · Chess.com · osu! · Speedrun.com

India-specific: Naukri · Internshala · Scaler · Unstop · ShareChat · Koo · Josh ·
GeeksForGeeks · InterviewBit · Code360/CodingNinjas · TCS iON · edu domain detection

### Breach / exposure
XposedOrNot · LeakCheck · HaveIBeenPwned passwords (k-anonymity) · Hudson Rock ·
Gravatar avatar existence · GitHub gist public pastes · Pastebin pastes

### Cascade (wildfire spreading)
Email → handle → 300 direct checks + 12,400 sweep → new handles/names discovered →
repeat up to 3 hops, max 15 leads total

## Why this isn't another username checker

**1. Ghost twin calibration.** Every run invents an identity that cannot exist
(`ghost-xxxx@ghost-xxxx.invalid`) and walks it through the same modules. Anything the
ghost also finds is subtracted. Measured on existing tools: `gosearch` returned 36 "sites"
for a real email and **34 for an impossible one**. thousand-eyes refuses to report what its
own control reports.

**2. Evidence, never inference.** A finding exists only if a response body confirmed it,
and carries `source · evidence_url · snippet`. Missing sources show as `skipped` / `failed`
with the reason — never silently as "not found".

**3. API-first identity extraction.** High-value APIs (GitHub REST, GitLab API, DEV.to API,
LeetCode GraphQL, HuggingFace API, BlueSky AT Protocol, StackExchange API, Keybase API)
return real names, employers, locations, bios, and cross-platform links in a single call.

**4. India-first coverage.** Full support for Naukri, Internshala, ShareChat, Koo, Josh,
GeeksForGeeks, Scaler, Unstop, edu domain detection (*.ac.in → college identity),
corp domain detection (TCS/Infosys/Wipro/etc employer detection from email domain).

## Architecture

```
email
  ├─ 300 direct modules  (async, parallel)
  │    ├─ Gravatar JSON → name + bio + phone
  │    ├─ GitHub REST   → name + company + location + email + twitter
  │    ├─ GitLab API    → name + org + location + twitter + linkedin
  │    ├─ DEV.to API    → name + location + github + twitter + bio
  │    ├─ LeetCode GQL  → name + country + company + school
  │    ├─ HuggingFace   → name + location + bio + models
  │    ├─ Keybase API   → name + location + proof chain (Twitter/GitHub/Reddit)
  │    └─ ... 293 more
  │
  ├─ Heavy sweeps (concurrent)
  │    ├─ WMN     7,000 sites  │ 80 concurrent, 360s timeout
  │    ├─ Sherlock 1,200 sites │
  │    └─ Maigret 4,000 sites  │  = 12,200 sites total
  │
  └─ Cascade (depth 3, max 15 leads)
       confirmed accounts → new handles/names → repeat
```

## Dossier output (12 sections)

```
§1  IDENTITY QUICK SUMMARY    name · DOB · age · gender · location · employer
§2  BREACH EXPOSURE           breach count · data classes exposed
§3  EMAIL INTEL               gravatar · pgp key · mail posture
§4  SOCIAL ACCOUNTS           Instagram · Twitter · Facebook · TikTok · …
§5  DEVELOPER NETWORK         GitHub · GitLab · LeetCode · Stack Overflow · …
§6  GAMING                    Steam · Roblox · Minecraft · Chess.com · …
§7  CREATIVE                  Behance · Dribbble · SoundCloud · Spotify · …
§8  ACADEMIC / PROFESSIONAL   LinkedIn · ResearchGate · Scholar · …
§9  INDIA-SPECIFIC            Naukri · GFG · InterviewBit · ShareChat · …
§10 WEB PRESENCE              GitHub Pages · personal sites · npm packages · …
§11 DARK WEB / AMBIENT        Pastebin · archived pages · dorks · …
§12 SCAN METADATA             modules run · ok/fail/skipped · sites probed
```

Each account shown as one line:  `● platform  handle  → https://url  [snippet]`

## Rules, enforced in code

1. No snippet, no finding — zero false positives tolerated.
2. No password-reset POSTs, no credential probing, no login walls.
3. No dump pulls. Passwords only via k-anonymity (HIBP range API).
4. Ghost twin runs in parallel; common results subtracted before display.
5. Rate limit: max 3 connections per host, 256 global concurrent.

## Development

```bash
git clone https://github.com/harshaxyZ/thousand-eyes-osint
cd thousand-eyes-osint
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

## Ethical use

This tool is built for **self-audit only** — run it on your own email to see what
information is publicly associated with your identity. The ghost-twin and evidence-only
architecture make it unsuitable for mass-scanning or offensive use.

MIT License.
