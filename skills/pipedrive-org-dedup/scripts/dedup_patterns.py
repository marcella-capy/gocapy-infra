"""Sort today's duplicate pairs into simple SURE / UNSURE patterns and fill the review sheet.

Reads the dry-run CSVs that dedup_persons.py / dedup_orgs.py wrote today (no Pipedrive calls) and
today's snapshot (for the field-conflict check). Then:
  SURE   (S1-S4, and NO conflicting field)  -> tab "Scheduled to merge" (merges the next night unless
                                              "Do not merge" is ticked; dedup_sheet.py does it)
  UNSURE (U1-U6)                            -> tab "To review" (Marcella picks a Decision)
  BAD DATA (X1: different people share one email/LinkedIn) -> tab "Bad data" (never merged)
  Never listed: same-name-only companies, protected companies (dedup_orgs.py already skips those).
A pair already on any tab, already merged (ledger) or in do_not_merge.json is never added again.
Tab "Patterns" is rewritten with today's counts.

    python dedup_patterns.py --report             # counts only, sheet untouched
    python dedup_patterns.py --examples 1         # add N new To-review rows per unsure pattern
    python dedup_patterns.py --fill               # nightly: add every new pair to its tab
Ends with a RESULT: line.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dedup_common as dc  # noqa: E402
import dedup_sheet as ds  # noqa: E402

HOLD_DAYS = 1  # Marcella 2026-11-25: merge the next night (was 7) to use the daily allowance
# Kodie picks that the Scheduled tab can carry out as its Action. Since 2026-11-25 (Marcella) an unsure
# pair WITH one of these picks goes to Scheduled Update; only pairs with no pick (or LinkedIn Lookup)
# stay on To review.
SCHED_PICKS = {"Merge", "Do not merge", "Retired", "Switched orgs", "ICP = No for Both"}
PATTERNS = [  # code, sure?, plain English, where it goes
    ("S1", "Sure", "Person: same full name + same email", "Scheduled to merge"),
    ("S2", "Sure", "Person: same full name + same LinkedIn + same company", "Scheduled to merge"),
    ("S3", "Sure", "Person: same full name + same company (no email or LinkedIn clash)", "Scheduled to merge"),
    ("S4", "Sure", "Company: same name (Inc/LLC aside) + same website or LinkedIn", "Scheduled to merge"),
    ("U1", "Checked", "Person: same LinkedIn, different company - Kodie reads the LinkedIn profile first", "Scheduled Update with an Action (Switched orgs / Merge / Retired / ICP = No for Both); To review if LinkedIn is unclear"),
    ("U2", "Unsure", "Person: name only matches loosely (nickname, initial, typo)", "Scheduled Update with Kodie's pick as the Action (since 2026-11-25)"),
    ("U3", "Unsure", "Person: only the phone or the email domain matches", "Scheduled Update with Kodie's pick as the Action (since 2026-11-25)"),
    ("U4", "Unsure", "The two records disagree on Person ICP, email, phone or LinkedIn (companies: website, Company ICP or industry)", "Scheduled Update with Kodie's pick as the Action (since 2026-11-25)"),
    ("U5", "Unsure", "Company: names differ - may be a division or parent/subsidiary", "To review"),
    ("U6", "Unsure", "Big group (5+ records) or linked only through a third record", "To review"),
    ("X1", "Never", "Two DIFFERENT people share one email or LinkedIn (bad data to fix)", "Bad data"),
    ("X2", "Never", "Protected companies (Lockheed, Northrop, Raytheon, Safran, struck pairs) and same-name-only companies", "Not listed"),
]
DESC = {p[0]: p[2] for p in PATTERNS}
RECOMMEND = {
    "U1": "LinkedIn Lookup: check where they work now.",
    "U2": "Merge if it is the same person (compare title and email).",
    "U3": "Probably different people unless title and city match - look at both.",
    "U4": "Merge if it is the same person - every differing value is saved in a note.",
    "U5": "Merge only if it is the same company, not a division.",
    "U6": "Look at the whole group before merging.",
}
REVIEW_HDR = ["Decision", "Type", "Kodie's recommendation", "Why I'm not sure", "Keep", "Keep record",
              "Merge in", "Merge-in record", "What differs (saved as a note on the kept record)",
              "Status", "Pattern", "LinkedIn says"]
SCHED_HDR = ["Do not merge", "Pattern", "Type", "Keep", "Keep record", "Merge in", "Merge-in record",
             "Added on", "Merges on", "Status", "Action", "LinkedIn says"]
BAD_HDR = ["Shared", "Value", "Person A", "Record A", "Company A", "Person B", "Record B", "Company B"]
# "Kodie's recommendation" first = accept the pick in that column (Marcella added it 2026-11-20).
DECISION_OPTS = ["Kodie's recommendation"] + ds.REC_OPTS
# A REAL disagreement = a field that changes who we email or how (Marcella 2026-11-19: keep it
# simple). Everything else that differs (titles, research, description, address, city/state, email
# validation status) is still saved in full in the merge note, so it never blocks a sure merge.
CRITICAL = {"persons": {"Person ICP", "Email", "Phone", "Person LinkedIn Profile"},
            "organizations": {"Website", "Company ICP", "Company Industry"}}
_IGNORE_CONFLICT = {"label", "owner_id", "org_id", "name", "first_name", "last_name"}


def _norm(v) -> str:
    s = str(ds._flat(v) or "").lower()
    s = re.sub(r"https?://(www\.)?", "", s).rstrip("/")
    return re.sub(r"[^a-z0-9]", "", s)


def conflicts(keep: dict, other: dict, names: dict) -> list:
    """Fields where both records have a value and the values really differ."""
    out = []
    for k in sorted(set(keep) | set(other)):
        if ds._skip(k) or k in _IGNORE_CONFLICT:
            continue
        a, b = keep.get(k), other.get(k)
        if ds._blank(ds._flat(a)) or ds._blank(ds._flat(b)):
            continue
        na, nb = _norm(a), _norm(b)
        if na and nb and na != nb:
            out.append((names.get(k, k), str(ds._flat(a))[:80], str(ds._flat(b))[:80]))
    return out


def classify_person(r: dict, conf: list) -> str:
    sig = set((r.get("match_on") or "").split("+"))
    note, tier, exact = r.get("note") or "", r.get("tier"), r.get("name_match") == "exact"
    if "large group" in note or "linked only through" in note or "names in this group disagree" in note:
        return "U6"
    if "job change" in note:
        return "U1"
    if not exact:
        return "U2"
    if tier in ("high", "medium"):
        if conf:
            return "U4"
        if "email" in sig:
            return "S1"
        if "linkedin" in sig and "org" in sig:
            return "S2"
        if "org" in sig:
            return "S3"
        return "U3"
    if sig <= {"phone", "email-domain", "-", ""}:
        return "U3"
    return "U4"  # review with exact names = the two records carry different LinkedIn profiles


def classify_org(r: dict, conf: list) -> "str | None":
    if r.get("tier") == "name-only":
        return None
    if r.get("tier") == "high":
        return "U4" if conf else "S4"
    return "U5"


def link(kind: str, i) -> str:
    return f'=HYPERLINK("https://capy.pipedrive.com/{kind}/{i}","#{i}")'


def latest(dirpath: Path, pattern: str) -> "Path | None":
    files = sorted(dirpath.glob(pattern))
    return files[-1] if files else None


def load_snapshot(root: Path):
    cache = root / "gocapy-claude-plugin/go-capy-outreach/shared-references/pipedrive-cache"
    p = json.loads(latest(cache, "persons_*.json").read_text(encoding="utf-8"))["persons"]
    o = json.loads(latest(cache, "orgs_*.json").read_text(encoding="utf-8"))
    o = o.get("orgs", o) if isinstance(o, dict) else o
    return {x["id"]: x for x in p}, {x["id"]: x for x in o}


def read_csv(path: "Path | None") -> list:
    import csv  # noqa: PLC0415
    if not path:
        return []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def build(root: Path):
    base = root / dc.DEDUP_OUT_REL
    pdir, odir = latest(base / "persons", "2*"), latest(base / "orgs", "2*")
    persons, orgs = load_snapshot(root)
    pnames, onames = ds.field_names(root, "persons"), ds.field_names(root, "organizations")
    rows = []
    for r in read_csv(latest(pdir, "person_dedup_review_*.csv")):
        s, l = int(r["survivor_id"]), int(r["loser_id"])
        a, b = persons.get(s), persons.get(l)
        if not a or not b:
            continue
        allc = conflicts(a, b, pnames)
        conf = [c[0] for c in allc if c[0] in CRITICAL["persons"]]
        pat = classify_person(r, conf)
        if pat == "U1" and (b.get("add_time") or "") > (a.get("add_time") or ""):
            s, l, a, b = l, s, b, a  # job change: the NEWER record (new company) is Keep
            allc = [(n, y, x) for n, x, y in allc]
        rows.append({"pattern": pat, "type": "Person", "kind": "person", "keep": s, "loser": l,
                     "keep_name": f"{a.get('name')} ({a.get('org_name') or '-'})",
                     "loser_name": f"{b.get('name')} ({b.get('org_name') or '-'})",
                     "why": "; ".join(x for x in [DESC[pat], r.get("note") or ""] if x),
                     "differs": "; ".join(f"{n}: {x} / {y}" for n, x, y in allc if n in conf or n == "Job title")})
    for r in read_csv(latest(odir, "org_dedup_review_*.csv")):
        s, l = int(r["survivor_id"]), int(r["loser_id"])
        a, b = orgs.get(s), orgs.get(l)
        if not a or not b:
            continue
        allc = conflicts(a, b, onames)
        conf = [c[0] for c in allc if c[0] in CRITICAL["organizations"]]
        pat = classify_org(r, conf)
        if not pat:
            continue
        rows.append({"pattern": pat, "type": "Company", "kind": "organization", "keep": s, "loser": l,
                     "keep_name": a.get("name"), "loser_name": b.get("name"),
                     "why": "; ".join(x for x in [DESC[pat], r.get("note") or ""] if x),
                     "differs": "; ".join(f"{n}: {x} / {y}" for n, x, y in allc if n in conf or n == "Job title")})
    bad = read_csv(latest(pdir, "person_dedup_bad_data_*.csv"))
    return rows, bad


def existing_pairs(sh) -> set:
    seen = set()
    for ws in sh.worksheets():
        for row in ws.get_all_values(value_render_option="FORMULA")[1:]:
            ids = [int(x) for x in re.findall(r"/(?:person|organization)/(\d+)", " ".join(map(str, row)))]
            if len(ids) >= 2:
                seen.add(frozenset(ids[:2]))
    return seen


def blocked_pairs(root: Path) -> set:
    base = root / dc.DEDUP_OUT_REL
    out = set()
    f = base / "do_not_merge.json"
    if f.exists():
        out |= {frozenset(x["ids"]) for x in json.loads(f.read_text(encoding="utf-8-sig"))}
    for led in (base / "persons" / "merged_ledger.jsonl", base / "orgs" / "merged_ledger.jsonl"):
        if led.exists():
            for line in led.read_text(encoding="utf-8").splitlines():
                try:
                    out.add(frozenset([int(json.loads(line)["loser"])]))
                except (ValueError, KeyError):
                    pass
    return out


def ensure_tabs(sh):
    tabs = {w.title: w for w in sh.worksheets()}
    reqs = []
    for title, hdr in (("Pattern", ["Code", "Sure?", "Pattern", "Goes to", "Pairs today"]),
                       (ds.SCHED_TAB, SCHED_HDR), ("Bad data", BAD_HDR)):
        if title not in tabs:
            tabs[title] = sh.add_worksheet(title=title, rows=200, cols=len(hdr))
            tabs[title].update(range_name="A1", values=[hdr])
            reqs.append({"repeatCell": {"range": {"sheetId": tabs[title].id, "startRowIndex": 0, "endRowIndex": 1},
                         "cell": {"userEnteredFormat": {"textFormat": {"bold": True},
                                  "backgroundColor": {"red": 0.9, "green": 0.93, "blue": 0.98}}},
                         "fields": "userEnteredFormat(textFormat,backgroundColor)"}})
            reqs.append({"updateSheetProperties": {"properties": {"sheetId": tabs[title].id,
                         "gridProperties": {"frozenRowCount": 1}}, "fields": "gridProperties.frozenRowCount"}})
    # Marcella renames/reorders columns: a header is written ONLY when row 1 is empty (2026-11-20).
    for t, h in ((ds.SCHED_TAB, SCHED_HDR), (ds.TAB, REVIEW_HDR)):
        if not any(str(c).strip() for c in tabs[t].row_values(1)):
            if tabs[t].col_count < len(h):
                tabs[t].add_cols(len(h) - tabs[t].col_count)
            tabs[t].update(range_name="A1", values=[h])
    rv = tabs[ds.TAB]
    sid, s2 = rv.id, tabs[ds.SCHED_TAB].id
    rhead = [str(c).strip().lower() for c in rv.row_values(1)]
    if "kodie's recommendation" in rhead:  # same choices as Decision, found by header name
        rc = rhead.index("kodie's recommendation")
        reqs.append({"setDataValidation": {"range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 20000,
                                                     "startColumnIndex": rc, "endColumnIndex": rc + 1},
                                           "rule": {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": o} for o in ds.REC_OPTS]},
                                                    "showCustomUi": True, "strict": True}}})
    reqs += [
        {"setDataValidation": {"range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 20000,
                                         "startColumnIndex": 0, "endColumnIndex": 1},
                               "rule": {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": o} for o in DECISION_OPTS]},
                                        "showCustomUi": True, "strict": True}}},
        {"setDataValidation": {"range": {"sheetId": s2, "startRowIndex": 1, "endRowIndex": 20000,
                                         "startColumnIndex": 0, "endColumnIndex": 1},
                               "rule": {"condition": {"type": "BOOLEAN"}}}},
        {"repeatCell": {"range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1},
                        "cell": {"userEnteredFormat": {"textFormat": {"bold": True},
                                 "backgroundColor": {"red": 0.9, "green": 0.93, "blue": 0.98}, "wrapStrategy": "WRAP"}},
                        "fields": "userEnteredFormat(textFormat,backgroundColor,wrapStrategy)"}},
        {"repeatCell": {"range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 20000, "startColumnIndex": 1, "endColumnIndex": 12},
                        "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP", "verticalAlignment": "TOP"}},
                        "fields": "userEnteredFormat(wrapStrategy,verticalAlignment)"}},
    ]
    for i, w in ((10, 70), (11, 220)):
        reqs.append({"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1},
                                                   "properties": {"pixelSize": w}, "fields": "pixelSize"}})
    sh.batch_update({"requests": reqs})
    return tabs


SCHED_KEYS = ["dnm", "pattern", "type", "keep_name", "keep", "loser_name", "loser", "added", "merges_on",
              "status", "action", "linkedin_says"]          # order of the lists built below
REVIEW_KEYS = ["decision", "type", "recommend", "why", "keep_name", "keep", "loser_name", "loser", "differs",
               "status", "pattern", "linkedin_says"]
REVIEW_ALIASES = {"decision": ["decision"], "type": ["type"], "recommend": ["kodie's recommendation"],
                  "why": ["why i'm not sure"], "keep_name": ["keep"], "keep": ["keep record"],
                  "loser_name": ["merge in"], "loser": ["merge-in record"],
                  "differs": ["what differs (saved as a note on the kept record)", "what differs"],
                  "status": ["status"], "pattern": ["pattern"], "linkedin_says": ["linkedin says"]}


def append(ws, rows: list) -> None:
    """Write new rows under the tab's CURRENT headers (matched by name), whatever their order."""
    if not rows:
        return
    header = ws.row_values(1)
    if ws.title == ds.SCHED_TAB:
        keys, cmap = SCHED_KEYS, ds.header_map(header, ds.SCHED_ALIASES, {})
    elif ws.title == ds.TAB:
        keys, cmap = REVIEW_KEYS, ds.header_map(header, REVIEW_ALIASES, {})
    else:
        keys, cmap = None, None
    if keys:
        missing = [k for k in keys if cmap.get(k) is None and k not in ("status", "differs", "linkedin_says")]
        if missing:
            raise RuntimeError(f"tab '{ws.title}' has no column for {missing} - check the header names")
        width = max(len(header), max(v for v in cmap.values() if v is not None) + 1)
        placed = []
        for r in rows:
            out = [""] * width
            for k, v in zip(keys, r):
                if cmap.get(k) is not None:
                    out[cmap[k]] = v
            placed.append(out)
        rows = placed
    grid = ws.get_all_values()
    last = 1
    for n, r in enumerate(grid, start=1):
        if any(str(c).strip() for c in r[1:]):
            last = n
    need = last + len(rows) + 10
    if ws.row_count < need:
        ws.add_rows(need - ws.row_count)
    for i in range(0, len(rows), 500):
        ws.update(range_name=f"A{last + 1 + i}", values=rows[i:i + 500], value_input_option="USER_ENTERED")


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--report", action="store_true")
    g.add_argument("--examples", type=int)
    g.add_argument("--fill", action="store_true")
    ap.add_argument("--patterns", default=None, help="With --examples: only these codes, e.g. S1,S2,U6")
    ap.add_argument("--max-lookups", type=int, default=200, help="LinkedIn reads (Bright Data) for new U1 pairs")
    ap.add_argument("--capy-root", default=None)
    a = ap.parse_args()
    root = dc.find_capy_root(a.capy_root, HERE)
    dc.bootstrap(root)
    sys.path.insert(0, str(root / "gocapy-claude-plugin/go-capy-outreach/scripts"))
    rows, bad = build(root)
    counts = {p[0]: 0 for p in PATTERNS}
    for r in rows:
        counts[r["pattern"]] += 1
    counts["X1"] = len(bad)
    summary = " ".join(f"{k}={v}" for k, v in counts.items() if k != "X2")
    if a.report:
        print(json.dumps(counts, indent=1))
        print(f"RESULT: patterns report {summary}")
        return 0

    import capy_env  # noqa: E402
    import gspread  # noqa: E402
    from google.oauth2.service_account import Credentials  # noqa: E402
    state = json.loads((root / dc.DEDUP_OUT_REL / "state.json").read_text(encoding="utf-8-sig"))
    gc = gspread.authorize(Credentials.from_service_account_file(
        capy_env.get("GOOGLE_SHEETS_SA_KEY"), scopes=["https://www.googleapis.com/auth/spreadsheets"]))
    sh = gc.open_by_key(state["review_sheet_id"])
    tabs = ensure_tabs(sh)
    tabs["Pattern"].clear()
    tabs["Pattern"].update(range_name="A1", values=[["Code", "Sure?", "Pattern", "Goes to", "Pairs today"]]
                            + [[c, s, d, w, counts.get(c, "") if c != "X2" else "-"] for c, s, d, w in PATTERNS]
                            + [[], [f"Updated {ds.TODAY}. Sure = the pattern AND no disagreement on ICP, email, phone or LinkedIn (companies: website, ICP, industry); "
                                    "other differences (title, research, address...) are saved in a note on merge. Sure rows merge the night after they are added "
                                    "unless 'Do not merge' is ticked."]])
    seen, blocked = existing_pairs(sh), blocked_pairs(root)

    def fresh(r):
        pair = frozenset([r["keep"], r["loser"]])
        return pair not in seen and pair not in blocked and frozenset([r["loser"]]) not in blocked

    review, sched, jobs = [], [], []
    per = {}
    only = set((a.patterns or "").upper().split(",")) - {""}
    merges_on = (datetime.date.today() + datetime.timedelta(days=HOLD_DAYS)).isoformat()
    for r in rows:
        if not fresh(r):
            continue
        sure = r["pattern"].startswith("S")
        if a.examples is not None:
            if (only and r["pattern"] not in only) or per.get(r["pattern"], 0) >= a.examples:
                continue
            per[r["pattern"]] = per.get(r["pattern"], 0) + 1
        seen.add(frozenset([r["keep"], r["loser"]]))
        if r["pattern"] == "U1":
            jobs.append(r)
        elif sure:
            sched.append([False, r["pattern"], r["type"], r["keep_name"], link(r["kind"], r["keep"]),
                          r["loser_name"], link(r["kind"], r["loser"]), ds.TODAY, merges_on, "", "Merge", ""])
        else:
            pick, why = ds.split_rec(RECOMMEND[r["pattern"]], r["why"])
            if pick in SCHED_PICKS:  # Marcella 2026-11-25: a row with Kodie's pick goes straight to Scheduled
                sched.append([False, r["pattern"], r["type"], r["keep_name"], link(r["kind"], r["keep"]),
                              r["loser_name"], link(r["kind"], r["loser"]), ds.TODAY, merges_on, "", pick, ""])
                continue
            review.append(["", r["type"], pick, why, r["keep_name"], link(r["kind"], r["keep"]),
                           r["loser_name"], link(r["kind"], r["loser"]),
                           (f"Differs: {r['differs']}" if r["differs"] else ""), "", r["pattern"], ""])
    # U1 job changes: read each LinkedIn profile (known URL only, 1 record each), then route.
    nlook = 0
    if jobs:
        persons, _ = load_snapshot(root)
        jobs = jobs[:a.max_lookups]  # the rest wait for the next run (not written anywhere yet)
        def url(r):
            return (ds._norm_li(persons[r["keep"]].get(ds.PERSON_LINKEDIN) or "")
                    or ds._norm_li(persons[r["loser"]].get(ds.PERSON_LINKEDIN) or ""))
        found = ds.lookup_many([url(r) for r in jobs])
        nlook = len({url(r) for r in jobs} - {""})
        for r in jobs:
            k, l = persons[r["keep"]], persons[r["loser"]]
            now = found.get(url(r)) if url(r) else None
            action, swap, rec = ds.decide_job_change(now, k.get("org_name") or "", l.get("org_name") or "")
            if swap:
                r = {**r, "keep": r["loser"], "loser": r["keep"], "keep_name": r["loser_name"], "loser_name": r["keep_name"]}
            says = f"Works at: {now} (LinkedIn, {ds.TODAY})" if now else ("No current job listed" if now == "" else "Profile not readable")
            if action:
                sched.append([False, "U1", "Person", r["keep_name"], link("person", r["keep"]), r["loser_name"],
                              link("person", r["loser"]), ds.TODAY, merges_on, "", action, says])
            else:
                pick, why = ds.split_rec(rec, r["why"])
                if pick in SCHED_PICKS:
                    sched.append([False, "U1", "Person", r["keep_name"], link("person", r["keep"]), r["loser_name"],
                                  link("person", r["loser"]), ds.TODAY, merges_on, "", pick, says])
                    continue
                review.append(["", "Person", pick, why, r["keep_name"], link("person", r["keep"]),
                               r["loser_name"], link("person", r["loser"]),
                               (f"Differs: {r['differs']}" if r["differs"] else ""), "", "U1", says])
    append(tabs[ds.TAB], review)
    append(tabs[ds.SCHED_TAB], sched)
    nbad = 0
    if a.fill:
        have = {frozenset(map(int, re.findall(r"/person/(\d+)", " ".join(map(str, x)))))
                for x in tabs["Bad data"].get_all_values(value_render_option="FORMULA")[1:]}
        badrows = [[b["shared"], b["value"], b["name_a"], link("person", b["id_a"]), b["org_a"],
                    b["name_b"], link("person", b["id_b"]), b["org_b"]]
                   for b in bad if frozenset([int(b["id_a"]), int(b["id_b"])]) not in have]
        append(tabs["Bad data"], badrows)
        nbad = len(badrows)
    print(f"RESULT: patterns added review={len(review)} scheduled={len(sched)} bad={nbad} linkedin_reads={nlook} | {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
