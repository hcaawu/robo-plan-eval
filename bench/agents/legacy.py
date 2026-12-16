"""Import replies saved before traces existed (the pilot Haiku sweep) as plan-ahead traces.

Usage:
    python -m bench import-legacy --responses pilot/haiku_sweep/responses --run-dir runs/haiku-5-5-low

Two fields are reconstructed and flagged: wall-clock times (from the file's modification time
and the recorded duration) and the request (rebuilt from the suite prompt and the runner's
fixed settings at the time).
"""
import argparse
import datetime as dt
import glob
import json
import os

from ..trace import plan_ahead_trace
from .common import episode_for, prompt_for, write_trace


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec="seconds")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench import-legacy")
    ap.add_argument("--responses", default="pilot/haiku_sweep/responses")
    ap.add_argument("--suite", default="data/suite")
    ap.add_argument("--run-dir", required=True)
    a = ap.parse_args(argv)
    manifest = {(m["instance"], m["variant"]): m for m in json.load(open(os.path.join(a.suite, "manifest.json")))}
    n = 0
    for path in sorted(glob.glob(os.path.join(a.responses, "*", "*.txt"))):
        label = os.path.basename(os.path.dirname(path))
        inst, variant, k = os.path.basename(path)[:-4].split("__")
        item = manifest[(inst, variant)]
        meta_path = path[:-4] + ".meta.json"
        meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
        usage = meta.get("usage") or {}
        end, secs = os.path.getmtime(path), meta.get("seconds")
        model_call = {
            "request": {"model": meta.get("model_requested"), "max_tokens": 64000, "thinking": {"type": "adaptive"},
                        "output_config": {"effort": meta.get("effort")},
                        "messages": [{"role": "user", "content": prompt_for(a.suite, item)}], "reconstructed": True},
            "response": {"text": open(path).read(), "stop_reason": meta.get("stop_reason"),
                         "usage": {"input_tokens": usage.get("input_tokens", 0), "output_tokens": usage.get("output_tokens", 0)},
                         "request_id": meta.get("request_id"), "model_served": meta.get("model_served")},
            "wall_start": iso(end - secs) if secs else None, "wall_end": iso(end), "latency_s": secs,
            "wall_reconstructed": True}
        agent = {"model": meta.get("model_requested"), "effort": meta.get("effort"), "context_window_tokens": None,
                 "label": label, "sample": int(k)}
        trace = plan_ahead_trace(episode_for(a.suite, item), agent, model_call)
        write_trace(os.path.join(a.run_dir, "traces", label, f"{inst}__{variant}__{k}.json"), trace)
        n += 1
    print(f"imported {n} replies as traces into {os.path.join(a.run_dir, 'traces')}")


if __name__ == "__main__":
    main()
