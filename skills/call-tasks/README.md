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

Why both: Telnyx's documentation describes the signature scheme but does not say that TeXML
fetches (this kind of request) are signed. So v4 logs which headers arrive. After the first
live test call, read the function log:

- `auth: "signature"` -> signatures work. Delete the `BRIDGE_TOKEN` secret; the dial script
  then needs no secret at all. This is the target state.
- `auth: "token"` with no signature headers -> Telnyx does not sign these. Keep the token,
  but only as the Supabase secret plus `BRIDGE_TOKEN` in the caller's environment.

**v4 is NOT deployed yet.** Deploy only on Marcella's go. Steps, in order:

1. Copy the public key from the Telnyx portal (Keys & Credentials > Public Key) and save it
   as function secret `TELNYX_PUBLIC_KEY`.
2. Create a NEW random `BRIDGE_TOKEN` function secret (not the old value) and put the same
   value in the caller's environment as `BRIDGE_TOKEN`.
3. Deploy with `verify_jwt` = **false** (the deploy tool defaults to true, which kills it).
4. An unsigned request with no token must return 403.
5. One live call to Marcella's own cell from the General Foundry line.
6. Read the log and settle the mode as above.

The old token was readable in the deployed source, so treat it as burned: it stops working
the moment v4 is deployed, and it must not be reused as the new secret.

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
