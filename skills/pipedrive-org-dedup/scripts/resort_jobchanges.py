"""Re-sort the U1 job-change rows on BOTH tabs with the current company matcher, using the LinkedIn
answers already saved in "LinkedIn says" (no new Bright Data lookups). Marcella 2026-11-19.
- Scheduled Update: U1 rows with no Status and not ticked -> keep (Action updated, swapped if
  needed) or move to To review.
- To review: U1 rows with no Decision and no Status -> move to Scheduled Update when the answer is
  now clear, else refresh the recommendation.
Columns are found by header name.   python resort_jobchanges.py [--dry-run]
"""
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import dedup_common as dc  # noqa: E402
import dedup_patterns as dp  # noqa: E402
import dedup_sheet as ds  # noqa: E402

REVIEW_ALIASES = {"decision": ["decision"], "type": ["type"], "recommend": ["kodie's recommendation"],
                  "why": ["why i'm not sure"], "keep_name": ["keep"], "keep": ["keep record"],
                  "loser_name": ["merge in"], "loser": ["merge-in record"], "differs": ["what differs (saved as a note on the kept record)"],
                  "status": ["status"], "pattern": ["pattern"], "linkedin_says": ["linkedin says"]}


def main() -> int:
    dry = "--dry-run" in sys.argv
    root = dc.find_capy_root(None, Path(__file__).parent)
    dc.bootstrap(root)
    sys.path.insert(0, str(root / "gocapy-claude-plugin/go-capy-outreach/scripts"))
    import capy_env  # noqa: E402
    import gspread  # noqa: E402
    from google.oauth2.service_account import Credentials  # noqa: E402
    persons, orgs = dp.load_snapshot(root)

    def org_name(p):
        o = p.get("org_id")
        oid = o.get("value") if isinstance(o, dict) else o
        return p.get("org_name") or (o.get("name") if isinstance(o, dict) else "") or (orgs.get(oid) or {}).get("name") or ""

    def decide(row, C):
        ids = [int(x) for x in re.findall(r"/person/(\d+)", " ".join(map(str, row)))]
        if len(ids) < 2:
            return None, False, "record ids missing"
        k, l = persons.get(ids[0]) or {}, persons.get(ids[1]) or {}
        says = str(row[C["linkedin_says"]])
        m = re.match(r"Works at: (.*) \(LinkedIn", says)
        now = m.group(1).strip() if m else ("" if "No current job" in says else None)
        return ds.decide_job_change(now, org_name(k), org_name(l))

    state = json.loads((root / dc.DEDUP_OUT_REL / "state.json").read_text(encoding="utf-8-sig"))
    gc = gspread.authorize(Credentials.from_service_account_file(
        capy_env.get("GOOGLE_SHEETS_SA_KEY"), scopes=["https://www.googleapis.com/auth/spreadsheets"]))
    sh = gc.open_by_key(state["review_sheet_id"])
    ws_s, ws_r = sh.worksheet(ds.SCHED_TAB), sh.worksheet(ds.TAB)
    gs, gr = ws_s.get_all_values(value_render_option="FORMULA"), ws_r.get_all_values(value_render_option="FORMULA")
    S = ds.header_map(gs[0], ds.SCHED_ALIASES, ds.SCOL)
    R = ds.header_map(gr[0], REVIEW_ALIASES, ds.COL)
    ws_w, wr_w = len(gs[0]), len(gr[0])
    sched_body = [list(r) + [""] * (ws_w - len(r)) for r in gs[1:] if any(str(c).strip() for c in r[1:])]
    rev_body = [list(r) + [""] * (wr_w - len(r)) for r in gr[1:] if any(str(c).strip() for c in r[1:])]
    today = datetime.date.today()
    runs_on = (today + datetime.timedelta(days=dp.HOLD_DAYS)).isoformat()
    tally = Counter()
    new_sched, new_rev = [], []

    def swap(row, C):
        row = list(row)
        for a, b in (("keep_name", "loser_name"), ("keep", "loser")):
            row[C[a]], row[C[b]] = row[C[b]], row[C[a]]
        return row

    for r in sched_body:
        ticked = str(r[S["dnm"]]).strip().upper() in ("TRUE", "YES", "X")
        if r[S["pattern"]] != "U1" or str(r[S["status"]]).strip() or ticked:
            new_sched.append(r)
            continue
        action, sw, rec = decide(r, S)
        old = r[S["action"]]
        if action:
            r = swap(r, S) if sw else r
            r[S["action"]] = action
            new_sched.append(r)
            tally[f"Scheduled: {old} -> {action}{' (swapped)' if sw else ''}"] += 1
        else:
            out = [""] * wr_w
            out[R["type"]], out[R["pattern"]] = "Person", "U1"
            out[R["recommend"]], out[R["why"]] = ds.split_rec(
                rec, f"{dp.DESC['U1']}; was scheduled as '{old}' before the 2026-11-19 re-check")
            for k in ("keep_name", "keep", "loser_name", "loser", "linkedin_says"):
                out[R[k]] = r[S[k]]
            new_rev.append(out)
            tally[f"Scheduled: {old} -> To review"] += 1
    kept_rev = []
    for r in rev_body:
        if r[R["pattern"]] != "U1" or str(r[R["decision"]]).strip() or str(r[R["status"]]).strip():
            kept_rev.append(r)
            continue
        action, sw, rec = decide(r, R)
        if action:
            r = swap(r, R) if sw else r
            out = [""] * ws_w
            out[S["dnm"]], out[S["pattern"]], out[S["type"]], out[S["action"]] = False, "U1", "Person", action
            for k in ("keep_name", "keep", "loser_name", "loser", "linkedin_says"):
                out[S[k]] = r[R[k]]
            out[S["added"]], out[S["merges_on"]] = today.isoformat(), runs_on
            new_sched.append(out)
            tally[f"To review -> Scheduled: {action}{' (swapped)' if sw else ''}"] += 1
        else:
            why = re.sub(r"^Kodie: .*?(?: \| |$)", "", str(r[R["why"]]))  # drop the old reasoning, keep the rest
            r[R["recommend"]], r[R["why"]] = ds.split_rec(rec, why)
            kept_rev.append(r)
            tally["To review: stays"] += 1
    kept_rev += new_rev
    for k, v in sorted(tally.items()):
        print(v, k)
    print(f"Scheduled Update rows: {len(sched_body)} -> {len(new_sched)} | To review rows: {len(rev_body)} -> {len(kept_rev)}")
    if dry:
        return 0
    for ws, body, old_n, w in ((ws_s, new_sched, len(gs) - 1, ws_w), (ws_r, kept_rev, len(gr) - 1, wr_w)):
        need = len(body) + 10
        if ws.row_count < need + 1:
            ws.add_rows(need + 1 - ws.row_count)
        last_col = gspread.utils.rowcol_to_a1(1, w).rstrip("1")
        ws.batch_clear([f"B2:{last_col}{max(old_n, len(body)) + 1}"])
        if body:
            ws.update(range_name="A2", values=body, value_input_option="USER_ENTERED")
    print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
