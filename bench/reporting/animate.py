"""Animated SVG of a schedule playing out: what the planning task looks like.

Usage:
    python -m bench animate --out docs/planning_task.svg                  # bundled gearbox example, optimal plan
    python -m bench animate --scenario data/suite/<id>/scenario.json --out x.svg

Left: the work zones, with each robot, where it is and what it is doing (mobile robots visibly travel).
Right: a timeline that fills in as a time cursor sweeps across, with one row per robot and one row per
shared resource (each tool, each cramped space), so you can see shared resources are never double-booked.

Pure SVG + CSS keyframes (no JavaScript), so it works inline in HTML and as an <img> in a README.
Follows prefers-color-scheme; with prefers-reduced-motion it shows the finished schedule, no motion.
"""
import argparse
import html
import json
import os

from ..env import Env, run_plan

EXAMPLE = os.path.join(os.path.dirname(__file__), "example_scenario.json")
UNIT_S = 0.45     # seconds of animation per unit of simulated time
PAUSE_S = 2.5     # hold the finished schedule before looping

STYLE = """
.anim{--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e7e7e7;--axis:#c2c2c2;--zone:#f4f4f4;
 --r1:#257de0;--r2:#f47230;--r3:#00b894;--rx:#8a8a8a;--cursor:#191919}
@media (prefers-color-scheme: dark){.anim{--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;
 --zone:#222222;--r1:#338ced;--r2:#e76624;--r3:#00a888;--rx:#7a7a7a;--cursor:#efefef}}
.anim text{font:12px system-ui,-apple-system,"Segoe UI",sans-serif;fill:var(--ink2)}
.anim .ink{fill:var(--ink)} .anim .title{font-size:15px;font-weight:600;fill:var(--ink)}
.anim .zl{font-size:13px;font-weight:600;fill:var(--ink)} .anim .bar-t{font-size:11px;fill:#ffffff}
.anim .grow{transform-box:fill-box;transform-origin:left center}
@media (prefers-reduced-motion: reduce){.anim *{animation:none !important}}
"""


def _color(robots, r):
    i = list(robots).index(r)
    return f"var(--r{i + 1})" if i < 3 else "var(--rx)"  # three validated hues; further robots go gray, always labelled


def animate_svg(scenario, plan, title=None):
    env = Env(scenario)
    results, _ = run_plan(env, plan)
    assert all(r["ok"] for r in results) and env.finished(), "the animation needs a valid, complete plan"
    T, robots = scenario["tasks"], scenario["robots"]
    sched = sorted([e for e in env.schedule if e["status"] == "done"], key=lambda e: (e["start"], e["task"]))
    makespan = max(e["end"] for e in sched)
    cycle = makespan * UNIT_S + PAUSE_S
    pct = lambda t: round(100 * t * UNIT_S / cycle, 3)  # noqa: E731
    css, out = [STYLE], []
    kid = [0]

    def keyframes(stops):
        """stops: [(percent, css declarations)] -> animation name."""
        kid[0] += 1
        name = f"k{kid[0]}"
        css.append(f"@keyframes {name}{{" + "".join(f"{p}%{{{d}}}" for p, d in stops) + "}")
        return name

    def anim(name):
        return f'style="animation:{name} {cycle:.2f}s linear infinite"'

    # ---------------- layout ----------------
    W, H = 900, 170 + 34 * (len(robots) + len(scenario["tools"]) + len(scenario.get("exclusive_groups", {}))) + 60
    zones = sorted(scenario["zones"], key=lambda z: (z == "Fixture", z))  # benches on top, Fixture below
    zx, zw, ztop, zgap = 20, 270, 60, 26
    zh = (H - ztop - 92 - zgap * (len(zones) - 1)) / len(zones)
    zy = {z: ztop + i * (zh + zgap) for i, z in enumerate(zones)}
    out.append(f'<text class="title" x="20" y="30">{html.escape(title or "The planning task")}</text>')
    for z in zones:
        cap = scenario["zones"][z]["capacity"]
        out.append(f'<rect x="{zx}" y="{zy[z]:.0f}" width="{zw}" height="{zh:.0f}" rx="10" fill="var(--zone)" stroke="var(--axis)"/>')
        out.append(f'<text class="zl" x="{zx + 12}" y="{zy[z] + 20:.0f}">{html.escape(z)}</text>')
        out.append(f'<text x="{zx + 12}" y="{zy[z] + 36:.0f}">up to {cap} tasks at once</text>')

    # where each robot sits: its slot inside a zone; fixed robots that work in several zones sit on the boundary
    zones_used = {r: {T[e["task"]]["zone"] for e in sched if e["robot"] == r} for r in robots}
    slot_x = {r: zx + 40 + i * ((zw - 60) / max(1, len(robots) - 1)) for i, r in enumerate(robots)}

    def pos(r, zone):
        if not robots[r].get("travel_time") and len(zones_used[r]) > 1:
            return slot_x[r], zy[zones[-1]] - zgap / 2  # on the boundary between zones
        return slot_x[r], zy[zone] + zh / 2 + 18

    for r, spec in robots.items():
        mine = [e for e in sched if e["robot"] == r]
        x0, y0 = pos(r, spec["start_zone"])
        g_attrs = f'transform="translate({x0:.1f},{y0:.1f})"'
        if spec.get("travel_time"):
            tt, stops, cur = spec["travel_time"], [(0, f"transform:translate({x0:.1f}px,{y0:.1f}px)")], (x0, y0)
            for e in mine:
                nx, ny = pos(r, T[e["task"]]["zone"])
                if (nx, ny) != cur:
                    stops += [(pct(e["start"] - tt), f"transform:translate({cur[0]:.1f}px,{cur[1]:.1f}px)"),
                              (pct(e["start"]), f"transform:translate({nx:.1f}px,{ny:.1f}px)")]
                    cur = (nx, ny)
            stops.append((100, f"transform:translate({cur[0]:.1f}px,{cur[1]:.1f}px)"))
            g_attrs = f'{anim(keyframes(stops))} transform="translate({cur[0]:.1f},{cur[1]:.1f})"'
        out.append(f"<g {g_attrs}>")
        out.append(f'<circle r="14" fill="{_color(robots, r)}"/><text class="bar-t" text-anchor="middle" y="4">{r}</text>')
        for e in mine:  # the task this robot is working on, shown only while it runs
            k = keyframes([(0, "opacity:0"), (max(0, pct(e["start"]) - 0.01), "opacity:0"), (pct(e["start"]), "opacity:1"),
                           (max(pct(e["start"]), pct(e["end"]) - 0.01), "opacity:1"), (pct(e["end"]), "opacity:0"), (100, "opacity:0")])
            tool = T[e["task"]]["tool"]
            on_boundary = not spec.get("travel_time") and len(zones_used[r]) > 1
            lx, ly, anchor = (22, 4, "start") if on_boundary else (0, -22, "middle")
            out.append(f'<text class="ink" x="{lx}" y="{ly}" text-anchor="{anchor}" opacity="0" {anim(k)}>'
                       f'{e["task"]}{" · " + html.escape(tool) if tool else ""}</text>')
        out.append("</g>")

    # ---------------- timeline ----------------
    gx0, gx1, gy0, row = 460, W - 20, 70, 34
    sx = lambda t: gx0 + (gx1 - gx0) * t / makespan  # noqa: E731
    rows = [("robot", r) for r in robots] + [("tool", t) for t in scenario["tools"]] + \
           [("group", g) for g in scenario.get("exclusive_groups", {})]
    for i, (kind, name) in enumerate(rows):
        y = gy0 + i * row + (22 if kind != "robot" else 0)
        label = {"robot": name, "tool": f"{name} (one)", "group": f"{name} (one task)"}[kind]
        out.append(f'<text x="{gx0 - 10}" y="{y + 21}" text-anchor="end" class="{"ink" if kind == "robot" else ""}">{html.escape(label)}</text>')
        out.append(f'<line x1="{gx0}" x2="{gx1}" y1="{y + row - 2}" y2="{y + row - 2}" stroke="var(--grid)"/>')
        if i == len(robots):
            out.append(f'<text x="{gx0}" y="{y - 4}">shared resources: never two tasks at once</text>')
        for e in sched:
            t = T[e["task"]]
            uses = {"robot": e["robot"] == name, "tool": t["tool"] == name,
                    "group": e["task"] in scenario.get("exclusive_groups", {}).get(name, {}).get("tasks", [])}[kind]
            if not uses:
                continue
            x, w = sx(e["start"]) + 1, max(2, sx(e["end"]) - sx(e["start"]) - 2)  # 2px surface gap between touching bars
            k = keyframes([(0, "transform:scaleX(0)"), (pct(e["start"]), "transform:scaleX(0)"),
                           (pct(e["end"]), "transform:scaleX(1)"), (100, "transform:scaleX(1)")])
            tip = f'{e["task"]} {t["desc"]} · {e["robot"]} · t={e["start"]}–{e["end"]}'
            out.append(f'<rect class="grow" x="{x:.1f}" y="{y + 6}" width="{w:.1f}" height="{row - 12}" rx="4" '
                       f'fill="{_color(robots, e["robot"])}" {anim(k)}><title>{html.escape(tip)}</title></rect>')
            if w > 24:
                out.append(f'<text class="bar-t" x="{x + w / 2:.1f}" y="{y + row / 2 + 3:.0f}" text-anchor="middle" '
                           f'opacity="1" {anim(keyframes([(0, "opacity:0"), (pct(e["end"]), "opacity:0"), (min(100, pct(e["end"]) + 0.5), "opacity:1"), (100, "opacity:1")]))}>'
                           f'{e["task"]}</text>')
    gy1 = gy0 + len(rows) * row + 22
    for t in range(0, makespan + 1, 5 if makespan > 15 else 2):
        out.append(f'<text x="{sx(t):.1f}" y="{gy1 + 16}" text-anchor="middle">{t}</text>')
    out.append(f'<line x1="{gx0}" x2="{gx1}" y1="{gy1}" y2="{gy1}" stroke="var(--axis)"/>')
    k = keyframes([(0, f"transform:translateX(0px)"), (pct(makespan), f"transform:translateX({sx(makespan) - gx0:.1f}px)"),
                   (100, f"transform:translateX({sx(makespan) - gx0:.1f}px)")])
    out.append(f'<g {anim(k)} transform="translate({sx(makespan) - gx0:.1f},0)">'
               f'<line x1="{gx0}" x2="{gx0}" y1="{gy0 - 8}" y2="{gy1}" stroke="var(--cursor)" stroke-width="1.5"/></g>')
    out.append(f'<text x="{gx1}" y="{gy0 - 14}" text-anchor="end">time → finishes at {makespan} (optimal plan)</text>')
    mobile = [f"{r} is mobile: {s['travel_time']} units to change zone" for r, s in robots.items() if s.get("travel_time")]
    fixed = [r for r in robots if not robots[r].get("travel_time") and len(zones_used[r]) > 1]
    notes = mobile + ([f"{', '.join(fixed)} reach{'es' if len(fixed) == 1 else ''} both zones without moving"] if fixed else [])
    for i, n in enumerate(notes[:2]):
        out.append(f'<text x="{zx}" y="{H - 58 + 16 * i}">{html.escape(n)}</text>')
    out.append(f'<text x="20" y="{H - 22}">Each task needs a robot allowed to do it, its prerequisites finished and any tool it uses free;</text>')
    out.append(f'<text x="20" y="{H - 6}">zones and cramped spaces have limits, and mobile robots lose time travelling. '
               f'The agent must plan all of this.</text>')

    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="anim" viewBox="0 0 {W} {H}" width="100%" role="img" '
            f'aria-label="Animation of an assembly schedule: robots work through {len(sched)} tasks, finishing at time {makespan}">'
            f'<style>{"".join(css)}</style><rect width="{W}" height="{H}" rx="8" fill="var(--surface)"/>{"".join(out)}</svg>')


EXAMPLE_PLAN = os.path.join(os.path.dirname(__file__), "example_plan.json")


def example_svg():
    """The bundled gearbox example with an optimal plan (makespan 21, the proven optimum) chosen because the
    mobile robot R3 travels in it, so the animation shows travel."""
    scn, plan = json.load(open(EXAMPLE)), json.load(open(EXAMPLE_PLAN))
    return animate_svg(scn, plan, title="The planning task: 3 robots, 12 tasks, shared tools and a cramped gear cavity")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bench animate")
    ap.add_argument("--scenario", help="scenario.json (default: the bundled gearbox example)")
    ap.add_argument("--plan", help="plan JSON (default: the solver's optimal plan)")
    ap.add_argument("--out", default="docs/planning_task.svg")
    a = ap.parse_args(argv)
    if not a.scenario and not a.plan:
        svg = example_svg()
    else:
        from ..scenarios.solver import solve
        scn = json.load(open(a.scenario or EXAMPLE))
        plan = json.load(open(a.plan)) if a.plan else solve(scn, time_limit=60)["plan"]
        svg = animate_svg(scn, plan)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w").write(svg)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
