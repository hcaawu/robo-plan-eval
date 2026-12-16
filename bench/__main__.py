"""Command line for the eval system: python -m bench <command> [options]

Scenarios
  generate        one random scenario (JSON to stdout)
  solve           optimal makespan / infeasibility proof for a scenario
  suite           generate + solve a size sweep into a suite folder (default data/suite)
Agents (produce traces in runs/NAME/traces/<agent>/)
  run-claude      plan-ahead runs with a Claude model (API calls)
  run-offline     offline agents for dry runs: oracle, faulty (plan ahead); loop-w6, loop-full (agent loop)
  import-legacy   import replies saved before traces existed (pilot/haiku_sweep)
Evaluation
  replay          rebuild every trace in a run from the trace alone and verify it reproduces exactly
  grade           traces -> grades.jsonl
  aggregate       grades.jsonl -> stats.json (pass@k, pass^k, cluster-bootstrap CIs, failure counts)
  report          stats.json -> report.md + report.html
  check           recompute every cited number in the reports from grades.jsonl
  judge           LLM judges the report's style (API call)
  animate         animated SVG of a schedule playing out (default: the bundled gearbox example)
  eval            replay + grade + aggregate + report + check for a run directory
  dryrun          build a small suite, run the offline agents, and evaluate it all: no API calls
"""
import argparse
import glob
import importlib
import json
import os
import sys

COMMANDS = {
    "generate": "bench.scenarios.generate", "solve": "bench.scenarios.solver", "suite": "bench.scenarios.suite",
    "run-claude": "bench.agents.claude", "run-offline": "bench.agents.offline", "import-legacy": "bench.agents.legacy",
    "grade": "bench.grading.grader", "aggregate": "bench.grading.aggregate",
    "report": "bench.reporting.document", "check": "bench.reporting.check", "judge": "bench.reporting.judge",
    "animate": "bench.reporting.animate",
}


def replay_run(argv=None):
    from .trace import replay
    ap = argparse.ArgumentParser(prog="bench replay")
    ap.add_argument("--run-dir", required=True)
    a = ap.parse_args(argv)
    files = sorted(glob.glob(os.path.join(a.run_dir, "traces", "*", "*.json")))
    bad = 0
    for f in files:
        problems = replay(json.load(open(f)))
        if problems:
            bad += 1
            print(f"REPLAY MISMATCH {f}: {problems}")
    print(f"replay: {len(files) - bad}/{len(files)} traces reproduce exactly")
    if bad:
        sys.exit(1)


def evaluate(run_dir):
    replay_run(["--run-dir", run_dir])
    for cmd in ("grade", "aggregate", "report"):
        importlib.import_module(COMMANDS[cmd]).main(["--run-dir", run_dir])
    importlib.import_module(COMMANDS["check"]).main(["--run-dir", run_dir])


def eval_cmd(argv=None):
    ap = argparse.ArgumentParser(prog="bench eval")
    ap.add_argument("--run-dir", required=True)
    evaluate(ap.parse_args(argv).run_dir)


def dryrun(argv=None):
    ap = argparse.ArgumentParser(prog="bench dryrun")
    ap.add_argument("--run-dir", default="runs/dryrun")
    ap.add_argument("--sizes", type=int, nargs="+", default=[8, 14, 20])
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--samples", type=int, default=3)
    a = ap.parse_args(argv)
    from .scenarios.suite import build
    suite = os.path.join(a.run_dir, "suite")
    for old in glob.glob(os.path.join(a.run_dir, "traces", "*", "*.json")):
        os.remove(old)  # a dry run always starts clean; it only ever deletes its own generated traces
    print(f"[1/3] building a small suite in {suite}")
    build(suite, a.sizes, a.seeds, time_limit=30, quiet=True)
    print("[2/3] running offline agents (no API calls)")
    importlib.import_module(COMMANDS["run-offline"]).main(["--run-dir", a.run_dir, "--suite", suite, "--samples", str(a.samples)])
    print("[3/3] evaluating")
    try:
        evaluate(a.run_dir)
    except SystemExit as e:
        if e.code:
            raise
    print(f"\nopen {os.path.join(a.run_dir, 'report.html')}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, argv = sys.argv[1], sys.argv[2:]
    if cmd == "replay":
        return replay_run(argv)
    if cmd == "eval":
        return eval_cmd(argv)
    if cmd == "dryrun":
        return dryrun(argv)
    if cmd not in COMMANDS:
        sys.exit(f"unknown command {cmd!r}; run `python -m bench --help`")
    importlib.import_module(COMMANDS[cmd]).main(argv)


if __name__ == "__main__":
    main()
