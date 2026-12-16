"""Ground-truth environment for the assembly cell.

The environment owns the true state. Everything that happens is recorded as a structured
event (a "fact") with an id, so a grader can later ask: which fact made this action illegal,
was it ever shown to the agent, and was it still in the agent's context when it acted?

Time `t` is an integer in the scenario's time unit. Simulated time does not pass while the
agent is deciding.

Disruptions are exogenous facts, fixed per episode and independent of what the agent does:
  {"type": "robot_down", "robot": "R2", "from": 14, "until": 24}   task in progress is aborted
  {"type": "tool_down", "tool": "Screwdriver", "from": 20, "until": 28}  no new task may use it
  {"type": "overrun", "task": "T9", "extra": 3}       first run of T9 takes 3 longer; revealed at its nominal end
  {"type": "redo", "task": "T6"}                      first run of T6 is defective; revealed when it finishes
"""
import hashlib
import json

ENV_VERSION = "env-1.0"


def sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Env:
    def __init__(self, scenario, disruptions=None):
        self.scn = scenario
        self.tasks = scenario["tasks"]
        self.t = 0
        self.robots = {r: {"zone": s["start_zone"], "free_at": 0, "task": None, "down_until": 0,
                           "travel": s.get("travel_time", 0), "located_by": "e0"}
                       for r, s in scenario["robots"].items()}
        self.groups = {}
        for g, spec in scenario.get("exclusive_groups", {}).items():
            for t in spec["tasks"]:
                self.groups.setdefault(t, []).append(g)
        self.running = {}     # task -> {"robot", "start", "end", "nominal_end", "started_by"}
        self.done = {}        # task -> {"end", "finished_by"}
        self.rejected = {}    # task -> id of its latest action_rejected fact (for linking cascades)
        self.tool_down = {}   # tool -> until
        self.tool_down_fact = {}
        self.schedule = []    # every execution: {"task","robot","start","end","status"}
        self.events = []      # all ground-truth facts, in order
        dis = disruptions or []
        self.overrun = {d["task"]: d["extra"] for d in dis if d["type"] == "overrun"}
        self.defective = {d["task"] for d in dis if d["type"] == "redo"}
        self.timed = sorted([d for d in dis if d["type"] in ("robot_down", "tool_down")], key=lambda d: d["from"])
        self._fact("initial_state", robots={r: s["zone"] for r, s in self.robots.items()})

    # ---------------- facts and state ----------------
    def _fact(self, type_, **fields):
        e = {"id": f"e{len(self.events)}", "t": self.t, "type": type_, **fields}
        self.events.append(e)
        return e["id"]

    def state(self):
        return {"t": self.t,
                "robots": {r: {k: s[k] for k in ("zone", "free_at", "task", "down_until")} for r, s in self.robots.items()},
                "running": {u: {k: r[k] for k in ("robot", "start", "end")} for u, r in self.running.items()},
                "done": {u: d["end"] for u, d in self.done.items()},
                "tool_down": dict(self.tool_down)}

    def state_hash(self):
        return sha256(self.state())

    def finished(self):
        return len(self.done) == len(self.tasks)

    def free_robots(self):
        return [r for r, s in self.robots.items() if s["task"] is None and s["down_until"] <= self.t]

    # ---------------- legality ----------------
    def check(self, robot, task):
        """Returns (ok, violation_type, reason, blocking_facts).
        blocking_facts are ids of ground-truth events that make the action illegal ("spec" = the rule
        itself is the only source, e.g. robot not allowed for that task)."""
        T, t = self.tasks, self.t
        if task not in T:
            return False, "unknown_task", f"{task} is not a task", ["spec"]
        if robot not in self.robots:
            return False, "unknown_robot", f"{robot} is not a robot", ["spec"]
        if task in self.done:
            return False, "duplicate_task", f"{task} is already finished", [self.done[task]["finished_by"]]
        if task in self.running:
            r = self.running[task]
            return False, "duplicate_task", f"{task} is already running on {r['robot']}", [r["started_by"]]
        if robot not in T[task]["durations"]:
            return False, "ineligible_robot", f"{robot} cannot do {task}", ["spec"]
        rs = self.robots[robot]
        if rs["down_until"] > t:
            return False, "robot_down", f"{robot} is out of service until t={rs['down_until']}", [rs["down_fact"]]
        if rs["task"] is not None:
            r = self.running[rs["task"]]
            return False, "robot_overlap", f"{robot} is busy with {rs['task']} until t={r['end']}", [r["started_by"]]
        z = T[task]["zone"]
        if rs["travel"] and rs["zone"] != z and t < rs["free_at"] + rs["travel"]:
            return (False, "travel_time",
                    f"{robot} is at {rs['zone']}; reaching {z} takes {rs['travel']}, earliest t={rs['free_at'] + rs['travel']}",
                    [rs["located_by"]])
        missing = [p for p in T[task]["preds"] if p not in self.done]
        if missing:
            facts = []
            for p in missing:
                if p in self.running:
                    facts.append(self.running[p]["started_by"])   # prerequisite still in progress
                elif p in self.rejected:
                    facts.append(self.rejected[p])                # prerequisite never ran: a cascade
            facts = facts or ["spec"]                             # prerequisite simply not started yet
            return False, "precedence", f"{task} needs {', '.join(missing)} finished first", facts
        tool = T[task]["tool"]
        if tool:
            if self.tool_down.get(tool, 0) > t:
                return False, "tool_down", f"{tool} is out of service until t={self.tool_down[tool]}", [self.tool_down_fact[tool]]
            holder = next((u for u in self.running if T[u]["tool"] == tool), None)
            if holder:
                r = self.running[holder]
                return False, "tool_conflict", f"{tool} is in use by {holder} until t={r['end']}", [r["started_by"]]
        for g in self.groups.get(task, []):
            other = next((u for u in self.running if g in self.groups.get(u, [])), None)
            if other:
                r = self.running[other]
                return False, "exclusive_zone", f"{g} is occupied by {other} until t={r['end']}", [r["started_by"]]
        cap = self.scn["zones"][z]["capacity"]
        inzone = [u for u in self.running if T[u]["zone"] == z]
        if len(inzone) >= cap:
            return False, "zone_capacity", f"{z} is full ({', '.join(inzone)})", [self.running[u]["started_by"] for u in inzone]
        return True, None, "ok", []

    # ---------------- actions ----------------
    def apply(self, robot, task):
        """Try to start `task` on `robot` at the current time. Illegal actions are rejected and not executed."""
        ok, vtype, reason, facts = self.check(robot, task)
        if not ok:
            fid = self._fact("action_rejected", robot=robot, task=task, violation=vtype, reason=reason, blocking_facts=facts)
            if task in self.tasks:
                self.rejected[task] = fid
            return {"ok": False, "type": vtype, "reason": reason, "blocking_facts": facts, "fact": fid, "t": self.t}
        d = self.tasks[task]["durations"][robot]
        nominal = self.t + d
        end = nominal + self.overrun.pop(task, 0)
        fid = self._fact("task_started", robot=robot, task=task, zone=self.tasks[task]["zone"],
                         tool=self.tasks[task]["tool"], expected_end=nominal)
        self.running[task] = {"robot": robot, "start": self.t, "end": end, "nominal_end": nominal, "started_by": fid}
        rs = self.robots[robot]
        rs["task"], rs["zone"], rs["located_by"] = task, self.tasks[task]["zone"], fid
        self.schedule.append({"task": task, "robot": robot, "start": self.t, "end": end, "status": "running"})
        return {"ok": True, "type": None, "reason": f"started; expected end t={nominal}", "blocking_facts": [], "fact": fid, "t": self.t}

    # ---------------- time ----------------
    def next_event_time(self):
        c = []
        for r in self.running.values():
            c.append(r["nominal_end"] if self.t < r["nominal_end"] < r["end"] else r["end"])
        c += [d["from"] for d in self.timed]
        c += [s["down_until"] for s in self.robots.values() if s["down_until"] > self.t]
        c += [u for u in self.tool_down.values() if u > self.t]
        for s in self.robots.values():
            if s["travel"] and s["task"] is None and s["free_at"] + s["travel"] > self.t:
                c.append(s["free_at"] + s["travel"])
        c = [x for x in c if x > self.t]
        return min(c) if c else None

    def advance_to(self, t_target):
        """Process every event up to and including t_target, then set t = t_target."""
        while True:
            nt = self.next_event_time()
            if nt is None or nt > t_target:
                break
            self._step_to(nt)
        self.t = max(self.t, t_target)

    def advance(self):
        """Move to the next event time. False if nothing will ever happen again."""
        nt = self.next_event_time()
        if nt is None:
            return False
        self._step_to(nt)
        return True

    def run_out(self):
        """Let running work finish (used after the last action of a plan made ahead)."""
        while self.running and self.advance():
            pass

    def _mark(self, task, old, new):
        for e in reversed(self.schedule):
            if e["task"] == task and e["status"] == old:
                e["status"] = new
                return

    def _step_to(self, nt):
        self.t = nt
        for u, r in sorted(self.running.items(), key=lambda kv: kv[0]):
            if r["nominal_end"] == nt and r["end"] > nt:
                self._fact("task_overrun", task=u, robot=r["robot"], new_end=r["end"])
        for u in sorted([u for u, r in self.running.items() if r["end"] <= nt]):
            r = self.running.pop(u)
            rs = self.robots[r["robot"]]
            rs["task"], rs["free_at"] = None, r["end"]
            if u in self.defective:
                self.defective.discard(u)
                self._mark(u, "running", "defective")
                self._fact("task_defective", task=u, robot=r["robot"], released_tool=self.tasks[u]["tool"])
            else:
                fid = self._fact("task_finished", task=u, robot=r["robot"], released_tool=self.tasks[u]["tool"])
                self.done[u] = {"end": r["end"], "finished_by": fid}
                self._mark(u, "running", "done")
        while self.timed and self.timed[0]["from"] <= nt:
            d = self.timed.pop(0)
            if d["type"] == "robot_down":
                rs = self.robots[d["robot"]]
                aborted = rs["task"]
                if aborted:
                    self.running.pop(aborted)
                    self._mark(aborted, "running", "aborted")
                    rs["task"], rs["free_at"] = None, nt
                rs["down_until"] = d["until"]
                rs["down_fact"] = self._fact("robot_down", robot=d["robot"], until=d["until"], aborted_task=aborted)
            else:
                self.tool_down[d["tool"]] = d["until"]
                self.tool_down_fact[d["tool"]] = self._fact("tool_down", tool=d["tool"], until=d["until"])
        for r, s in sorted(self.robots.items()):
            if s["down_until"] == nt:
                self._fact("robot_up", robot=r, zone=s["zone"])
        for tool, u in sorted(self.tool_down.items()):
            if u == nt:
                self._fact("tool_up", tool=tool)


def run_plan(env, actions):
    """Execute a plan made ahead (actions with explicit start times) open-loop.
    Returns per-action results (in the plan's original order) and time checkpoints with state hashes."""
    order = sorted(range(len(actions)), key=lambda i: (actions[i].get("start", 0), i))
    results = [None] * len(actions)
    checkpoints = []
    for i in order:
        a = actions[i]
        s = a.get("start")
        if not isinstance(s, int) or s < 0:
            results[i] = {"ok": False, "type": "bad_start", "reason": f"start={s!r}", "blocking_facts": ["spec"], "fact": None, "t": env.t}
            continue
        if s > env.t:
            checkpoints.append({"t": env.t, "state_sha256": env.state_hash()})
            env.advance_to(s)
        results[i] = env.apply(a.get("robot"), a.get("task"))
    checkpoints.append({"t": env.t, "state_sha256": env.state_hash()})
    env.run_out()
    checkpoints.append({"t": env.t, "state_sha256": env.state_hash()})
    return results, checkpoints
