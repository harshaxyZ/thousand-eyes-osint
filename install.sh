#!/usr/bin/env bash
# thousand-eyes - one command install. No sudo, no docker, no daemon.
set -euo pipefail
BOLD=$'\033[1m'; PINK=$'\033[38;5;176m'; DIM=$'\033[2m'; OFF=$'\033[0m'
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

echo "  installing dependencies (httpx, rich)"
"$VENV/bin/python" -m pip install --quiet "httpx[http2]>=0.27,<0.29" "rich>=13,<16" || { echo "  install failed"; exit 1; }

if [ -f "$(dirname "$0")/pyproject.toml" ]; then
  echo "  installing thousand-eyes from this checkout"
  "$VENV/bin/python" -m pip install --quiet --no-deps -e "$(cd "$(dirname "$0")" && pwd)"
else
  echo "  installing thousand-eyes from source"
  "$VENV/bin/python" -m pip install --quiet --no-deps "git+https://github.com/harshaxyZ/thousand-eyes-osint.git"
fi

"$VENV/bin/python" -m pip install --quiet "numpy>=1.26,<3" >/dev/null 2>&1 && echo "  banner: animated" || echo "  banner: plain (numpy unavailable)"

BIN="$HOME/.local/bin"; mkdir -p "$BIN"
ln -sf "$VENV/bin/thousand-eyes" "$BIN/thousand-eyes" 2>/dev/null || true
case ":$PATH:" in *":$BIN:"*) ;; *) echo "  add to PATH: export PATH=\"$BIN:\$PATH\"" ;; esac

echo
echo "  ${BOLD}installed${OFF} - run: thousand-eyes"
