Title: Add call-tasks skill (daily Pipedrive calls from the principal lines)

## What this adds

A new skill, `call-tasks`, that runs the daily Pipedrive call routine the way it was done by hand on Dec 11, 2026: build the call list and wait for approval, dial each person from the right principal line (the cell rings first, then bridges), log the outcome on the task, write the follow-up email as a draft, and leave a next task for every person.

## Rules built in

- Only people on the approved list are dialed. A referral becomes a call task on a chosen date; a "call him now" gets a read-back of name, number and line before any dial.
- Emails are drafts only. Tech-Max and Blue Origin drafts are never sent.
- Every participant on a task is called, and a shared task closes only after the last one.
- Task titles are checked so they can never match the call-task-scheduler trigger pattern.

## Phone bridge security change (NOT deployed)

`shared-references/phone/outbound-bridge.index.ts` is a new version of the outbound bridge with no secret in its source. It accepts a valid Telnyx request signature, or a token held only as a Supabase function secret. Telnyx documentation does not say whether this kind of request is signed, so the function logs which one arrived; one live test call settles it. Deploy steps are in `skills/call-tasks/README.md`. The token in the currently deployed version should be treated as burned once this is deployed.

The inbound `phone-lines` function is untouched. The README records that it still has a token and a Discord webhook typed into its source.

## Tested

- Dial script in dry-run mode: refuses a bad number, a line that is not one of the 11, and an empty name. No call was placed.
- Three mocked test cases, with and without the skill: 12 of 15 checks passed with the skill, 4 of 15 without. The misses were fixed in the skill or were checks that contradicted the skill; the cases were not re-run after those fixes.
- No real calls, Pipedrive tasks or email drafts were made.

## To confirm before merge

- General Foundry signature includes `Mobile: 949-524-5765`, which the mailbox-onboarder rule says should not appear in a signature. Used as given.
- Signatures and capability lines for every principal other than General Foundry still need wording.
- Patriot Forge = aeroforging.com and Harvey Vogel = metalstampingmfg.com are matched by name only.
- This branch is based on `feature/bottom-shelf-split`, because `main` is far behind it.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
