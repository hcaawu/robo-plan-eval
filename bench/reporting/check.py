"""Check every cited number in the reports against the grades file.

Usage: python -m bench check --run-dir runs/NAME      (checks report.md and report.html)

For each number, read its statistic id (hidden in the report), look up its filter, formula and
file in the source registry, recompute the statistic directly from the grades file with this module's own code (it does not read
stats.json), and compare at the precision shown. Exits non-zero on any mismatch.
"""
import argparse
import html
import json
import os
import random
import re
import sys
from collections import defaultdict
from math import factorial


def _choose(n, k):  # written out here on purpose, independent of aggregate.py
    return 0 if k > n else factorial(n) // (factorial(k) * factorial(n - k))


def _est(name, c, n, k):
    return 1 - _choose(n - c, k) / _choose(n, k) if name == "pass@k" else _choose(c, k) / _choose(n, k)

NOTE = re.compile(r"^\[\^(\d+)\]: `([^`]+)` · filter: (.*?) · (\d+) runs / (\d+) episodes · (.*) · `([^`]+)`$")
CITED = re.compile(r"\*\*([^*]+)\*\*\[\^(\d+)\]")


def parse_filter(s):
    out = {}
    for part in [p for p in s.split(", ") if p]:
        k, v = part.split("=", 1)
        out[k] = {"True": True, "False": False, "None": None}.get(v, int(v) if v.isdigit() else v)
    return out


def episodes(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["episode_id"]].append(1 if r["passed"] else 0)
    return by


def recompute(formula, rows):
    if formula == "count(rows)":
        return len(rows)
    m = re.match(r"mean over episodes of (pass@k|pass\^k), k=(\d+)$", formula)
    if m:
        name, k = m.group(1), int(m.group(2))
        vals = [_est(name, sum(v), len(v), k) for v in episodes(rows).values() if len(v) >= k]
        return sum(vals) / len(vals)
    m = re.match(r"cluster bootstrap of (pass@k|pass\^k), k=(\d+), (\d+) reps, seed (\d+)$", formula)
    if m:
        name, k, reps, seed = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
        cl = [v for v in episodes(rows).values() if len(v) >= k]
        rng = random.Random(seed)
        vals = []
        for _ in range(reps):
            draw = [rng.choice(cl) for _ in cl]
            vals.append(sum(_est(name, sum(v), len(v), k) for v in draw) / len(draw))
        vals.sort()
        return [vals[int(0.025 * reps)], vals[int(0.975 * reps) - 1]]
    m = re.match(r"share\((\w+)\)$", formula)
    if m:
        return sum(bool(r[m.group(1)]) for r in rows) / len(rows) if rows else None
    if formula == "count(not answered)":
        return sum(not r["answered"] for r in rows)
    if formula == "count(not passed)":
        return sum(not r["passed"] for r in rows)
    if formula == "min over episodes of samples":
        return min(len(v) for v in episodes(rows).values())
    if formula == "mean over episodes of passes/samples":
        by = episodes(rows)
        return sum(sum(v) / len(v) for v in by.values()) / len(by)
    if formula.startswith("cluster bootstrap"):
        reps, seed = map(int, re.findall(r"(\d+) reps, seed (\d+)", formula)[0])
        by = list(episodes(rows).values())
        rng = random.Random(seed)
        vals = sorted(sum(sum(c) / len(c) for c in (rng.choice(by) for _ in by)) / len(by) for _ in range(reps))
        return [vals[int(0.025 * reps)], vals[int(0.975 * reps) - 1]]
    if formula == "count(episodes where every sample passed)":
        return sum(all(v) for v in episodes(rows).values())
    if formula == "count(episodes where every sample failed)":
        return sum(not any(v) for v in episodes(rows).values())
    m = re.match(r"mean\((\w+)\)", formula)
    if m:
        xs = [r[m.group(1)] for r in rows if r[m.group(1)] is not None]
        return sum(xs) / len(xs) if xs else None
    if formula == "sum(output_tokens) / count(passed rows)":
        p = sum(r["passed"] for r in rows)
        return sum(r["output_tokens"] for r in rows) / p if p else None
    m = re.match(r"sum\((\w+)\)", formula)
    if m:
        return sum(r[m.group(1)] for r in rows)
    m = re.match(r"count\((\w+)\)", formula)
    if m:
        return sum(bool(r[m.group(1)]) for r in rows)
    raise ValueError(f"unknown formula: {formula}")


def shown_matches(shown, value):
    """Does the displayed text equal the recomputed value at the displayed precision?"""
    if value is None:
        return shown == "n/a"
    nums = [float(x.replace(",", "")) for x in re.findall(r"[\d,]*\.?\d+", shown)]
    if "–" in shown:  # CI
        lo, hi = nums
        return f"{100 * value[0]:.1f}" == f"{lo:.1f}" and f"{100 * value[1]:.1f}" == f"{hi:.1f}"
    x = nums[0]
    if shown.endswith("%"):
        return f"{100 * value:.1f}" == f"{x:.1f}"
    if shown.endswith("×"):
        return f"{value:.2f}" == f"{x:.2f}"
    if shown.endswith("s"):
        return f"{value:.0f}" == f"{x:.0f}"
    return round(value) == round(x)


MD_NUM = re.compile(r"([0-9][0-9.,]*(?:–[0-9.,]+)?[%×s]?)<!--([^\s>]+)-->")
HTML_NUM = re.compile(r'<span class="num" data-sid="([^"]+)"[^>]*>([^<]+)</span>')
HTML_REGISTRY = re.compile(r'<script type="application/json" id="report-sources">(.*?)</script>', re.S)


def citations(path):
    """[(shown text, statistic id)] and the registry {statistic id: source} for one report file."""
    text = open(path).read()
    if path.endswith(".html"):
        m = HTML_REGISTRY.search(text)
        registry = json.loads(m.group(1).replace("<\\/", "</")) if m else {}
        return [(html.unescape(v), html.unescape(sid)) for sid, v in HTML_NUM.findall(text)], registry
    reg_path = os.path.join(os.path.dirname(path), "report_sources.json")
    registry = json.load(open(reg_path)) if os.path.exists(reg_path) else {}
    return MD_NUM.findall(text), registry


def check(path):
    """Returns (checked, mismatches) for one report file."""
    cites, registry = citations(path)
    base, cache, bad = os.path.dirname(path), {}, 0
    for shown, sid in cites:
        note = registry.get(sid)
        if not note:
            print(f"{os.path.basename(path)}: {sid} is cited but not in the source registry"); bad += 1; continue
        f = os.path.join(base, note["file"])
        if f not in cache:
            cache[f] = [json.loads(l) for l in open(f)]
        rows = [r for r in cache[f] if all(r.get(k) == v for k, v in note["filter"].items())]
        value = recompute(note["formula"], rows)
        if not (shown_matches(shown, value) and len(rows) == note["n_rows"]):
            bad += 1
            print(f"MISMATCH {os.path.basename(path)} {sid}: shows {shown!r}, recomputed {value!r} from {len(rows)} rows")
    return len(cites), bad


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench check")
    ap.add_argument("--run-dir")
    ap.add_argument("--report", nargs="*", help="specific report files (default: report.md and report.html in --run-dir)")
    a = ap.parse_args(argv)
    paths = a.report or [os.path.join(a.run_dir, f) for f in ("report.md", "report.html") if os.path.exists(os.path.join(a.run_dir, f))]
    total_bad = 0
    for p in paths:
        n, bad = check(p)
        total_bad += bad
        print(f"{p}: checked {n} cited numbers, {n - bad} match, {bad} mismatch")
    sys.exit(1 if total_bad else 0)


if __name__ == "__main__":
    main()
