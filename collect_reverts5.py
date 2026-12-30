# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Collector for phase 5 (PREREG-5-replication.md).

Downloads every Expensify/App pull request merged 2026-09-01..2027-03-28 through the public
GitHub search API (no token), keeping title, body, author, author type, GitHub App and merge
time, exactly as phase 4 did. It then looks up the head branch name of every candidate revert
PR (title containing a word starting "revert", or found by a `head:revert` search) through
the pulls API, because the phase 5 matcher reads `revert-<N>-...` and `revert/<N>` branches.

Before collecting anything it checks that PREREG-5-replication.md and grade_reverts5.py on
munimtechnologies/bounty-flood main are byte-identical (line endings aside) to the copies
next to this script, and records their commit and SHA-256. The replication collection refuses
to start before 2027-03-30T00:00Z (28-day follow-up of the last window PR, plus one day).

    python collect_reverts5.py --out-dir out [--wait-minutes 90]
    python collect_reverts5.py --out-dir out --instrument-check   # phase 4 window only

--instrument-check collects 2026-09-01..2026-12-29 (the phase 4 range) so the new matcher can
be checked against the phase 4 hand check before any replication data exist. It also saves
the frozen phase 4 grader from main (checked by SHA-256) as grade_reverts_phase4.py.

Output: <name>-raw.json (one file) and <name>-raw-split/ (half-month files under 2 MB each,
for committing). Standard library only. Search: 10 requests a minute unauthenticated (7 s
pause); pulls API: 60 an hour unauthenticated (the script waits for each reset).
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

import grade_reverts5 as g

REPO = "Expensify/App"
STUDY_REPO = "munimtechnologies/bounty-flood"
FROZEN = ("PREREG-5-replication.md", "grade_reverts5.py")
FIRST_DAY = date(2026, 9, 1)
LAST_DAY = date(2027, 3, 28)
INSTRUMENT_LAST_DAY = date(2026, 12, 29)
NOT_BEFORE = datetime(2027, 3, 30, tzinfo=timezone.utc)
PHASE4_GRADER = "grade_reverts.py"
PHASE4_GRADER_SHA = "6290dd95a045c501ce87573eb86b2cf92b691170bdf729d4d5a9eab48d840e7f"
CHUNK_DAYS = 7
HEAD_CHUNK_DAYS = 31
CAP = 1000
UA = "bounty-flood-collector (MV2 of Munim, Inc.; open research)"
PAUSE = 7.0
CORE_PAUSE = 1.0


def too_early(now):
    return now < NOT_BEFORE


def date_chunks(first, last, days):
    out, d = [], first
    while d <= last:
        e = min(last, d + timedelta(days=days - 1))
        out.append((d, e))
        d = e + timedelta(days=1)
    return out


def split(chunk):
    a, b = chunk
    span = (b - a).days
    if span < 1:
        return None
    mid = a + timedelta(days=span // 2)
    return [(a, mid), (mid + timedelta(days=1), b)]


def http_get(url, raw=False, tries=8):
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                return data if raw else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                reset = e.headers.get("X-RateLimit-Reset")
                wait = 65.0
                if reset and reset.isdigit():
                    wait = max(5.0, int(reset) - time.time() + 3)
                retry = e.headers.get("Retry-After")
                if retry and retry.isdigit():
                    wait = max(wait, int(retry) + 1)
                print(f"rate limited ({e.code}); sleeping {wait:.0f}s", flush=True)
                time.sleep(min(wait, 3700))
                continue
            if e.code == 404 and raw:
                return None
            if e.code >= 500:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"network error {e}; retrying", flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"giving up on {url}")


def sha256(b):
    """SHA-256 of the text with line endings normalised (so CRLF/LF copies compare equal)."""
    return hashlib.sha256(b.replace(b"\r\n", b"\n").rstrip()).hexdigest()


def check_frozen(here, wait_minutes):
    """Wait until both frozen files on main equal the local copies; return their record."""
    local = {}
    for name in FROZEN:
        with open(os.path.join(here, name), "rb") as f:
            local[name] = f.read()
    deadline = time.time() + wait_minutes * 60
    while True:
        ok, rec = True, {}
        for name in FROZEN:
            url = f"https://raw.githubusercontent.com/{STUDY_REPO}/main/{name}?t={int(time.time())}"
            remote = http_get(url, raw=True)
            if remote is None or sha256(remote) != sha256(local[name]):
                ok = False
                print(f"{name}: not on main yet or differs", flush=True)
                break
            commits = http_get(f"https://api.github.com/repos/{STUDY_REPO}/commits?"
                               + urllib.parse.urlencode({"path": name, "per_page": 100}))
            first = commits[-1] if commits else None
            rec[name] = {"sha256": sha256(local[name]),
                         "first_commit": first["sha"] if first else None,
                         "first_commit_date": first["commit"]["committer"]["date"] if first else None}
        if ok:
            return rec
        if time.time() > deadline:
            raise SystemExit("frozen files are not on main (or differ); refusing to collect")
        time.sleep(120)


def fetch_phase4_grader(out_dir):
    """Save the frozen phase 4 grader from main if its SHA-256 matches; return a record."""
    url = f"https://raw.githubusercontent.com/{STUDY_REPO}/main/{PHASE4_GRADER}?t={int(time.time())}"
    try:
        body = http_get(url, raw=True)
    except Exception as e:  # the comparison with the phase 4 grader is a side output
        return {"file": PHASE4_GRADER, "ok": False, "error": str(e)}
    if body is None or sha256(body) != PHASE4_GRADER_SHA:
        return {"file": PHASE4_GRADER, "ok": False, "error": "missing or SHA-256 differs"}
    with open(os.path.join(out_dir, "grade_reverts_phase4.py"), "wb") as f:
        f.write(body)
    return {"file": PHASE4_GRADER, "ok": True, "sha256": PHASE4_GRADER_SHA}


def search(q, page):
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": q, "per_page": 100, "page": page, "sort": "created", "order": "asc"})
    time.sleep(PAUSE)
    return http_get(url)


def slim(it):
    app = it.get("performed_via_github_app")
    return {"number": it["number"], "title": it.get("title"), "body": it.get("body"),
            "login": (it.get("user") or {}).get("login"), "user_type": (it.get("user") or {}).get("type"),
            "app": (app or {}).get("slug") or (app or {}).get("name") if app else None,
            "created_at": it.get("created_at"),
            "merged_at": (it.get("pull_request") or {}).get("merged_at")}


def fetch_chunk(chunk, extra=""):
    a, b = chunk
    q = f"repo:{REPO} is:pr is:merged merged:{a.isoformat()}..{b.isoformat()}"
    if extra:
        q += " " + extra
    best = None
    for attempt in range(3):
        first = search(q, 1)
        total = first["total_count"]
        if total > CAP:
            return {"split": True, "q": q, "total_count": total}
        items = {it["number"]: slim(it) for it in first["items"]}
        incomplete = bool(first.get("incomplete_results"))
        for page in range(2, math.ceil(total / 100) + 1):
            res = search(q, page)
            incomplete = incomplete or bool(res.get("incomplete_results"))
            for it in res["items"]:
                items[it["number"]] = slim(it)
        rec = {"q": q, "total_count": total, "fetched": len(items), "incomplete_results": incomplete,
               "attempts": attempt + 1, "items": items}
        if best is None or rec["fetched"] > best["fetched"]:
            best = rec
        if not incomplete and len(items) >= total:
            return rec
        print(f"chunk {q} incomplete ({len(items)}/{total}); retrying", flush=True)
    return best


def collect(first, last, extra="", days=CHUNK_DAYS):
    queue = date_chunks(first, last, days)
    queries, items = [], {}
    while queue:
        chunk = queue.pop(0)
        rec = fetch_chunk(chunk, extra)
        if rec.get("split"):
            parts = split(chunk)
            if parts is None:
                queries.append({"q": rec["q"], "total_count": rec["total_count"], "fetched": 0,
                                "incomplete_results": True, "note": "single day over the cap"})
                continue
            queue = parts + queue
            continue
        got = rec.pop("items")
        items.update(got)
        queries.append(rec)
        print(f"{rec['q']}: {rec['fetched']}/{rec['total_count']}", flush=True)
    return queries, items


def collect_head_search(first, last):
    """Numbers of merged PRs whose head branch starts with the word 'revert' (best effort).

    If GitHub rejects the qualifier, the error is recorded and collection goes on: branch-only
    reverts whose title lacks 'revert' then cannot be found (a limit stated in the prereg).
    """
    try:
        queries, items = collect(first, last, extra="head:revert", days=HEAD_CHUNK_DAYS)
    except Exception as e:
        return [{"q": f"repo:{REPO} is:pr is:merged head:revert", "kind": "head:revert",
                 "error": str(e)}], set()
    for q in queries:
        q["kind"] = "head:revert"
    return queries, set(items)


def revert_candidates(items, head_numbers):
    out = {n for n, it in items.items() if g.REVERT_WORD.search(it.get("title") or "")}
    out |= {n for n in head_numbers if n in items}
    return sorted(out)


def fetch_head_refs(items, numbers):
    """Add 'head_ref' to each candidate; return the numbers whose branch could not be read."""
    missing = []
    for n in numbers:
        try:
            time.sleep(CORE_PAUSE)
            pr = http_get(f"https://api.github.com/repos/{REPO}/pulls/{n}")
            items[n]["head_ref"] = (pr.get("head") or {}).get("ref")
        except Exception as e:
            print(f"head branch of #{n} not read: {e}", flush=True)
            missing.append(n)
    return missing


def half_month(merged_at):
    if not merged_at:
        return "unmerged"
    return merged_at[:7] + ("a" if int(merged_at[8:10]) <= 15 else "b")


def write_split(data, out_dir):
    """Write data as raw-meta.json plus one raw-<yyyy-mm><a|b>.json per half month."""
    os.makedirs(out_dir, exist_ok=True)
    parts = {}
    for it in data["items"]:
        parts.setdefault(half_month(it.get("merged_at")), []).append(it)
    names = sorted(parts)
    for name in names:
        with open(os.path.join(out_dir, "raw-%s.json" % name), "w", encoding="utf-8") as f:
            json.dump({"part": name, "items": parts[name]}, f)
    meta = {k: v for k, v in data.items() if k != "items"}
    meta["parts"] = names
    meta["n_items"] = len(data["items"])
    with open(os.path.join(out_dir, "raw-meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    return names


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--wait-minutes", type=float, default=90)
    ap.add_argument("--instrument-check", action="store_true")
    args = ap.parse_args(argv)
    if not args.instrument_check and too_early(datetime.now(timezone.utc)):
        raise SystemExit("the replication may not be collected before 2027-03-30T00:00Z")
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(args.out_dir, exist_ok=True)
    frozen = check_frozen(here, args.wait_minutes)
    phase4 = fetch_phase4_grader(args.out_dir) if args.instrument_check else None
    last = INSTRUMENT_LAST_DAY if args.instrument_check else LAST_DAY
    started = datetime.now(timezone.utc).isoformat()
    queries, items = collect(FIRST_DAY, last)
    head_queries, head_numbers = collect_head_search(FIRST_DAY, last)
    cands = revert_candidates(items, head_numbers)
    print(f"{len(cands)} revert candidates; reading their head branches", flush=True)
    missing = fetch_head_refs(items, cands)
    name = "instrument" if args.instrument_check else "replication"
    data = {"collected_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
            "mode": name, "repo": REPO, "merged_range": [FIRST_DAY.isoformat(), last.isoformat()],
            "frozen_files": frozen, "phase4_grader": phase4,
            "queries": queries + head_queries,
            "head_ref_candidates": cands, "head_ref_missing": missing,
            "items": [items[n] for n in sorted(items)]}
    path = os.path.join(args.out_dir, f"{name}-raw.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    parts = write_split(data, os.path.join(args.out_dir, f"{name}-raw-split"))
    print(f"wrote {path}: {len(items)} PRs from {len(queries)} queries; {len(parts)} split parts; "
          f"{len(missing)} head branches missing", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
