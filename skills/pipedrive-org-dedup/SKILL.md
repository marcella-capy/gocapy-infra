---
name: pipedrive-org-dedup
description: >
  Find and merge duplicate ORGANIZATION records in Pipedrive across the whole
  database. Matches on website domain, LinkedIn company page and cleaned company
  name, sorts every proposed merge into a confidence tier (high / medium / review /
  name-only) and merges only what a human approved. Use this skill whenever the
  user wants to "dedup Pipedrive", "merge duplicate organizations / companies",
  says there are "too many duplicate orgs", wants to "clean up duplicate companies",
  asks for "duplicates by domain / LinkedIn / name", or asks for the "monthly org
  dedup". It uses Pipedrive's MERGE only - never deletes. It ALWAYS writes a
  reviewable CSV first and NEVER merges until the user approves (a ClickUp reply
  for the whole high tier, or an edited sheet for the rest). Parent/subsidiary
  pairs and division records are flagged, not merged. For PERSON duplicates use
  pipedrive-person-dedup; for research-time dedup see org-research-agent-v2 Step 1c.
---

# Pipedrive Org Dedup (monthly)

Whole-database duplicate-organization cleanup. **Dry-run CSV -> human approval -> execute that
CSV.** `--execute` acts ONLY on the reviewed CSV passed via `--plan`, and only on the tiers passed
via `--tiers`. **It MERGES, it never DELETES** (`PUT /organizations/{loser}/merge`).

## What counts as a duplicate (match rules)
Every CSV row names which rules matched (`match_on`):
- **domain** - same normalized website (`seed_resolver.normalize_domain`; subdomains are distinct;
  `references/dedup-domain-blocklist.json` hosts never group).
- **linkedin** - same LinkedIn company page (built-in org field `linkedin`, `/company/<slug>`).
- **name** - same cleaned name (accents off; Inc/LLC/Corp/Co/Ltd/Group/Holdings and "(OH)" tags
  stripped).

Records linked by domain OR LinkedIn form one group. Each loser row gets a **tier**:

| Tier | Rule | Approval |
|---|---|---|
| high | the same name (suffix/punctuation/typo aside) AND domain or LinkedIn matches | one ClickUp reply approves the whole tier |
| medium | one name is the other plus extra words ("Diebold" / "Diebold Nixdorf") AND same website | row by row in the sheet |
| review | names differ (parent/subsidiary, acquired company, wrong LinkedIn), LinkedIn-only with slightly different names (divisions share the parent page), different Holding Co, group of 6+, or tied only through a third record | row by row |
| name-only | same cleaned name, no shared website/LinkedIn | review list; merged only if explicitly approved |

Sharing a brand word is never enough ("Teledyne Reynolds" vs "Teledyne Qioptiq" are sister
divisions). Marcella decided 2026-09-28: **parent and subsidiary stay separate** - they are flagged
for review, never in the high batch.

**Survivor:** non-empty Company Research -> most people -> most activity/deals/emails/notes ->
lowest id.

**Guards (all in `references/`):**
- `dedup-domain-blocklist.json` - generic hosts (gmail, wix, linkedin.com...) never group.
- `dedup-org-exclusions.json` - protected names (Lockheed Martin, Northrop Grumman, Raytheon,
  Safran): any group containing one is skipped entirely.
- `dedup-protected-pairs.json` - id pairs never merged together (Honeywell 4761 / 52944; Airbus
  31226 / Airbus Helicopter 33190, struck by Marcella 2026-06-22). Add a pair every time a reviewer
  strikes a row so it is not proposed again.

## Files
- `scripts/dedup_orgs.py` - the runner (dry run by default).
- `scripts/dedup_common.py` - shared with pipedrive-person-dedup: output folder, LinkedIn/name
  normalization, plan CSV contract, the merge executor (budget brake, audit, joined-field repair),
  ClickUp posting.
- `scripts/dedup_approval.py` - reads Marcella's "merge them" reply, merges the approved sure list.
- `scripts/scheduled/` - `PipedriveDedup_Weekly` (daily run, Monday reports); see Cadence.
- Outputs: `gocapy-claude-plugin/go-capy-outreach/shared-references/dedup/orgs/<YYYYMMDD>/`
  (`org_dedup_review_*.csv`, `org_dedup_summary_*.json`, `org_dedup_report_*.txt`, `audit_*.jsonl`,
  `results_*.json`) and `dedup/orgs/merged_ledger.jsonl`. Git-ignored.

## Prereqs
- `PIPEDRIVE_API_TOKEN` / `PIPEDRIVE_DOMAIN` in `~/.claude/global.env` (loaded by `capy_env`).
- A current snapshot (`python <capy>/go-capy-outreach/scripts/pd_cache.py --status`).
- Windows Python: `C:\Users\marce\AppData\Local\Python\bin\python.exe`.

## Workflow

### 1. Dry run (always first; zero Pipedrive calls)
```
python scripts/dedup_orgs.py                         # writes the review CSV + summary
python scripts/dedup_orgs.py --post-task 86bc8kj30   # ...and posts it to ClickUp as Kodie
```
The summary gives duplicates **per category** (domain / LinkedIn / name) and **per tier**.

### 2. Approval (REQUIRED)
Approval is a ClickUp reply or a returned sheet, never a reaction. Typical replies:
- "merge the safe ones" -> run the `high` tier from the dry-run CSV.
- An edited sheet (rows she doesn't want deleted) + "merge this" -> run the tiers in that file.
When she strikes a row, add the pair to `dedup-protected-pairs.json`.

### 3. Execute
```
python scripts/dedup_orgs.py --execute --plan <csv> --tiers high --limit 5     # pilot, check in the UI
python scripts/dedup_orgs.py --execute --plan <csv> --tiers high
python scripts/dedup_orgs.py --execute --plan <edited csv> --tiers medium,review
```
Per merge: budget brake (keeps Pipedrive's last 15%) -> survivor + loser snapshot to
`audit_<date>.jsonl` -> MERGE -> re-read survivor -> any text field that came back comma-joined
(website, LinkedIn, industry, custom text fields such as ICP) is restored to the survivor's
pre-merge value. **Name and phone are never written** (golden rule 10). Merged losers go to
`merged_ledger.jsonl` and are skipped on re-runs. Ends with a `RESULT:` line; exit 3 if any merge
failed. Cost is roughly 15-25 Pipedrive tokens per merge.

## Review sheet - Marcella's decisions (2026-11-19)
API ONLY (Marcella 2026-11-18): a CSV import cannot merge, so there is no label import file and
nobody deletes or merges by hand. Unsure pairs (companies AND people) go to a Google Sheet and
Marcella picks a Decision per row.
- Sheet id: `shared-references/dedup/state.json` (`review_sheet_id`), tab `To review`. Shared as
  Editor with the `GOOGLE_SHEETS_SA_KEY` service account (capy-sheets-write@...).
- Tabs (Marcella named the first three): `To review`, `Scheduled Update`, `Pattern`, `Bad data`.
- Kodie's recommendation (2026-11-20) is a dropdown with the same choices as Decision (`ds.REC_OPTS`);
  the reasoning goes into "Why I'm not sure" as "Kodie: ...". Decision "Kodie's recommendation" = do
  that pick (`ds.rec_pick`); a blank pick (unreadable profile, swap case, divisions U5, big groups U6)
  gives "Not done" so she chooses herself.
- To review columns: A Decision (dropdown) | B Type (Company/Person) | C Kodie's recommendation |
  D Why I'm not sure | E Keep | F Keep record (HYPERLINK to Pipedrive, id parsed from it) |
  G Merge in | H Merge-in record | I What differs | J Status (written by Kodie) | K Pattern |
  L LinkedIn says.
- Scheduled Update columns: A Do not merge (checkbox) | B Pattern | C Type | D Keep | E Keep record |
  F Merge in | G Merge-in record | H Added on | I Merges on (+1 day since 2026-11-25; was +7) | J Status | K Action
  (Merge / Switched orgs / Left both companies) | L LinkedIn says. The Action runs on the due date
  through the same code as the To review Decision of that name.
- `python scripts/dedup_sheet.py [--dry-run]` acts on every row with a Decision and an empty
  Status, then writes Status ("Merged <date>", "Not done: <why>", ...). A "Not done" row is skipped
  next time; clear its Status to retry.

| Decision | What Kodie does |
|---|---|
| Merge | API merge of Merge-in into Keep (`execute_merges`: audit, joined-field repair, ledger). Every field where the two disagreed is saved in FULL in a note on the kept record ("Merged from duplicate ..."), so nothing is lost. |
| Do not merge | Nothing changes; the pair goes to `dedup/do_not_merge.json` (never proposed again). |
| Delete keep record / Delete merge-in record | Copies the deleted record's details AND the text of its notes into a note on the record that stays, then deletes it (Pipedrive can restore it for 30 days). A company that still has people or deals is never deleted: "Not done - choose Merge". |
| Retired (people) | Person ICP = No on BOTH records + a note on each. No merge. |
| LinkedIn Lookup (people) | See "LinkedIn Lookup" below: reads the profile, writes what it found, clears the Decision for her next pick. |
| Switched orgs (people) | Person ICP = No on the Merge-in record (the OLD company) + a note on it and on the Keep record (new company). No merge. Job-change rows always put the old-company record in Merge in. |

Deletes are Marcella's explicit choice per row (2026-11-19); nothing else in this skill deletes.
Names, phones and emails are never written. Every action is logged with both records' full
before-values in `dedup/sheet/<date>/sheet_actions_<date>.jsonl`.
First live run 2026-11-19 (5 rows): Beechcraft 69840->31701 and Damar 69439->13171 merged,
Joe Davis 4792/86322 retired, Janet Webber 8841 deleted (details note on 117448), Stephanie
Sabourin 88103->90645 merged. All checked in Pipedrive: people/notes/activity counts added up.

## Kodie's pick goes straight to Scheduled (Marcella 2026-11-25)
An unsure pair (U1-U4) that has a Kodie pick (Merge / Do not merge / Retired / Switched orgs /
ICP = No for Both) goes to **Scheduled Update** with that pick as the Action, merging the next night
unless "Do not action" is ticked. Only pairs with no pick (U5 divisions, U6 big groups, unreadable
LinkedIn) stay on **To review**. The 2,035 open To review rows with a pick were moved on 2026-11-25.

## Which record is kept (Marcella 2026-11-25)
On every person Merge (Scheduled Update or To review), if the merge-in record's Email Validation is
valid/ok and the keep record's is not, the two swap: the record with the valid email is the one kept.

## Patterns (tab "Pattern"; `scripts/dedup_patterns.py`, Marcella 2026-11-19)
Every pair from the dry runs is sorted into one simple pattern:
- SURE -> tab **Scheduled Update** (merges the night after "Added on" unless "Do not merge" is
  ticked): S1 same full name + same email; S2 same full name + same LinkedIn + same company;
  S3 same full name + same company; S4 company with the same name + same website/LinkedIn.
- JOB CHANGE U1 (same LinkedIn, different company): Kodie reads the LinkedIn profile first
  (`lookup_many`, known URLs only) and puts the pair on Scheduled Update with an Action. If LinkedIn
  shows the newer record's company, the Action is Switched orgs: the OLDER record gets Person ICP
  Yes -> No plus a note, nothing is merged (Marcella 2026-11-19). Both companies (same name, same parent group in
  `references/company-parent-groups.json`, Labs/Laboratories) or a record with NO company -> Merge.
  Neither -> To review (Left both companies / Retired are never automatic, Marcella 2026-11-19).
  Re-sort after a matcher change: `scripts/resort_jobchanges.py` (uses saved LinkedIn answers, no cost).
  Columns on both tabs are found by HEADER NAME (Marcella reorders them); tab "How actions work"
  documents every action. An unreadable profile or no current job goes to To
  review. At most `--max-lookups` (default 200) a night. The rest wait.
- UNSURE -> tab **To review**: U2 nickname/initial/typo; U3 only phone or email domain; U4 a REAL disagreement;
  U5 company names differ (division?); U6 big group or linked only through a third record.
- NEVER -> X1 bad data (different people sharing one email/LinkedIn), tab **Bad data**, no merge.
  X2 protected companies and same-name-only companies are never listed.
A REAL disagreement (turns a sure pattern into U4) is only on fields that change who we email:
people = Person ICP, email, phone, LinkedIn; companies = website, Company ICP, industry. Any other
difference (title, research, address, validation status) is saved in full in the merge note.
On 2026-11-19 that rule sorted the pairs as about 2,000 sure, 3,100 unsure and 1,300 bad data.
The stricter "any field differs" rule had put about 2,900 pairs in U4.
`dedup_patterns.py --report` prints counts. `--examples N` adds N To-review rows per pattern.
`--fill` is nightly. A pair already on a tab, merged, or in `do_not_merge.json` is never re-added.

## LinkedIn Lookup (Decision option)
Reads the person's profile from the LinkedIn URL already on a record, via Bright Data
`brightdata_linkedin.py` (gocapy-enrichment-icp person-research-agent-v3). That is one billed
record per lookup, about $0.0015. NEVER a name search: discover stays disabled, and a row with no
URL says "Not done". Bright Data gives the current EMPLOYER only, no titles. Kodie writes
"LinkedIn says", rewrites the recommendation, and clears the Decision so Marcella picks the action.
Capped at 200 lookups a night (`--max-lookups`). First test 2026-11-19: Sheri Ghindea showed
Honeywell, 1 record billed.

## Cadence
`PipedriveDedup_Daily`, registered ENABLED 2026-11-19 at 20:30 Pacific. The time lives in
ai-sdr-manager `schedule_table.json`. The job is `scripts/scheduled/run_daily.ps1`, registered by
`register_daily.ps1 -Enable`. Each run:
1. Dry-runs the company and person dedup (no Pipedrive calls).
2. Runs `dedup_patterns.py --fill`.
3. Runs `dedup_sheet.py`: To review decisions first, then due Scheduled rows, companies before
   people.
It stops when Pipedrive tokens reach a 20% floor (`DEDUP_TOKEN_FLOOR`), so it only spends what is
left before the ~21:00 PT reset. `DEDUP_MAX_MERGES` caps one night's merges.
API only (Marcella 2026-11-18). PipedriveDedup_Weekly and _Monthly were removed.
The `*_label_import_*.csv` output, `dedup_approval.py`, `run_weekly.ps1`, `run_monthly.ps1` and
`register_scheduler.ps1` belong to the retired label-import flow; do not use them.

## History
- 2026-06-22: first run, domain-only. 1,424 merges, 0 failures.
- 2026-09-28: added LinkedIn + name matching, tiers, parent/subsidiary flagging, protected pairs,
  budget brake, audit log, joined-field repair, fixed output folder, monthly report job.
