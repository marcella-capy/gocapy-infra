#!/usr/bin/env python3
"""Create a principal's HotHawk workspace and copy its settings from a reference workspace.

WHY (Marcella 2026-12-16): the HotHawk workspace must exist BEFORE onboarding day-1 warm-up, because the
principal's warmup tag lives in it (checklist row 3b), and mailboxes cannot connect (row 4) without it.
Every new workspace should match how an existing principal's workspace is set up, instead of HotHawk's
defaults.

What is copied (reference -> target):
  client settings : isOpportunitiesBoardEnabled, isLabelManagementEnabled, isLinkedInInboxEnabled,
                    isBlocklistEnabled, emailVisibilityMode
                    (emailLabelIds are NOT copied - label ids belong to one workspace; labels come from
                    hothawk-label-automation/scripts/ensure_labels.py)
  workspace       : isSendDisconnectNotification, isSendReceivedNewNotification, emailAssignmentMode,
                    recipientDomainDailySendLimit
  always forced   : isAiCategorisationEnabled = false (the label->action automation needs HUMAN labels)

Default is a DRY RUN that prints the diff. --apply writes it and reads it back. --create makes the
workspace first when no workspace by that name exists (POST /workspaces {name, currencyCode: USD}).
Every write needs Marcella's yes in chat first (new-client-onboarding Step 0).

Usage:
    py clone_workspace_settings.py --target "Delaware Dynamics"                    # diff vs General Foundry
    py clone_workspace_settings.py --target "Delaware Dynamics" --create --apply   # create + copy
    py clone_workspace_settings.py --target "Delaware Dynamics" --reference "TMX" --apply
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = "https://api.hothawk.ai/v1"
DEFAULT_REFERENCE = "General Foundry"

CLIENT_KEYS = ["isOpportunitiesBoardEnabled", "isLabelManagementEnabled", "isLinkedInInboxEnabled",
               "isBlocklistEnabled", "emailVisibilityMode"]
WS_KEYS = ["isSendDisconnectNotification", "isSendReceivedNewNotification", "emailAssignmentMode",
           "recipientDomainDailySendLimit"]
FORCED = {"isAiCategorisationEnabled": False}

_HERE = Path(__file__).resolve()
for _p in _HERE.parents:
    _cand = _p / "gocapy-claude-plugin" / "go-capy-outreach" / "scripts"
    if (_cand / "capy_env.py").exists():
        sys.path.insert(0, str(_cand))
        break
import capy_env  # noqa: E402


def _token() -> str:
    tok = capy_env.get("HOTHAWK_API_TOKEN")
    if not tok:
        sys.exit("ERROR: HOTHAWK_API_TOKEN not found in global.env(.md)")
    return tok


def _req(method: str, path: str, token: str, body=None, query=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token}",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"ERROR: {method} {path} -> HTTP {e.code}: {e.read()[:400]!r}")


def _unwrap(x):
    return x.get("data", x) if isinstance(x, dict) else x


def find_workspace(token: str, name: str) -> "str | None":
    rows = _unwrap(_req("GET", "/workspaces/short", token)) or []
    hits = [w["id"] for w in rows if (w.get("name") or "").strip().lower() == name.strip().lower()]
    if len(hits) > 1:
        sys.exit(f"ERROR: {len(hits)} workspaces are named '{name}' - resolve by hand")
    return hits[0] if hits else None


def full_workspace(token: str, ws_id: str) -> dict:
    rows = _unwrap(_req("GET", "/workspaces", token)) or []
    for w in rows:
        if w.get("id") == ws_id:
            return w
    sys.exit(f"ERROR: workspace {ws_id} not in GET /workspaces")


def client_settings(token: str, ws_id: str) -> dict:
    return _unwrap(_req("GET", "/workspaces/settings", token, query={"workspaceId": ws_id})) or {}


def snapshot(token: str, ws_id: str) -> dict:
    ws, cs = full_workspace(token, ws_id), client_settings(token, ws_id)
    snap = {k: cs.get(k) for k in CLIENT_KEYS}
    snap.update({k: ws.get(k) for k in WS_KEYS})
    snap["isAiCategorisationEnabled"] = ws.get("isAiCategorisationEnabled")
    return snap


def wanted_from(ref: dict) -> dict:
    want = {k: ref.get(k) for k in CLIENT_KEYS + WS_KEYS}
    want.update(FORCED)
    return want


def diff(cur: dict, want: dict) -> dict:
    return {k: (cur.get(k), v) for k, v in want.items() if cur.get(k) != v}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", required=True, help="the new principal's HotHawk workspace NAME")
    ap.add_argument("--reference", default=DEFAULT_REFERENCE, help=f"workspace to copy (default {DEFAULT_REFERENCE})")
    ap.add_argument("--create", action="store_true", help="create the target workspace if it does not exist")
    ap.add_argument("--apply", action="store_true", help="write (default: dry run)")
    a = ap.parse_args()
    tok = _token()

    ref_id = find_workspace(tok, a.reference)
    if not ref_id:
        sys.exit(f"ERROR: reference workspace '{a.reference}' not found")
    want = wanted_from(snapshot(tok, ref_id))

    tgt_id = find_workspace(tok, a.target)
    if not tgt_id:
        if not a.create:
            print(f"Workspace '{a.target}' does not exist. Re-run with --create (and --apply) to make it.")
            print("Would copy from", a.reference, json.dumps(want, indent=2))
            return 0
        if not a.apply:
            print(f"DRY RUN: would create workspace '{a.target}' (USD) and set:")
            print(json.dumps(want, indent=2))
            return 0
        made = _unwrap(_req("POST", "/workspaces", tok, body={"name": a.target, "currencyCode": "USD"}))
        tgt_id = made.get("id") or find_workspace(tok, a.target)
        if not tgt_id:
            sys.exit("ERROR: workspace create returned no id and is not listed - stop, check HotHawk UI")
        print(f"Created workspace '{a.target}': {tgt_id}")

    cur = snapshot(tok, tgt_id)
    d = diff(cur, want)
    print(f"Target '{a.target}' ({tgt_id}) vs reference '{a.reference}' ({ref_id}):")
    if not d:
        print("  settings already match - nothing to do")
        return 0
    for k, (old, new) in d.items():
        print(f"  {k}: {old!r} -> {new!r}")
    if not a.apply:
        print("DRY RUN - re-run with --apply after Marcella's yes")
        return 0

    cs_body = {k: want[k] for k in CLIENT_KEYS if k in d}
    if cs_body:
        _req("PATCH", f"/workspaces/settings/{tgt_id}", tok, body=cs_body)
    ws_body = {k: want[k] for k in WS_KEYS + list(FORCED) if k in d and want[k] is not None}
    if ws_body:
        # isSendReceivedNewNotification is REQUIRED on this PATCH (cheat sheet): always send it.
        ws_body.setdefault("isSendReceivedNewNotification",
                           want.get("isSendReceivedNewNotification")
                           if want.get("isSendReceivedNewNotification") is not None
                           else cur.get("isSendReceivedNewNotification"))
        _req("PATCH", f"/workspaces/{tgt_id}", tok, body=ws_body)

    left = diff(snapshot(tok, tgt_id), want)
    if left:
        print("READ-BACK MISMATCH:", json.dumps(left))
        return 1
    print("Applied and read back: settings match the reference.")
    print("Next: hothawk-label-automation/scripts/ensure_labels.py and register_webhooks.py for this workspace.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
