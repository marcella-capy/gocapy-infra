#!/usr/bin/env bash
# Place one bridged call: Marcella's cell rings first, then the call bridges to
# the contact, who sees the principal's line as caller ID.
#
# Usage: dial.sh [--dry-run] <target E.164> <principal line E.164> "<contact name>"
# Prints the call id on success (keep it for hangup.sh).
#
# Credentials: nothing secret lives in this file.
#   - Claude Code cloud environment: the proxy adds the Telnyx key for
#     api.telnyx.com, so no key is needed here.
#   - Laptop: the key is read at run time from $TELNYX_API_KEY or from
#     ~/.claude/global.env. It is never printed.
#   - $BRIDGE_TOKEN is only needed if the bridge is running in token mode
#     (see README.md). Leave it unset once signature checking is confirmed.
set -euo pipefail

CELL="+12247279327"                      # Marcella's cell: the first leg of every call
APP_ID="3031621020919268523"             # Telnyx TeXML app "Capy principal lines"
BRIDGE_URL="https://qedvkecwtooqjoxkgrme.supabase.co/functions/v1/outbound-bridge"
URL_METHOD="${BRIDGE_URL_METHOD:-GET}"

LINES="+19495932822 +19495932811 +19494090384 +19495932786 +19495932145 +19494090482 +19493126568 +19495932774 +19495932799 +19495932812 +19495461242"

DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; shift; fi

if [ "$#" -ne 3 ]; then
  echo "usage: dial.sh [--dry-run] <target +1XXXXXXXXXX> <principal line> \"<name>\"" >&2
  exit 2
fi
TARGET="$1"; LINE="$2"; NAME="$3"

if ! printf '%s' "$TARGET" | grep -Eq '^\+1[0-9]{10}$'; then
  echo "refused: target must be +1 followed by 10 digits (got: $TARGET)" >&2; exit 2
fi
ok=0; for l in $LINES; do [ "$l" = "$LINE" ] && ok=1; done
if [ "$ok" -ne 1 ]; then
  echo "refused: $LINE is not one of the principal lines" >&2; exit 2
fi
if [ -z "$NAME" ]; then
  echo "refused: contact name is empty" >&2; exit 2
fi
if [ "$TARGET" = "$LINE" ]; then
  echo "refused: target and line are the same number" >&2; exit 2
fi

urlencode() {
  local s="$1" out="" c i
  local LC_ALL=C
  for ((i = 0; i < ${#s}; i++)); do
    c="${s:i:1}"
    case "$c" in
      [a-zA-Z0-9.~_-]) out+="$c" ;;
      *) out+=$(printf '%%%02X' "'$c") ;;
    esac
  done
  printf '%s' "$out"
}

URL="${BRIDGE_URL}?target=$(urlencode "$TARGET")&line=$(urlencode "$LINE")&name=$(urlencode "$NAME")"
SHOWN_URL="$URL"
if [ -n "${BRIDGE_TOKEN:-}" ]; then
  URL="${URL}&token=$(urlencode "$BRIDGE_TOKEN")"
  SHOWN_URL="${SHOWN_URL}&token=<hidden>"
fi

body() { printf '{"To":"%s","From":"%s","Url":"%s","UrlMethod":"%s"}' "$CELL" "$LINE" "$1" "$URL_METHOD"; }

if [ "$DRY" -eq 1 ]; then
  echo "DRY RUN - no call placed"
  echo "POST https://api.telnyx.com/v2/texml/calls/${APP_ID}"
  body "$SHOWN_URL"; echo
  exit 0
fi

# Laptop fallback for the key; in the cloud environment the proxy supplies it.
if [ -z "${TELNYX_API_KEY:-}" ] && [ -f "$HOME/.claude/global.env" ]; then
  TELNYX_API_KEY="$(grep -E '^TELNYX_API_KEY=' "$HOME/.claude/global.env" | head -1 | cut -d= -f2- | tr -d '"'"'"'\r')"
fi

# Headers go to curl on stdin so the key never shows up in the process list.
RESP="$(
  {
    printf 'header = "Content-Type: application/json"\n'
    if [ -n "${TELNYX_API_KEY:-}" ]; then
      printf 'header = "Authorization: Bearer %s"\n' "$TELNYX_API_KEY"
    fi
  } | curl -g -sS -K - -X POST "https://api.telnyx.com/v2/texml/calls/${APP_ID}" --data "$(body "$URL")"
)" || true
ID="$(printf '%s' "$RESP" | sed -n 's/.*"call_control_id"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -1)"
if [ -z "$ID" ]; then
  ID="$(printf '%s' "$RESP" | sed -n 's/.*"call_sid"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -1)"
fi
if [ -z "$ID" ]; then
  echo "call was not started. Telnyx said:" >&2
  printf '%s\n' "$RESP" | head -c 600 >&2; echo >&2
  exit 1
fi
echo "$ID"
