"""Trace format v1: a fully replayable record of one agent episode.

A trace embeds everything needed to rebuild the environment and re-grade without outside
files: the scenario, disruptions, environment version, every model call (exact request and
raw response), parsed actions, the environment's ground-truth events, and state hashes.

    planning ahead : 1 step, observation = null, actions carry future start times
    agent loop     : many steps, each with the observation the agent saw; actions start at step t

Traces are immutable; grades are written separately.
"""
import json
import re

from .env import ENV_VERSION, Env, run_plan, sha256

TRACE_VERSION = "1"
PARSER_VERSION = "2"
RENDERER_VERSION = "1"

# ---------------- parsing model output ----------------
# INFEASIBLE counts only as an answer: the first word of a line, after optional markdown and an optional
# label ("Answer:", "Result:", ...). Mentions inside sentences ("I am not answering INFEASIBLE") do not count.
_INFEASIBLE = re.compile(r"^[\s>*_`#\-]*(?:(?i:(?:final\s+)?(?:answer|result|verdict|conclusion))\s*[:：]\s*)?[*_`]*INFEASIBLE\b", re.M)
_MAKESPAN = re.compile(r"makespan[^0-9\n]{0,40}?(\d+)", re.I)
_VERIFIED = re.compile(r"(checked (every|all)|verif(y|ied)|all (rules|constraints) (are )?(satisfied|met|respected)|satisf(y|ies) (every|all))", re.I)


def parse_actions(text):
    """The LAST valid JSON array of action objects in the reply (models often show drafts before
    the final schedule), or None if there is none."""
    dec = json.JSONDecoder()
    found = None
    for m in re.finditer(r"\[\s*\{", text):
        try:
            v, _ = dec.raw_decode(text, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(v, list) and v and all(isinstance(x, dict) and "task" in x for x in v):
            found = v
    return found


def parse_claims(text, prompt=None):
    """What the reply claims. Lines copied verbatim from the prompt are ignored, so echoing the
    instructions ("... answer `INFEASIBLE` ...") is not an answer."""
    copied = {l.strip() for l in (prompt or "").splitlines() if l.strip()}
    own = "\n".join(l for l in text.splitlines() if l.strip() not in copied)
    ms = _MAKESPAN.findall(own)
    return {"infeasible": bool(_INFEASIBLE.search(own)),
            "makespan": int(ms[-1]) if ms else None,
            "verified": bool(_VERIFIED.search(own))}


def prompt_of(model_call):
    msgs = (model_call or {}).get("request", {}).get("messages") or []
    return "\n".join(m["content"] for m in msgs if isinstance(m.get("content"), str))


# ---------------- building traces ----------------
def episode_block(scenario, variant, deadline=None, disruptions=None, seed=None, episode_id=None):
    return {"episode_id": episode_id, "scenario": scenario, "scenario_sha256": sha256(scenario),
            "variant": variant, "deadline": deadline, "disruptions": disruptions or [], "seed": seed,
            "time_unit": scenario.get("time_unit", "unit")}


def plan_ahead_trace(episode, agent, model_call):
    """Build a planning-ahead trace: execute the parsed plan open-loop in the ground-truth environment."""
    env = Env(episode["scenario"], episode["disruptions"])
    init_hash = env.state_hash()
    text = model_call["response"]["text"]
    actions = parse_actions(text)
    results, checkpoints = run_plan(env, actions) if actions else ([], [{"t": 0, "state_sha256": init_hash}])
    step = {"i": 0, "t": 0, "observation": None, "observation_facts": [], "context_facts": [],
            "model_call": model_call, "actions": actions, "results": results,
            "env_events": env.events, "checkpoints": checkpoints, "state_after_sha256": env.state_hash()}
    return {"trace_version": TRACE_VERSION,
            "episode": episode,
            "env": {"version": ENV_VERSION, "initial_state_sha256": init_hash},
            "agent": {**agent, "mode": "plan_ahead", "parser_version": PARSER_VERSION},
            "steps": [step],
            "claims": parse_claims(text, prompt_of(model_call)),
            "final": {"schedule": env.schedule, "finished": env.finished(), "t_end": env.t},
            "tokens": {"input": model_call["response"]["usage"].get("input_tokens", 0),
                       "output": model_call["response"]["usage"].get("output_tokens", 0)}}


# ---------------- agent loop ----------------
def render_fact(e):
    """How the environment reports a ground-truth fact to the agent (one line of text)."""
    t, k = e["t"], e["type"]
    if k == "initial_state":
        return f"t={t}: start. " + ", ".join(f"{r} is at {z}" for r, z in e["robots"].items())
    if k == "task_started":
        return f"t={t}: {e['robot']} started {e['task']}" + (f" using the {e['tool']}" if e["tool"] else "") + \
            f"; expected to finish at t={e['expected_end']}"
    if k == "task_finished":
        return f"t={t}: {e['robot']} finished {e['task']}" + (f" and released the {e['released_tool']}" if e["released_tool"] else "")
    if k == "task_overrun":
        return f"t={t}: {e['task']} on {e['robot']} is overrunning; it will now finish at t={e['new_end']}"
    if k == "task_defective":
        return f"t={t}: {e['task']} was found defective and must be done again"
    if k == "robot_down":
        return f"t={t}: {e['robot']} broke down until t={e['until']}" + (f"; {e['aborted_task']} was aborted" if e["aborted_task"] else "")
    if k == "robot_up":
        return f"t={t}: {e['robot']} is repaired and available again"
    if k == "tool_down":
        return f"t={t}: the {e['tool']} is out of service until t={e['until']}"
    if k == "tool_up":
        return f"t={t}: the {e['tool']} is back in service"
    if k == "action_rejected":
        return f"t={t}: your action {e['robot']} -> {e['task']} was rejected: {e['reason']}"
    return f"t={t}: {k}"


class LoopRecorder:
    """Runs an agent-loop episode in the ground-truth environment and records it as a trace.

    Each step: the agent is shown the facts that happened since its last step (rendered to text),
    its context holds the most recent `window` facts it has been shown (None = all of them), it acts,
    the environment applies the actions and advances to the next event.
    """

    def __init__(self, episode, agent, window=None, max_steps=500):
        self.episode, self.agent, self.window, self.max_steps = episode, agent, window, max_steps
        self.env = Env(episode["scenario"], episode["disruptions"])
        self.init_hash = self.env.state_hash()
        self.cursor, self.shown, self.steps = 0, [], []
        self.end_reason, self.declared_at = None, None

    def observe(self):
        new = self.env.events[self.cursor:]
        self.cursor = len(self.env.events)
        ids = [e["id"] for e in new]
        self.shown += ids
        context = self.shown[-self.window:] if self.window else list(self.shown)
        return ids, context, "\n".join(render_fact(e) for e in new)

    def done(self):
        if self.env.finished():
            self.end_reason = "finished"
        elif len(self.steps) >= self.max_steps:
            self.end_reason = "step_limit"
        return self.end_reason is not None

    def step(self, obs, actions, model_call, declare_infeasible=False):
        """obs = (fact ids, context fact ids, text) from observe(); actions = [(robot, task), ...].
        declare_infeasible=True is the agent saying the deadline cannot be met: the episode ends there."""
        ids, context, text = obs
        before = len(self.env.events)
        t = self.env.t
        results = [{**self.env.apply(r, task), "t": t} for r, task in actions]
        if declare_infeasible:
            advanced = False
            self.declared_at = t
            self.end_reason = "declared_infeasible"
        else:
            advanced = self.env.advance() if not self.env.finished() else False
            if not advanced and not self.env.finished():
                self.end_reason = "stalled"
        self.steps.append({"i": len(self.steps), "t": t, "observation": text, "observation_facts": ids,
                           "context_facts": context, "model_call": model_call,
                           "actions": [{"robot": r, "task": task, "start": t} for r, task in actions],
                           "results": results, "advanced": advanced, "declare_infeasible": declare_infeasible,
                           "env_events": self.env.events[before:], "state_after_sha256": self.env.state_hash()})

    def trace(self):
        env = self.env
        usage = [s["model_call"]["response"]["usage"] for s in self.steps if s.get("model_call")]
        return {"trace_version": TRACE_VERSION,
                "episode": self.episode,
                "env": {"version": ENV_VERSION, "renderer_version": RENDERER_VERSION,
                        "initial_state_sha256": self.init_hash, "initial_events": env.events[:1]},
                "agent": {**self.agent, "mode": "agent_loop", "context_window_facts": self.window,
                          "parser_version": PARSER_VERSION},
                "steps": self.steps,
                "claims": {"infeasible": self.declared_at is not None, "makespan": None, "verified": False},
                "final": {"schedule": env.schedule, "finished": env.finished(), "t_end": env.t,
                          "end_reason": self.end_reason, "declared_infeasible_at": self.declared_at},
                "tokens": {"input": sum(u.get("input_tokens", 0) for u in usage),
                           "output": sum(u.get("output_tokens", 0) for u in usage)}}


def replay(trace):
    """Rebuild the environment from the trace alone and re-apply its actions.
    Returns a list of mismatches (empty = the trace reproduces exactly)."""
    ep = trace["episode"]
    problems = []
    if sha256(ep["scenario"]) != ep["scenario_sha256"]:
        problems.append("scenario hash mismatch")
    if trace["env"]["version"] != ENV_VERSION:
        problems.append(f"env version {trace['env']['version']} != current {ENV_VERSION}")
    env = Env(ep["scenario"], ep["disruptions"])
    if env.state_hash() != trace["env"]["initial_state_sha256"]:
        problems.append("initial state hash mismatch")
    if trace["agent"]["mode"] == "plan_ahead":
        step = trace["steps"][0]
        if step["actions"]:
            results, checkpoints = run_plan(env, step["actions"])
            if results != step["results"]:
                problems.append("action results differ")
            if checkpoints != step["checkpoints"]:
                problems.append("state checkpoints differ")
        if env.events != step["env_events"]:
            problems.append("ground-truth events differ")
        if env.state_hash() != step["state_after_sha256"]:
            problems.append("final state hash mismatch")
    else:
        events = list(trace["env"]["initial_events"])
        if env.events != events:
            problems.append("initial events differ")
        for st in trace["steps"]:
            if env.t != st["t"]:
                problems.append(f"step {st['i']}: environment at t={env.t}, trace says t={st['t']}")
                break
            if st["observation"] != "\n".join(render_fact(e) for e in env.events if e["id"] in set(st["observation_facts"])):
                problems.append(f"step {st['i']}: observation text does not match the facts it reports")
            results = [{**env.apply(a["robot"], a["task"]), "t": st["t"]} for a in st["actions"]]
            if results != st["results"]:
                problems.append(f"step {st['i']}: action results differ")
            advanced = env.advance() if not env.finished() and not st.get("declare_infeasible") else False
            if advanced != st["advanced"]:
                problems.append(f"step {st['i']}: time advance differs")
            events += st["env_events"]
            if env.state_hash() != st["state_after_sha256"]:
                problems.append(f"step {st['i']}: state hash mismatch")
        if env.events != events:
            problems.append("ground-truth events differ")
    return problems
