# Principals: line, mailbox, signature, capability line

One row per principal. The line is the caller ID the contact sees and the only `From` the
dial script accepts. None of these values is secret.

## Lines and mailboxes

| Principal | Title prefixes | Line | Primary email domain | HotHawk mailbox (marcella@...) |
|---|---|---|---|---|
| General Foundry | General Foundry, GF | +19495932822 | gen-foundry.com | `1d0af691-3d0a-4a59-90ea-54112366e2b2` |
| Shellcast | Shellcast, SHC | +19495932786 | shellcastfoundries.com | `64a5dcdf-ca2d-4287-9448-e926b37661ea` |
| Tech-Max | Tech-Max, TMX | +19494090384 | tech-maxmachine.com | `2076c39f-f4a6-4206-859d-116204f7b394` |
| Tech-Max (2nd) | - | - | techmaxmfg.com | `e712e9cf-0cb0-4f71-840f-795a425bd54b` (TMX workspace; used for the 12-15 Rich Mata and Lora Poston drafts - Rich's Saronic RFQ thread lives on this mailbox) |
| L&P Machining | L&P, LNP | +19495932811 | lnp-machining.com | look up |
| Patriot Forge | Patriot, PF | +19495932145 | aeroforging.com (confirm on first use) | look up |
| VRC | VRC | +19494090482 | vrc-eng.com | look up |
| Alpha Grainger | Alpha Grainger, AG | +19493126568 | agmi-mfg.com | look up |
| Franklin | Franklin | +19495932774 | franklincasting.com | look up |
| Harvey Vogel | Harvey Vogel, HV | +19495932799 | metalstampingmfg.com (confirm on first use) | look up |
| A.T. Wall | A.T. Wall, ATW | +19495932812 | atwallprecision.com | look up |
| Workplace | Workplace, Workplace Modular | +19495461242 | goworkstations.com | look up |

"Look up" = `mailboxes_list email=marcella@<domain>` in HotHawk. When it returns a mailbox,
use it and add its id to this table. When it returns nothing, stop and tell Marcella; a new
mailbox goes through the `mailbox-onboarder` skill (one login test must pass first). Never
draft from another principal's mailbox.

Two domains from Marcella's list are not tied to a line here: `mega-techaq.com` (Megatech)
and `metalproductsamp.com`. Neither has its own Telnyx line in the bridge, so a call task
for them cannot be dialed from a principal line - ask Marcella what to do.

The two rows marked "confirm on first use" are matched by name only. Confirm the pairing
with Marcella the first time, then remove the marker.

## Workspaces, rep mailboxes, Gmail labels (for "Where a draft goes")

| Principal | HotHawk workspace | Rep mailbox for email-only drafts | Gmail label (besides `1. Funnel/New-Deal`) |
|---|---|---|---|
| General Foundry | `9e14ce45-dca8-4c46-b30a-c17652222d2d` | Luciana Reis - lucianar@genfoundryco.com `a9446d01-76f4-4dce-8d8c-078b32582669` | `2. Capy/General Foundry` |
| Tech-Max | `56508f2a-ed5f-44b9-a11f-d86b81c8f172` | Stephanie Nunes - stephanie.nunes@techmaxprecision.com `1419f760-a199-40af-8c90-67f5c8d05185` | `2. Capy/TMX` |
| Shellcast | `7e286994-b107-472a-8fd7-65bca6ec550d` | Luiza Campos - luiza@shellcastcastings.com `5a1d8885-b113-4d8a-968d-fd8ed29c9d2b` | `2. Capy/Shellcast` |
| Harvey Vogel | look up | look up | `2. Capy/Harvey Vogel` |
| Patriot Forge | look up | look up | `2. Capy/Patriot` |
| VRC | look up | look up | `2. Capy/VRC` |
| L&P Machining | look up | look up | `2. Capy/LNP` |
| A.T. Wall | look up | look up | `2. Capy/ATW` |
| Others | look up | look up | none - New-Deal only |

The three rep mailboxes are the ones used on 2026-12-14. Each rep has many mailboxes; a
reply in an existing thread goes from the mailbox that thread was sent from. For a new
email, any CONNECTED mailbox of that rep in the workspace works (`GET /v1/mailboxes
?workspaceId=`, check `currentConnectionStatus`); prefer the one listed here. Workspace ids:
`workspaces_list`. Add what you look up to this table.

## Signatures

Marcella's own signatures (drafts from her marcella@ mailboxes) live in ONE place:
`go-capy-outreach/shared-references/marcella-signatures.md` in the outreach repo, copied
word for word. Tech-Max, General Foundry and Franklin are on file; Shellcast is not yet. Do
not keep copies here - they drift. A principal not in that file: ask her for the wording
once and add it there. The files under `shared-references/signatures/` are legacy (old
shared phone numbers, merge tags) - do not copy phone numbers from them.

Rep signatures (email-only drafts from a rep mailbox): the source is Marcella's Google Doc
"Signatures BDRS - with media"
(https://docs.google.com/document/d/1i2BTLSg6lGezm2Rd7_RvZcjZHInfbewo1Nuvmp8JjJ0), TOP table
only - everything under "OLD VERSION DO NOT USE" has old phone numbers. Read it with the
Drive connector before the first rep draft of a session, and copy the block for that
principal (one line per element). The General Foundry block there says "70+ years"; the
claim rules want "Since 1946" for General Foundry, so use "Since 1946" in that line and
tell her. The three blocks used on 2026-12-14 (General Foundry, Tech-Max, Shellcast) were:

```
Best regards,
Luciana Reis
General Foundry
Aluminum Castings - Since 1946 | ISO 9001 | ITAR
M: 949-593-2822 | Independent Sales Representative
```

```
Best regards,
Stephanie Nunes
Tech-Max - Large Parts for Aerospace & Defense
AS9100D | ISO 9001 | ITAR Compliance | NIST 800-171
Tel: 949-409-0384 | Independent Sales Representative
```

```
Best regards,
Luiza Campos
Shellcast Foundries
Aluminum Investment Castings for Aerospace & Defense Since 1971
Independent Sales Representative
P: 949-593-2786
```

Rep names from the doc: LNP = Sofia Alvarez, Harvey Vogel = Julia Brooks, Patriot = Juliana
Matos, ATW = Karine Diaz, Franklin = Camila Andrade, Alpha Grainger = Diana Brunel, VRC =
Larissa Tavares. If the doc and the rep's last sent message disagree, use the doc and tell her.

## Capability lines (the second sentence of the voicemail email)

| Principal | Capability line | Ask ("any immediate need for ...") |
|---|---|---|
| General Foundry | With six unique casting processes and in-house engineering services, we are well positioned to support new turnkey castings. | castings |
| Tech-Max | needs her wording | large machined parts |
| All others | needs her wording | ask her |

Only General Foundry's line is approved. For the rest, take the facts from the principal's
client profile in the outreach repo (`go-capy-outreach/shared-references/clients/<slug>.md`),
propose one sentence, and add it here once she approves it. Do not invent a certification,
process or number.
