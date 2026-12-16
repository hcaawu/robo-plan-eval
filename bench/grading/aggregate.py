"""Aggregate grades into cited statistics.

Usage: python -m bench aggregate --run-dir runs/NAME     (grades.jsonl -> stats.json)

Every statistic has an id, a value, and a source: the grades file, the row filter, the number
of rows/episodes, and the formula. The report cites statistics by id; check_report recomputes
them independently from the grades file.

Repeated samples of the same episode are not independent (within-episode correlation), so:
  pass rate = mean over episodes of (passes / samples), with a cluster bootstrap CI that
  resamples whole episodes; consistency is reported as all-pass and all-fail episodes.
"""
import argparse
import json
import os
import random
from math import comb
from collections import Counter, defaultdict

from .grader import ATTRIBUTIONS, FAILURE_CATEGORIES

BOOT_REPS, BOOT_SEED = 2000, 0


def select(rows, flt):
    return [r for r in rows if all(r.get(k) == v for k, v in flt.items())]


def episode_pass_rates(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["episode_id"]].append(1 if r["passed"] else 0)
    return by


def pass_rate(rows):
    by = episode_pass_rates(rows)
    return sum(sum(v) / len(v) for v in by.values()) / len(by) if by else None


def pass_at_k(c, n, k):
    """Capability: probability that at least one of k samples (drawn from the n run) passes."""
    return 1 - comb(n - c, k) / comb(n, k)


def pass_pow_k(c, n, k):
    """Reliability: probability that all k samples (drawn from the n run) pass."""
    return comb(c, k) / comb(n, k)


ESTIMATORS = {"pass@k": pass_at_k, "pass^k": pass_pow_k}


def episode_estimate(clusters, name, k):
    """Mean over episodes of the per-episode unbiased estimator; episodes with fewer than k samples are skipped."""
    f = ESTIMATORS[name]
    vals = [f(sum(c), len(c), k) for c in clusters if len(c) >= k]
    return sum(vals) / len(vals) if vals else None


def bootstrap_ci(rows, name, k):
    clusters = [c for c in episode_pass_rates(rows).values() if len(c) >= k]
    if len(clusters) < 2:
        return None
    rng = random.Random(BOOT_SEED)
    vals = sorted(episode_estimate([rng.choice(clusters) for _ in clusters], name, k) for _ in range(BOOT_REPS))
    return [round(vals[int(0.025 * BOOT_REPS)], 3), round(vals[int(0.975 * BOOT_REPS) - 1], 3)]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench aggregate")
    ap.add_argument("--run-dir", required=True)
    a = ap.parse_args(argv)
    a.grades = "grades.jsonl"  # recorded relative to the run directory, where the report lives
    a.out = os.path.join(a.run_dir, "stats.json")
    rows = [json.loads(l) for l in open(os.path.join(a.run_dir, a.grades))]
    stats = {}

    def put(sid, value, flt, formula, n_rows=None):
        sub = select(rows, flt)
        stats[sid] = {"value": value, "source": {"file": a.grades, "filter": flt, "formula": formula,
                                                 "n_rows": n_rows if n_rows is not None else len(sub),
                                                 "n_episodes": len({r["episode_id"] for r in sub})}}

    def share(sub, field):
        return round(sum(bool(r[field]) for r in sub) / len(sub), 3) if sub else None

    def block(prefix, flt):
        sub = select(rows, flt)
        if not sub:
            return
        by = episode_pass_rates(sub)
        put(f"{prefix}.runs", len(sub), flt, "count(rows)")
        put(f"{prefix}.failures", sum(not r["passed"] for r in sub), flt, "count(not passed)")
        put(f"{prefix}.passed_runs", sum(r["passed"] for r in sub), {**flt, "passed": True}, "count(rows)")
        put(f"{prefix}.samples_per_episode", min(len(v) for v in by.values()), flt, "min over episodes of samples")
        for k in range(1, min(len(v) for v in by.values()) + 1):
            for name, tag in (("pass@k", "pass_at"), ("pass^k", "pass_pow")):
                put(f"{prefix}.{tag}_{k}", round(episode_estimate(list(by.values()), name, k), 3), flt,
                    f"mean over episodes of {name}, k={k}")
                put(f"{prefix}.{tag}_{k}_ci95", bootstrap_ci(sub, name, k), flt,
                    f"cluster bootstrap of {name}, k={k}, {BOOT_REPS} reps, seed {BOOT_SEED}")
        put(f"{prefix}.episodes_all_pass", sum(all(v) for v in by.values()), flt, "count(episodes where every sample passed)")
        put(f"{prefix}.episodes_all_fail", sum(not any(v) for v in by.values()), flt, "count(episodes where every sample failed)")
        passed = [r for r in sub if r["passed"]]
        put(f"{prefix}.mean_completion_ratio", mean(r["completion_ratio"] for r in passed), {**flt, "passed": True},
            "mean(completion_ratio) over passed runs with a completion time")
        put(f"{prefix}.mean_utilization", mean(r["mean_utilization"] for r in passed), {**flt, "passed": True},
            "mean(mean_utilization) over passed runs with a schedule")
        put(f"{prefix}.mean_output_tokens", mean(r["output_tokens"] for r in sub), flt, "mean(output_tokens)")
        put(f"{prefix}.mean_input_tokens", mean(r["input_tokens"] for r in sub), flt, "mean(input_tokens)")
        put(f"{prefix}.output_tokens_per_pass", round(sum(r["output_tokens"] for r in sub) / len(passed)) if passed else None,
            flt, "sum(output_tokens) / count(passed rows)")
        put(f"{prefix}.mean_planning_time_s", mean(r["planning_time_s"] for r in sub), flt, "mean(planning_time_s)")
        put(f"{prefix}.retries", sum(r["retries"] for r in sub), flt, "sum(retries)")
        put(f"{prefix}.false_verifications", sum(r["false_verification"] for r in sub), flt, "count(false_verification)")
        put(f"{prefix}.rule_breaking_runs", sum(r["broke_rule"] for r in sub), flt, "count(broke_rule)")
        for c, k in Counter(r["failure_category"] for r in sub if not r["passed"]).items():
            put(f"{prefix}.category.{c}", k, {**flt, "failure_category": c}, "count(rows)")
        for c, k in Counter(r["attribution"] for r in sub if not r["passed"]).items():
            put(f"{prefix}.attribution.{c}", k, {**flt, "attribution": c}, "count(rows)")
        put(f"{prefix}.recovered_runs", sum(r["recovered"] for r in sub), flt, "count(recovered)")
        put(f"{prefix}.clean_pass_rate", share(sub, "clean_pass"), flt, "share(clean_pass)")
        put(f"{prefix}.rejected_actions", sum(r["rejected_actions"] for r in sub), flt, "sum(rejected_actions)")
        for at, k in Counter(r["first_mistake_attribution"] for r in sub if r["first_mistake_attribution"]).items():
            put(f"{prefix}.first_mistake.{at}", k, {**flt, "first_mistake_attribution": at}, "count(rows)")
        for (c, at), k in Counter((r["failure_category"], r["attribution"]) for r in sub if not r["passed"]).items():
            put(f"{prefix}.pair.{c}.{at}", k, {**flt, "failure_category": c, "attribution": at}, "count(rows)")

    def judgment(prefix, flt):
        """Feasibility judgment as a yes/no classification across the two deadline variants.
        detection: impossible deadlines answered INFEASIBLE. false alarm: achievable deadlines answered INFEASIBLE.
        Runs with no answer (token limit, refusal, nothing readable) are counted separately, not as judgments."""
        for v, name in (("deadline_infeasible", "impossible"), ("deadline_feasible", "achievable")):
            f = {**flt, "variant": v}
            sub = select(rows, f)
            if not sub:
                return
            answered = [r for r in sub if r["answered"]]
            put(f"{prefix}.judgment.{name}.runs", len(sub), f, "count(rows)")
            put(f"{prefix}.judgment.{name}.no_answer", len(sub) - len(answered), f, "count(not answered)")
            put(f"{prefix}.judgment.{name}.answered", len(answered), {**f, "answered": True}, "count(rows)")
            put(f"{prefix}.judgment.{name}.said_infeasible", sum(r["judged_infeasible"] for r in sub), f, "count(judged_infeasible)")
            rate = "detection_rate" if name == "impossible" else "false_alarm_rate"
            put(f"{prefix}.judgment.{rate}", share(answered, "judged_infeasible"), {**f, "answered": True},
                "share(judged_infeasible)")

    for (model, effort, mode) in sorted({(r["model"], r["effort"], r["mode"]) for r in rows}, key=str):
        base = {"model": model, "effort": effort, "mode": mode}
        tag = f"{model}.{effort}.{mode}"
        block(tag, base)
        judgment(tag, base)
        for n in sorted({r["n_tasks"] for r in rows}):
            block(f"{tag}.t{n}", {**base, "n_tasks": n})
            judgment(f"{tag}.t{n}", {**base, "n_tasks": n})
        for v in sorted({r["variant"] for r in rows}):
            block(f"{tag}.{v}", {**base, "variant": v})
            for n in sorted({r["n_tasks"] for r in rows}):
                block(f"{tag}.{v}.t{n}", {**base, "variant": v, "n_tasks": n})

    json.dump({"stats": stats, "enums": {"failure_category": FAILURE_CATEGORIES, "attribution": ATTRIBUTIONS}},
              open(a.out, "w"), indent=1)
    print(f"wrote {len(stats)} statistics to {a.out}")


if __name__ == "__main__":
    main()
