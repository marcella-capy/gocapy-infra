"""Act on Marcella's decisions in the duplicate review Google Sheet (companies + people).

Sheet id: gocapy-claude-plugin/go-capy-outreach/shared-references/dedup/state.json
(`review_sheet_id`). Tab "To review"; column A "Decision" is a dropdown:

  Merge                   merge the "Merge in" record into the "Keep" record (API merge with
                          audit + joined-field repair via dedup_common.execute_merges). Any field
                          where the two records disagreed is saved in a note on the kept record.
  Do not merge            nothing changes; the pair goes to dedup/do_not_merge.json and is never
                          proposed again.
  Delete keep record      delete the "Keep" record. Its details and the text of its notes are
  Delete merge-in record  first copied into a note on the record that stays. A company that still
                          has people or deals is never deleted (use Merge).
  Retired                 people only: Person ICP = No on BOTH records + a note on each.
  Switched orgs           people only: Person ICP = No on the "Merge in" record (the old company)
                          + a note on it and on the "Keep" record (the new company).
  ICP = No for Both       people only (Marcella 2026-11-20): both records are OLD jobs - the person
                          has moved on again (switched companies twice). Person ICP = No on BOTH
                          records + a note on each. Nothing is merged or deleted.
  Kodie's recommendation  do whatever the "Kodie's recommendation" dropdown on that row says
                          (blank there = "Not done", she picks). Kodie's reasoning is in
                          "Why I'm not sure".

Only rows with a Decision and an empty Status are acted on; Status gets what was done + date.
Names, phones and emails are never written. Stops at the Pipedrive token brake.

    python dedup_sheet.py            # act on the sheet
    python dedup_sheet.py --dry-run  # show what it would do, change nothing
Ends with a RESULT: line.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dedup_common as dc  # noqa: E402

TAB = "To review"
COL = {"decision": 0, "type": 1, "keep_name": 4, "keep": 5, "loser_name": 6, "loser": 7, "status": 9,
       "pattern": 10, "linkedin_says": 11}
SCHED_TAB = "Scheduled Update"
SCOL = {"dnm": 0, "pattern": 1, "type": 2, "keep_name": 3, "keep": 4, "loser_name": 5, "loser": 6,
        "added": 7, "merges_on": 8, "status": 9, "action": 10, "linkedin_says": 11}
# Columns are found by HEADER NAME (Marcella reorders/renames them); these are the accepted names.
REVIEW_ALIASES = {"decision": ["decision"], "type": ["type"], "recommend": ["kodie's recommendation"],
                  "why": ["why i'm not sure"], "keep_name": ["keep"], "keep": ["keep record"],
                  "loser_name": ["merge in"], "loser": ["merge-in record"],
                  "differs": ["what differs (saved as a note on the kept record)", "what differs"],
                  "status": ["status"], "pattern": ["pattern"], "linkedin_says": ["linkedin says"]}
SCHED_ALIASES = {"dnm": ["do not action", "do not merge"], "pattern": ["pattern"], "type": ["type"],
                 "action": ["action"], "keep_name": ["keep"], "keep": ["keep record"],
                 "loser_name": ["merge in"], "loser": ["merge-in record"], "added": ["added on"],
                 "merges_on": ["merges on", "runs on"], "status": ["status"], "linkedin_says": ["linkedin says"]}


def header_map(header: list, aliases: dict, fallback: dict) -> dict:
    low = [str(h).strip().lower() for h in header]
    out = {}
    for key, names in aliases.items():
        idx = next((low.index(n) for n in names if n in low), None)
        out[key] = idx if idx is not None else fallback.get(key)
    return out


def as_date(v) -> str:
    """Sheet date -> 'YYYY-MM-DD' (handles text dates and Google serial numbers)."""
    v = str(v).strip()
    if re.fullmatch(r"\d{5}(\.0+)?", v):
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v)))).isoformat()
    return v[:10]


PERSON_ICP = "1a8684b9333f530c727f9bff307391d3d200c897"
PERSON_LINKEDIN = "cf2472711fcbe2a22cef32aea82f1a5a555761a8"
BD_SCRIPTS = Path(r"gocapy-enrichment-icp/enrichment-icp/skills/person-research-agent-v3/scripts")
DECISIONS = {"merge", "do not merge", "delete keep record", "delete merge-in record",
             "retired", "switched orgs", "left both companies", "icp = no for both"}
# Fields never worth a "differs" line (ids, counters, timestamps, derived values).
_SKIP = {"id", "add_time", "update_time", "first_char", "cc_email", "company_id", "label_ids",
         "visible_to", "org_name", "owner_name", "picture_id", "primary_email", "active_flag",
         "delete_time", "country_code", "first_name", "last_name"}
TODAY = datetime.date.today().isoformat()


def _flat(v):
    if isinstance(v, dict):
        return v.get("name") or v.get("value")
    if isinstance(v, list):
        return ", ".join(sorted(str(_flat(x)) for x in v if _flat(x) not in (None, "")))
    return v


def _blank(v) -> bool:
    return v in (None, "", 0, [], False)


def _skip(k: str) -> bool:
    return (k in _SKIP or k.endswith("_count") or "activity" in k or "mail_time" in k
            or k.startswith("address_") or k.endswith("_id") and k not in ("org_id", "owner_id"))


def field_names(root: Path, entity: str) -> dict:
    cache = root / "gocapy-claude-plugin/go-capy-outreach/shared-references/pipedrive-cache"
    files = sorted(cache.glob("fields_*.json"))
    if not files:
        return {}
    f = json.loads(files[-1].read_text(encoding="utf-8-sig"))
    by = f.get("person_by_key" if entity == "persons" else "org_by_key") or {}
    return {k: (v.get("name") if isinstance(v, dict) else str(v)) for k, v in by.items()}


def differences(keep: dict, other: dict, names: dict) -> list:
    """Lines for fields set on both records with different values."""
    out = []
    for k in sorted(set(keep) | set(other)):
        if _skip(k):
            continue
        a, b = _flat(keep.get(k)), _flat(other.get(k))
        if _blank(a) or _blank(b) or str(a).strip() == str(b).strip():
            continue
        out.append(f"{names.get(k, k)}: {str(b)[:20000]}")
    return out


def details(rec: dict, names: dict) -> list:
    out = []
    for k in sorted(rec):
        if _skip(k):
            continue
        v = _flat(rec.get(k))
        if not _blank(v):
            out.append(f"{names.get(k, k)}: {str(v)[:20000]}")
    return out


EMAIL_VALIDATION = "e6314b70c8ff11d9d68ef9cf6a58c96cae10dfb3"


def _email_ok(rec: dict) -> bool:
    """Person's Email Validation says the address is good ('valid' or 'ok')."""
    return str(rec.get(EMAIL_VALIDATION) or "").strip().lower() in ("valid", "ok")


def sheet_status(status: str) -> str:
    """What goes in the sheet's Status cell (Marcella 2026-11-19: just 'Done'; the detail stays in
    the log and the audit file). Failures keep their reason so she can see why."""
    return status if status.startswith(("Not done", "(dry", CLOSED_GONE)) or not status else "Done"


def ids_from(cell: str) -> "int | None":
    m = re.search(r"/(?:person|organization)/(\d+)", cell or "") or re.search(r"#?(\d+)", cell or "")
    return int(m.group(1)) if m else None


class PD:
    def __init__(self, pd_call, dry: bool):
        self.call, self.dry = pd_call, dry

    def get(self, entity, rid):
        return dc._get(self.call, entity, rid)

    def note(self, entity, rid, lines: list) -> bool:
        body = {("person_id" if entity == "persons" else "org_id"): rid,
                "content": "<br>".join(html.escape(x) for x in lines)}
        if self.dry:
            dc.log(f"[dry] note on {entity} {rid}: {lines[0]}")
            return True
        r = self.call("POST", "/notes", body=body, api_version="v1")
        return isinstance(r, dict) and r.get("success") is True

    def notes_text(self, entity, rid) -> list:
        key = "person_id" if entity == "persons" else "org_id"
        r = self.call("GET", "/notes", query=[f"{key}={rid}", "limit=100"], api_version="v1")
        rows = (r or {}).get("data") or []
        return [re.sub(r"<[^>]+>", " ", n.get("content") or "").strip() for n in rows]

    def set_icp_no(self, rid) -> bool:
        if self.dry:
            dc.log(f"[dry] Person ICP = No on person {rid}")
            return True
        r = self.call("PUT", f"/persons/{rid}", body={PERSON_ICP: "No"}, api_version="v1")
        return isinstance(r, dict) and r.get("success") is not False

    def delete(self, entity, rid) -> bool:
        if self.dry:
            dc.log(f"[dry] delete {entity} {rid}")
            return True
        r = self.call("DELETE", f"/{entity}/{rid}", api_version="v1")
        return isinstance(r, dict) and r.get("success") is True


def _norm_li(u: str) -> str:
    u = (u or "").strip().lower().split("?")[0].rstrip("/")
    # Bare "linkedin.com/in/x" (no scheme) must also get https://www. - Bright Data 400s the whole batch otherwise.
    return re.sub(r"^(https?://)?(www\.|[a-z]{2}\.)?", "https://www.", u) if "linkedin.com/in/" in u else ""


def _co(s: str) -> str:
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())
    s = re.sub(r"\b(inc|llc|corp|corporation|co|company|ltd|group|holdings|the)\b", " ", s)
    return " ".join(s.split())


_GROUPS = None


def _squash(s: str) -> str:
    s = (s or "").lower().strip()
    s = re.sub(r"^https?://", "", s)
    s = re.sub(r"^www\.", "", s)
    s = re.sub(r"\.(com|net|org|us|co|io|aero)(/.*)?$", "", s)  # a website used as a company name
    s = _co(s)
    return s.replace(" ", "")


def _groups() -> list:
    global _GROUPS
    if _GROUPS is None:
        f = HERE.parent / "references" / "company-parent-groups.json"
        _GROUPS = json.loads(f.read_text(encoding="utf-8-sig"))["groups"] if f.exists() else []
    return _GROUPS


def _hit(name: str, token: str) -> bool:
    """A parent-group token matches a squashed name: exact, or a long token inside it."""
    return name == token or (len(token) >= 6 and token in name) or (len(token) >= 5 and name.startswith(token))


def _same_co(a: str, b: str) -> bool:
    """Same employer? Ignores spaces/punctuation/legal suffixes, reads a website used as a name,
    and treats parent groups in references/company-parent-groups.json as one company."""
    x, y = _squash(a), _squash(b)
    if not x or not y:
        return False
    if x == y or (min(len(x), len(y)) >= 6 and (x in y or y in x)):
        return True
    if len(x) >= 14 and len(y) >= 14 and x[:14] == y[:14]:  # 'Cleveland Electric Labs' / '... Laboratories'
        return True
    for g in _groups():
        if any(_hit(x, t) for t in g) and any(_hit(y, t) for t in g):
            return True
    return False


def linkedin_lookup(pd: PD, keep: int, loser: int, dry: bool):
    """Read the person's LinkedIn profile from a KNOWN url via Bright Data (1 billed record).
    Never searches by name (Marcella 2026-11-06). Returns (status, {"says", "recommend"} | None)."""
    k, l = pd.get("persons", keep), pd.get("persons", loser)
    if not k or not l:
        return "Not done: one of the records is gone", None
    url = _norm_li(k.get(PERSON_LINKEDIN) or "") or _norm_li(l.get(PERSON_LINKEDIN) or "")
    if not url:
        return "Not done: no LinkedIn on either record (no name search)", None
    if dry:
        return f"(dry run) would look up {url}", None
    import importlib.util  # noqa: PLC0415
    root = dc.find_capy_root(None, HERE)
    spec = importlib.util.spec_from_file_location("brightdata_linkedin",
                                                  root / BD_SCRIPTS / "brightdata_linkedin.py")
    bd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bd)
    assert bd.DISCOVER_DISABLED, "name search must stay disabled"
    env = bd.load_env()
    key = env.get("BRIGHTDATA_API_KEY")
    if not key:
        return "Not done: Bright Data key missing", None
    ds = env.get("BRIGHTDATA_LINKEDIN_DATASET_ID") or bd.DEFAULT_DATASET_ID
    snap = bd.trigger([url], key, ds)
    bd.wait_until_ready(snap, key)
    recs = [r for r in bd.fetch_snapshot(snap, key) if isinstance(r, dict)]
    dc.log(f"[credits] brightdata kind=enrich records={len(recs)} (dedup linkedin lookup)")
    r = recs[0] if recs else {}
    if not r or r.get("error"):
        return "Not done: LinkedIn profile could not be read (1 lookup used)", {"says": "Profile not readable", "recommend": "Look at it by hand"}
    cc = r.get("current_company") or {}
    now = (cc.get("name") if isinstance(cc, dict) else str(cc)) or r.get("current_company_name") or ""
    kc, lc = _flat(k.get("org_id")) or "", _flat(l.get("org_id")) or ""
    lname = lc or "no company on it"
    kname = kc or "no company on it"
    says = f"Works at: {now or 'no current company listed'} (LinkedIn, {TODAY})"
    if not now:
        rec = "LinkedIn shows no current job: likely Retired or between jobs."
    elif _same_co(now, kc) and not _same_co(now, lc):
        rec = f"Still at {kc}: choose Switched orgs (the Merge-in record, {lname}, is the old job)."
    elif _same_co(now, lc) and not _same_co(now, kc):
        rec = f"LinkedIn says {lc}, the 'Merge in' record. The Keep record ({kname}) is the old job: swap and choose Switched orgs, or Delete keep record."
    elif _same_co(now, kc) and _same_co(now, lc):
        rec = "Both records are at the company LinkedIn shows: choose Merge."
    else:
        rec = f"Now at {now}, neither record's company: choose Retired (no longer reachable at either)."
    return f"Looked up {TODAY} - pick a Decision", {"says": says, "recommend": rec}


def _bd():
    import importlib.util  # noqa: PLC0415
    root = dc.find_capy_root(None, HERE)
    spec = importlib.util.spec_from_file_location("brightdata_linkedin", root / BD_SCRIPTS / "brightdata_linkedin.py")
    bd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bd)
    assert bd.DISCOVER_DISABLED, "name search must stay disabled"
    env = bd.load_env()
    return bd, env.get("BRIGHTDATA_API_KEY"), env.get("BRIGHTDATA_LINKEDIN_DATASET_ID") or bd.DEFAULT_DATASET_ID


def lookup_many(urls: list, chunk: int = 250) -> dict:
    """{normalized url: current company ('' = none listed) or None (unreadable)} for KNOWN profile
    URLs only - one billed record per URL. Never a name search."""
    bd, key, ds_id = _bd()
    if not key:
        raise RuntimeError("Bright Data key missing")
    out = {}
    # Only well-formed profile URLs: one bad line makes Bright Data reject the whole batch (400).
    # Skipped ones stay out of `out` -> "Profile not readable" -> To review.
    urls = [u for u in dict.fromkeys(urls) if u and re.fullmatch(r"https://www\.linkedin\.com/in/[^\s/?#]+", u)]
    # Never pay twice: results are cached per URL (li_cache.json) and a triggered batch's snapshot id
    # is saved (li_pending.json) BEFORE waiting, so a timeout/crash resumes that snapshot on rerun.
    import hashlib
    sdir = dc.find_capy_root(None, HERE) / dc.DEDUP_OUT_REL
    cache_f, pend_f = sdir / "li_cache.json", sdir / "li_pending.json"
    def _load(f):
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return {}
    def _save(f, d):
        f.write_text(json.dumps(d, indent=0), encoding="utf-8")
    cache, pend = _load(cache_f), _load(pend_f)
    todo = [u for u in urls if u not in cache]
    for i in range(0, len(todo), chunk):
        part = todo[i:i + chunk]
        h = hashlib.sha1("\n".join(sorted(part)).encode()).hexdigest()
        snap = pend.get(h)
        if not snap:
            snap = bd.trigger(part, key, ds_id)
            pend[h] = snap
            _save(pend_f, pend)
        bd.wait_until_ready(snap, key, timeout=3600)
        recs = [r for r in bd.fetch_snapshot(snap, key) if isinstance(r, dict)]
        dc.log(f"[credits] brightdata kind=enrich records={len(recs)} snapshot={snap} (dedup job-change lookups {i + len(part)}/{len(todo)})")
        got = {}
        for r in recs:
            inp = r.get("input") if isinstance(r.get("input"), dict) else {}
            u = _norm_li(inp.get("url") or r.get("input_url") or r.get("url") or "")
            if not u:
                continue
            if r.get("error") or r.get("error_code"):
                got.setdefault(u, None)
                continue
            cc = r.get("current_company") or {}
            got[u] = ((cc.get("name") if isinstance(cc, dict) else str(cc)) or r.get("current_company_name") or "").strip()
        for u in part:  # billed even when unreadable: cache None so it is not bought again
            cache[u] = got.get(u)
        _save(cache_f, cache)
        pend.pop(h, None)
        _save(pend_f, pend)
    return {u: cache.get(u) for u in urls}


def decide_job_change(now, kc: str, lc: str):
    """(action, swap, recommendation) for a same-LinkedIn / different-company pair, Keep = newer.
    action None = unsure -> To review."""
    lname, kname = lc or "no company on it", kc or "no company on it"
    if now is None:
        return None, False, "LinkedIn profile could not be read - look at it by hand."
    if not lc or not kc:
        # Marcella 2026-11-19: same name + same LinkedIn and a record with no company = same person.
        return "Merge", False, f"LinkedIn shows {now}; one record has no company - same person: merge."
    if not now:
        return None, False, "LinkedIn shows no current job - Retired, or a private profile?"
    k, l = _same_co(now, kc), _same_co(now, lc)
    if k and l:
        return "Merge", False, f"LinkedIn shows {now} - both records are that company: merge."
    if k:
        return "Switched orgs", False, f"Now at {now}: old record ({lname}) gets Person ICP = No."
    if l:
        return "Switched orgs", True, f"Now at {now}: the newer record ({kname}) is the old job - swapped."
    # Marcella 2026-11-19: never automatic - a new employer unrelated to both records goes to review.
    return None, False, f"LinkedIn shows {now}, which matches neither record's company - choose Retired, Switched orgs or Left both companies."


# "Kodie's recommendation" column = a dropdown with the SAME choices as Decision (Marcella 2026-11-20),
# so she can pick "Kodie's recommendation" in Decision (or copy the column across) to accept it.
# The reasoning text goes into "Why I'm not sure". Blank = Kodie has no pick; she must look.
REC_OPTS = ["Merge", "Do not merge", "Delete keep record", "Delete merge-in record", "Retired",
            "Switched orgs", "LinkedIn Lookup", "ICP = No for Both"]
ACCEPT = "kodie's recommendation"


def rec_pick(text: str) -> str:
    """Turn a recommendation sentence into one Decision choice ('' = no safe pick)."""
    t = (text or "").strip().lower()
    if not t or t in {o.lower() for o in REC_OPTS}:
        return next((o for o in REC_OPTS if o.lower() == t), "")
    if any(w in t for w in ("could not be read", "look at it by hand", "swap", "whole group",
                            "same company, not a division", "record ids missing")):
        return ""
    if "matches neither" in t or "neither record's company" in t:
        return "ICP = No for Both"
    if "no current job" in t:
        return "Retired"
    if "switched orgs" in t or t.startswith("still at"):
        return "Switched orgs"
    if t.startswith("linkedin lookup"):
        return "LinkedIn Lookup"
    if "probably different people" in t or t.startswith("do not merge"):
        return "Do not merge"
    if "merge" in t:
        return "Merge"
    return ""


def split_rec(text: str, why: str = "") -> tuple[str, str]:
    """(dropdown pick, why-text with Kodie's reasoning in front)."""
    pick = rec_pick(text)
    reason = "" if (text or "").strip() == pick else (text or "").strip()
    if reason and reason in (why or ""):
        return pick, why
    return pick, " | ".join(x for x in [reason and f"Kodie: {reason}", why] if x)


def actions_today(out: Path) -> int:
    """Merges/updates already attempted today (all runs), from today's action log."""
    f = out / f"sheet_actions_{TODAY.replace('-', '')}.jsonl"
    if not f.exists():
        return 0
    return sum(1 for line in f.open(encoding="utf-8") if line.strip() and '"dry_run": true' not in line)


def audit(out: Path, row: dict) -> None:
    with (out / f"sheet_actions_{TODAY.replace('-', '')}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": datetime.datetime.now().isoformat(timespec="seconds"), **row},
                            ensure_ascii=False, default=str) + "\n")


def remember_pair(root: Path, entity: str, keep: int, loser: int, dry: bool) -> None:
    """A decided pair is never proposed again, even after its row is deleted from the sheet
    (Marcella 2026-11-20). do_not_merge.json is what dedup_patterns.blocked_pairs reads."""
    if dry:
        return
    f = root / dc.DEDUP_OUT_REL / "do_not_merge.json"
    data = json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else []
    pair = sorted([int(keep), int(loser)])
    if not any(x.get("ids") == pair for x in data):
        data.append({"entity": entity, "ids": pair})
        f.write_text(json.dumps(data, indent=1), encoding="utf-8")


# A row whose record is STILL gone on its one retry is closed with this Status and never tried again
# (2026-12-10: two such rows failed every hourly run for two weeks and raised a false alert).
CLOSED_GONE = "Record no longer exists"


def retry_gone(status: str) -> bool:
    """A row that failed only because a record was already merged away is retried ONCE (2026-11-24)."""
    return status.strip().startswith("Not done: one of the records is gone")


def settle_gone(status: str, before: str) -> str:
    """Second 'gone' in a row (the row's Status already said gone) -> close the row for good."""
    return CLOSED_GONE if retry_gone(status) and retry_gone(before) else status


def survivor_map(root: Path, entity: str) -> dict:
    """loser id -> survivor id from the merged ledger."""
    f = root / dc.DEDUP_OUT_REL / ("persons" if entity == "persons" else "orgs") / "merged_ledger.jsonl"
    m = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                m[int(r["loser"])] = int(r["survivor"])
            except (ValueError, KeyError, TypeError):
                continue
    return m


def follow(chain: dict, rid: int) -> int:
    seen = set()
    while rid in chain and rid not in seen:
        seen.add(rid)
        rid = chain[rid]
    return rid


def act(dec: str, entity: str, keep: int, loser: int, pd: PD, root: Path, out: Path,
        merge_fn, budget) -> str:
    status = _act(dec, entity, keep, loser, pd, root, out, merge_fn, budget)
    if dec in ("retired", "left both companies", "icp = no for both", "switched orgs") \
            and not status.startswith("Not done"):
        remember_pair(root, entity, keep, loser, pd.dry)
    return status


def _act(dec: str, entity: str, keep: int, loser: int, pd: PD, root: Path, out: Path,
         merge_fn, budget) -> str:
    word = "person" if entity == "persons" else "company"
    names = field_names(root, entity)
    # 3+ copies of one person: an earlier row may already have merged this row's record away.
    # Follow it to the record it merged into (2026-11-24) instead of failing "gone".
    chain = survivor_map(root, entity)
    keep, loser = follow(chain, keep), follow(chain, loser)
    if keep == loser:
        return f"Merged {TODAY} (already the same record)"
    k, l = pd.get(entity, keep), pd.get(entity, loser)
    if not k or not l or k.get("active_flag") is False or l.get("active_flag") is False:
        return "Not done: one of the records is gone or already merged"
    audit(out, {"decision": dec, "entity": entity, "keep": keep, "loser": loser,
                "keep_before": k, "loser_before": l, "dry_run": pd.dry})

    if dec == "do not merge":
        remember_pair(root, entity, keep, loser, pd.dry)
        return f"Kept separate {TODAY}"

    if dec == "merge":
        # Marcella 2026-11-25: the record whose email is VALID is the one kept, so the merged
        # person keeps the good address as primary and its "valid" Email Validation.
        if entity == "persons" and _email_ok(l) and not _email_ok(k):
            dc.log(f"[sheet] keep #{loser} instead of #{keep}: its email is valid")
            keep, loser, k, l = loser, keep, l, k
        diff = differences(k, l, names)
        if pd.dry:
            dc.log(f"[dry] merge {entity} {loser} -> {keep}; {len(diff)} differing field(s) to note")
            return "(dry run) would merge"
        res = dc.execute_merges([{"loser": loser, "survivor": keep, "tier": "sheet"}],
                                entity=entity, merge_fn=merge_fn, pd_call=pd.call, out=out,
                                ledger=root / dc.DEDUP_OUT_REL / ("persons" if entity == "persons" else "orgs") / "merged_ledger.jsonl",
                                limit=1)
        if res["merged_count"] != 1:
            why = (res["failed"] or res["skipped"] or [{}])[0]
            return f"Not done: merge failed ({str(why.get('why') or why.get('response'))[:80]})"
        if diff:
            pd.note(entity, keep, [f"Merged from duplicate {word} #{loser} ({l.get('name')}) on {TODAY}. "
                                   "Values on the merged record that differed from this one:", *diff])
        return f"Merged {TODAY}"

    if dec in ("delete keep record", "delete merge-in record"):
        gone, stays = (keep, loser) if dec == "delete keep record" else (loser, keep)
        g = k if gone == keep else l
        if entity == "organizations" and (g.get("people_count") or g.get("open_deals_count")
                                          or g.get("closed_deals_count")):
            return "Not done: this company still has people or deals - choose Merge instead"
        lines = [f"Duplicate {word} #{gone} ({g.get('name')}) was deleted on {TODAY} from the duplicate review. "
                 "Its details:", *details(g, names)]
        old_notes = [] if pd.dry else [t for t in pd.notes_text(entity, gone) if t]
        if old_notes:
            lines += ["", "Its notes:", *[f"- {t[:20000]}" for t in old_notes]]
        if not pd.note(entity, stays, lines):
            return "Not done: could not save the details note, so nothing was deleted"
        if not pd.delete(entity, gone):
            return "Not done: delete failed (details note was saved)"
        return f"Deleted #{gone} {TODAY}"

    if entity != "persons":
        return f"Not done: '{dec}' only applies to people"

    if dec == "retired":
        for rid, rec in ((keep, k), (loser, l)):
            if not pd.set_icp_no(rid):
                return f"Not done: could not set Person ICP on #{rid}"
            pd.note(entity, rid, [f"Marked RETIRED on {TODAY} in the duplicate review "
                                  f"(other record #{loser if rid == keep else keep}). Person ICP set to No."])
        return f"Retired - ICP No on both {TODAY}"

    if dec == "left both companies":
        for rid in (keep, loser):
            if not pd.set_icp_no(rid):
                return f"Not done: could not set Person ICP on #{rid}"
            pd.note(entity, rid, [f"LinkedIn on {TODAY} shows this person at a different company than both "
                                  f"records (#{keep}, #{loser}). Person ICP set to No."])
        return f"Left both companies - ICP No on both {TODAY}"

    if dec == "icp = no for both":
        for rid in (keep, loser):
            other = loser if rid == keep else keep
            if not pd.set_icp_no(rid):
                return f"Not done: could not set Person ICP on #{rid}"
            pd.note(entity, rid, [f"Old record: this person has since left the company on this record and on "
                                  f"#{other} (moved on again). Marked on {TODAY} in the duplicate review. "
                                  "Person ICP set to No."])
        return f"ICP No on both {TODAY}"

    if dec == "switched orgs":
        old_org, new_org = _flat(l.get("org_id")) or "?", _flat(k.get("org_id")) or "?"
        if not pd.set_icp_no(loser):
            return f"Not done: could not set Person ICP on #{loser}"
        already = (l.get(PERSON_ICP) == "No" and not pd.dry
                   and any(f"Marked on {TODAY}" in t and "Left " in t for t in pd.notes_text(entity, loser)))
        if already:  # another row already switched this same old record today - one note is enough
            pd.note(entity, keep, [f"Previously at {old_org} (old record #{loser}, Person ICP set to No on {TODAY})."])
            return f"Switched orgs - old record ICP No {TODAY}"
        pd.note(entity, loser, [f"Left {old_org} - now at {new_org} (record #{keep}). Marked on {TODAY} "
                                "in the duplicate review. Person ICP set to No on this old record."])
        pd.note(entity, keep, [f"Previously at {old_org} (old record #{loser}, Person ICP set to No on {TODAY})."])
        return f"Switched orgs - old record ICP No {TODAY}"

    return f"Not done: unknown decision '{dec}'"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--capy-root", default=None)
    ap.add_argument("--max-merges", type=int, default=None, help="Cap Scheduled-tab merges this run.")
    ap.add_argument("--max-lookups", type=int, default=200, help="Cap LinkedIn lookups (Bright Data) per run.")
    ap.add_argument("--now", action="store_true", help="Treat Scheduled rows as due today (only on Marcella's ask).")
    ap.add_argument("--rows", default=None, help="Scheduled tab row numbers to act on, e.g. 2-24,26,27")
    ap.add_argument("--daily-cap", type=int, default=None,
                    help="Max merges/updates per calendar day across ALL runs today (Marcella 2026-11-25: 1000).")
    a = ap.parse_args()
    root = dc.find_capy_root(a.capy_root, HERE)
    if not root:
        print("RESULT: error capy root not found")
        return 2
    dc.bootstrap(root)
    sys.path.insert(0, str(root / "gocapy-claude-plugin/go-capy-outreach/scripts"))
    import capy_env  # noqa: E402
    import gspread  # noqa: E402
    from google.oauth2.service_account import Credentials  # noqa: E402
    from pipedrive_create import merge_orgs, merge_persons, pd_call  # noqa: E402

    state = json.loads((root / dc.DEDUP_OUT_REL / "state.json").read_text(encoding="utf-8-sig"))
    gc = gspread.authorize(Credentials.from_service_account_file(
        capy_env.get("GOOGLE_SHEETS_SA_KEY"), scopes=["https://www.googleapis.com/auth/spreadsheets"]))
    sh = gc.open_by_key(state["review_sheet_id"])
    out = dc.out_dir(root, "sheet")
    pd, budget = PD(pd_call, a.dry_run), dc.Budget()
    tally = {"done": 0, "failed": 0, "dry": 0, "lookups": 0, "gone": 0}
    used_today = actions_today(out)  # earlier runs today count toward --daily-cap

    def budget_ok():
        if a.daily_cap is not None and not a.dry_run and used_today + tally["done"] + tally["failed"] >= a.daily_cap:
            return False, f"daily cap {a.daily_cap} reached"
        return budget.ok()
    stop = ""

    def count(status: str) -> None:
        # A record that no longer exists is not a job failure: nothing to merge, nothing to alert on.
        if retry_gone(status) or status.startswith(CLOSED_GONE):
            tally["gone"] += 1
            return
        tally["failed"] += status.startswith("Not done")
        tally["dry"] += status.startswith("(dry")
        tally["done"] += not status.startswith(("Not done", "(dry"))

    def run_one(dec, entity, keep, loser):
        return act(dec, entity, keep, loser, pd, root, out,
                   merge_persons if entity == "persons" else merge_orgs, budget)

    # 1) To review: Marcella's Decision per row.
    ws = sh.worksheet(TAB)
    grid = ws.get_all_values(value_render_option="FORMULA")
    R = header_map(grid[0], REVIEW_ALIASES, COL)
    rwidth = max(v for v in R.values() if v is not None) + 1

    def a1(row, key):
        return gspread.utils.rowcol_to_a1(row, R[key] + 1)
    for i, row in enumerate(grid[1:], start=2):
        row = [str(x) for x in row] + [""] * (rwidth - len(row))
        dec = row[R["decision"]].strip().lower()
        if not dec or (row[R["status"]].strip() and not retry_gone(row[R["status"]])):
            continue
        if dec == ACCEPT:  # "do what Kodie recommends" = the pick in the recommendation column
            dec = rec_pick(row[R["recommend"]]).lower() if R.get("recommend") is not None else ""
            if not dec:
                dc.log(f"[sheet] row {i} Kodie's recommendation chosen but Kodie has no pick")
                tally["failed"] += 1
                if not a.dry_run:
                    ws.update_cell(i, R["status"] + 1, sheet_status("Not done: Kodie has no pick on this row - choose a Decision"))
                continue
        entity = "persons" if row[R["type"]].strip().lower() == "person" else "organizations"
        keep, loser = ids_from(row[R["keep"]]), ids_from(row[R["loser"]])
        if dec == "linkedin lookup":
            if entity != "persons" or not keep or not loser:
                status, says = "Not done: LinkedIn Lookup is for people only", None
            elif tally["lookups"] >= a.max_lookups:
                continue  # nightly cap reached; the row waits for the next run
            else:
                status, says = linkedin_lookup(pd, keep, loser, a.dry_run)
                tally["lookups"] += says is not None
            dc.log(f"[sheet] row {i} linkedin lookup keep={keep} other={loser}: {status}")
            count(status)
            if not a.dry_run:
                if says is not None:
                    ws.update(range_name=a1(i, "decision"), values=[[""]])
                    ws.update(range_name=a1(i, "linkedin_says"), values=[[says["says"]]])
                    pick, why = split_rec(says["recommend"], row[R["why"]] if R.get("why") is not None else "")
                    ws.update(range_name=a1(i, "recommend"), values=[[pick]])
                    if R.get("why") is not None:
                        ws.update(range_name=a1(i, "why"), values=[[why]])
                    status = ""  # Status stays empty so her next Decision on this row is acted on
                ws.update_cell(i, R["status"] + 1, sheet_status(status))
            continue
        if dec not in DECISIONS or not keep or not loser:
            status = "Not done: unknown decision or record id"
        else:
            ok, why = budget_ok()
            if not ok:
                stop = why
                if why.startswith("daily cap"):
                    continue  # LinkedIn Lookups further down are reads, not merges - they still run
                break
            try:
                status = run_one(dec, entity, keep, loser)
            except Exception as exc:  # noqa: BLE001 - one bad row never stops the rest
                status = f"Not done: error {str(exc)[:80]}"
        status = settle_gone(status, row[R["status"]])
        dc.log(f"[sheet] row {i} {dec} {entity} keep={keep} other={loser}: {status}")
        count(status)
        if not a.dry_run:
            ws.update_cell(i, R["status"] + 1, sheet_status(status))

    # 2) Scheduled to merge: due rows merge unless "Do not merge" is ticked. Companies first.
    if not stop:
        try:
            ws2 = sh.worksheet(SCHED_TAB)
        except gspread.exceptions.WorksheetNotFound:
            ws2 = None
        grid2 = ws2.get_all_values(value_render_option="FORMULA") if ws2 else []
        C = header_map(grid2[0], SCHED_ALIASES, SCOL) if grid2 else SCOL
        width = max(v for v in C.values() if v is not None) + 1
        wanted = None
        if a.rows:
            wanted = set()
            for part in a.rows.split(","):
                lo, _, hi = part.partition("-")
                wanted |= set(range(int(lo), int(hi or lo) + 1))
        due = []
        for i, row in enumerate(grid2[1:], start=2):
            row = [str(x) for x in row] + [""] * (width - len(row))
            if (row[C["status"]].strip() and not retry_gone(row[C["status"]])) or not row[C["keep"]].strip():
                continue
            entity = "persons" if row[C["type"]].strip().lower() == "person" else "organizations"
            keep, loser = ids_from(row[C["keep"]]), ids_from(row[C["loser"]])
            if wanted is not None and i not in wanted:
                continue
            ticked = row[C["dnm"]].strip().upper() in ("TRUE", "YES", "X")
            if ticked:
                due.append((0, i, "do not merge", entity, keep, loser, row[C["status"]]))
            elif a.now or (row[C["merges_on"]].strip() and as_date(row[C["merges_on"]]) <= TODAY):
                action = (row[C["action"]].strip() or "Merge").lower()
                due.append((1 if entity == "organizations" else 2, i, action, entity, keep, loser, row[C["status"]]))
        for _, i, dec, entity, keep, loser, before in sorted(due):
            if a.max_merges is not None and dec != "do not merge" and tally["done"] >= a.max_merges:
                break
            if not keep or not loser:
                status = "Not done: record id missing"
            else:
                ok, why = budget_ok()
                if not ok:
                    stop = why
                    break
                try:
                    status = run_one(dec, entity, keep, loser)
                except Exception as exc:  # noqa: BLE001
                    status = f"Not done: error {str(exc)[:80]}"
            status = settle_gone(status, before)
            dc.log(f"[scheduled] row {i} {dec} {entity} keep={keep} other={loser}: {status}")
            count(status)
            if not a.dry_run:
                ws2.update_cell(i, C["status"] + 1, sheet_status(status))
    print(f"RESULT: sheet done={tally['done']} not_done={tally['failed']} gone={tally['gone']} dry={tally['dry']} "
          f"lookups={tally['lookups']}" + (f" stopped={stop}" if stop else ""))
    return 3 if tally["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
