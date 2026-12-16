"""Plan-ahead agent backed by a Claude model: one model call per run, written straight to a trace.

Usage:
    python -m bench run-claude --run-dir runs/haiku-low --model claude-haiku-5-5 --effort low --samples 3
    python -m bench run-claude ... --dry-run      # list what would be sent; no API calls

Credentials: `ant auth login`, or set ANTHROPIC_API_KEY.

The model gets no tools; it must plan in its own reasoning. Server-side refusal fallbacks are
deliberately NOT enabled: a fallback model's answer would be graded as the requested model's.
Existing traces are skipped, so an interrupted run resumes where it left off.
"""
import argparse
import datetime as dt
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import anthropic

from ..trace import plan_ahead_trace
from .common import episode_for, load_items, prompt_for, trace_path, write_trace


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def call(client, model, effort, prompt, max_tokens):
    request = {"model": model, "max_tokens": max_tokens, "thinking": {"type": "adaptive"},
               "messages": [{"role": "user", "content": prompt}]}
    if effort:
        request["output_config"] = {"effort": effort}
    start, t0 = now(), time.time()
    with client.messages.stream(**request) as stream:
        msg = stream.get_final_message()
        request_id = stream.request_id
    return {"request": request,
            "response": {"text": "".join(b.text for b in msg.content if b.type == "text"),
                         "stop_reason": msg.stop_reason,
                         "usage": {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens},
                         "request_id": request_id, "model_served": msg.model},
            "wall_start": start, "wall_end": now(), "latency_s": round(time.time() - t0, 1)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench run-claude")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--suite", default="data/suite")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default=None, help="low | medium | high | xhigh | max (omit for the model default)")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--sizes", type=int, nargs="*")
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--max-tokens", type=int, default=64000)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    label = f"{a.model}__{a.effort or 'default'}"
    jobs = [(m, k, trace_path(a.run_dir, label, m, k)) for m in load_items(a.suite, a.sizes, a.variants)
            for k in range(a.samples)]
    jobs = [j for j in jobs if not os.path.exists(j[2])]
    print(f"{len(jobs)} calls to make -> {os.path.join(a.run_dir, 'traces', label)}")
    if a.dry_run or not jobs:
        for _, _, p in jobs[:10]:
            print("  would write", p)
        return

    client = anthropic.Anthropic(max_retries=4)
    stop = threading.Event()  # set on errors that would fail every remaining call
    agent = {"model": a.model, "effort": a.effort, "context_window_tokens": None, "label": label}

    def work(job):
        if stop.is_set():
            return None
        m, k, path = job
        mc = call(client, a.model, a.effort, prompt_for(a.suite, m), a.max_tokens)
        write_trace(path, plan_ahead_trace(episode_for(a.suite, m), {**agent, "sample": k}, mc))
        return mc

    fatal, failures = None, 0
    with ThreadPoolExecutor(a.concurrency) as ex:
        futs = {ex.submit(work, j): j for j in jobs}
        for f in as_completed(futs):
            path = futs[f][2]
            try:
                mc = f.result()
                if mc:
                    r = mc["response"]
                    print(f"ok   {os.path.basename(path)}  stop={r['stop_reason']}  out_tokens={r['usage']['output_tokens']}  {mc['latency_s']}s")
            except anthropic.AuthenticationError:
                stop.set(); fatal = "authentication failed: run `ant auth login` or set ANTHROPIC_API_KEY"
            except anthropic.NotFoundError as e:
                stop.set(); fatal = f"model not found: {a.model} ({e.message})"
            except anthropic.BadRequestError as e:
                if "credit balance" in str(e.message).lower():
                    stop.set(); fatal = "credit balance too low: add credits under Plans & Billing, then rerun"
                else:
                    failures += 1; print(f"FAIL {os.path.basename(path)}: HTTP 400 {e.message}")
            except anthropic.RateLimitError:
                failures += 1; print(f"FAIL {os.path.basename(path)}: still rate limited after retries; rerun to resume")
            except anthropic.APIStatusError as e:
                failures += 1; print(f"FAIL {os.path.basename(path)}: HTTP {e.status_code} {e.message}")
            except anthropic.APIConnectionError:
                failures += 1; print(f"FAIL {os.path.basename(path)}: network error; rerun to resume")
            except Exception as e:  # a bug here: stop rather than keep paying for calls
                stop.set(); fatal = f"unexpected error on {os.path.basename(path)}: {type(e).__name__}: {e}"
    if fatal:
        sys.exit(f"stopped: {fatal}")
    print(f"done; {failures} failed (rerun the same command to retry them)")


if __name__ == "__main__":
    main()
