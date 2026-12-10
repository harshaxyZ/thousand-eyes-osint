#!/usr/bin/env bash
# thousand-eyes - one command install. No sudo, no docker, no daemon.
#
# A fresh install installs EVERY arm the README advertises, not just the core:
#   httpx, rich            core transport + terminal rendering
#   numpy                  animated banner (falls back to plain)
#   phonenumbers           the phone arm (offline libphonenumber metadata)
#   ddgs                   keyless web search / dorking fallback
#   sherlock-project       +445 username rules
#   maigret                +2543 username rules
#   user-scanner           email -> registration vectors (highest-recall email arm)
# Each optional arm is installed on its own, so one failure degrades to a
# REPORTED gap instead of a broken tool - and the last lines say exactly which
# arms are live, so nobody runs a sweep wondering why it is 663 hosts wide.
set -euo pipefail
BOLD=$'\033[1m'; PINK=$'\033[38;5;176m'; DIM=$'\033[2m'; OFF=$'\033[0m'

# ---- platform guard: one plain sentence instead of a wall of shell errors ----
if [ "${OS:-}" = "Windows_NT" ] && [ -z "${MSYSTEM:-}" ] && [ -z "${WSL_DISTRO_NAME:-}" ]; then
  echo "  this is the bash installer, but you are in a Windows shell (cmd or PowerShell)."
  echo "  run the PowerShell installer instead:"
  echo "    powershell -ExecutionPolicy Bypass -File .\\install.ps1"
  echo "  or use WSL:  wsl bash ./install.sh"
  exit 1
fi
case "${PREFIX:-}" in
  *com.termux*)
    echo "  Termux detected. Install python first:  pkg install python git"
    echo "  (the two big username datasets may not build here; the installer reports each arm)"
    ;;
esac
echo "${PINK}${BOLD}  ████ THOUSAND EYES ████${OFF}"
echo "${DIM}  one seed in · your whole public footprint out${OFF}"

PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys;raise SystemExit(0 if sys.version_info>=(3,10) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
[ -z "$PY" ] && { echo "  python 3.10+ required"; exit 1; }
echo "  python: $("$PY" -V 2>&1)"

HOME_DIR="${THOUSAND_EYES_HOME:-$HOME/.thousand-eyes}"
VENV="$HOME_DIR/venv"
mkdir -p "$HOME_DIR"
[ -d "$VENV" ] || "$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip wheel >/dev/null 2>&1 || true

echo "  installing core (httpx, rich)"
"$VENV/bin/python" -m pip install --quiet "httpx[http2]>=0.27,<0.29" "rich>=13,<16" || { echo "  install failed"; exit 1; }

# Install path order matters:
#   1. a local checkout (the normal case: the user cloned the repo)
#   2. an explicit source spec via THOUSAND_EYES_SRC (works for a private repo with a token)
#   3. the public git URL (works once the repo is public)
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$HERE/pyproject.toml" ]; then
  echo "  installing thousand-eyes from this checkout"
  "$VENV/bin/python" -m pip install --quiet --no-deps -e "$HERE" || { echo "  local install failed"; exit 1; }
elif [ -n "${THOUSAND_EYES_SRC:-}" ]; then
  echo "  installing thousand-eyes from THOUSAND_EYES_SRC"
  "$VENV/bin/python" -m pip install --quiet --no-deps "$THOUSAND_EYES_SRC" || { echo "  install from THOUSAND_EYES_SRC failed"; exit 1; }
else
  echo "  installing thousand-eyes from github"
  if ! "$VENV/bin/python" -m pip install --quiet --no-deps "git+https://github.com/harshaxyZ/thousand-eyes-osint.git"; then
    echo
    echo "  that repository is PRIVATE, so an unauthenticated git install cannot work."
    echo "    clone it first:  git clone REPO_URL && cd thousand-eyes-osint && ./install.sh"
    echo "    or with a token: THOUSAND_EYES_SRC='git+https://TOKEN@github.com/harshaxyZ/thousand-eyes-osint.git' ./install.sh"
    exit 1
  fi
fi

# ---------------------------------------------------------------------------
# Optional arms. Every one of these is advertised as working in the README, so
# a fresh install installs it. A failure is recorded and reported, never fatal.
# ---------------------------------------------------------------------------
declare -a ARM_NAME=() ARM_STATE=() ARM_NOTE=()

install_arm() {                       # name, pip spec, [skip env flag]
  local name="$1" spec="$2" skipflag="${3:-}" skipval="0"
  if [ -n "$skipflag" ]; then skipval="${!skipflag:-0}"; fi
  if [ -n "$skipflag" ] && [ "$skipval" = "1" ]; then
    ARM_NAME+=("$name"); ARM_STATE+=("off"); ARM_NOTE+=("skipped by $skipflag=1"); return 0
  fi
  if "$VENV/bin/python" -m pip install --quiet "$spec" >/dev/null 2>&1; then
    ARM_NAME+=("$name"); ARM_STATE+=("on"); ARM_NOTE+=("$spec")
  else
    ARM_NAME+=("$name"); ARM_STATE+=("MISSING"); ARM_NOTE+=("$spec failed to install")
  fi
}

install_arm "banner"       "numpy>=1.26,<3"
install_arm "phone"        "phonenumbers>=8"
install_arm "search"       "ddgs>=9"
install_arm "sherlock"     "sherlock-project>=0.16"
install_arm "maigret"      "maigret>=0.6"
install_arm "tor"          "socksio>=1.0,<2"
install_arm "user-scanner" "user-scanner>=1.5" THOUSAND_EYES_NO_USERSCAN

# What the datasets actually give us. Counted from the installed packages by the
# sweep's own loaders, so this line cannot drift from what the sweeps will probe.
COVERAGE="$("$VENV/bin/python" - <<'PY' 2>/dev/null || true
try:
    from thousand_eyes.modules import sherlock_sweep, maigret_sweep
    sh = len([r for r in sherlock_sweep._load_rules() if r.get("url")])
    mg = len([r for r in maigret_sweep._load_rules() if r.get("url")])
    print("sherlock %d + maigret %d = %d verified username rules" % (sh, mg, sh + mg))
except Exception:
    print("")
PY
)"

BIN="$HOME/.local/bin"; mkdir -p "$BIN"
ln -sf "$VENV/bin/thousand-eyes" "$BIN/thousand-eyes" 2>/dev/null || true
PATH_OK=0
case ":$PATH:" in *":$BIN:"*) PATH_OK=1 ;; esac

echo
echo "  ${BOLD}arms${OFF}"
for i in "${!ARM_NAME[@]}"; do
  printf "    %-13s %-8s %s\n" "${ARM_NAME[$i]}" "${ARM_STATE[$i]}" "${ARM_NOTE[$i]}"
done
[ -n "$COVERAGE" ] && echo "    dataset      $COVERAGE"
if [ "$PATH_OK" = "1" ]; then
  NEXT="thousand-eyes you@example.com"
else
  NEXT="$BIN/thousand-eyes you@example.com"
fi

echo
echo "  ${BOLD}installed${OFF}"
if [ "$PATH_OK" != "1" ]; then
  echo "  $BIN is not on your PATH yet; this line makes it stick for this shell:"
  echo "    export PATH=\"$BIN:\$PATH\""
  echo
fi
echo "  ${BOLD}next command:${OFF}"
echo "    ${PINK}${NEXT}${OFF}"
echo
echo "${DIM}  (add --quick for a 45s run, --deep for 900s, --handle for a username, --dossier for the full report)${OFF}"
