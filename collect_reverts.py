# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Collector for phase 4 (PREREG-4-reverts.md).

Downloads every Expensify/App pull request merged 2026-09-01..2026-12-29 through the
public GitHub search API (no token), keeping title, body, author, author type, GitHub App
and merge time. Before collecting anything it checks that PREREG-4-reverts.md and
grade_reverts.py on munimtechnologies/bounty-flood main are byte-identical to the copies
next to this script, and records their commit and SHA-256.

    python collect_reverts.py --out-dir out [--wait-minutes 90]

Standard library only. Unauthenticated search allows 10 requests a minute; this script
sleeps 7 s between requests and honours rate-limit resets.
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

REPO = "Expensify/App"
STUDY_REPO = "munimtechnologies/bounty-flood"
FROZEN = ("PREREG-4-reverts.md", "grade_reverts.py")
FIRST_DAY = date(2026, 9, 1)
LAST_DAY = date(2026, 12, 29)
CHUNK_DAYS = 7
CAP = 1000
UA = "bounty-flood-collector (MV2 of Munim, Inc.; open research)"
PAUSE = 7.0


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


def fetch_chunk(chunk):
    a, b = chunk
    q = f"repo:{REPO} is:pr is:merged merged:{a.isoformat()}..{b.isoformat()}"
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


def collect():
    queue = date_chunks(FIRST_DAY, LAST_DAY, CHUNK_DAYS)
    queries, items = [], {}
    while queue:
        chunk = queue.pop(0)
        rec = fetch_chunk(chunk)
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


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--wait-minutes", type=float, default=90)
    args = ap.parse_args(argv)
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(args.out_dir, exist_ok=True)
    frozen = check_frozen(here, args.wait_minutes)
    started = datetime.now(timezone.utc).isoformat()
    queries, items = collect()
    data = {"collected_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
            "repo": REPO, "merged_range": [FIRST_DAY.isoformat(), LAST_DAY.isoformat()],
            "frozen_files": frozen, "queries": queries,
            "items": [items[n] for n in sorted(items)]}
    path = os.path.join(args.out_dir, "reverts-raw.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    print(f"wrote {path}: {len(items)} PRs from {len(queries)} queries", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
