---
name: siteground-manual-emails
description: >
  Manual version of the SiteGround mailbox setup - for when a person creates the
  cold-email accounts BY HAND (no browser-console script). Reads the new sending
  domains from a ClickUp task, builds the standard 5 mailboxes per domain from each
  client's BDR name, and posts ONE ClickUp comment (as Kodie) in PORTUGUESE with the
  password and step-by-step instructions: add the website in SiteGround first, then
  create each email in Site Tools > Email > Accounts. Also saves the account CSV per
  client to the shared drive. Use for "manual email setup", "emails to create for
  these domains", "give the team the emails and password for <task>", "post the
  mailbox list in Portuguese", "siteground manual". For the console-script version
  use siteground-email-setup.
---

# SiteGround manual mailbox setup (Portuguese how-to on ClickUp)

Script: `scripts/manual_mailboxes.py`. Mailbox convention, BDR table and password are the
same as `../siteground/SKILL.md` (keep the `BDRS` dict in the script in sync with that table).

## Steps

1. **Preview (always first).** `python scripts/manual_mailboxes.py --task <task id>`
   - Domains are read from the task description + comments; the client is inferred from
     the domain name (`DOMAIN_HINTS`). If a domain can't be matched it stops and asks for
     `--group "Client:dom1,dom2"`.
   - `--exclude <domain>` drops one (e.g. a domain not bought yet).
2. **Show Marcella the preview in chat** - domain count, the names per domain, password.
   Flag any count mismatch (she says "6 domains", the task lists 7) and any client whose
   BDR isn't in the table. Never post before her yes.
3. **On her yes:** same command + `--post`. Posts as Kodie (via clickup_call.py, so the
   comment guards apply) and writes `<FOLDER>_<MM.DD.YY>_<BDR first>.csv` per client to
   `G:\Shared drives\Capy Outreach\Cold Email Accounts\<FOLDER>\` (`--no-csv` to skip).
4. When the team replies "pronto", the next step is warmup (mailbox-onboarder) - not
   part of this skill.

## Rules

- Comment text is Portuguese, plain (no markdown - ClickUp plain comments don't render it).
- New client -> ask Marcella for the BDR name, add it to `BDRS` here AND the table in
  `../siteground/SKILL.md`.
- Never asks anyone to approve by reacting; the reply "pronto" is the signal.

First run: task 86bd2hdab, 2026-12-03 (Tech-Max x2, L&P x3, ATW x2 = 35 accounts).
