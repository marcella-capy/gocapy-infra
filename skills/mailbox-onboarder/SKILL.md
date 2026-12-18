---
name: mailbox-onboarder
description: >
  Onboard cold-email sending mailboxes for a Go Capy client (principal) into PlusVibe
  AND HotHawk, in one credential-verified batch. Use whenever the user wants to "add
  mailboxes / email accounts to PlusVibe", "onboard sending accounts", "add the new
  emails to PlusVibe and HotHawk", "set up the warmup for these mailboxes", or hands a
  client + a list of addresses (or a CSV with email/password) that already exist in
  SiteGround. The mailboxes MUST already be created in SiteGround first (use the
  `siteground` skill). This skill: (0) verifies every password with a single IMAP+SMTP
  login, (1) bulk-adds the passing mailboxes to PlusVibe with the canonical delivery +
  warmup settings, (2) sets the warmup filter tag + Manufacturing business type + randomized limit
  (NO PlusVibe signature, Marcella 2026-11-19), (3) assigns the client/principal tag,
  (4) bulk-adds the same mailboxes to HotHawk, (5) ensures the warmup tag in HotHawk,
  (6) enables warmup in PlusVibe. Also ships `warmup_stats.py` for periodic warmup
  health checks. Inbox-placement testing is a SEPARATE skill (`inbox-placement`), run
  later. Triggers on "mailbox onboarder", "onboard mailboxes", "add accounts to plusvibe/hothawk".
---

# Mailbox Onboarder

Adds a batch of **already-created SiteGround mailboxes** to both outreach platforms with
verified credentials and the standard Go Capy settings. The non-negotiable rule:
**never add a mailbox anywhere until its password passes a one-shot IMAP+SMTP login.**
This prevents the HotHawk `GATHERING` stall and the SiteGround IP-block that wrong
credentials cause (silent auth retries against a host that doesn't whitelist our IPs).

### ⚠️ The host, not just the password, must match (domain-match gate)
A confirmed root cause of HotHawk `GATHERING` stalls is a **wrong host**, not a wrong
password: onboarding CSVs sometimes list an `imap_host`/`smtp_host` that points at the
wrong domain (observed 2026-06-05 — every "Stephanie" row listed
`imap_host=mail.techmaxmfg.com` regardless of the address's actual domain; IMAP auth was
rejected there even though the password was valid on the address's own server). **The
address's own-domain host `mail.<domain>` is authoritative; treat the CSV's host columns
as untrusted.** `check_login.py` enforces this: if a protocol fails on the provided host
and that host differs from `mail.<domain>`, it retries that protocol once on the domain
host and reports the correction. **Always add to PlusVibe/HotHawk using the host that
`check_login` actually verified (the corrected `mail.<domain>`), not the CSV value.**

## Prerequisites (not in scope here)
- Mailboxes exist in **SiteGround** (the `siteground` skill creates them; default password
  `NewAirton@19642026!`). SiteGround is SSL-only: host `mail.<domain>`, IMAP 993 / SMTP 465,
  username = full email.
- You have the address list + password(s) — usually a CSV with `email` and `password` columns.
- `~/.claude/global.env` has `PLUSVIBE_API_KEY` (+ workspace ids) and `HOTHAWK_API_TOKEN`.

## Platforms & the invariant
- **PlusVibe** has ONE workspace for every principal: `69fa2d9be1623d61f71e9ded` (PlusVibe still
  titles it "Forge + Casting"; the Machining workspace `69fd080546e55fcda1d94da6` is GONE - the API
  answers "Workspace id does not belong to this user"). Marcella 2026-11-19: all principals go there.
  Every account carries its client (principal) tag - read the tag ids live with
  `tags.py list -w 69fa2d9be1623d61f71e9ded` (never from a remembered table). A "forge" in our script
  aliases is the WORKSPACE nickname, never a tag to put on a mailbox.
  `warmup_custom_words` is NOT accepted by bulk-add (400 "not allowed") - set it with bulk-update.
- **HotHawk** uses one workspace per client (no client tag needed). Resolve the workspace id
  **live** via the HotHawk MCP `workspaces_short_list` (e.g. Tech-Max = `56508f2a-ed5f-44b9-a11f-d86b81c8f172`).
- **Invariant: PlusVibe ⊆ HotHawk** — every mailbox added to PlusVibe must also be in HotHawk.
  HotHawk may hold extra mailboxes that aren't in PlusVibe; that's fine.

## Canonical settings profile (hard-coded — do not improvise)
Source: client screenshots, 2026-06-04. Applies to every client.
- **Delivery:** `daily_limit=20`, `min_interval=20` (minutes), campaign ramp-up ON
  (`enable_camp_rampup=yes`, `camp_rampup_start=10`, `camp_rampup_increment=2`).
- **Warmup:** max daily `20` (hard cap 50), warmup ramp-up ON (start `10`, increment `2`),
  randomize ON `20%`, `warmup_business_type="Manufacturing Companies"`, schedule ON /
  timezone `America/Chicago (UTC-05:00)` / **weekdays only**, custom tracking domain OFF,
  warmup signature OFF, reply rate `35%`.
- **`warmup_custom_words`** is per-client — a shared warmup-pool grouping word, NOT the
  same thing as a PlusVibe account/client tag (see below) and NOT a column in PlusVibe's
  own bulk-upload CSV template (it's applied via `accounts.py bulk-update`, separately from
  upload). Canonical mapping (2026-07-24):
  - TMX / LNP / Alpha Grainger = `machining-parts`
  - Franklin / General Foundry / Harvey Vogel / Shellcast / Patriot = `casting-components`
  - VRC = `plastic-wonders`
  - USAI = `gasket-seals`
  - Workplace = `workbench-components` (live in HotHawk HV OpCos; corrected 2026-11-19)
  - Seconn = `metal-fabrication`
  - ATW = `precision-tubing`
  - Capy = `outsourced-sales`
  - Megatech = not yet assigned — ask Marcella before this client's next onboarding run.
  **New principal → new word:** always ask Marcella for the word (industry-appropriate,
  e.g. "what does this client make?") rather than inventing one — do not reuse another
  principal's word. There is no live API to list existing `warmup_custom_words` values
  across accounts; the closest live check is `accounts.py list -w <ws>` on an existing
  account for that client and reading its `warmup_custom_words` field.
  ⚠️ Still unresolved: whether HotHawk's own separate warmup-tag system
  (`warmups_tags_list`/`warmups_tags_create`) auto-links to a mailbox on connect, or must
  be set manually in the HotHawk UI. Verify this the next time it matters and record the
  answer here.
- **Add with warmup DISABLED**, then enable it in the last step (step 6).

## Signatures
Per-client templates live in `gocapy-infra/shared-references/signatures/<slug>.md`. Each:
- starts with the BDR's **literal full name** (e.g. `Juliana Matos`) — NEVER the
  `{{sender_first_name}} {{sender_last_name}}` merge tags (Marcella's rule, re-confirmed 2026-07-20;
  each client has one fixed BDR, see the client → BDR table in the `siteground` skill). If a
  signature file still starts with merge tags, replace them with the client's BDR name before applying;
- contains exactly ONE phone number: **the client's own Telnyx line** (2026-08-21 phone
  rollout — one number per principal, forwards to the sales reps with the principal shown
  as caller ID). Current map: Patriot `949-593-2145`, VRC `949-409-0482`, Alpha Grainger
  `949-312-6568`, Tech-Max `949-409-0384`, LNP `949-593-2811`, Franklin `949-593-2774`,
  General Foundry `949-593-2822`, Shellcast `949-593-2786`, Workplace `949-546-1242`, Delaware Dynamics `949-593-2034` (both divisions, Liliane Moreno), Harvey Vogel/Seconn
  `949-593-2799`, ATW `949-593-2812`, Megatech `949-209-9625`, Capy `949-209-9625`.
  A NEW principal needs its own Telnyx number bought and wired first — ask Marcella.
  The old shared numbers (`949-524-5765`, `949-436-6696`, `949-820-8005`) are personal
  work lines and must never appear in a signature again.
**No signature goes on PlusVibe mailboxes** (Marcella 2026-11-19) - PlusVibe only warms. The approved
signature lives in the HotHawk campaign steps.

## The batch workflow
Run as stages over the whole list (not one mailbox at a time).

### Step 0 — Credential pre-check (MANDATORY, first)
`scripts/check_login.py` does one IMAP + one SMTP SSL login per mailbox (no retry).
```
py scripts/check_login.py --csv <accounts.csv> --delay 6 --max-consecutive-timeouts 3
py scripts/check_login.py --email a@b.com --password 'pw'    # single
```
Needs outbound network (993/465); if the Bash sandbox blocks egress, run with the sandbox
disabled. **Drop and report any `auth rejected` FAIL** (mailbox deleted or wrong password — fix in
SiteGround); only PASS mailboxes continue. Never loop a failed login.

⚠️ **SiteGround brute-force protection — throttle big batches.** Too many failed logins from one IP
in a short window gets that **IP blocked** by SiteGround server protection (unblock via the SiteGround
support page → "I have other technical issues" → Unblock IP). A blocked IP then makes EVERY further
login **time out**. So for a large list:
- always pass `--delay` (e.g. 6s) and `--max-consecutive-timeouts 3` so the batch **auto-aborts** the
  moment the block trips instead of digging in deeper (exit code 2 = aborted);
- a **`connection error`/timeout is NOT a bad mailbox** — it means "couldn't reach the server" (likely
  the block). Only `auth rejected` proves a deleted/invalid mailbox. Treat timeouts as UNVERIFIED, never
  as failures or deletions;
- **skip mailboxes already known-good**: cross-reference HotHawk — any mailbox `CONNECTED` there is
  already proven valid, so don't re-test it (fewer logins = less block risk);
- if you do get blocked, wait for the unblock, then re-check only the still-unverified subset with `--delay`.

### Step 0.5 — Dedup pre-check (before ANY add)
List the existing emails on **both** platforms first and add only what's missing — do not rely on
platform-side dedupe. PlusVibe: `accounts.py list -w <ws> --tags <client>` (or `list_email_accounts`).
HotHawk: `mailboxes_list` for the client workspace. Compute `toPlusVibe`/`toHotHawk` independently (a
mailbox may already be in one platform but not the other). This makes duplicates impossible regardless
of platform behavior, and keeps re-runs idempotent.

### Alternative: PlusVibe's own CSV upload (manual UI, instead of `accounts.py`)
PlusVibe's bulk-upload screen accepts a CSV directly — follow the **exact column layout**
in `references/account_bulk_upload_sample.csv` (PlusVibe's real Sample File, saved
verbatim in this skill — don't invent columns or reorder them):

```
first_name,last_name,email,daily_limit,username,password,imap_host,imap_port,smtp_host,smtp_port,smtp_username,smtp_password,tags,min_interval,enable_camp_rampup,camp_rampup_start,camp_rampup_increment,enable_warmup,warmup_daily_limit,enable_warmup_rampup,warmup_rampup_start,warmup_rampup_increment
```

Note `imap_host`/`imap_port` come **before** `smtp_host`/`smtp_port` — easy to get backwards.
`username` = the email address; `password` = the SiteGround password verified by
`check_login.py`. Optional columns (blank is fine — PlusVibe's own sample leaves several
blank per row):

| Column | Meaning |
|---|---|
| `smtp_username` / `smtp_password` | only needed if different from the IMAP credentials |
| `tags` | assigns the account to a tag (semicolon-separated for multiple, e.g. `Tag A;Tag B`) — **the tag(s) must already exist in PlusVibe** before upload |
| `min_interval` | minimum sending interval per account (minutes) |
| `enable_camp_rampup` | `yes`/`no` — campaign ramp-up on/off |
| `camp_rampup_start` | initial campaign ramp-up value |
| `camp_rampup_increment` | daily campaign ramp-up increment |
| `enable_warmup` | `yes`/`no` — warm-up on/off |
| `warmup_daily_limit` | daily warm-up email limit — **independent of `daily_limit`**, not necessarily equal (PlusVibe's own sample uses `daily_limit=30` with `warmup_daily_limit=15` on one row) — always get this value explicitly, never assume it matches `daily_limit` |
| `enable_warmup_rampup` | `yes`/`no` — warm-up ramp-up on/off |
| `warmup_rampup_start` | initial warm-up ramp-up value |
| `warmup_rampup_increment` | daily warm-up ramp-up increment |

This is a manual alternative to Steps 1-3 below (which use the `accounts.py` API instead) —
use whichever path Marcella asks for; don't mix a partial CSV upload with API calls for the
same batch.

**Internal record-keeping convention:** the mailbox CSVs saved to the shared drive (see
Output 3 in the `siteground` skill) append one extra column, `warmup_custom_words`, with
each row's principal's warmup word (see the canonical mapping below) — even though this
column is NOT part of PlusVibe's own upload template and must still be applied separately
via `accounts.py bulk-update` (Step 2). It's there so the word is visible on the saved
record, not because PlusVibe's CSV import reads it.

### Step 1 — Bulk-add PASS mailboxes to PlusVibe (warmup disabled)
Build a JSON array of account objects (canonical delivery values, `enable_warmup=no`,
`warmup_custom_words=<client>`, host `mail.<domain>` 993/465, username/password = the address/pwd)
and call `accounts.py bulk-add`:
```
py <plusvibe-api>/scripts/accounts.py bulk-add -w <ws> --json accounts.json
```
(`<plusvibe-api>` = `go-capy-outreach/skills/plusvibe-api/scripts`.)

### Step 2 — Warmup filter tag + advanced config (BEFORE warmup is ever turned on)
PlusVibe's defaults are WRONG for us: a random `warmup_custom_words` (e.g. `rocky-temporal`), a BLANK business
type, randomize OFF. Fix all three before step 6, or the first warmup emails go out unfiltered.
`accounts.py bulk-update -w <ws> --ids <new ids> --fields warmup.json` (NO `--signature`) where `warmup.json` =
`{"warmup_custom_words":"<principal's warmup tag, warmup-tags.md>", "warmup_business_type":"Manufacturing Companies",
"warmup_randomize":"yes", "warmup_randomize_num":20, "warmup_max_daily_limit":20, "warmup_initial_daily_limit":10,
"warmup_pace_increment":2, "bulk_warmup_is_slow_rampup":"yes", "warmup_signature":"no"}`.
Do ONE mailbox first and read it back (`/account/list` payload: `warmup.warmup_custom_words`,
`warmup.advanced.warmup_business_type`, `warmup_rampup.randomize`), then the rest. Reply rate is already 35 by
default; do NOT send `warmup_reply_rate: 35` (the API wants a fraction <= 1 and rejects the whole call).
The SAME word must exist as a warmup tag in the principal's HotHawk workspace (step 5) before step 6.

### Step 3 — Assign the principal/client tag
`accounts.py bulk-assign-tags -w <ws> --ids <new ids> --tag-id <client tag> --action ASSIGN`.

### Step 4 — Bulk-add the same mailboxes to HotHawk (REST API, not MCP)
Use the **REST API** (`POST /v1/mailboxes/connect-imap`) so this works in headless/cron runs too —
the HotHawk MCP server is only present in interactive sessions. Script:
`scripts/connect_hothawk.py` (`HOTHAWK_API_TOKEN` via `capy_env`):
```
py scripts/connect_hothawk.py --workspace-id <uuid> --csv <accounts.csv>
   # columns: email,password + first_name,last_name
```
`imapHost`/`smtpHost`=`mail.<domain>`, 993/465, username=email, password=verified pwd. The script
skips mailboxes already in the workspace (idempotent) and makes ONE login attempt each. **No separate
PlusVibe-auth check — step 0 already proved the credentials.** GATHERING is normal up to ~30 min; only
`GATHERING > 6 h` is the stall bug → stop, do not re-add in a loop. (The MCP `mailboxes_connect_imap_create`
tool remains a valid interactive alternative when the MCP server is connected.)

> **⚠ The BDR name is mandatory and can only be set here.** `firstName`/`lastName` become the
> mailbox's HotHawk **Full Name** — the sender name the prospect sees. HotHawk accepts a connect
> call without them and creates a **permanently nameless** mailbox: verified 2026-08-28, no API
> route can set a name afterwards (`PATCH /mailboxes/{id}` 404s, `/reconnect` rejects name fields,
> and connect-imap / imap-bulk on an existing address update only the credentials). The only remedy
> is delete-and-re-add — which needs the password and loses warmup history — or hand-editing in the
> UI. This is how 187 of 469 live mailboxes ended up nameless.
>
> The script now takes the name from the CSV's `first_name`/`last_name` columns (the standard
> SiteGround CSVs already carry them), else `--first-name`/`--last-name`, else the domain's BDR in
> `shared-references/voices/client-domains.json`. If it can name none of them it **refuses the whole
> run before attempting any login** — do not work around that, fix the CSV.

### Step 4.1 — Confirm every new mailbox has its name
```
py ../hothawk-mailbox-connect/scripts/audit_display_names.py --workspace "<Workspace>"
```
`NO_NAME` must be **0**. Anything listed there is only fixable by hand now, so catch it here.

### Step 4.5 — Test send (SMTP smoke test)
PlusVibe has **no ad-hoc test-send endpoint** (only warmup + email-placement seed tests). To prove a
mailbox delivers, send one real email over its own SMTP via `scripts/test_send.py`:
```
py scripts/test_send.py --from <mailbox> --password 'NewAirton@19642026!' --to marcella@gocapy.com \
   --display-name "<BDR name>" --subject "<Client> test send (please ignore)"
```
One send from the first mailbox, no retries; confirm arrival (inbox vs spam).

### Step 5 — Ensure the warmup tag in HotHawk
The canonical per-principal list is **`gocapy-infra/shared-references/warmup-tags.md`** — use it,
don't re-derive from CSVs.

REST (works headless, unlike the MCP tools): `GET /v1/warmups/tags?workspaceId=…` then
`POST /v1/warmups/tags {workspaceId, value}`. The field is **`value`**, not `name`. Or just run
`go-capy-outreach/scripts/migration/ensure_warmup_tags.py --apply` (additive + idempotent).

Two things that bite:
- **Tags are workspace-scoped and don't travel.** A new workspace starts with ZERO tags — the five
  created by the 2026-07-31 Bottom Shelf split all did. Seed them at creation time.
- **A principal often needs MORE THAN ONE tag** (current + older batches still warming, e.g. Alpha
  Grainger runs `swiss-machining` AND `machining-parts`). Adding one doesn't retire the other.
- Most of what `GET /warmups/tags` returns is other tenants' noise (`#XXXX-XXX` codes, vendor
  names, random word-pairs) — Patriot lists 1,332. See warmup-tags.md for how to filter.

⚠️ Open question: no endpoint binds a mailbox→warmup-tag; verify whether HotHawk applies the
workspace's tags to every mailbox automatically, and record the answer here.

### Step 6 — Enable warmup in PlusVibe
`warmup.py bulk-update -w <ws> --ids <new ids> --status ACTIVE`.

Onboarding ends here. Run the **`inbox-placement`** skill later (after warmup has progressed).

## Monitoring — `scripts/warmup_stats.py`
Periodic warmup health for a principal:
```
py scripts/warmup_stats.py --workspace <machining|forge|id> [--tag <client tag>]
py scripts/warmup_stats.py --workspace machining --start-date 2026-05-28 --end-date 2026-06-04
```
Reports per-account warmup status + 7-day warmup health + warmup sent today, flags any below 90%,
and (with a date range) the inbox/spam/promotion aggregate.

## Reused scripts
`go-capy-outreach/skills/plusvibe-api/scripts/`: `accounts.py` (bulk-add / bulk-update /
bulk-assign-tags / status / list), `tags.py` (create-if-missing), `warmup.py` (bulk-update / stats / enable).
HotHawk side via its MCP server (`mailboxes_connect_imap_create`, `mailboxes_list`,
`warmups_tags_list/create`) — see the `hothawk-api` skill.

## Verification
- `check_login.py` on a known-good vs a wrong password → PASS/exit 0 vs FAIL/exit 1, one attempt each.
- After a batch: PlusVibe accounts have settings + warmup filter tag + Manufacturing + randomize + client tag (no signature); HotHawk shows them (CONNECTED
  within ~30 min); warmup tag present; warmup ACTIVE. Confirm PlusVibe ⊆ HotHawk for the client.
