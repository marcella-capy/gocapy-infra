#!/usr/bin/env bash
# End a call started by dial.sh.
# Usage: hangup.sh <call id printed by dial.sh>
# Credentials work the same way as dial.sh: nothing secret in this file.
set -euo pipefail

if [ "$#" -ne 1 ] || [ -z "$1" ]; then
  echo "usage: hangup.sh <call id>" >&2; exit 2
fi
ID="$1"
if ! printf '%s' "$ID" | grep -Eq '^[A-Za-z0-9:_.-]+$'; then
  echo "refused: that does not look like a call id" >&2; exit 2
fi

if [ -z "${TELNYX_API_KEY:-}" ] && [ -f "$HOME/.claude/global.env" ]; then
  TELNYX_API_KEY="$(grep -E '^TELNYX_API_KEY=' "$HOME/.claude/global.env" | head -1 | cut -d= -f2- | tr -d '"'"'"'\r')"
fi

RESP="$(
  {
    printf 'header = "Content-Type: application/json"\n'
    if [ -n "${TELNYX_API_KEY:-}" ]; then
      printf 'header = "Authorization: Bearer %s"\n' "$TELNYX_API_KEY"
    fi
  } | curl -g -sS -K - -X POST "https://api.telnyx.com/v2/calls/${ID}/actions/hangup" --data '{}'
)" || true

if printf '%s' "$RESP" | grep -q '"errors"'; then
  echo "hangup did not go through. Telnyx said:" >&2
  printf '%s\n' "$RESP" | head -c 600 >&2; echo >&2
  exit 1
fi
echo "hung up $ID"
