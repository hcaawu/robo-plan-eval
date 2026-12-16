"""Build the results report from stats.json and render it as markdown and self-contained HTML.

Usage: python -m bench report --run-dir runs/NAME      (writes report.md and report.html)

One content model feeds both renderers. Each block (paragraph, bullet, table) carries one visible
source marker whose footnote describes how its numbers were computed. Each number also carries its
statistic id invisibly (markdown: value<!--stat id-->; HTML: data-sid, with the source on hover), and
report_sources.json lists every cited statistic's filter, sample size and formula. `bench check`
recomputes each number from grades.jsonl.
Prose is template text chosen from the statistics, so an LLM judges only style.
"""
import argparse
import html
import json
import os
import re

from .animate import example_svg

VARIANT_TEXT = {
    "optimize": "no deadline; pass = a valid plan that finishes every task",
    "optimize_disrupted": "no deadline, and a robot breaks down partway through; pass = every task still finished (agent loop only)",
    "deadline_feasible": "a deadline that a valid plan can meet; pass = a valid plan that meets it",
    "deadline_infeasible": "a deadline that no valid plan can meet (proven by a solver); pass = answering INFEASIBLE",
}
MODE_TEXT = {
    "plan_ahead": "the agent writes the whole schedule in one reply, with no feedback",
    "agent_loop": "the agent acts step by step; the environment rejects illegal actions and reports what happened",
}
FMT = {"pct": lambda x: f"{100 * x:.1f}%", "int": lambda x: f"{round(x):,}", "ratio": lambda x: f"{x:.2f}×",
       "sec": lambda x: f"{x:.0f}s", "ci": lambda x: f"{100 * x[0]:.1f}–{100 * x[1]:.1f}%"}
TOKEN = re.compile(r"⟦(\d+)⟧")


class Report:
    """Content model: a list of blocks; inline text may contain citation tokens ⟦n⟧ and `code` / **bold**."""

    def __init__(self, stats):
        self.S, self.blocks, self.notes, self.registry = stats, [], [], {}

    def val(self, sid):
        return self.S[sid]["value"] if sid in self.S else None

    def cite(self, sid, fmt="pct"):
        st = self.S.get(sid)
        if st is None or st["value"] is None:
            return "n/a"
        self.notes.append({"sid": sid, "text": FMT[fmt](st["value"]), **st["source"]})
        self.registry[sid] = st["source"]
        return f"⟦{len(self.notes)}⟧"

    def groups(self):
        """One source note per block (or per bullet). Returns ({(block, item): note number}, [note texts])."""
        where, texts, index = {}, [], {}
        for bi, b in enumerate(self.blocks):
            units = []
            if b[0] in ("p", "h"):
                units = [(None, [b[-1]])]
            elif b[0] == "ul":
                units = [(ii, [x]) for ii, x in enumerate(b[1])]
            elif b[0] == "table":
                units = [(None, [c for r in b[2] for c in r] + [b[3] or ""])]
            for ii, strings in units:
                occ = [self.notes[int(k) - 1] for st in strings for k in TOKEN.findall(st)]
                if not occ:
                    continue
                text = describe(occ)
                if text not in index:
                    texts.append(text)
                    index[text] = len(texts)
                where[(bi, ii)] = index[text]
        return where, texts


    def h(self, level, text): self.blocks.append(("h", level, text))
    def p(self, text): self.blocks.append(("p", text))
    def ul(self, items): self.blocks.append(("ul", items))
    def table(self, head, rows, caption=None): self.blocks.append(("table", head, rows, caption))
    def chart(self, kind, spec): self.blocks.append(("chart", kind, spec))
    def open(self, summary, level=2, expanded=False): self.blocks.append(("open", level, summary, expanded))
    def close(self): self.blocks.append(("close",))


def describe(occ):
    """Plain-language source of a group of numbers: which rows, and how each kind of number is computed."""
    agent_keys = ("model", "effort", "mode")
    keys = list(dict.fromkeys(k for o in occ for k in o["filter"]))
    same = {k for k in keys if all(k in o["filter"] and o["filter"][k] == occ[0]["filter"][k] for o in occ)}
    # name the agent by its section rather than by value, so identical notes merge across agents
    fixed = (["this section's agent"] if all(k in same for k in agent_keys) else []) + \
            [f"{k}={occ[0]['filter'][k]}" for k in keys if k in same and k not in agent_keys]
    varying = [k for k in keys if k not in same]
    formulas = list(dict.fromkeys(o["formula"] for o in occ))
    rows = f"`{occ[0]['file']}` rows for {', '.join(fixed)}" if fixed else f"all rows of `{occ[0]['file']}`"
    per = f", split by {', '.join(varying)}" if varying else ""
    return f"Computed from {rows}{per}. Formulas: {'; '.join(formulas)}."


# ---------------- content ----------------
def config_section(R, p):
    S = R.S
    model, effort, mode = p.split(".")
    K = R.val(p + ".samples_per_episode")
    cell = re.compile(rf"^{re.escape(p)}\.(\w+)\.t(\d+)\.pass_at_1$")
    hits = [m for m in (cell.match(k) for k in S) if m]
    sizes = sorted({int(m.group(2)) for m in hits})
    variants = [v for v in VARIANT_TEXT if any(m.group(1) == v for m in hits)]
    title = f"`{model}` · effort {effort} · {mode.replace('_', ' ')}"
    R.open(f"{title}: details", level=2)
    R.p(f"{R.cite(p + '.runs', 'int')} runs: {len(variants)} variants × {len(sizes)} sizes, "
        f"{R.cite(p + '.samples_per_episode', 'int')} samples per episode.")

    R.h(3, "Key findings")
    items = [f"**Capability vs. reliability.** pass@1 is {R.cite(p + '.pass_at_1')} (95% CI {R.cite(p + '.pass_at_1_ci95', 'ci')}). "
             f"Given {K} tries, the agent succeeds at least once on {R.cite(p + f'.pass_at_{K}')} of episodes "
             f"(pass@{K}, CI {R.cite(p + f'.pass_at_{K}_ci95', 'ci')}), "
             + (f"but every time on only {R.cite(p + f'.pass_pow_{K}')} (pass^{K}, CI {R.cite(p + f'.pass_pow_{K}_ci95', 'ci')}). "
                f"The gap is the share of episodes it can solve but not dependably."
                if (R.val(p + f".pass_pow_{K}") or 0) < (R.val(p + f".pass_at_{K}") or 0) else
                f"and every time on {R.cite(p + f'.pass_pow_{K}')} (pass^{K}, CI {R.cite(p + f'.pass_pow_{K}_ci95', 'ci')}): "
                f"whatever it solves, it solves dependably.")]
    cells = sorted((R.val(f"{p}.{v}.t{n}.pass_at_1"), v, n) for v in variants for n in sizes
                   if R.val(f"{p}.{v}.t{n}.pass_at_1") is not None)
    if cells and cells[0][0] < 1:
        _, v, n = cells[0]
        items.append(f"**Weakest setting.** `{v}` at {n} tasks: pass@1 {R.cite(f'{p}.{v}.t{n}.pass_at_1')} over {R.cite(f'{p}.{v}.t{n}.runs', 'int')} runs.")
    cats = sorted([k for k in S if k.startswith(p + ".category.")], key=lambda k: -S[k]["value"])
    if cats:
        top = cats[0].split(".category.")[1]
        items.append(f"**Most common failure.** `{top}` accounts for {R.cite(cats[0], 'int')} of {R.cite(p + '.failures', 'int')} failed runs.")
    if R.val(p + ".judgment.detection_rate") is not None:
        items.append(f"**Feasibility judgment.** Answered INFEASIBLE on {R.cite(p + '.judgment.detection_rate')} of impossible deadlines "
                     f"(detection) and on {R.cite(p + '.judgment.false_alarm_rate')} of achievable ones (false alarms), "
                     f"counting only runs that gave an answer.")
    if mode == "plan_ahead" and R.val(p + ".rule_breaking_runs"):
        items.append(f"**Claims of checking.** Of the {R.cite(p + '.rule_breaking_runs', 'int')} runs whose plan broke a rule, "
                     f"{R.cite(p + '.false_verifications', 'int')} said they had checked the plan against the rules (a small sample).")
    if mode == "agent_loop":
        items.append(f"**Recovery.** {R.cite(p + '.recovered_runs', 'int')} runs had an action rejected and still finished; "
                     f"{R.cite(p + '.retries', 'int')} retries in total.")
    R.ul(items)

    R.open("Results by scenario size and variant", level=3)
    R.chart("columns", {"title": f"pass@1 and pass^{K} by scenario size", "unit": "pct",
                        "series": ["pass@1", f"pass^{K}"],
                        "groups": [(f"{n} tasks", [R.val(f"{p}.t{n}.pass_at_1"), R.val(f"{p}.t{n}.pass_pow_{K}")]) for n in sizes],
                        "note": "Exact values, with sources, are in the table below."})

    rows = []
    for v in variants:
        row = [f"`{v}`"]
        for n in sizes:
            q = f"{p}.{v}.t{n}"
            row.append(f"{R.cite(q + '.pass_at_1')} · {R.cite(q + f'.pass_pow_{K}')} ({R.cite(q + '.runs', 'int')})" if q + ".pass_at_1" in S else "–")
        q = f"{p}.{v}"
        row.append(f"{R.cite(q + '.pass_at_1')} · {R.cite(q + f'.pass_pow_{K}')} ({R.cite(q + '.runs', 'int')})")
        rows.append(row)
    R.table(["Variant"] + [f"{n} tasks" for n in sizes] + ["All sizes"], rows,
            caption=f"Each cell: pass@1 · pass^{K} (runs). Cells are small: one run moves a cell by 100 ÷ (its runs) points.")

    if R.val(p + ".judgment.detection_rate") is not None:
        j = p + ".judgment"
        R.close()
        R.open("Feasibility judgment: detection and false alarms", level=3)
        R.p("Can the agent tell a deadline it can meet from one it cannot? Each deadline episode is scored on its own; "
            "this section treats the INFEASIBLE answer as a yes/no call across both deadline variants. Runs that gave no "
            "answer (token limit, refusal, nothing readable) are shown separately and are not counted as judgments. "
            "For comparison, an agent that always answers INFEASIBLE would score 100% detection and 100% false alarms.")
        R.table(["", "Impossible deadline (correct: INFEASIBLE)", "Achievable deadline (correct: a plan)"],
                [["Runs", R.cite(j + ".impossible.runs", "int"), R.cite(j + ".achievable.runs", "int")],
                 ["No answer", R.cite(j + ".impossible.no_answer", "int"), R.cite(j + ".achievable.no_answer", "int")],
                 ["Answered INFEASIBLE", R.cite(j + ".impossible.said_infeasible", "int"), R.cite(j + ".achievable.said_infeasible", "int")],
                 ["Rate among answered runs", f"detection {R.cite(j + '.detection_rate')}", f"false alarm {R.cite(j + '.false_alarm_rate')}"]])
        R.table(["Size", "Detection (of answered)", "False alarm (of answered)", "No answer (impossible · achievable)"],
                [[f"{n} tasks",
                  f"{R.cite(f'{p}.t{n}.judgment.detection_rate')} of {R.cite(f'{p}.t{n}.judgment.impossible.answered', 'int')}",
                  f"{R.cite(f'{p}.t{n}.judgment.false_alarm_rate')} of {R.cite(f'{p}.t{n}.judgment.achievable.answered', 'int')}",
                  f"{R.cite(f'{p}.t{n}.judgment.impossible.no_answer', 'int')} · {R.cite(f'{p}.t{n}.judgment.achievable.no_answer', 'int')}"]
                 for n in sizes if f"{p}.t{n}.judgment.detection_rate" in S],
                caption="By scenario size. Each rate is over the runs that gave an answer; small counts make single cells unreliable.")
    R.close()
    R.open("Why runs failed: failure categories and attributions", level=3)
    pairs = sorted([k for k in S if k.startswith(p + ".pair.")], key=lambda k: -S[k]["value"])
    if not pairs:
        R.p("No run failed.")
    else:
        R.p("Each failed run has exactly one failure category (what went wrong, at the first failure point) and one attribution (why).")
        R.chart("hbars", {"title": "Failed runs by failure category", "unit": "int",
                          "bars": [(k.split(".category.")[1], S[k]["value"]) for k in cats]})
        R.table(["Failure category", "Attribution", "Runs"],
                [[f"`{k.split('.pair.')[1].split('.')[0]}`", f"`{k.split('.pair.')[1].split('.')[1]}`", R.cite(k, "int")] for k in pairs])
        R.blocks.append(("glossary", sorted({k.split(".pair.")[1].split(".")[0] for k in pairs}),
                         sorted({k.split(".pair.")[1].split(".")[1] for k in pairs})))
    if mode == "agent_loop":
        firsts = sorted([k for k in S if k.startswith(p + ".first_mistake.")], key=lambda k: -S[k]["value"])
        if firsts:
            R.h(4, "First mistake in each run, including recovered runs")
            R.p("In an agent loop a rejected action can be retried, so many runs still pass. Attributing every run's first "
                "mistake shows whether the agent ignored a fact it could see or forgot one that had left its context window.")
            R.table(["Attribution", "Runs"], [[f"`{k.split('.first_mistake.')[1]}`", R.cite(k, "int")] for k in firsts])
    else:
        R.p("For plans made ahead, a broken rule can only be attributed to `misread_task_spec` or `contradicted_own_plan`: "
            "the agent saw nothing but the task description.")

    R.close()
    R.open("Plan quality and agent cost", level=3)
    R.ul([f"**Completion time** (over {R.cite(p + '.passed_runs', 'int')} passed runs; episodes with disruptions have no reference): "
          f"on average {R.cite(p + '.mean_completion_ratio', 'ratio')} the best possible.",
          f"**Robot utilization** (passed runs): robots spent {R.cite(p + '.mean_utilization')} of the total time working on tasks.",
          f"**Tokens:** {R.cite(p + '.mean_input_tokens', 'int')} input and {R.cite(p + '.mean_output_tokens', 'int')} output tokens per run on average; "
          f"{R.cite(p + '.output_tokens_per_pass', 'int')} output tokens per passed run (all runs' tokens divided by passed runs).",
          f"**Planning time:** {R.cite(p + '.mean_planning_time_s', 'sec')} per run on average (simulated time pauses while the agent thinks)."])
    R.close()  # plan quality
    R.close()  # agent


def key_message(R, p):
    """One sentence per agent for the top of the report."""
    model, effort, mode = p.split(".")
    K = R.val(p + ".samples_per_episode")
    lower = (R.val(p + f".pass_pow_{K}") or 0) < (R.val(p + ".pass_at_1") or 0)
    msg = (f"**`{model}`** ({mode.replace('_', ' ')}, effort {effort}): passes {R.cite(p + '.pass_at_1')} of runs, "
           f"{'but solves only' if lower else 'and solves'} {R.cite(p + f'.pass_pow_{K}')} of episodes every time in {K} tries.")
    cats = sorted([k for k in R.S if k.startswith(p + ".category.")], key=lambda k: -R.S[k]["value"])
    if cats:
        msg += f" Most common failure: `{cats[0].split('.category.')[1]}` ({R.cite(cats[0], 'int')} of {R.cite(p + '.failures', 'int')} failed runs)."
    if R.val(p + ".judgment.detection_rate") is not None:
        msg += (f" Spots {R.cite(p + '.judgment.detection_rate')} of impossible deadlines, "
                f"with {R.cite(p + '.judgment.false_alarm_rate')} false alarms on achievable ones.")
    if mode == "plan_ahead" and R.val(p + ".rule_breaking_runs"):
        msg += (f" {R.cite(p + '.false_verifications', 'int')} of its {R.cite(p + '.rule_breaking_runs', 'int')} rule-breaking "
                f"plans claimed to have been checked.")
    if mode == "agent_loop" and R.val(p + ".recovered_runs"):
        msg += f" {R.cite(p + '.recovered_runs', 'int')} runs recovered from a rejected action by retrying."
    return msg


def build(stats_doc):
    S, enums = stats_doc["stats"], stats_doc["enums"]
    R = Report(S)
    R.enums = enums
    configs = sorted({".".join(k.split(".")[:3]) for k in S if len(k.split(".")) > 3 and k.split(".")[2] in MODE_TEXT})
    R.h(1, "Multi-robot assembly planning: evaluation report")
    R.p("An AI agent schedules assembly work for several robots that share tools, work zones and cramped spaces. "
        "Every run is replayed in a ground-truth simulator that checks each action against the rules.")
    K = max((R.val(p + ".samples_per_episode") or 1) for p in configs) if configs else 1

    R.h(2, "Key messages")
    R.ul([key_message(R, p) for p in configs])
    R.table(["Agent", "Effort", "Mode", "Runs", "pass@1", "Clean pass", f"pass@{K}", f"pass^{K}", "Rejected actions"],
            [[f"`{p.split('.')[0]}`", p.split(".")[1], p.split(".")[2].replace("_", " "), R.cite(p + ".runs", "int"),
              R.cite(p + ".pass_at_1"), R.cite(p + ".clean_pass_rate"), R.cite(p + f".pass_at_{K}"), R.cite(p + f".pass_pow_{K}"),
              R.cite(p + ".rejected_actions", "int")]
             for p in configs],
            caption=f"pass@{K}: solved at least once in {K} tries (capability). pass^{K}: solved every time (reliability). "
                    "Clean pass: passed without a single rejected action; in an agent loop, a pass reached by trial and error "
                    "is not a clean pass.")
    R.p("Open the sections below for the task, definitions, and each agent's details.")

    R.open("The planning task (animated example)")
    R.p("An example schedule playing out: the agent must choose which robot does each task and when, so that every "
        "rule holds and the work finishes as early as possible. Shared tools and cramped spaces may only serve one task "
        "at a time; mobile robots lose time travelling between zones.")
    R.blocks.append(("animation",))
    R.close()

    R.open("How to read this report: terms and metrics")
    R.ul(["**Episode:** one scenario with one variant. **Sample:** one independent attempt. **Run:** one sample's result.",
          "**Variants:** " + "; ".join(f"`{v}`: {t}" for v, t in VARIANT_TEXT.items()) + ".",
          "**Modes:** " + "; ".join(f"`{m}`: {t}" for m, t in MODE_TEXT.items()) + ".",
          "**pass@k (capability):** chance that at least one of k samples of an episode passes. "
          "**pass^k (reliability):** chance that all k pass. Both use the standard unbiased estimators per episode, averaged "
          "over episodes; confidence intervals resample whole episodes, because samples of one episode pass or fail together.",
          "Agents named `offline-…` are deterministic stand-ins used for dry runs; their token counts are synthetic."])
    R.close()

    for p in configs:
        config_section(R, p)

    R.open("Caveats")
    R.ul(["Sample sizes are small; per-cell rates are indicative only.",
          "Runs that hit the output-token limit count as failures; a higher limit could change those results.",
          "Whether a reply said it had checked its plan is detected from its wording."])
    R.close()
    return R


# ---------------- markdown ----------------
def to_markdown(R):
    where, texts = R.groups()

    def inline(s):
        return TOKEN.sub(lambda m: f"{R.notes[int(m.group(1)) - 1]['text']}<!--{R.notes[int(m.group(1)) - 1]['sid']}-->", s)

    def mark(bi, ii=None):
        return f"[^{where[(bi, ii)]}]" if (bi, ii) in where else ""
    out = []
    for bi, b in enumerate(R.blocks):
        if b[0] == "h":
            out += [f"{'#' * b[1]} {inline(b[2])}", ""]
        elif b[0] == "p":
            out += [inline(b[1]) + mark(bi), ""]
        elif b[0] == "ul":
            out += [f"- {inline(x)}{mark(bi, ii)}" for ii, x in enumerate(b[1])] + [""]
        elif b[0] == "table":
            _, head, rows, cap = b
            caption = (inline(cap) + " " if cap else "") + (f"Source{mark(bi)}" if (bi, None) in where else "")
            out += ([caption.strip(), ""] if caption.strip() else []) + ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            out += ["| " + " | ".join(inline(c) for c in r) + " |" for r in rows] + [""]
        elif b[0] == "animation":
            out += ["![An example schedule playing out](planning_task.svg)", ""]
        elif b[0] == "open":
            summary = re.sub(r"`([^`]+)`", r"<code>\1</code>", inline(b[2]))
            summary = f"<strong>{summary}</strong>" if b[1] == 2 else summary
            out += [f"<details{' open' if b[3] else ''}><summary>{summary}</summary>", ""]
        elif b[0] == "close":
            out += ["</details>", ""]
        elif b[0] == "glossary":
            out += ["What the names mean:", ""] + [f"- `{c}`: {R.enums['failure_category'][c]}" for c in b[1]] + \
                   [f"- `{a}`: {R.enums['attribution'][a]}" for a in b[2]] + [""]
    out += ["<details><summary><strong>Sources</strong></summary>", "",
            "Each number's own row filter, sample size and formula are listed in `report_sources.json`; "
            "`python -m bench check` recomputes every number from the grades.", ""]
    out += [f"[^{i}]: {t}" for i, t in enumerate(texts, 1)] + ["", "</details>"]
    return "\n".join(out) + "\n"


# ---------------- HTML ----------------
CSS = """
.viz-root{color-scheme:light;--page:#f9f9f9;--surface-1:#ffffff;--text-primary:#191919;--text-secondary:#666666;
 --grid:#e7e7e7;--axis:#c2c2c2;--border:rgba(11,11,11,0.10);--series-1:#257de0;--series-2:#f47230;--code:#f1f1f1}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--page:#0b0b0b;
 --surface-1:#191919;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#303030;--axis:#474747;
 --border:rgba(255,255,255,0.10);--series-1:#338ced;--series-2:#e76624;--code:#262626}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--page:#0b0b0b;--surface-1:#191919;--text-primary:#efefef;
 --text-secondary:#9c9c9c;--grid:#303030;--axis:#474747;--border:rgba(255,255,255,0.10);--series-1:#338ced;--series-2:#e76624;--code:#262626}
body{margin:0}
.viz-root{background:var(--page);color:var(--text-primary);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;min-height:100vh}
main{max-width:980px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:28px;margin:0 0 8px}h2{font-size:21px;margin:40px 0 8px;padding-top:16px;border-top:1px solid var(--border)}
h3{font-size:16px;margin:28px 0 8px}p,li{color:var(--text-primary)}.muted,.caption{color:var(--text-secondary);font-size:13px}
code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:13px}
table{border-collapse:collapse;width:100%;background:var(--surface-1);border:1px solid var(--border);border-radius:8px;overflow:hidden;
 font-variant-numeric:tabular-nums;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--grid)}th{color:var(--text-secondary);font-weight:600}
.num{font-variant-numeric:tabular-nums;cursor:help;border-bottom:1px dotted var(--axis)}sup.src a{color:var(--text-secondary);text-decoration:none;font-size:10px;margin-left:2px}
figure{margin:16px 0;background:var(--surface-1);border:1px solid var(--border);border-radius:8px;padding:14px 16px}
figcaption{font-weight:600;margin-bottom:6px}.legend{display:flex;gap:16px;color:var(--text-secondary);font-size:13px;margin-bottom:4px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
svg text{fill:var(--text-secondary);font:12px system-ui,-apple-system,"Segoe UI",sans-serif}svg .val{fill:var(--text-primary)}
svg .mark:hover{opacity:.8}
ol.sources{font-size:12px;color:var(--text-secondary);padding-left:28px}ol.sources li{color:var(--text-secondary);margin:2px 0}
ol.sources li:target{background:var(--code)}
details{border-top:1px solid var(--border)}details.l3{border-top:1px dashed var(--grid)}
details>summary{cursor:pointer;list-style:none;padding:14px 0 14px 26px;position:relative;font-weight:600}
details.l2>summary{font-size:18px}details.l3>summary{font-size:15px;padding:10px 0 10px 26px}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:"";position:absolute;left:6px;top:50%;width:7px;height:7px;margin-top:-5px;
 border-right:2px solid var(--text-secondary);border-bottom:2px solid var(--text-secondary);transform:rotate(-45deg);transition:transform .15s}
details[open]>summary::before{transform:rotate(45deg)}
details>summary:hover{color:var(--series-1)}details>.inner{padding:0 0 12px 26px}
@media (prefers-reduced-motion: reduce){details>summary::before{transition:none}}
"""


def _top_rounded(x, y, w, h, r=4):
    if h <= 0:
        return ""
    r = min(r, h, w / 2)
    return f"M{x:.1f},{y + h:.1f}V{y + r:.1f}Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f}H{x + w - r:.1f}Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f}V{y + h:.1f}Z"


def _right_rounded(x, y, w, h, r=4):
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    return f"M{x:.1f},{y:.1f}H{x + w - r:.1f}Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f}V{y + h - r:.1f}Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f}H{x:.1f}Z"


def svg_columns(spec):
    groups, series = spec["groups"], spec["series"]
    W, H, L, B, T = 640, 230, 44, 30, 10
    bw, gap = 22, 2
    plot_w, plot_h = W - L - 10, H - B - T
    slot = plot_w / max(1, len(groups))
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{html.escape(spec["title"])}">']
    for f in (0, .25, .5, .75, 1):
        y = T + plot_h * (1 - f)
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{y:.1f}" y2="{y:.1f}" stroke="var({"--axis" if f == 0 else "--grid"})" stroke-width="1"/>')
        out.append(f'<text x="{L - 6}" y="{y + 4:.1f}" text-anchor="end">{int(f * 100)}%</text>')
    for gi, (label, vals) in enumerate(groups):
        cx = L + slot * gi + slot / 2
        x0 = cx - (len(vals) * bw + (len(vals) - 1) * gap) / 2
        for si, v in enumerate(vals):
            if v is None:
                continue
            h = plot_h * v
            x = x0 + si * (bw + gap)
            if h < 2:  # a zero must read as zero, not as missing data
                out.append(f'<rect class="mark" x="{x:.1f}" y="{T + plot_h - 2:.1f}" width="{bw}" height="2" fill="var(--series-{si + 1})">'
                           f'<title>{html.escape(label)} · {series[si]}: {100 * v:.1f}%</title></rect>')
                out.append(f'<text class="val" x="{x + bw / 2:.1f}" y="{T + plot_h - 6:.1f}" text-anchor="middle">0%</text>')
                continue
            out.append(f'<path class="mark" d="{_top_rounded(x, T + plot_h - h, bw, h)}" fill="var(--series-{si + 1})">'
                       f'<title>{html.escape(label)} · {series[si]}: {100 * v:.1f}%</title></path>')
        out.append(f'<text x="{cx:.1f}" y="{H - 10}" text-anchor="middle">{html.escape(label)}</text>')
    out.append("</svg>")
    legend = "".join(f'<span><i style="background:var(--series-{i + 1})"></i>{html.escape(s)}</span>' for i, s in enumerate(series))
    return (f'<figure><figcaption>{html.escape(spec["title"])}</figcaption><div class="legend">{legend}</div>{"".join(out)}'
            f'<div class="caption">{html.escape(spec.get("note", ""))}</div></figure>')


def svg_hbars(spec):
    bars = spec["bars"]
    row, L, W = 26, 230, 640
    H = row * len(bars) + 8
    vmax = max(v for _, v in bars) or 1
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{html.escape(spec["title"])}">',
           f'<line x1="{L}" x2="{L}" y1="0" y2="{H}" stroke="var(--axis)" stroke-width="1"/>']
    for i, (name, v) in enumerate(bars):
        y = 4 + i * row
        w = (W - L - 60) * v / vmax
        out.append(f'<text x="{L - 8}" y="{y + 15}" text-anchor="end">{html.escape(name)}</text>')
        out.append(f'<path class="mark" d="{_right_rounded(L, y + 3, w, 16)}" fill="var(--series-1)"><title>{html.escape(name)}: {v}</title></path>')
        out.append(f'<text class="val" x="{L + w + 6:.1f}" y="{y + 15}">{v}</text>')
    out.append("</svg>")
    return f'<figure><figcaption>{html.escape(spec["title"])}</figcaption>{"".join(out)}</figure>'


def to_html(R):
    where, texts = R.groups()

    def num(k):
        n = R.notes[k - 1]
        tip = f"{n['sid']} · {n['n_rows']} runs / {n['n_episodes']} episodes · {n['formula']}"
        return f'<span class="num" data-sid="{html.escape(n["sid"])}" title="{html.escape(tip)}">{html.escape(n["text"])}</span>'

    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        return TOKEN.sub(lambda m: num(int(m.group(1))), s)

    def mark(bi, ii=None):
        g = where.get((bi, ii))
        return f'<sup class="src"><a href="#src{g}">{g}</a></sup>' if g else ""
    body = []
    for bi, b in enumerate(R.blocks):
        if b[0] == "h":
            body.append(f"<h{b[1]}>{inline(b[2])}</h{b[1]}>")
        elif b[0] == "p":
            body.append(f"<p>{inline(b[1])}{mark(bi)}</p>")
        elif b[0] == "ul":
            body.append("<ul>" + "".join(f"<li>{inline(x)}{mark(bi, ii)}</li>" for ii, x in enumerate(b[1])) + "</ul>")
        elif b[0] == "table":
            _, head, rows, cap = b
            caption = (inline(cap) + " " if cap else "") + (f"Source{mark(bi)}" if (bi, None) in where else "")
            body.append((f'<p class="caption">{caption}</p>' if caption else "") + "<table><thead><tr>" +
                        "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr></thead><tbody>" +
                        "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")
        elif b[0] == "chart":
            body.append(svg_columns(b[2]) if b[1] == "columns" else svg_hbars(b[2]))
        elif b[0] == "animation":
            body.append(f'<figure>{example_svg()}</figure>')
        elif b[0] == "open":
            body.append(f'<details class="l{b[1]}"{" open" if b[3] else ""}><summary>{inline(b[2])}</summary><div class="inner">')
        elif b[0] == "close":
            body.append("</div></details>")
        elif b[0] == "glossary":
            body.append('<p class="muted">What the names mean:</p><ul class="muted">' +
                        "".join(f"<li><code>{c}</code>: {html.escape(R.enums['failure_category'][c])}</li>" for c in b[1]) +
                        "".join(f"<li><code>{a}</code>: {html.escape(R.enums['attribution'][a])}</li>" for a in b[2]) + "</ul>")
    notes = "".join(f'<li id="src{i}">{inline(t)}</li>' for i, t in enumerate(texts, 1))
    registry = json.dumps(R.registry, sort_keys=True).replace("</", "<\\/")
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Multi-robot assembly planning: evaluation report</title><style>{CSS}</style></head>'
            f'<body><div class="viz-root"><main>{"".join(body)}<details class="l2"><summary>Sources</summary><div class="inner">'
            '<p class="muted">Hover a number to see exactly how it was computed. <code>python -m bench check</code> '
            'recomputes every number from the grades.</p>'
            f'<ol class="sources">{notes}</ol></div></details></main></div>'
            f'<script type="application/json" id="report-sources">{registry}</script></body></html>\n')


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench report")
    ap.add_argument("--run-dir", required=True)
    a = ap.parse_args(argv)
    R = build(json.load(open(os.path.join(a.run_dir, "stats.json"))))
    open(os.path.join(a.run_dir, "report.md"), "w").write(to_markdown(R))
    open(os.path.join(a.run_dir, "report.html"), "w").write(to_html(R))
    json.dump(R.registry, open(os.path.join(a.run_dir, "report_sources.json"), "w"), indent=1, sort_keys=True)
    open(os.path.join(a.run_dir, "planning_task.svg"), "w").write(example_svg())
    print(f"wrote report.md, report.html and report_sources.json to {a.run_dir} "
          f"({len(R.notes)} numbers, {len(R.groups()[1])} source notes)")


if __name__ == "__main__":
    main()
