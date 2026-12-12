# Principals: line, mailbox, signature, capability line

One row per principal. The line is the caller ID the contact sees and the only `From` the
dial script accepts. None of these values is secret.

## Lines and mailboxes

| Principal | Title prefixes | Line | Primary email domain | HotHawk mailbox (marcella@...) |
|---|---|---|---|---|
| General Foundry | General Foundry, GF | +19495932822 | gen-foundry.com | `1d0af691-3d0a-4a59-90ea-54112366e2b2` |
| Shellcast | Shellcast, SHC | +19495932786 | shellcastfoundries.com | `64a5dcdf-ca2d-4287-9448-e926b37661ea` |
| Tech-Max | Tech-Max, TMX | +19494090384 | tech-maxmachine.com | `2076c39f-f4a6-4206-859d-116204f7b394` |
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

## Signatures

Line 1 is always `Marcella Lobo`. Use the block exactly as written. The files under
`shared-references/signatures/` are legacy (old shared phone numbers, merge tags) - do not
copy phone numbers from them.

### General Foundry (fixed wording, from Marcella 2026-12-11)

```
Marcella Lobo
General Foundry Service - "Custom Cast & Machined Aluminum Components"
ISO 9001:2015 Certified
Office: 949-593-2822 | Mobile: 949-524-5765
Since 1946, Celebrating Our "80th" Year of Service.
```

### Every other principal

No approved block yet. The first time a draft is needed, show Marcella a proposal built from
her name, the principal's name and its line (formatted `949-xxx-xxxx`), get her wording, and
add the approved block here under its own heading.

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
