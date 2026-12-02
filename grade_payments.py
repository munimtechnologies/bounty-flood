# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Grader for phase 3 (PREREG-3-payments.md), frozen with the pre-registration on 2026-12-02.

Input: a JSON file
  {"counts": {"A": {"label": int, "phrase": int}, "B": {"label": int, "phrase": int}},
   "sample": [{"period": "A"|"B", "month": "YYYY-MM", "number": int,
               "class": "IMPL"|"REVONLY"|"REPONLY"|"NONE",
               "outside_usd": float|null, "melvin_pr": true|false|null, "note": str}, ...]}
Output: verdicts for M1-M4 as JSON on stdout.

Standard library only.
"""
import json
import math
import statistics
import sys

CLASSES = ("IMPL", "REVONLY", "REPONLY", "NONE")
PERIODS = ("A", "B")
MONTHS_PER_PERIOD = 3


def sample_positions(n_month, per_month=10):
    """1-indexed positions ceil((i - 0.5) * N / 10), i = 1..10; all issues if N < 10."""
    if n_month < per_month:
        return list(range(1, n_month + 1))
    return [math.ceil((i - 0.5) * n_month / per_month) for i in range(1, per_month + 1)]


def wilson(k, n, z=1.959964):
    """Wilson 95% interval for k successes out of n, or None if n == 0."""
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def class_counts(sample, period):
    counts = {c: 0 for c in CLASSES}
    for row in sample:
        if row["period"] == period:
            if row["class"] not in CLASSES:
                raise ValueError(f"unknown class {row['class']!r} on #{row.get('number')}")
            counts[row["class"]] += 1
    return counts


def grade(data):
    counts = data["counts"]
    sample = data["sample"]
    cc = {p: class_counts(sample, p) for p in PERIODS}
    n = {p: sum(cc[p].values()) for p in PERIODS}
    out = {"class_counts": cc, "n_sampled": n, "hypotheses": {}, "descriptive": {}}
    h = out["hypotheses"]

    # M1 reviewer shift
    m1 = {}
    for p in PERIODS:
        base = cc[p]["IMPL"] + cc[p]["REVONLY"]
        m1[f"base_{p}"] = base
        m1[f"rev_share_{p}"] = round(cc[p]["REVONLY"] / base, 4) if base else None
        m1[f"rev_share_{p}_ci95"] = wilson(cc[p]["REVONLY"], base)
    if m1["base_A"] < 10 or m1["base_B"] < 10:
        m1["verdict"] = "INCONCLUSIVE"
    else:
        diff = m1["rev_share_B"] - m1["rev_share_A"]
        m1["diff"] = round(diff, 4)
        m1["verdict"] = "PASS" if (m1["rev_share_B"] >= 0.50 and diff >= 0.30) else "FAIL"
    h["M1_reviewer_shift"] = m1

    # M2 money still flows
    ratio = counts["B"]["label"] / counts["A"]["label"]
    ratio2 = counts["B"]["phrase"] / counts["A"]["phrase"] if counts["A"]["phrase"] else None
    m2 = {"label_A": counts["A"]["label"], "label_B": counts["B"]["label"],
          "phrase_A": counts["A"]["phrase"], "phrase_B": counts["B"]["phrase"],
          "ratio": round(ratio, 4), "ratio_phrase": None if ratio2 is None else round(ratio2, 4)}
    if ratio2 is None or abs(ratio - ratio2) > 0.25:
        m2["verdict"] = "INCONCLUSIVE"
    else:
        m2["verdict"] = "PASS" if ratio >= 0.50 else "FAIL"
    h["M2_money_still_flows"] = m2

    # M3 paid implementation collapsed
    m3 = {}
    for p in PERIODS:
        share = cc[p]["IMPL"] / n[p] if n[p] else 0.0
        m3[f"impl_share_{p}"] = round(share, 4)
        m3[f"impl_per_month_{p}"] = round(counts[p]["label"] / MONTHS_PER_PERIOD * share, 4)
    if m3["impl_per_month_A"] == 0:
        m3["verdict"] = "INCONCLUSIVE"
    else:
        m3["ratio"] = round(m3["impl_per_month_B"] / m3["impl_per_month_A"], 4)
        m3["verdict"] = "PASS" if m3["impl_per_month_B"] <= 0.25 * m3["impl_per_month_A"] else "FAIL"
    h["M3_paid_implementation_collapsed"] = m3

    # M4 the agent wrote the paid fixes
    paid_b = [r for r in sample if r["period"] == "B" and r["class"] in ("IMPL", "REVONLY", "REPONLY")
              and r.get("melvin_pr") is not None]
    k = sum(1 for r in paid_b if r["melvin_pr"] is True)
    m4 = {"n": len(paid_b), "melvin": k,
          "share": round(k / len(paid_b), 4) if paid_b else None, "ci95": wilson(k, len(paid_b))}
    if len(paid_b) < 10:
        m4["verdict"] = "INCONCLUSIVE"
    else:
        m4["verdict"] = "PASS" if k / len(paid_b) >= 0.50 else "FAIL"
    h["M4_agent_wrote_paid_fixes"] = m4

    # descriptive
    d = out["descriptive"]
    for p in PERIODS:
        usd = [r["outside_usd"] for r in sample
               if r["period"] == p and r["class"] != "NONE" and r.get("outside_usd") is not None]
        d[f"median_outside_usd_{p}"] = statistics.median(usd) if usd else None
        d[f"n_usd_{p}"] = len(usd)
        months = {}
        for r in sample:
            if r["period"] == p:
                months.setdefault(r["month"], {c: 0 for c in CLASSES})[r["class"]] += 1
        d[f"by_month_{p}"] = dict(sorted(months.items()))
    return out


def main(argv):
    if len(argv) != 2:
        print("usage: python grade_payments.py results/payments-sample-<date>.json", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        data = json.load(f)
    print(json.dumps(grade(data), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
