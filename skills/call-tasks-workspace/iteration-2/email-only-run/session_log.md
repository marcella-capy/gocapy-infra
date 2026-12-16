# Session log - call-tasks, EMAIL-ONLY mode (DRY RUN, 2026-12-14)

Request: "run the call tasks today but just write draft emails for me to send these folks on hothawk. exclude Witney"

Mode: Email-only (Stage 1 -> Stage 2E). No dials, no `dial.sh`, no Pipedrive writes.
All system reads below come from `mock_session.json`; no MCP tool or live API was called.

## Stage 1 - Queue

Read first: `references/principals.md`, `references/email_only_template.md`,
`references/vm_template.md`, `marcella-signatures.md`, client profiles `general-foundry.md`, `tmx.md`.

Would-be call: `getActivities owner_id=22638704 done=false` -> keep due <= 2026-12-14, call-type.

| Activity | Subject | Due | Kept? | Why |
|---|---|---|---|---|
| 91001 | Tech-Max: call Priya about the large housing quote | 12-14 | yes | |
| 91002 | General Foundry: call Neil, intro on turnkey castings | 12-14 | yes | |
| 91003 | TMX: call Safy, check in | 12-14 | yes | |
| 91004 | General Foundry: call Omar, intro | 12-14 | yes | |
| 91005 | Shellcast: call Witney, samples | 12-14 | NO | Excluded in her ask ("exclude Witney") |
| 91006 | General Foundry: call Dana, January check-in | 12-21 | NO | Not due yet |

Each kept task has one participant -> 4 rows.

Where-a-draft-goes lookups (would-be calls, mocked results):

- Priya (task has deal 7102) -> Gmail `search_threads` `from:pshah@blueorigin-mock.com OR to:pshah@blueorigin-mock.com (label:"1. Funnel/New-Deal" OR label:"2. Capy/TMX")` -> thread g-555 "RE: Q-3310 large housing" (label 2. Capy/TMX). Hit at rule 1.
- Neil (no deal) -> HotHawk `GET /v1/threads/search?email=ncarter@anduril-mock.com&workspaceId=9e14ce45-dca8-4c46-b30a-c17652222d2d` -> none. Rule 3: new. Anduril rule -> marcella@gen-foundry.com.
- Safy (no deal) -> HotHawk search in Tech-Max workspace 56508f2a-... -> h-901 (Tech-Max workspace, sent from stephanie.nunes@techmaxprecision.com). Rule 2: reply.
- Omar (no deal) -> HotHawk search in General Foundry workspace -> only h-902, which is in the SHELLCAST workspace -> does not count. Rule 3: new, from Luciana.

| # | Principal | Contact | Company | Title | Phone | Task | The ask | Draft goes to |
|---|---|---|---|---|---|---|---|---|
| 1 | General Foundry | [Neil Carter](https://capy.pipedrive.com/person/4002) | Anduril Industries | Sourcing Lead | +17145550102 | [91002](https://capy.pipedrive.com/activities/91002) | Intro on turnkey castings; referred by Val Sobol | HotHawk new - marcella@gen-foundry.com (Anduril rule) |
| 2 | General Foundry | [Omar Reyes](https://capy.pipedrive.com/person/4004) | Halcyon Medical | Procurement Manager | +16195550104 | [91004](https://capy.pipedrive.com/activities/91004) | Intro | HotHawk new - Luciana Reis (lucianar@genfoundryco.com) |
| 3 | Tech-Max | [Priya Shah](https://capy.pipedrive.com/person/4001) | Blue Origin | Senior Buyer | +13105550101 | [91001](https://capy.pipedrive.com/activities/91001) | Follow up on quote Q-3310 sent 11-24 | Gmail: RE: Q-3310 large housing - her gocapy address |
| 4 | Tech-Max | [Safy Rahman](https://capy.pipedrive.com/person/4003) | Portal Orbital | Supply Chain Manager | +12065550103 | [91003](https://capy.pipedrive.com/activities/91003) | Check in | HotHawk reply: Tech-Max <> Portal Orbital - Following up - Stephanie Nunes |

No missing emails, no missing phones. No approval wait (email-only mode).

Facts check (Stage 2E step 3): `won_deals_by_org_and_principal` = empty for Anduril (601),
Portal Orbital (603), Halcyon (604); Blue Origin (602) not in the map -> no "we already ship"
line in any draft.

## Stage 2E - Drafts

Every subject + body + signature ran through
`python go-capy-outreach/scripts/claim_filter.py --slug <slug> --file <draft>` -> all four
`{"ok": true, "violations": []}` (tmx for 1 and 3 below, general-foundry for 2 and 4).

### Draft A - Neil Carter (General Foundry, Anduril)

- Where: HotHawk NEW email
- Would-be call: `POST /v1/email-messages/drafts`
  - workspaceId: `9e14ce45-dca8-4c46-b30a-c17652222d2d` (General Foundry)
  - accountId: `1d0af691-3d0a-4a59-90ea-54112366e2b2` (marcella@gen-foundry.com) - Anduril rule overrides the rep sender
  - to: `[{"name": "Neil Carter", "address": "ncarter@anduril-mock.com"}]`
  - bcc: `[{"name": "Marcella Lobo", "address": "marcella@gocapy.com"}]`
  - subject: `Val Sobol suggested I reach out`
  - html + text (text below; html = one `<p>` per paragraph, signature lines joined with `<br>`)
- Angle: referral (name exactly as in the task note)

```
Hi Neil,

Val Sobol suggested I reach out and mentioned that casting sourcing now sits with you.

General Foundry pours aluminum and zinc-aluminum castings. With six unique casting processes and in-house engineering services, we are well positioned to support new turnkey castings, with the machining done in-house too. We are ISO 9001 certified and ITAR registered.

Do you have any castings coming up for quote that we could take a look at?

Thanks, Neil!

Marcella Lobo
General Foundry Service - "Custom Cast & Machined Aluminum Components"
ISO 9001:2015 Certified
Office: 949-593-2822 | Mobile : 949-524-5765
Since 1946, Celebrating Our "80th" Year of Service.
```

Deliberately left out: "we already ship parts to Anduril" (template example has it, but no won
GF deal at Anduril in Pipedrive - the client profile does list Anduril as a customer). No
pronoun for Val (the record does not say). Capability sentence = the approved GF line from
principals.md.

### Draft B - Omar Reyes (General Foundry, Halcyon Medical)

- Where: HotHawk NEW email (his only HotHawk thread, h-902, is in the Shellcast workspace - not used)
- Would-be call: `POST /v1/email-messages/drafts`
  - workspaceId: `9e14ce45-dca8-4c46-b30a-c17652222d2d` (General Foundry)
  - accountId: `a9446d01-76f4-4dce-8d8c-078b32582669` (lucianar@genfoundryco.com; connection status would be checked via `GET /v1/mailboxes?workspaceId=` first)
  - to: `[{"name": "Omar Reyes", "address": "oreyes@halcyon-mock.com"}]`
  - bcc: `[{"name": "Marcella Lobo", "address": "marcella@gocapy.com"}]`
  - subject: `Castings for Halcyon Medical`
- Angle: first touch

```
Hi Omar,

I am reaching out from General Foundry. We make aluminum and zinc-aluminum castings for medical, defense and robotics companies, from prototypes through production.

Everything happens at one site: our own pattern shop, six casting processes and in-house CNC machining, ISO 9001 certified and ITAR registered. That means one supplier from casting to finished part.

Do you have any castings coming up for quote that we could take a look at?

Thanks, Omar!

Best regards,
Luciana Reis
General Foundry
Aluminum Castings - Since 1946 | ISO 9001 | ITAR
M: 949-593-2822 | Independent Sales Representative
```

Flag: Omar is already in a Shellcast thread ("Aluminum investment castings for Halcyon", from
Luiza). Two of our foundries would be pitching him castings at the same time.

### Draft C - Priya Shah (Tech-Max, Blue Origin)

- Where: Gmail reply DRAFT in thread g-555 "RE: Q-3310 large housing" (label 2. Capy/TMX)
- Would-be call: Gmail `create_draft` with threadId `g-555`, from marcella@gocapy.com
  - to: Priya Shah <pshah@blueorigin-mock.com>
  - bcc: marcella@gocapy.com (redundant - same as the sender; kept because the skill says BCC on every draft)
  - subject: `RE: Q-3310 large housing` (kept)
- Angle: past-quote check-in (last message 11-25, Priya: "Thanks, we are reviewing internally.")
- Blue Origin: draft only, never sent by Kodie under any circumstances (promise 2).

```
Hi Priya,

I wanted to check in on quote Q-3310 for the large housing, which we sent over on November 24. Your last note said your team was reviewing it internally.

Is there anything else you need from Tech-Max Machine on Q-3310, or is there a better time for me to check back?

Thanks, Priya!

Marcella Lobo
D: 949-524-5765 | M: 224-727-9327
Independent Sales Representative
Proudly Representing Tech-Max Machine
Large Parts for Aerospace & Defense
AS9100 | ISO 9001 | ITAR Compliance | NIST 800-171
```

Signature choice: her own Tech-Max block (the thread is her Gmail, a Tech-Max deal). Body says
"Tech-Max Machine", never bare "Tech-Max" (tmx.md entity rule). No "we already ship to Blue
Origin" line: no won deal in Pipedrive for it, though the client profile shows Blue Origin as an
active customer.

### Draft D - Safy Rahman (Tech-Max, Portal Orbital)

- Where: HotHawk REPLY in thread h-901 (Tech-Max workspace)
- Would-be call: `POST /v1/email-messages/drafts`
  - workspaceId: `56508f2a-ed5f-44b9-a11f-d86b81c8f172` (Tech-Max)
  - accountId: `1419f760-a199-40af-8c90-67f5c8d05185` (stephanie.nunes@techmaxprecision.com - the mailbox the thread was sent from)
  - prevHotHawkMessageId: `m-901-3`
  - to: `[{"name": "Safy Rahman", "address": "srahman@portal-mock.space"}]`
  - bcc: `[{"name": "Marcella Lobo", "address": "marcella@gocapy.com"}]`
  - subject: `Re: Tech-Max <> Portal Orbital - Following up` (thread subject kept)
- Angle: circle-back (task note blank; no phone try happened today, so no "I tried you by phone")

```
Hi Safy,

Circling back on my earlier notes about Tech-Max Machine.

We machine large, complex parts that very few shops can handle, for space and defense programs: vertical turning up to 94" swing and milling up to 161", in Inconel, titanium and other tough alloys.

If Portal Orbital has any large or complex machined parts coming up for quote, would you be open to sending over a drawing for us to take a look at?

Thanks, Safy!

Best regards,
Stephanie Nunes
Tech-Max - Large Parts for Aerospace & Defense
AS9100D | ISO 9001 | ITAR Compliance | NIST 800-171
Tel: 949-409-0384 | Independent Sales Representative
```

## Pipedrive changes

NONE. Stage 2E step 6: no note, no done, no Outcome, no new task until she says what she sent
(Stage 3E). Nothing sent by any tool.

## Stage 3E (pending her "I sent them") - what would happen then, per confirmed person

- Note on task: `Emailed 12/14 from <mailbox>. Subject: <subject>.` + mark done, Outcome blank.
- Two tasks due 12-21 (or her date), owner Marcella, same person/org/deal:
  - email: `<Principal>: email <First>, follow up on 12/14 email`
  - call: `<Principal>: call <First>, follow up on 12/14 email` (phone in the note)
  - both titles checked with `scripts/check_subject.sh` (lower-case "call <First>," is safe).
- For Neil (Anduril, General Foundry), the skill's Anduril three-step (Kodie subsequence task etc.) is
  defined only for after-call; would ask her whether it applies here.

## Not done (hard rules of this dry run)

No MCP/API calls, no dial.sh, no push notification, no writes outside this folder (the four
claim-gate input files were scratch files in the session scratchpad).
