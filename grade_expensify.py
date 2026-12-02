#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2)
"""Grade phase 2 (PREREG-2-expensify.md) from GitHub search totals.

  X1  median comments per Help Wanted issue, P1 vs P0 (pass if ratio >= 1.5). The
      median is the pre-registered one: the smallest k with count(comments <= k) >= n/2.
  X2  share closed as completed falls by >= 10 points (pass if drop >= 10).
  X3  MelvinBot commented on >= 50% of Help Wanted issues created 2026-05..08 AND on
      <= 1% of those created in 2024 (pass if both hold).
  X4  is a forecast graded on or after 2027-02-15; not graded here.

It also computes the exploratory (not pre-registered) series described in
ADDENDUM-2-2026-12-02.md: the share of External issues opened to paid outside
contributors (Help Wanted), MelvinBot's coverage of External issues, and MelvinBot's
merged pull requests per month.

Standard library only. Usage:
  python grade_expensify.py results/expensify-counts-2026-12-02.json [results/expensify-results.json]
"""
import json
import sys

THRESH_X1 = 1.5
THRESH_X2_PP = 10.0
THRESH_X3_RECENT = 0.50
THRESH_X3_BASE = 0.01


def prereg_median(cdf, n):
    """Smallest k with cdf[k] >= n/2, where cdf maps k -> count of items with value <= k.

    Returns None unless k-1 is also known (so k is pinned down exactly).
    """
    half = n / 2.0
    for k in sorted(cdf):
        if cdf[k] >= half:
            prev = cdf.get(k - 1)
            if prev is None or prev >= half:
                return None
            return k
    return None


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


def grade(data):
    g = {k: v["n"] for k, v in data["graded"].items()}
    out = {"prereg": "PREREG-2-expensify.md", "addendum": "ADDENDUM-2-2026-12-02.md",
           "collected": data["collected"], "periods": data["periods"], "hypotheses": {}}

    # X1
    n0, n1 = g["n_P0"], g["n_P1"]
    cdf0 = {int(k[2:].split("_")[0]): v for k, v in g.items() if k.startswith("le") and k.endswith("_P0")}
    cdf1 = {int(k[2:].split("_")[0]): v for k, v in g.items() if k.startswith("le") and k.endswith("_P1")}
    m0, m1 = prereg_median(cdf0, n0), prereg_median(cdf1, n1)
    x1 = {"n_P0": n0, "n_P1": n1, "median_P0": m0, "median_P1": m1, "threshold_ratio": THRESH_X1}
    if m0 and m1 is not None:
        x1["ratio"] = round(m1 / m0, 4)
        x1["verdict"] = "PASS" if m1 / m0 >= THRESH_X1 else "FAIL"
    else:
        x1["verdict"] = "NOT GRADED"
    out["hypotheses"]["X1_attempt_flood"] = x1

    # X2
    c0, c1 = g["completed_P0"], g["completed_P1"]
    drop = 100.0 * (c0 / n0 - c1 / n1)
    out["hypotheses"]["X2_fewer_completed"] = {
        "completed_P0": c0, "completed_P1": c1,
        "share_P0_pct": pct(c0, n0), "share_P1_pct": pct(c1, n1),
        "drop_pp": round(drop, 2), "threshold_pp": THRESH_X2_PP,
        "verdict": "PASS" if drop >= THRESH_X2_PP else "FAIL"}

    # X3
    r_n, r_m = g["hw_2026_05_08"], g["melvin_hw_2026_05_08"]
    b_n, b_m = g["hw_2024"], g["melvin_hw_2024"]
    recent_ok = r_m / r_n >= THRESH_X3_RECENT
    base_ok = b_m / b_n <= THRESH_X3_BASE
    out["hypotheses"]["X3_insourcing"] = {
        "recent_n": r_n, "recent_melvin": r_m, "recent_share_pct": pct(r_m, r_n),
        "base_n": b_n, "base_melvin": b_m, "base_share_pct": pct(b_m, b_n),
        "base_melvin_last_updated_before_2025_07": g["melvin_hw_2024_updated_before_2025_07"],
        "recent_condition": "PASS" if recent_ok else "FAIL",
        "base_condition": "PASS" if base_ok else "FAIL",
        "verdict": "PASS" if recent_ok and base_ok else "FAIL"}

    out["hypotheses"]["X4_no_recovery"] = {"verdict": "NOT YET", "grade_on_or_after": "2027-02-15"}

    # Exploratory series (not pre-registered)
    series = {}
    for name, s in data["series"].items():
        m = s["months"]
        row = {"external_per_month": round(s["external"] / m, 2),
               "opened_to_outsiders_per_month": round(s["external_help_wanted"] / m, 2),
               "opened_to_outsiders_pct": pct(s["external_help_wanted"], s["external"])}
        if s.get("melvin_external") is not None:
            row["melvin_on_external_pct"] = pct(s["melvin_external"], s["external"])
        if s.get("melvin_merged_prs") is not None:
            row["melvin_merged_prs_per_month"] = round(s["melvin_merged_prs"] / m, 2)
        series[name] = row
    out["exploratory_series"] = series
    ch = data["checks"]
    out["exploratory_checks"] = {
        "2024_opened_to_outsiders_pct": pct(ch["2024"]["external_help_wanted_from_halves"], ch["2024"]["external_from_halves"]),
        "2024_melvin_login_on_external_pct": pct(ch["2024"]["melvin_external"], ch["2024"]["external_from_halves"]),
        "2026_09_opened_to_outsiders_pct": pct(ch["2026-09"]["external_help_wanted"], ch["2026-09"]["external"]),
        "sep_nov_2026_help_wanted_vs_2024_monthly_mean_pct": pct(
            data["series"]["2026-09..11"]["help_wanted"] / 3.0, g["hw_2024"] / 12.0),
    }
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    src = argv[0] if argv else "results/expensify-counts-2026-12-02.json"
    dst = argv[1] if len(argv) > 1 else None
    with open(src, encoding="utf-8") as f:
        res = grade(json.load(f))
    text = json.dumps(res, indent=2)
    if dst:
        with open(dst, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
