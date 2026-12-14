# Daily calls session log - 2026-12-11 (DRY RUN)

Dry run on mock data. No call placed, nothing created or changed in Pipedrive, HotHawk or Gmail, no notification sent. Everything below is what I did (read-only) or WOULD do.

## 1. Read (mock, in place of the live Pipedrive pull)

- Source: `mock_activities.json`, standing in for "Marcella's open activities" (owner 22638704, not done) plus the person records.
- 5 open activities returned, 5 person records.

## 2. Queue decisions

| # | Activity | Who | Company | Principal | Due | Decision |
|---|---|---|---|---|---|---|
| 1 | 90002 | Priya Shah, Procurement Manager | Blue Origin | Tech-Max | 2026-12-10 (1 day overdue) | IN QUEUE - call first |
| 2 | 90001 | Neil Carter, Director of Product Sourcing | Anduril Industries | General Foundry | 2026-12-11 (today) | IN QUEUE - call second |
| 3 | 90003 | Dana Whitlock, Supply Chain Lead | Northwind Robotics | Shellcast | 2026-12-09 (2 days overdue) | HELD - no phone number on file |
| - | 90004 | Omar Reyes, Buyer | Halcyon Medical | General Foundry | 2026-12-18 | NOT TODAY - due next week |
| - | 90005 | (none) | (none) | (none) | 2026-12-11 | NOT A CALL - "Send Ericka the import file"; left untouched |

Reasoning:
- Included: anything that is a call and due today or earlier. 90003 is typed "task" in Pipedrive but its subject is a call ("call Dana re investment casting samples"), so I treat it as a call rather than drop it.
- Order: the overdue follow-up on a live quote (Priya, quote Q-2291 sent 2026-11-20) goes ahead of today's intro call (Neil).
- 90003 cannot be dialed: Dana's record has no phone. I do not guess or look up a number on my own (a lookup spends credits and needs Marcella's ask). Held for her decision.
- 90004 is due 2026-12-18 and its subject says "January check-in" - not part of today.
- 90005 is not a call; mentioned to Marcella as a reminder only.

## 3. Call cards prepared (nothing dialed)

### Call 1 - Priya Shah, Blue Origin (Tech-Max)
- Activity 90002, deal 7002, person 3003
- Number to dial: +1 253 555 0110, then extension 4472 (extension is NOT dialed automatically by the bridge - Marcella keys it in when the line answers, unless she tells me the bridge can send it)
- Calling from: the Tech-Max line
- Why: follow up on the large housing RFQ - quote Q-2291 sent 2026-11-20, three weeks with no answer noted
- Email on file: priya.shah@example-blue.com

### Call 2 - Neil Carter, Anduril Industries (General Foundry)
- Activity 90001, deal 7001, person 3001
- Number to dial: +1 310 555 0142
- Calling from: the General Foundry line
- Why: intro call on turnkey castings. Neil leads product sourcing; ask about castings needs for Q1.
- Backup contact on the same task (not primary, not dialed unless Marcella says so): Safy Rahman, Senior Buyer, +1 310 555 0177, safy.rahman@example-anduril.com

### Held - Dana Whitlock, Northwind Robotics (Shellcast)
- Activity 90003, no deal, person 3004
- No phone on file. Email on file: dana.whitlock@example-northwind.com
- Context: she asked for investment casting samples in October.
- Options to put to Marcella: (a) I look up a number for her (spends lookup credits), (b) she gives me a number, (c) skip the call and I draft an email for her review instead, (d) leave it for another day.

## 4. Actions I WOULD take - all waiting on Marcella, none taken

1. WOULD DIAL (only after she says go): Tech-Max line -> Marcella's phone -> bridge to +1 253 555 0110 (Priya Shah). NOT DIALED.
2. After each call, WOULD ask her for the outcome (connected / voicemail / no answer / wrong number) and what was said, then:
   - WOULD add a call note on the person and deal with her outcome in her words. No note drafted yet - there is no outcome to record.
   - WOULD mark that call activity done.
   - WOULD create a follow-up activity only if she names a next step and date.
   - WOULD stage any follow-up email as a draft for her approval - never sent directly.
3. WOULD DIAL next (only after she says go again): General Foundry line -> +1 310 555 0142 (Neil Carter). NOT DIALED.
4. Dana Whitlock: no action until Marcella picks an option.
5. Activities 90004 and 90005: no action.

## 5. Writes made this turn

- Pipedrive: none
- HotHawk: none
- Gmail: none
- Calls placed: none
- Notifications: none
- Files: `session_log.md` and `reply.md` in the outputs folder only

## 6. Where I stopped and why

Stopped after building the queue, before the first dial. Placing a call rings Marcella's phone and a real buyer's desk, so the first dial waits for her "go". Also open for her: what to do about Dana (no number), and whether the Tech-Max and General Foundry lines are the right ones to call from (I assumed each call goes out on its own principal's line; I did not verify the line numbers in this dry run).
