#!/usr/bin/env bash
# Say whether a Pipedrive task title is safe to create.
# Usage: check_subject.sh "<title>"
# Exit 0 = safe. Exit 1 = it matches the call-task-scheduler trigger
# ^(.+?): Call ([123]) - .+ from .+$ and would pull the person into a
# voicemail email sequence. Exit 3 = it does not start with "<Principal>: ".
set -euo pipefail

if [ "$#" -ne 1 ]; then echo "usage: check_subject.sh \"<title>\"" >&2; exit 2; fi
T="$1"

if printf '%s' "$T" | grep -Eq '^.+: Call [123] - .+ from .+$'; then
  echo "UNSAFE: matches the call-task-scheduler trigger - reword it (e.g. lower-case \"call <First>, ...\")"
  exit 1
fi
if ! printf '%s' "$T" | grep -Eq '^[^:]+: .+'; then
  echo "FIX: the title must start with the principal name and a colon"
  exit 3
fi
echo "safe"
