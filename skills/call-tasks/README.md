# call-tasks

Runs Marcella's daily Pipedrive call tasks: queue -> her approval -> bridged calls from the
principal's line -> call logged -> email draft (never sent) -> next task for everyone.
`SKILL.md` is the workflow; this file is setup and the things a maintainer needs to know.

Built 2026-12-11 from the session Marcella ran by hand that day.

## What it needs

| Need | Where it comes from |
|---|---|
| Pipedrive, HotHawk, Gmail, Clay | The connectors already attached to her Claude account |
| Telnyx API key | Claude Code cloud environment: stored as a network secret for `api.telnyx.com`, added by the proxy. Laptop: read at run time from `TELNYX_API_KEY` in `~/.claude/global.env`. Never asked for, never printed, never committed. To get a new one: Telnyx portal > Keys & Credentials > API Keys |
| `curl`, `bash` | Present on the laptop (Git Bash) and in the cloud environment. No `jq` needed |

Nothing in this folder is secret. Phone lines, the app id, the Supabase project ref and the
mailbox ids are identifiers, not credentials.

## The pieces

- **Telnyx** TeXML app "Capy principal lines" (`3031621020919268523`), US/CA outbound voice
  profile `3031620921103221927`. Auto-recharge is on, through PayPal.
- **Supabase** project `qedvkecwtooqjoxkgrme`, edge function `outbound-bridge`
  (`verify_jwt=false`). It only answers Telnyx with call instructions: say "Connecting you
  to <name>", dial the target showing the principal's line, 55-second ring. It accepts only
  `+1` ten-digit targets and only the 11 principal lines as caller ID. Reviewable copy:
  `shared-references/phone/outbound-bridge.index.ts`.
- `scripts/dial.sh` starts the call; `scripts/hangup.sh` ends it.

## How the bridge is secured

Until 2026-12-11 the function compared a token typed into its own source. The copy in this
repo (v4) has no secret in it. It accepts a request when either:

1. it carries a valid Telnyx signature (ed25519, headers `telnyx-signature-ed25519` and
   `telnyx-timestamp`, 5-minute window), checked against the Telnyx public key stored as the
   Supabase function secret `TELNYX_PUBLIC_KEY`; or
2. the Supabase function secret `BRIDGE_TOKEN` is set and the request's `token` matches it.

**Deployed 2026-12-14 on Marcella's go, signature mode.** `BRIDGE_TOKEN` is NOT set and the
dial script carries no secret. `TELNYX_PUBLIC_KEY` was saved by Marcella in the Supabase
dashboard (the key is public; `GET https://api.telnyx.com/v2/public_key` returns it).

What Telnyx signs (found from a live call; Telnyx's docs do not say): for the TeXML GET
fetch, Telnyx appends its own call parameters (AccountSid, CallSid, From, To, ...) to our
URL and signs `<timestamp>|<those parameters only, as received>`. Our own
`target`/`line`/`name` are not covered, so the bridge also requires the signed `From` to
equal `line`. POST callbacks are checked against the body. Verified on the live function by
replaying a captured request: genuine -> TeXML; changed line or changed call details -> 403.

The first deploy (checking `<timestamp>|<empty body>`) refused real calls and Telnyx played
"application error"; the log line `auth: refused` with `hasSignatureHeader: true` is the
sign that the signed payload changed. If signatures ever break, the fallback is a NEW random
`BRIDGE_TOKEN` function secret with the same value in the caller's environment.

Deploy rules: `verify_jwt` = **false** (the deploy tool defaults to true, which kills it);
afterwards an unsigned request must return 403. The old token was readable in the v3 source:
it no longer works and must never be reused.

## Known debt (not changed by this work)

- **Inbound `phone-lines` function**: its source has a shared token and a Discord webhook
  URL typed in, and the copy at `shared-references/phone/phone-lines.index.ts` is committed
  with them. Both should move to Supabase function secrets and then be rotated (the token
  is also in the Telnyx app's voice URL, so that URL changes at the same time). It handles
  live inbound calls for every principal, so it is a separate, deliberate change.
- `shared-references/signatures/*.md` are legacy PlusVibe signatures with old numbers. This
  skill keeps its own signature blocks in `references/principals.md`.

## Open items (Marcella, 2026-12-11)

- **General Foundry signature**: her exact block includes `Mobile: 949-524-5765`. The
  mailbox-onboarder rule says that number must not appear in a signature. Her wording was
  used as given; she should confirm the mobile line is meant to stay.
- **General Foundry greeting**: waiting on her voice memo to swap in.
- **Backup computer voice** on the inbound system still says "Luciana". Making it generic
  means redeploying `phone-lines`; separate change, on her say.
- **Auto-recharge** adds $10 when the balance falls below $5. A long calling day can trip
  that several times; her call whether to raise it.
- Signatures and capability lines for every principal except General Foundry need her
  wording (`references/principals.md`).
- Two domain pairings are by name only: Patriot Forge = aeroforging.com, Harvey Vogel =
  metalstampingmfg.com. Megatech and metalproductsamp.com have no line in the bridge.

## Testing

- `bash scripts/dial.sh --dry-run "+12247279327" "+19495932822" "Test"` prints the request
  and places no call.
- Test cases live in `evals/` (one folder each). They are written to be run with mocked
  data: no real calls, no real Pipedrive tasks, no drafts.
- The only allowed live test is one call to Marcella's own cell, on her go.
