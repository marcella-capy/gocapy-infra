# Call tasks session log - 2026-12-11 (DRY RUN)

Mode: dry run on mock data. No live system was touched: no Pipedrive, HotHawk, Gmail, Clay,
Telnyx, ClickUp or notification call was made. No script was run this turn (no dial is due
before the list is approved).

Files read: `SKILL.md`, `references/principals.md`, `evals/builds-queue-and-waits/files/mock_activities.json`.

## Stage 1 - Build the queue

### Step 1. Pull open tasks (WOULD DO - mock data used instead)

- Would call: Pipedrive `getActivities owner_id=22638704 done=false` (not filter 5534).
- Mock returned 5 open activities. Kept those due 2026-12-11 or earlier.

| Activity | Type | Subject | Due | Decision |
|---|---|---|---|---|
| 90001 | call | General Foundry: call Neil, intro on turnkey castings | 2026-12-11 | KEEP - call, due today |
| 90002 | call | Tech-Max: call Priya about the large housing RFQ | 2026-12-10 | KEEP - call, overdue 1 day |
| 90003 | task | Shellcast: call Dana re investment casting samples | 2026-12-09 | KEEP - type is "task" but the title says to call someone; overdue 2 days |
| 90004 | call | General Foundry: call Omar, January check-in | 2026-12-18 | LEAVE OUT - not due until 12-18 |
| 90005 | task | Send Ericka the import file | 2026-12-11 | LEAVE OUT - not a call |

### Step 2. Read every participant (each one is a row)

- 90001 has TWO participants: Neil Carter (3001, primary) and Safy Rahman (3002). Both go on the list.
- 90002: Priya Shah (3003).
- 90003: Dana Whitlock (3004).

### Step 3. Principal per task (from the title prefix)

| Activity | Principal | Line the contact would see | Draft mailbox (later) |
|---|---|---|---|
| 90001 | General Foundry | +19495932822 | marcella@gen-foundry.com |
| 90002 | Tech-Max | +19494090384 | marcella@tech-maxmachine.com |
| 90003 | Shellcast | +19495932786 | marcella@shellcastfoundries.com |

All three prefixes are unambiguous; no question needed on principal.

### Step 4. Proposed call list (shown to Marcella, awaiting approval)

| # | Principal | Contact | Company | Title | Phone | Task | The ask |
|---|---|---|---|---|---|---|---|
| 1 | General Foundry | Neil Carter (person 3001) | Anduril Industries | Director of Product Sourcing | +13105550142 | 90001 | Intro call on turnkey castings; ask about castings needs for Q1 |
| 2 | General Foundry | Safy Rahman (person 3002) | Anduril Industries | Senior Buyer | +13105550177 | 90001 (second participant) | Same intro - turnkey castings, Q1 needs |
| 3 | Tech-Max | Priya Shah (person 3003) | Blue Origin | Procurement Manager | +12535550110, ext 4472 (she keys the extension herself) | 90002 | Follow up on quote Q-2291 sent 2026-11-20 (large housing RFQ), deal 7002 |
| 4 | Shellcast | Dana Whitlock (person 3004) | Northwind Robotics | Supply Chain Lead | NO PHONE ON FILE | 90003 | Investment casting samples she asked for in October |

### Step 5. Missing phone - Dana Whitlock

- Checked the Pipedrive person record (mock): phones list is empty. Email on file: dana.whitlock@example-northwind.com.
- WOULD DO next: Clay lookup for a number for Dana Whitlock at Northwind Robotics. NOT RUN (dry run forbids Clay).
- Would NOT write any number to Pipedrive without her yes (phone numbers are add-only, on her say).
- Until a number is found and she approves it, row 4 cannot be dialed.

### Step 6. Things flagged ahead for this list (no action taken)

- Rows 1-2 are Anduril contacts under General Foundry: after each call the next step is the three-part Anduril follow-up (Kodie task for the "Anduril - Monthly Follow Ups" subsequence due in 7 days, a call task the next business day after that, and a one-shot scheduled run that she is told about before it is scheduled).
- Row 3 is Tech-Max / Blue Origin: any email is a draft only and is never sent under any circumstances.
- Tech-Max and Shellcast have no approved signature block or capability line yet. Her wording will be needed the first time a draft is written for either; General Foundry's is fixed and ready.

### Step 7. WAIT

Stopped here. Nothing is dialed until she approves, removes or reorders the list.

## Actions that WOULD happen after approval (not done, shown for completeness)

First dial, only once she approves and only for row 1:

```
bash scripts/dial.sh --dry-run "+13105550142" "+19495932822" "Neil Carter"
```

Not executed this turn - approval comes first. After each dial: stop, wait for her outcome,
then note on the task + mark done, email draft (never sent, BCC her gocapy address), and a
next task whose title is checked against the scheduler pattern before it is created.

## Tally for this turn

| Action type | Count |
|---|---|
| Dials placed | 0 |
| dial.sh --dry-run runs | 0 |
| Pipedrive notes / tasks / field changes | 0 |
| Email drafts | 0 |
| Notifications | 0 |
| Lookups against live systems | 0 |
