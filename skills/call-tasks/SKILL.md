---
name: kodie-duet
description: >
  Kodie Duet (renamed from "call-tasks" 2026-12-15; the folder is still call-tasks). Runs Marcella Lobo's daily Pipedrive tasks from start to finish - ALL her open tasks due
  today or overdue, calls AND emails AND everything else, in one session: builds one queue
  and gets her approval, dials the calls first (East Coast first, West Coast last) through
  Telnyx click-to-call (her cell rings first, then bridges to the contact, who sees the
  principal's company line as caller ID), logs the outcome + Outcome field on the task, then
  writes every email DRAFT (never sends) using what the calls taught, then walks her through
  the other tasks (meetings, deadlines, to-dos) for a ruling each, and creates the next task
  for every contact. Use this skill whenever she says "Kodie Duet", "start Kodie Duet",
  "let's do Kodie Duet", "start my daily tasks", "my tasks",
  "let's do my tasks", "start my daily calls", "call tasks", "let's do my calls", "next
  call", "dial the next one", "who do I call today", or reports a call outcome mid-session ("voicemail", "no answer", "connected,
  he said...", "wrong number", "cancel"). Also use it when she asks to call one Pipedrive
  person from a principal line. ALSO the email-only run: "run the call tasks but just write
  drafts", "email my call tasks", "draft emails for today's tasks" - same queue, one email
  draft per person instead of a dial (reply in her Gmail deal thread or the same principal's
  HotHawk thread when one exists) - and its close-out when she says "I sent them" / "all
  emails sent". Not for creating call tasks in bulk from the Call Task
  Scheduler sheet (that is `call-task-scheduler`) and not for inbound call routing.
---

# Kodie Duet

(Formerly "Call Tasks". The skill lives in the `skills/call-tasks/` folder; scripts, evals
and the bridge docs still use that path.)

Marcella calls buyers on behalf of manufacturing principals. Each call has to come from the
right principal's phone line, be logged on the right Pipedrive task, get a follow-up email
draft from the right mailbox, and leave a next task behind so nobody falls through. This
skill is that routine, written down from the session she ran by hand on 2026-12-11.

It has two modes, chosen by how she asks:

- **Full run** (default - "start my daily tasks", "my tasks", "start my daily calls", "call
  tasks"; Marcella 2026-12-15): every open task of hers due today or overdue, whatever its
  type, in ONE session and ONE approved list:
  Stage 1 -> calls (Stages 2 + 3, East Coast first) -> emails (Stage 2E, written AFTER the
  calls, because who picked up changes what the email says) -> other tasks (Stage 5) ->
  Stage 4 summary -> later, when she says what she sent, Stage 3E.
  Every call that reaches a voicemail or a person gets a draft afterwards.
- **Email-only mode** ("just write drafts", "email my call tasks"; first run 2026-12-14):
  Stage 1 -> Stage 2E -> she sends from HotHawk / Gmail herself -> Stage 3E. Nobody is
  dialed and no task is touched until she says what she sent.

Both modes use the same rules for where a draft goes ("Where a draft goes", below).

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
| Gmail (her gocapy address) | Replying inside an existing deal thread (labels `1. Funnel/New-Deal` and `2. Capy/<principal>`), or a thread she names | Draft reply, never send |
| Clay | Finding a missing phone number | ZoomInfo is gone; do not plan on it |

Links: person `https://capy.pipedrive.com/person/<id>`, task
`https://capy.pipedrive.com/activities/<id>`.

Read `references/principals.md` before the first dial or draft of a session. It holds each
principal's line, email domain, mailbox, signature and capability line.

## Pipedrive task types

Read from Pipedrive's activity types on 2026-12-15 (active ones, in the order of the toolbar
she sees when she makes a task). Re-read `/activityTypes` if a type is refused.

| Toolbar icon | Type (key) | Group in the queue |
|---|---|---|
| inbox | Email (`email`) | Emails |
| phone | Call (`call`) | Calls |
| speech bubble | Reply (`reply`) | Emails |
| people | Meeting (`meeting`) | Other |
| phone with arrow | Call logged (`call_logged`) | Calls |
| loop | Follow-Up (`follow_up`) | by title (call / email), else Other |
| address book | Voicemail (`voicemail`) | Calls |
| bell | Unanswered Call (`unanswered_call`) | Calls |
| flag | Deadline (`deadline`) | Other |
| brush | Email sent (`email_sent`) | Emails |
| inbox | Positive Reply (`positive_reply4`) | Emails |
| clock | Task (`task`) | by title, else Other |
| inbox | Negative Reply (`negative_reply2`) | Emails |
| inbox | Email Opened (`email_opened3`) | Emails |
| clock | Reply Task (`reply_task1`) | Emails |

Tasks this skill CREATES use only `call` (a call) or `email` (an email) - never another type.
Exception: her own to-dos (below) use type `task`.

**Her own to-dos go on HER person record** (Marcella 2026-12-18). When she asks for a task that
is not for a buyer, person or deal - a future activity for herself to do something for a
principal or for Capy ("start warm-up for Workplace", "finish the Intel doc") - create it as
type `task`, owner 22638704, with the person "Marcella Lobo (My Tasks)"
(https://capy.pipedrive.com/person/102446, person id 102446) as the primary participant.
Title starts with the principal, or `Capy:` for Capy's own work. No org and no deal unless she
names one. The time-off rule applies (`references/time-off.md`).

**Gmail label `1. Funnel/My Tasks` = email-to-task** (Marcella 2026-12-18). Every thread with
that label is a to-do for her: read it and create ONE task per thread on person 102446 as
above, with the email's gist and any link in the note. Check her open tasks on 102446 first
and skip a thread that already has one (the label stays on the thread). Due date = the date
she gives or that the email states ("before vacation" = her last workday before it); when
there is none, ask, or use the next workday and say so. A label hit that is really about a
buyer (e.g. a forwarded positive reply from a prospect) is NOT her own to-do: show it to her
and ask before creating anything.

**Email tasks: it all depends on the phone number** (Marcella 2026-12-15; many tasks were
handed to her as type Email, e.g. "approach for GF" / "reapproach for GF"). Calling before
emailing is her preferred workflow, and "a call is always followed by an email":

- Person HAS a phone -> the queue table asks "call first?" on that row.
- No phone -> the background lookup in Stage 1 step 6; a number found -> "call first?";
  none -> the row stays email only.
- She says call -> create a NEW task, type `call`, due today, same person / org / deal,
  title `<Principal>: call <First>, <the ask>` (check it with `scripts/check_subject.sh`).
  The EMAIL TASK STAYS OPEN - the email still has to go. The call row joins Calls in
  time-zone order; the rest is "One person, call + email task" in Stage 3.

## Stage 1 - Build the queue and get approval

0. **FIRST STEP, before anything else: show her EVERY task on her list** (Marcella 2026-12-16:
   "show me every task on my list before we get started - that should be the first step").
   Right after the pull in step 1, and before any phone lookup, Gmail search, ruling or dial,
   post one plain numbered list of ALL her open tasks due today or overdue - every one, none
   filtered out, none merged: task link, person, company, due, what the task says. Say how
   many more are due later. ALWAYS this exact table, every time, never a different layout
   (Marcella 2026-12-16 "why are you changing formats?"): opening line "Here is every open
   task due today or earlier. There are N, plus M more due later." then columns
   `# | Task | Person | Company | Due | What it says` - Task = the type word (call / email)
   linked to the task; Person linked to the person page; Due = "today" or "overdue N days";
   What it says = the task subject, plus a short italic status note when there is one;
   rows grouped by company (same company together), Blue Origin first. Only then build the detailed queue (steps 2-7). Re-show the
   current full list whenever she asks or a session resumes, and never start dialing from a
   list she has not seen in this session.
1. Pull her open tasks: `getActivities owner_id=22638704 done=false`, then keep the ones due
   today or earlier. Do not use filter 5534 - through the API it returns only done
   activities, so the queue comes back empty or wrong.
2. Full run: keep EVERY task (any type) and sort each into one of three groups:
   - **Calls** - call-type tasks, plus any other type whose title says to call someone.
   - **Emails** - email-type tasks, plus any other type whose title says to email someone.
   - **Other** - everything else (meetings, deadlines, to-dos, "Kodie to ..." tasks).
   Email-only mode: Calls and Emails both become email rows; Other is listed at the end only.
3. For every task, read all participants, not just the primary one. Each participant is a row.
   **Same person in Calls AND Emails** (Marcella 2026-12-15): no "call first?" needed - the
   call task already exists. Call first; the email row waits for the outcome
   ("One person, call + email task" in Stage 3).
3b. **Call order = East Coast first** (Marcella 2026-12-15: she is on Pacific time and East
   Coast offices close first - "Witiney is in Florida, it's 2pm, call her first"). Work out
   each call row's time zone from the org's address state, else the person's address, else
   the phone's area code. Order: Eastern -> Central -> Mountain -> Pacific (Alaska / Hawaii
   after Pacific), then by principal inside each zone. Unknown zone goes last, marked `?`
   so she can move it. Add a `Local time` column (their clock now).
3c. **Business-hours check before every call** (Marcella 2026-12-15: "check the person's state
   before calling to see if they are even working, and if they are outside trade hours move
   the task to the next day"). Business hours = Monday-Friday, 8:00 to 17:00 in THEIR time
   zone. Check when the queue is built AND again right before each dial (a long session
   crosses 5pm on the East Coast). Outside hours -> do not dial; move the task's due date to
   their next business day (Friday evening -> Monday) and tell her in one line. For a
   handed-over email task whose person she would call first, move that email task too, so
   the call still comes before the email. Unknown time zone -> ask her before dialing.
   Get their clock with PowerShell
   (`[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'Eastern Standard Time')`,
   'Central / Mountain / US Mountain (Arizona) / Pacific Standard Time'). The Git Bash
   `TZ=America/New_York date` trick prints UTC on this laptop - never trust it.
   Her word beats the record: big companies list HQ (Witiney Ruiz at Blue Origin shows
   Kent, WA and a 253 main line, but she sits in Florida). When she says where someone is,
   use it and offer to add it to the person's notes.
4. Work out the principal from the title prefix ("General Foundry:", "Tech-Max:", "TMX",
   "GF", "SHC"...), else from the deal or org. If it is not clear, ask - the principal
   decides the caller ID, the mailbox and the signature, so a guess is expensive.
5. Show ONE table for the whole queue - not one table per principal - in three sections in
   this order: Calls (in the 3b time-zone order), Emails (each principal's rows together),
   Other. Numbered straight through so "skip 3" is unambiguous:

   | # | Type | Principal | Contact | Company | Local time | Phone | Task | Due | The ask | Draft goes to |
   |---|---|---|---|---|---|---|---|---|---|---|

   `Due` shows overdue ones plainly ("overdue 3 days"). Other rows only need #, Type,
   Task, Due and what the task says.

   Contact and Task are links. "The ask" comes from the task subject or note. "Draft goes
   to" is worked out now, with the lookups in "Where a draft goes": `Gmail: <thread subject>`,
   `HotHawk reply: <thread subject>` or `HotHawk new`, plus the sender (her mailbox or the
   rep's). In email-only mode the Phone column may be blank; a missing phone is not a blocker
   there, but a missing EMAIL is - mark it, check every email on the person record, and
   tell her (find-phone finds phones only).
6. **Rows with no phone: look it up in the background** (Marcella 2026-12-15, any group -
   Calls, Emails). First check the Pipedrive person record (all phones). Still none -> run
   the outreach repo's find-phone script in the background (`run_in_background`) while
   she reviews the table, never in front of her:

   ```
   python go-capy-outreach/skills/find-phone/scripts/find_phone.py --recheck --asked-by "Marcella (daily tasks)" --person-id <id> --person-id <id> ...
   ```

   `--recheck` = always try, even if the person was looked up in the last 90 days (Marcella
   2026-12-15: "for just the call tasks - there should be no rule - always try the phone
   lookup"). Only this run uses it.

   - At most 10 people per run (the script refuses more); split bigger lists.
   - A task with no participant (e.g. "TMX: Call Ismael and Lora") -> first `searchPersons`
     by first name INSIDE the task's org (`organization_id`), then pass `--person-id`. The
     free-text `--person "Lora at Relativity Space"` missed Lora Poston on 12-15 while the
     org search found her at once. `PICK ONE` -> show her the matches; never guess. When she
     says to split such a task, create one call task per person and close the shared one
     with a note naming the two new tasks.
   - It looks in Clay first, then FullEnrich for whoever Clay missed (Marcella 2026-12-16), then Icypeas, and ADDS a
     found mobile to the person live (never changes or removes a number), and costs 10
     (FullEnrich) / about 11 (Clay) / 20 (Icypeas) credits per number found - a person with no number is tried again on every daily run.
   - Update the table when it finishes: `ADDED` -> phone filled in + "call first?";
     `NOT FOUND` -> "no phone found", email only; `COULD NOT CHECK` ->
     say so. Never type a number into Pipedrive by hand.
   This is the one sanctioned list use of find-phone: people on HER OWN open tasks due today
   or overdue. Never point it at any other list, file or scheduled job.
7. Full run: wait. She approves, removes or reorders (e.g. "call Witiney first") - once, for
   calls, emails and other tasks together. The Calls she approves are the dial list for the
   session; adding anyone later needs her to say so.
   Email-only mode: drafts are not dials, so do not wait for approval and do not show this
   table - she sees ONE table, the summary at the end of Stage 2E. Leave out anyone she
   excluded in her ask, matching names loosely ("Witney" = "Witiney"); if an exclusion could
   be two people, ask. Then go straight to Stage 2E.

## Where a draft goes (both modes)

**Blue Origin = always her Gmail** (Marcella 2026-12-15: "anything blue origin is via email
and there will be an email about the associated deal in my inbox"). Every Blue Origin draft
- email task or after a call - is a Gmail reply draft inside the deal's thread in her inbox
(search by the contact's address, the deal title or quote number). Never HotHawk for Blue
Origin. No thread found -> stop and ask her which email it is; never start a new one. As
always, Blue Origin drafts are never sent by Kodie.

Decide in this order, per person. Stop at the first hit.

0. **The thread on file wins** (Marcella 2026-12-16: recurring follow-ups must stay in ONE
   conversation). If the task note has a `Thread:` line (written by Stage 3E, see "Thread on
   file" below), reply in THAT thread from the mailbox on its `Mailbox:` line. Check it first:
   read the thread (`get_thread` for Gmail, `threads_messages_get` for HotHawk); it must
   include this person's address and, for HotHawk, sit in this principal's workspace. If the
   check fails (thread gone, other person, other principal), fall back to steps 1-3 and say so
   in the "check before sending" notes. A thread she names in the request still beats it.
   Blue Origin: a `Thread:` line pointing at her Gmail counts as the deal thread.
   **ASTRANIS = GMAIL TOO (Marcella 2026-12-16: "use gocapy email for Astranis emails").** Same handling as Anduril below.
   **ANDURIL = GMAIL, ALWAYS (Marcella 2026-12-16).** Every email to an Anduril contact, any
   principal (General Foundry first), is a draft in HER gocapy Gmail (marcella@gocapy.com),
   never HotHawk and never a `marcella@<principal domain>` mailbox: Anduril's supplier system
   has her under gocapy.com, and on 12-16 Ward Combs would not send an RFQ package to her
   gen-foundry address because the domain did not match. Reply in an existing Gmail thread
   with that person when there is one, else a new Gmail draft. `includeSignature: true` adds
   NOTHING (no default Gmail signature is set) - write her SAVED Gmail signature template for
   that principal into the HTML yourself (see "Signatures" below).
   An old HotHawk `Thread:` line on an Anduril task is ignored for this reason (say so in the
   "check before sending" notes). Steps 1-3 below are for everyone else.
1. **The task has a Pipedrive deal -> look in her Gmail first.** Search her gocapy Gmail
   (`search_threads`) for the contact's email address(es) under the label
   `1. Funnel/New-Deal` OR the principal's `2. Capy/<label>` label (label per principal in
   `references/principals.md`), e.g. `from:x@acme.com OR to:x@acme.com
   (label:"1. Funnel/New-Deal" OR label:"2. Capy/TMX")`. Found -> the draft is a Gmail reply
   draft inside the newest such thread (`create_draft` with that thread), from her gocapy
   address, keeping the thread's subject. If the deal is a quote, name the quote and its
   date. Tech-Max deal follow-ups usually land here. A Gmail draft is signed with HER
   signature for that principal (`marcella-signatures.md`) and needs no BCC. This rule wins
   even when she says "on HotHawk" - mention in the summary that it went to Gmail.
2. **A HotHawk thread with this person in the SAME principal's workspace.**
   `GET /v1/threads/search?email=<address>&workspaceId=<principal workspace>`. A thread from
   another principal's campaign never counts - a General Foundry note must not land in a
   Shellcast or ATW thread (list such threads in the "check before sending" notes; she may
   want to know). Found -> reply in it: `prevHotHawkMessageId` = the newest
   message, keep its subject ("Re: ..."), and send from the mailbox that thread was sent
   from (unless the Anduril rule below says otherwise).
3. **Otherwise a new HotHawk email** in the principal's workspace, with a short plain
   subject.

**Sender (HotHawk):**

| Situation | Mailbox | Signature |
|---|---|---|
| After a call (voicemail / connected template) | `marcella@<principal domain>` | Hers |
| Email task (full run or email-only mode) | The mailbox the LAST email went from, when the task note names it (Stage 3E follow-ups do); otherwise the principal's rep (Stephanie for Tech-Max, Luciana for General Foundry, Luiza for Shellcast...) | That mailbox's owner's |
| Anyone at Astranis, either mode (Marcella 2026-12-16: "use gocapy email for Astranis emails") | Same as Anduril: her gocapy Gmail (marcella@gocapy.com), never HotHawk; reply in the existing Gmail thread (Jon's "Tech-Max Machine - Gen 2 Panel Machine Shop Introduction" chain) when there is one | Her Gmail signature |
| Anyone at Anduril, either mode | NOT HotHawk: her gocapy Gmail (marcella@gocapy.com), see "ANDURIL = GMAIL" above (2026-12-16; was `marcella@<principal domain>`) | Her Gmail signature |

**Signatures** (Marcella 2026-12-16: "use the saved gmail signatures"). Every draft ends with
a real signature - never stop at "Best regards,". Where to find it, in this order:
1. **Gmail drafts (gocapy):** her saved Gmail template for that principal. The connector
   cannot read Gmail signature settings, so copy it from one of her SENT gocapy emails for
   that principal (`search_threads` `in:sent "Proudly representing"` + the principal name, then
   `get_message` FULL_CONTENT). Tech-Max: "Marcella Lobo | Independent Sales Agent" / "D:
   949-524-5765 | M: 224-727-9327" / "Proudly representing:" + Tech-Max logo (sent msg
   1a267973a42d1e0e, image.png). Capy: msg 1a280fe933c059ff ("VP, Business Development and
   Operations"). The logo must be an INLINE attachment (`cid:att0`) on `create_draft`;
   `update_draft` cannot attach by file reference, so to add a signature to an existing draft
   create a new one and delete the old. Phone numbers as plain text (Gmail turns tel: links
   into javascript:void).
2. **Her HotHawk marcella@ mailboxes:** `go-capy-outreach/shared-references/marcella-signatures.md`
   (outreach repo), copied word for word.
3. **Rep / BDR mailboxes, or when 1-2 have nothing:** the Google Doc "Signatures BDRS - with
   media" (Drive id `1i2BTLSg6lGezm2Rd7_RvZcjZHInfbewo1Nuvmp8JjJ0`, `read_file_content`):
   one row per principal (LNP Sofia Alvarez, Harvey Vogel Julia Brooks, General Foundry
   Luciana Reis, Tech-Max Stephanie Nunes, Patriot Juliana Matos, ATW Karine Diaz, Shellcast
   Luiza Campos, Franklin Camila Andrade, Alpha Grainger Diana Brunel, VRC Larissa Tavares).
   Use only the TOP table; the table under "OLD VERSION DO NOT USE" is retired.
Still nothing -> end with "Marcella Lobo" and the principal name and tell her it is missing -
never invent one. Rep mailboxes per principal are in `references/principals.md`.

A HotHawk draft's sender cannot be changed. If she asks for a different sender, delete the
draft and recreate it from the right mailbox; if the delete fails, leave both and tell her
(she may already have edited or sent it).

### Thread on file (Marcella 2026-12-16)

Every email that goes out leaves its thread on the person's tasks, so a follow-up that
comes back every few weeks replies in the SAME conversation instead of guessing the newest
one. Two lines, exactly this shape, at the end of the task note:

```
Thread: gmail <threadId>      (or: hothawk <threadId> ws <workspaceId>, or: unknown)
Mailbox: <the address the last email went from>
```

- Written by Stage 3E on the closed task AND on the touch-base task (call or email type).
- Copied forward, unchanged, onto every task made from a task that has them: the email task
  created after a call (Stage 3b), a connected call's agreed-date task (3c), a referral or
  wrong-number follow-up, a "move to <date>" re-create. A task note that already has them is
  never stripped of them.
- Read first by "Where a draft goes" step 0. A newer thread replaces the lines only when
  Stage 3E confirms an email actually went in it.
- `Thread: unknown` means search as usual (steps 1-3).

## Stage 2 - Dial, one person at a time, in list order

Before each call give a short brief: name and title, company, task link, the ask, deal
context, and any extension. The bridge dials the main number only, so tell her the
extension she has to key in herself.

**The person's Pipedrive link comes BEFORE the dial** (Marcella 2026-12-15: a call rang
before she had the person page open and "it freaked me out"). Write the brief - with the
person link `https://capy.pipedrive.com/person/<id>` on its first line - as a message to her
FIRST, and only then run `dial.sh`. Never dial in the same step as, or ahead of, the brief.

**The brief ENDS THE TURN** (Marcella 2026-12-16, after Witiney rang before the brief showed:
"never call me without sharing the pipedrive page of the person you are calling"). Text
written in the same turn as the `dial.sh` call is NOT on her screen when her phone rings - the
`sleep 15` did not fix it. So: send the brief with the person link, end the turn, and run
`dial.sh` only in the NEXT turn, after she says go / call / dial. This applies to every dial,
including the first one of the session, a direct-line -> mobile second try, and a redial.

**A quote to review = 15 seconds before the dial** (Marcella 2026-12-15: "give me 15
seconds before calling so I can get the quote open on my end"). When the call is about a
quote (the deal is at the quoted stage, or the task / deal names a quote, event or RFQ),
the brief names the quote, says "dialing in 15 seconds", and the dial waits 15 seconds
(`sleep 15` before `dial.sh`). This applies to redials too.

**Several numbers: direct line first, then mobile** (Marcella 2026-12-15, tried on Lisett
Torres). When a person has a direct line and a mobile (and maybe a main line with an
extension), dial the DIRECT line first. No pickup -> say so and dial the MOBILE next (her
earlier OK covers this second dial; same person, same principal line). Never dial a number
marked "old". The main line + extension is last and only on her word, since the bridge
cannot key the extension. Log every number tried in the one note line.

**Tech-Max only: name the past business** (Marcella 2026-12-15). Before a Tech-Max call
or email, look the company up on the "Account Planning" tab of the "TMX 2027 Plan" sheet
(`1IoIQn4v0H0qdEFCrdRk3c7k2FPxv2NG546IGpQJpiNI`, tab gid 2040558575; key = Org PD ID).
If it is there with closed-won business (Last Order / All Time Closed Won), the brief says
so and the voicemail and email mention it ("Tech-Max has worked with <Company> before").
Lost or quoted only means mention that Tech-Max has quoted for them before. Also honor the
sheet's "Talk to Jon Before Calling Account" column: when it says to check with Jon, put that
in the brief and dial only on her OK. Never use this list for any other principal.
Named facts she gave (use these words):
- Relativity Space (org 12165): "Tech-Max received our first order from Relativity in
  December, working with Kyle Dalton" (Staff Global Supply Manager, Vehicle Structures),
  and we are looking for other Relativity programs that need large machined parts.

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

Then stop and wait for her to tell you how it went. Do not dial the next person until her
outcome for the current one is RECORDED in the running outcome list (below) - record first,
then brief, then dial (12-15: Nick was dialed seconds before Rahul's outcome was written).

**HOLD ALL WRITES UNTIL THE CALLS ARE DONE (Marcella 2026-12-16: "hold everything until I
finish all calls --- add that as a rule for moving forward").** During the call block, an
outcome is only recorded - one line per person in a running list in the chat AND in the
session file `state/outcomes-<YYYY-MM-DD>.md` (so it survives a context reset): person, task
ids, outcome, her notes, what to draft, next-task date. Write NOTHING to Pipedrive or Gmail
between calls: no task closed, no Outcome field, no note, no draft, no next task. When she
says the calls are done (or "log everything" / "now the emails"), run Stage 3 for every
person in one pass, in list order, then show one summary. Exceptions (do these right away):
a change she asks for in so many words ("move this task to tomorrow", "delete that task",
"add a task for ..."), and a mid-session wrong-number second try. Never mix the two styles
in one session.

**She missed it / "try again" / "call him":** a redial of the SAME person on the same line.
Run `hangup.sh` on the old call id first (a "Call has already ended" 90018 reply is harmless),
then dial again. One line with the person link is enough as the brief; the 15-second wait
still applies to a quote call. A missed first ring is not an outcome - log nothing until she
reports one.

**A dial blocked by the permission checker** (auto mode stopped `dial.sh` twice on 12-15):
tell her in one line that the call needs her one-time OK, and once she grants it retry the
exact same command - do not reword it or dial a different way.

**Someone who is not on the list** (a referral, a name she mentions, a number from a
voicemail greeting): the default is a call task on a date she picks - ask her for the date.
If she tells you in so many words to call that person now, do not dial on that sentence
alone: read back the name, the number and which principal's line you would use, and dial
only after she confirms. The read-back is what catches a misheard number or the wrong
line before a stranger's phone rings.

## Stage 3 - After ALL the calls (batch; see "HOLD ALL WRITES" in Stage 2)

Outcomes: **voicemail**, **connected** (with her notes), **no answer / no voicemail**,
**wrong number**.

If she says "done, do not make any changes" about someone, leave that record exactly as it
is - no note, no draft, no task - and move on.

### a. Log it

Add a note on the task:

> Called <M/D> from the <Principal> line (<line>) to <number>. Outcome: <outcome>. <notes>

Then mark the task done AND set Pipedrive's **Outcome** field, in the same
`updateActivity` call (`done: true` plus `outcome: <id>`). The note alone is not enough: the
Outcome field is what shows the badge on the task ("LEFT VOICEMAIL") and what Pipedrive's
reports and filters count. Marcella set it by hand on 12-14 after the skill left it blank.

| Her outcome | Outcome field |
|---|---|
| Voicemail | 201 Left voicemail |
| Connected | 200 Connected |
| No answer / no voicemail | 202 No answer |
| Wrong number | leave blank (no matching option; the note says it) |

Option ids read from Pipedrive's activity fields on 2026-12-14 (also there: 203 Completed,
204 Rescheduled, 205 No show, 206 Cancelled - not used here). If a set is refused, re-read
the options from the activity fields instead of guessing an id.

The notes part holds only what she told you. "voicemail" means the outcome is voicemail and
nothing more - do not add what the message said or how the call felt. The same goes for
people she mentions: if she says "Nick Mora in purchasing", the record says that, not a
company or title you inferred. A CRM note is read later as fact.

When one task has several participants, each call gets its own note line, and the task is
marked done only after its last participant has been handled. Closing it after the first
call would hide the others from the queue and from the end-of-session check. The task has
one Outcome field, so set it when the task is closed, from the best result across its
participants (connected, then voicemail, then no answer); each person's own outcome stays
in their note line. "Done, do not make any changes" means no Outcome either.

### b. Email draft (never send)

| Outcome | Draft |
|---|---|
| Voicemail | `references/vm_template.md` - change only the reason and capability paragraph |
| Connected | `references/connected_template.md` - "Thanks for speaking with me...", recap what was agreed |
| No answer, no voicemail | An email too (Marcella 2026-12-15: "a call is always followed by an email") - the Stage 2E shapes, may say "I tried you by phone today" |
| Wrong number | No email; tell her, and look for a better number the same way as Stage 1 |

Where the draft goes: follow "Where a draft goes" above (Gmail deal thread first, then a
same-principal HotHawk thread, then a new HotHawk email), from `marcella@<principal's
primary domain>`. Known mailbox ids are in `references/principals.md`. For any other
principal, look it up with `mailboxes_list email=marcella@<domain>`. If there is none, stop
and tell her - do not borrow another principal's mailbox. A new mailbox goes through the
`mailbox-onboarder` skill, where one login test must pass before the mailbox is added
anywhere. A Gmail thread she names herself (for example "RE: Maverick NDA") always wins.

How the draft is built:

- Only a first contact gets a new subject; a reply keeps the thread's subject.
- The draft lives in Gmail / HotHawk, NOT in chat (Marcella 2026-12-15: "the drafts should go
  on gmail not here"). In chat give only one line per draft: who, where (link), and the angle.
  Paste the wording only if she asks for it.

- A Gmail reply drafted inside a FORWARDED message (a colleague forwarded the customer's
  email to her - 12-15 Jay Page #93457, Lisett's Pre-award thread) would go back to the
  forwarder. Set To / Cc explicitly to the customer and the principal's people, and flag it
  in "check before sending" so she checks the address lines.
- `to` and `bcc` are objects: `{"address": "...", "name": "..."}`. Any other shape saves a
  draft with empty addresses, which looks fine until someone opens it.
- BCC her gocapy address on every draft.
- HTML body: `<p>Hi X,<br><br></p>` with `<br><br>` between paragraphs. Always include a
  plain-text version too.
- Signature: her block for that principal in
  `go-capy-outreach/shared-references/marcella-signatures.md`, copied exactly. If a
  principal has no block there yet, ask her for the wording once and add it to that file.
- If the draft is written on a later day than the call, change "earlier today" to match
  ("on Friday").
- When she gives you her own text, fix grammar and make small polishes only. Do not add
  opinions or tell the recipient what to do - it is her voice going to her buyer.

### One person, call + email task (full run, Marcella 2026-12-15)

Her rules: "a call is always followed by an email", and "the outcome on the call always has
to be updated on the outcome field of the task". So every call is PAIRED with an email task:

1. **The call task** is logged the moment she reports the outcome - note, done, and the
   **Outcome field always set** (200 Connected / 201 Left voicemail / 202 No answer; wrong
   number blank). The outcome lives in that field, never in the task type - do not switch
   the task to `call_logged`, `voicemail` or `unanswered_call`.
2. **The email task** is the one she already had (handed-over "approach for ..." or any
   email task for that person). If the person had only a call task, create one now: type
   `email`, due today, `<Principal>: email <First>, follow up on <M/D> call` (copy the call
   task's "Thread on file" lines into its note when it has them). It stays OPEN
   - it is the person's "next task" until the email goes.
3. **The draft** for that email task (one per person) is written after the call, from the
   outcome: voicemail -> vm template, connected -> connected template, no answer -> the
   Stage 2E shapes with "I tried you by phone today". Wrong number or "done, no changes" ->
   no draft; tell her, and leave the email task for her ruling.
4. **Close-out** in Stage 3E: when she says the email went, the email task is closed, and
   once BOTH tasks are done ONE touch-base task is created 7 days out (Stage 3E step 2).

### c. Next task (every call gets one)

**Time off first (Marcella 2026-12-16: "you are adding tasks for days I am on vacation").**
Before setting ANY due date - here, in Stage 3E, anywhere - read `references/time-off.md`.
A date inside a time-off range moves to the first business day after it. At session start,
also list her already-open tasks that fall inside an upcoming range and ask whether to move them.

Voicemail and no answer: the next task is the open EMAIL task from "One person, call + email
task"; the 7-day touch-base is made in Stage 3E once the email is sent. Do not also create a
7-day call task here - that made duplicates.

| Outcome | Next task |
|---|---|
| Voicemail | The open email task -> 7-day touch-base after it is sent (Stage 3E) |
| No answer / no voicemail | The open email task -> 7-day touch-base after it is sent (Stage 3E) |
| Connected | Task on the agreed date, what was said in the note (e.g. `Shellcast: call Unique, January check-in...`) |
| Referral | Call task on the date Marcella chooses, noting who referred them. Ask for the date first; create the task once she answers, so a "call him now" does not leave a duplicate behind |
| Wrong number | Ask her: a task to find the right number, or close it out |
| Connected, **disqualified** (12-15, Ismael Gutierrez: "he is disqualified. flip his ICP to No") | NO next task and NO draft. Log the call (Outcome 200), add "Disqualified - no follow-up" to the note, set the person's **Person ICP** field (text, key `1a8684b9333f530c727f9bff307391d3d200c897`) to `No` - only on her word, read it first and change nothing else - and close any open email task for that person on this run |
| She says **stop calling** someone (12-15, Lisett Torres) | No more dials to that person this run, even on another number. Their follow-ups - including the Stage 3E touch-base - are type `email` even though they have a phone, with the reason in the note |
| Anduril contact (General Foundry) | The three steps below |

Rules for every task:

- The title starts with the principal name: `Tech-Max: ...`.
- Keep the deal link and the org from the original task. Put the phone number and extension
  in the note, and copy the original task's "Thread on file" lines when it has them.
- The title must not match `^(.+?): Call ([123]) - .+ from .+$` (for example
  `General Foundry: Call 2 - Smith from Anduril`). That exact shape is the trigger for the
  separate call-task-scheduler automation, which would sweep the person into a voicemail
  email sequence. Lower-case "call <First>, ..." as in the table is safe. Check each title
  against the pattern before creating it.

**Anduril contacts (General Foundry):**

OPEN QUESTION (2026-12-16): Anduril emails now go from her gocapy Gmail (see "ANDURIL = GMAIL"),
and a Gmail thread cannot join the HotHawk subsequence below. Until Marcella decides how the
monthly follow-ups work for Gmail threads, do NOT create step 1's Kodie task for a Gmail
thread - create only the call task (step 2) and ask her.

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
   open next task (normally their open email task), and that every CALL task closed this
   session has its Outcome field set (wrong-number tasks excepted). List the people whose
   email is drafted but not yet confirmed sent - their touch-base comes after "I sent them".
   If something is missing, say what and fix it.

## Stage 5 - Other tasks (full run, after the emails)

Show the Other rows as a short numbered list (task link, due, what it says). She rules each:
**done** (mark done, no Outcome), **move to <date>**, or **leave it**. A "Kodie to ..." task
Kodie can do itself (e.g. add someone to a HotHawk subsequence) is offered, and done only on
her yes. Never close or move an Other task she did not rule on.

## Stage 2E - Email drafts: one per person

Runs for the Email rows of a full run (AFTER the calls - skip rows already "covered by
after-call draft"), and for every row in email-only mode.
For every such row (each participant is a row; two people at one company on
one task may share one email to both, as with Relativity on 12-14):

1. **Read before writing:** the task subject and note, the deal (title, stage, quote
   number/date, won or lost), the person's and org's recent Pipedrive notes, and the last
   messages of the thread picked in "Where a draft goes". Names of referrers or colleagues
   come only from those notes.
2. **Pick the angle from the task**, and write it with the shapes in
   `references/email_only_template.md`: circle-back after earlier notes or a phone try,
   referral ("<Name> suggested I reach out"), check-in on a past quote, first-touch
   introduction. Three to five short paragraphs, plain words, one question at the end.
3. **Facts only from the record.** "We already ship parts to <company>" needs a won deal
   for that principal at that company in Pipedrive, or the company on the customer / active
   PO list of the principal's client profile - name which one in the "check before sending"
   notes. Capabilities and the company name come from the client profile
   (`go-capy-outreach/shared-references/clients/<slug>.md`; e.g. "Tech-Max Machine", never a
   bare "Tech-Max", in a body). "I tried you by phone" only if a call really happened. Never
   invent a certification, number or name.
4. **Claim gate:** run every subject + body through
   `python go-capy-outreach/scripts/claim_filter.py --slug <slug> --file <draft.txt>` (outreach
   repo). A hard violation: rewrite the line, do not save the draft.
5. **Save the draft** to the place and sender from "Where a draft goes". HotHawk:
   `POST /v1/email-messages/drafts` with `workspaceId`, `accountId` (the mailbox id), `to`
   as ONE object `{"name","address"}` (an array is rejected: "expected record, received
   array" - 2026-12-15; same for `cc` / `bcc`, so a second recipient goes in `cc`), `subject`, `html` and `text`, plus `prevHotHawkMessageId` for a
   reply. Gmail: `create_draft` as a reply in the thread. BCC her gocapy address. Never send.
6. **Do not touch Pipedrive yet** - no note, no done, no new task. She sends the drafts
   herself, so nothing is true about them until she says so.

Then one summary table, and nothing more to approve:

| Who | Company | Principal | Where the draft is | Sender | Angle |
|---|---|---|---|---|---|

Below it, a short "check before sending" list: anything that did not fit the rules (a task
asking for a rep who is not on that principal's workspace, a "we already ship" line and the
deal it rests on, a missing signature, a person with no email). Show the full wording only
if she asks; she reviews it in HotHawk / Gmail.

## Stage 3E - She says what she sent

Triggered by "I sent them", "all emails sent to Anduril", "I sent Lulu's myself". Apply it
ONLY to the people she names (a company name covers everyone at that company in this run);
everyone else stays as it is.

For each person she confirms:

0. **Check it really went, and get the thread** (Marcella 2026-12-16). Gmail: `get_thread`
   on the draft's thread - a message from her gocapy address dated today/after the draft,
   not labelled DRAFT. HotHawk: `GET /v1/threads/search?email=<address>&workspaceId=<ws>`,
   then `threads_messages_get` - the newest outbound message is sent, not a draft (a new
   HotHawk email only gets its thread id here, after it is sent). Found -> keep the thread
   id and the mailbox it went from. Not found / still a draft -> do NOT close that person's
   task; tell her "<Name>'s email still looks unsent in <Gmail/HotHawk>" and ask. Her
   "I sent Lulu's myself" from another mailbox -> search that person's address across her
   Gmail and the principal's workspace for today's message; if nothing turns up, close it
   on her word and write `Thread: unknown` (so the next round searches).
1. Add a note on the task: `Emailed <M/D> from <mailbox>. Subject: <subject>.` (when two
   people shared one email, add `Sent to <both names>`), then the two "Thread on file" lines
   (below), and mark the task done. Leave the Outcome field blank - nobody was called.
2. Once ALL of that person's tasks from this run are done (the call task, if there was a
   call, and the email task) create ONE touch-base task (Marcella 2026-12-15: "once both
   tasks are done, you close them out and create another one to touch base in 7 days"),
   due **7 days later** by default, owner Marcella, same person, org and deal. If she names
   a date in this request, use hers (on 12-14 she chose 3 weeks because of a vacation -
   that was a one-off, not the rule). She may split the dates by kind: on 12-15 (holidays
   ahead) it was "January 18 for tasks with quotes, January 5 for tasks without
   quotes/deals" - "with quotes" = the email task is linked to a deal. Ask for the dates
   again on the next run rather than reusing these. Its TYPE depends on the phone number:
   - person has a phone -> type `call`: `<Principal>: call <First>, touch base after <M/D>
     email` - note: phone number and extension, the email's subject, then the two "Thread on
     file" lines (the after-call email will go in that thread).
   - no phone -> type `email`: `<Principal>: email <First>, touch base after <M/D> email` -
     note: the subject, then the two "Thread on file" lines (the next email goes in that
     thread, from that mailbox).
   Check the title with `scripts/check_subject.sh`. Skip it when a connected call already
   set a task on an agreed date (3c) - that task is the touch-base.
3. If she already has an open follow-up for that person (e.g. one made earlier in the
   session), say so and ask before adding another.
4. Anduril contacts get this same touch-base and nothing else. The "Anduril - Monthly Follow Ups"
   subsequence steps in Stage 3c belong to call mode only; do not add them here unless she
   asks.

Then a short table (person, task closed, the two new tasks with dates) and the Stage 4
re-check: every confirmed person has an open email task and an open call task, and every
task closed or created in this step carries the two "Thread on file" lines (list anyone
left at `Thread: unknown`, and anyone held back as "still looks unsent"). No push
notification in email-only mode - she is at the screen.

## Mid-session entry

If she opens with an outcome ("voicemail") or "next call" and there is no approved list in
this conversation, do not guess who she means. Rebuild the queue (Stage 1), ask which
person the outcome is for, and carry on from there.

## Files

- `scripts/dial.sh` - places the bridged call, prints the call id
- `scripts/hangup.sh` - ends a call by id
- `scripts/check_subject.sh` - says whether a task title is safe (not the scheduler pattern)
- `references/principals.md` - lines, domains, mailboxes, signatures, capability lines
- `references/vm_template.md`, `references/connected_template.md` - after-call email drafts
- `references/email_only_template.md` - email-only mode drafts (angles + real examples)
- `go-capy-outreach/shared-references/marcella-signatures.md` (outreach repo) - her own
  signatures, word for word
- `README.md` - setup, credentials, how the bridge is secured, open items
