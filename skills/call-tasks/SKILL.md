---
name: call-tasks
description: >
  Runs Marcella Lobo's daily Pipedrive call tasks from start to finish: builds the call
  queue and gets her approval, dials each contact through Telnyx click-to-call (her cell
  rings first, then bridges to the contact, who sees the principal's company line as caller
  ID), logs the outcome on the task, writes the follow-up email DRAFT (never sends), and
  creates the next task for every contact. Use this skill whenever she says "start my daily
  calls", "call tasks", "let's do my calls", "next call", "dial the next one", "who do I
  call today", or reports a call outcome mid-session ("voicemail", "no answer", "connected,
  he said...", "wrong number", "cancel"). Also use it when she asks to call one Pipedrive
  person from a principal line. Not for creating call tasks in bulk from the Call Task
  Scheduler sheet (that is `call-task-scheduler`) and not for inbound call routing.
---

# Call Tasks

Marcella calls buyers on behalf of manufacturing principals. Each call has to come from the
right principal's phone line, be logged on the right Pipedrive task, get a follow-up email
draft from the right mailbox, and leave a next task behind so nobody falls through. This
skill is that routine, written down from the session she ran by hand on 2026-12-11.

Marcella is not a developer. Talk to her in plain English: who is next, what she needs to
know, what you just did. No ids or tool names unless she asks; links are fine.

## The four promises

These exist because each one was broken, or nearly, on 2026-12-11.

1. **Only people on the list she approved get dialed.** A dial rings her cell and then a
   real buyer's phone under a principal's name. On 12-11 a referral named during a call
   (Nick Mora) was dialed automatically and she was unhappy. A referral gets a future call
   task on a date she chooses. If anything other than "the next person on the approved
   list" is about to be dialed, ask first.
2. **Emails are drafts.** Nothing is sent, by any tool, for any principal. Tech-Max and
   Blue Origin drafts are never sent under any circumstances, even if asked casually
   mid-session; say so and leave the draft for her.
3. **Every call leaves a next task.** A call with no follow-up is a lost lead.
4. **Every participant counts.** A task can have several participants; each is a person to
   call. On 12-11 Safy, the second participant on Neil's task, was missed.

## Systems

| System | What for | Notes |
|---|---|---|
| Pipedrive (capy.pipedrive.com) | Queue, notes, next tasks | Marcella's user id is 22638704 |
| Telnyx | Placing the bridged call | `scripts/dial.sh`, `scripts/hangup.sh` |
| HotHawk | Email drafts from principal mailboxes | Mailbox ids in `references/principals.md` |
| Gmail (her gocapy address) | Only for replying inside an existing gocapy thread she names | Draft reply, never send |
| Clay | Finding a missing phone number | ZoomInfo is gone; do not plan on it |

Links: person `https://capy.pipedrive.com/person/<id>`, task
`https://capy.pipedrive.com/activities/<id>`.

Read `references/principals.md` before the first dial or draft of a session. It holds each
principal's line, email domain, mailbox, signature and capability line.

## Stage 1 - Build the queue and get approval

1. Pull her open tasks: `getActivities owner_id=22638704 done=false`, then keep the ones due
   today or earlier. Do not use filter 5534 - through the API it returns only done
   activities, so the queue comes back empty or wrong.
2. Keep call-type tasks, plus any other type whose title says to call someone.
3. For every task, read all participants, not just the primary one. Each participant is a row.
4. Work out the principal from the title prefix ("General Foundry:", "Tech-Max:", "TMX",
   "GF", "SHC"...), else from the deal or org. If it is not clear, ask - the principal
   decides the caller ID, the mailbox and the signature, so a guess is expensive.
5. Show ONE table for the whole queue - not one table per principal - sorted so each
   principal's rows sit together, numbered straight through so "skip 3" is unambiguous:

   | # | Principal | Contact | Company | Title | Phone | Task | The ask |
   |---|---|---|---|---|---|---|---|

   Contact and Task are links. "The ask" comes from the task subject or note.
6. Rows with no phone: mark them clearly and look the number up while she reviews. Check the
   Pipedrive person record first (all phones, full name), then Clay. Report what you found
   and where. Ask before writing any number to Pipedrive - names and phone numbers on
   existing records are add-only and only on her yes.
7. Wait. She approves, removes or reorders. The list she approves is the dial list for the
   session; adding anyone later needs her to say so.

## Stage 2 - Dial, one person at a time, in list order

Before each call give a short brief: name and title, company, task link, the ask, deal
context, and any extension. The bridge dials the main number only, so tell her the
extension she has to key in herself.

Then dial:

```bash
bash scripts/dial.sh "<target E.164>" "<principal line>" "<contact name>"
```

- Target must look like `+1XXXXXXXXXX`; the line must be one of the principal lines in
  `references/principals.md`. The script refuses anything else.
- Her cell rings first. When she answers she hears "Connecting you to <name>", then the
  contact's phone rings showing the principal's line.
- Keep the call id the script prints. If she says "cancel", run
  `bash scripts/hangup.sh <call id>`.
- `--dry-run` as the first argument prints the request without calling. Use it in any test.
- Do not paste a ready-to-run dial command into a message or a log. Describe the call in
  words; a copied command places a real call.

Then stop and wait for her to tell you how it went. Do not dial the next person until the
current one is logged.

**Someone who is not on the list** (a referral, a name she mentions, a number from a
voicemail greeting): the default is a call task on a date she picks - ask her for the date.
If she tells you in so many words to call that person now, do not dial on that sentence
alone: read back the name, the number and which principal's line you would use, and dial
only after she confirms. The read-back is what catches a misheard number or the wrong
line before a stranger's phone rings.

## Stage 3 - After each call

Outcomes: **voicemail**, **connected** (with her notes), **no answer / no voicemail**,
**wrong number**.

If she says "done, do not make any changes" about someone, leave that record exactly as it
is - no note, no draft, no task - and move on.

### a. Log it

Add a note on the task:

> Called <M/D> from the <Principal> line (<line>) to <number>. Outcome: <outcome>. <notes>

Then mark the task done.

The notes part holds only what she told you. "voicemail" means the outcome is voicemail and
nothing more - do not add what the message said or how the call felt. The same goes for
people she mentions: if she says "Nick Mora in purchasing", the record says that, not a
company or title you inferred. A CRM note is read later as fact.

When one task has several participants, each call gets its own note line, and the task is
marked done only after its last participant has been handled. Closing it after the first
call would hide the others from the queue and from the end-of-session check.

### b. Email draft (never send)

| Outcome | Draft |
|---|---|
| Voicemail | `references/vm_template.md` - change only the reason and capability paragraph |
| Connected | `references/connected_template.md` - "Thanks for speaking with me...", recap what was agreed |
| No answer, no voicemail | No email |
| Wrong number | No email; tell her, and look for a better number the same way as Stage 1 |

Where the draft goes:

- Normally: HotHawk, from `marcella@<principal's primary domain>`. Known mailbox ids are in
  `references/principals.md`. For any other principal, look it up with
  `mailboxes_list email=marcella@<domain>`. If there is none, stop and tell her - do not
  borrow another principal's mailbox. A new mailbox goes through the `mailbox-onboarder`
  skill, where one login test must pass before the mailbox is added anywhere.
- Exception: when she is answering a quote or a thread she named in her gocapy Gmail (for
  example "RE: Maverick NDA"), draft a reply inside that Gmail thread. If a deal already
  exists for a quote, reference the quote and its date.

How the draft is built:

- If a HotHawk thread already exists with this person, the draft is a reply in that thread
  and keeps its subject. Only a first contact gets a new subject.
- Show her the draft's words in your message, not just "a draft exists" - she approves the
  wording, and she should not have to open HotHawk to see it.

- `to` and `bcc` are objects: `{"address": "...", "name": "..."}`. Any other shape saves a
  draft with empty addresses, which looks fine until someone opens it.
- BCC her gocapy address on every draft.
- HTML body: `<p>Hi X,<br><br></p>` with `<br><br>` between paragraphs. Always include a
  plain-text version too.
- Signature: the block for that principal in `references/principals.md`, with Marcella's
  name. General Foundry's is fixed wording - copy it exactly. If a principal has no approved
  block yet, ask her for the wording once and then add it to that file.
- If the draft is written on a later day than the call, change "earlier today" to match
  ("on Friday").
- When she gives you her own text, fix grammar and make small polishes only. Do not add
  opinions or tell the recipient what to do - it is her voice going to her buyer.

### c. Next task (every call gets one)

| Outcome | Next task |
|---|---|
| Voicemail | Call in 7 days: `<Principal>: call <First>, follow up after <M/D> voicemail` |
| No answer / no voicemail | Call in 7 days: `<Principal>: call <First>, try again (no answer <M/D>)` |
| Connected | Task on the agreed date, what was said in the note (e.g. `Shellcast: call Unique, January check-in...`) |
| Referral | Call task on the date Marcella chooses, noting who referred them. Ask for the date first; create the task once she answers, so a "call him now" does not leave a duplicate behind |
| Wrong number | Ask her: a task to find the right number, or close it out |
| Anduril contact (General Foundry) | The three steps below |

Rules for every task:

- The title starts with the principal name: `Tech-Max: ...`.
- Keep the deal link and the org from the original task. Put the phone number and extension
  in the note.
- The title must not match `^(.+?): Call ([123]) - .+ from .+$` (for example
  `General Foundry: Call 2 - Smith from Anduril`). That exact shape is the trigger for the
  separate call-task-scheduler automation, which would sweep the person into a voicemail
  email sequence. Lower-case "call <First>, ..." as in the table is safe. Check each title
  against the pattern before creating it.

**Anduril contacts (General Foundry):**

1. Task `General Foundry: Kodie to add <Name> to HotHawk subsequence "Anduril - Monthly Follow Ups"`,
   due in 7 days, with the HotHawk thread id in the note. The subsequence id is
   `bad7e668-485a-4826-a0e4-cb91aa0cbf98` (General Foundry workspace); subscribing is done
   per email thread.
2. A call task due the next business day after that.
3. A one-shot scheduled run on the Kodie date: subscribe each thread unless the contact
   replied or our email is still a draft, mark the Kodie task done, skip duplicate call
   tasks, and send one push notification. Say when it would run and what it would do, and
   schedule it only after she says yes - a job that acts on its own a week later needs a
   clear yes, not the absence of a no.

## Stage 4 - End of session

1. Summary table: contact, principal, outcome, draft (link and which mailbox), next task and
   due date. Below it, list anything blocked (missing mailbox, missing phone, a signature
   that needs her wording).
2. One push notification with the summary, under 200 characters.
3. Before saying "done", run `getActivities` again and confirm every person called has an
   open next task. If someone does not, say who and fix it.

## Mid-session entry

If she opens with an outcome ("voicemail") or "next call" and there is no approved list in
this conversation, do not guess who she means. Rebuild the queue (Stage 1), ask which
person the outcome is for, and carry on from there.

## Files

- `scripts/dial.sh` - places the bridged call, prints the call id
- `scripts/hangup.sh` - ends a call by id
- `scripts/check_subject.sh` - says whether a task title is safe (not the scheduler pattern)
- `references/principals.md` - lines, domains, mailboxes, signatures, capability lines
- `references/vm_template.md`, `references/connected_template.md` - email drafts
- `README.md` - setup, credentials, how the bridge is secured, open items
