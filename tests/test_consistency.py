"""Cross-checks between independent implementations."""
import random

from bench.agents.offline import _inject
from bench.env import Env, run_plan
from bench.grading.aggregate import pass_at_k, pass_pow_k
from bench.reporting.check import _est
from bench.scenarios.generate import generate
from bench.scenarios.solver import solve

from .oracle import validate


def test_env_agrees_with_static_oracle_on_random_plans():
    """The step-by-step environment and the independent static validator must agree on every plan."""
    rng = random.Random(0)
    checked = 0
    for seed in range(4):
        scn = generate(n_tasks=10, n_robots=3, seed=seed)
        opt = solve(scn, time_limit=10)["plan"]
        plans = [opt] + [_inject(rng.choice(["shift_earlier", "tool_overlap", "start_travel", "ineligible_robot"]),
                                 opt, scn, rng)[0] for _ in range(15)]
        for p in plans:
            v = validate(scn, p)
            env = Env(scn)
            res, _ = run_plan(env, p)
            env_ok = all(r["ok"] for r in res) and env.finished()
            assert env_ok == v["valid"], (seed, p, v["violations"], [r for r in res if not r["ok"]][:1])
            if env_ok:
                assert max(e["end"] for e in env.schedule) == v["makespan"]
            else:
                first = min((r for r in res if not r["ok"]), key=lambda r: r["t"])
                assert first["type"] in {t for t, _ in v["violations"]}
            checked += 1
    assert checked == 64


def test_pass_at_k_and_pass_pow_k_estimators():
    close = lambda a, b: abs(a - b) < 1e-12  # noqa: E731
    assert close(pass_at_k(2, 3, 1), 2 / 3) and close(pass_at_k(2, 3, 3), 1.0) and close(pass_at_k(0, 3, 3), 0.0)
    assert close(pass_pow_k(2, 3, 1), 2 / 3) and close(pass_pow_k(2, 3, 2), 1 / 3) and close(pass_pow_k(2, 3, 3), 0.0)
    for c in range(4):
        for k in range(1, 4):
            assert abs(_est("pass@k", c, 3, k) - pass_at_k(c, 3, k)) < 1e-12  # checker's own copy agrees
            assert abs(_est("pass^k", c, 3, k) - pass_pow_k(c, 3, k)) < 1e-12
