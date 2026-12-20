#!/usr/bin/env bash
#
# Dyehouse server: one foreground process, bound to 0.0.0.0 on $PORT (default 8000).
# The boot path creates the schema and seeds the demo library if the database is empty.

set -euo pipefail
cd "$(dirname "$0")"

# Honour .env when it exists (install.sh writes the session key there), without
# overriding anything already passed in the environment.
if [ -f .env ]; then
  while IFS='=' read -r key value; do
    case "$key" in ''|'#'*) continue ;; esac
    [ -n "$value" ] || continue
    if [ -z "$(printenv "$key" 2>/dev/null || true)" ]; then
      export "$key=$value"
    fi
  done < .env
fi

PORT="${PORT:-8000}"

echo "Dyehouse listening on 0.0.0.0:${PORT}"
exec "${PYTHON:-python3}" -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
