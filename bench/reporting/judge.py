"""Have an LLM judge the report's style (never its numbers; check_report verifies those).

Usage: python -m bench judge --run-dir runs/NAME [--model claude-opus-5-5]   (judges report.md -> report_judgment.json)

Credentials: `ant auth login`, or set ANTHROPIC_API_KEY.
Server-side refusal fallback is enabled (a declined judgment is retried on a fallback model);
the model that actually answered is recorded in the output.
"""
import argparse
import json
import os
import re

import anthropic

RUBRIC = """You are reviewing the STYLE of an evaluation report. Do not check or comment on whether the numbers are
correct: every number has been verified separately against the source data. Judge only how well the report communicates.

Score each criterion from 1 (poor) to 5 (excellent):
1. clarity: a reader new to the project understands what was tested and what the results mean.
2. structure: sections and tables are in a sensible order; the most important result comes first.
3. explainability: failure categories and attributions are named and described so they are understandable without a glossary.
4. honesty_of_framing: caveats, sample sizes and uncertainty are stated plainly; nothing is overstated.
5. concision: no padding or repetition; tables are used where they help.

Return ONLY a JSON object of this shape:
{"scores": {"clarity": n, "structure": n, "explainability": n, "honesty_of_framing": n, "concision": n},
 "strengths": ["..."], "improvements": ["..."]}"""


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench judge")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium")
    a = ap.parse_args(argv)
    a.out = os.path.join(a.run_dir, "report_judgment.json")
    report = open(os.path.join(a.run_dir, "report.md")).read()
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=a.model, max_tokens=16000, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": a.effort},
        messages=[{"role": "user", "content": f"{RUBRIC}\n\n<report>\n{report}\n</report>"}],
    ) as stream:
        msg = stream.get_final_message()
        request_id = stream.request_id
    if msg.stop_reason == "refusal":
        raise SystemExit("judge refused (including fallback); no judgment written")
    text = "".join(b.text for b in msg.content if b.type == "text")
    m = re.search(r"\{.*\}", text, re.S)
    judgment = json.loads(m.group(0)) if m else {"unparsed": text}
    out = {"model_requested": a.model, "model_served": msg.model, "effort": a.effort, "request_id": request_id,
           "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens, **judgment}
    json.dump(out, open(a.out, "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
