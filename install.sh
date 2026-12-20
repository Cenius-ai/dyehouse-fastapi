#!/usr/bin/env bash
#
# Dyehouse install: project dependencies + the demo library, then exit.
# Run as an unprivileged user:  sh install.sh
# It installs nothing at system level, never starts the server, and is safe to
# run again (every step is idempotent).

set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "!! $PYTHON was not found on PATH. Install Python 3.10+ and try again." >&2
  exit 1
fi

echo "==> Using $("$PYTHON" -V 2>&1)"

echo "==> Upgrading pip, setuptools and wheel"
"$PYTHON" -m pip install --quiet --upgrade pip setuptools wheel

echo "==> Installing Python dependencies from requirements.txt"
"$PYTHON" -m pip install --quiet -r requirements.txt

if [ ! -f .env ] && [ -f .env.example ]; then
  echo "==> Creating .env from .env.example"
  cp .env.example .env
  # generate per-install secrets (auto-added by cenius)
  _cenius_gen() { openssl rand -hex 32 2>/dev/null || (head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'); }
  for _k in SESSION_SECRET; do
    if grep -qiE "^${_k}=(<.*>|change[-_]?me.*|your[-_]secret|replace[-_]?me.*|[[:space:]]*)$" .env 2>/dev/null; then
      sed -i "s|^${_k}=.*|${_k}=$(_cenius_gen)|" .env; fi
  done
fi

if [ -f .env ] && ! grep -qE '^SESSION_SECRET=.+' .env; then
  echo "==> Generating a session signing key into .env"
  SECRET="$("$PYTHON" -c 'import secrets; print(secrets.token_hex(32))')"
  "$PYTHON" -c '
import pathlib, sys
path = pathlib.Path(".env")
lines = [
    ("SESSION_SECRET=" + sys.argv[1]) if line.startswith("SESSION_SECRET=") else line
    for line in path.read_text().splitlines()
]
path.write_text("\n".join(lines) + "\n")
' "$SECRET"
fi

echo "==> Creating the SQLite database and seeding the demo library"
"$PYTHON" -m app.seed

echo "==> Checking that the application imports cleanly"
"$PYTHON" -c "import app.main"

echo
echo "Setup complete."
echo "Start Dyehouse with:"
echo "  sh start.sh"
echo "  (or: uvicorn app.main:app --host 0.0.0.0 --port \${PORT:-8000})"
echo "Demo sign-in: cenius@cenius.ai / cenius"
