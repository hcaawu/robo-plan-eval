"""The planning-task animation: valid SVG, built only from valid plans, accessible, works for any scenario."""
import json
import xml.dom.minidom

import pytest

from bench.reporting.animate import EXAMPLE, EXAMPLE_PLAN, animate_svg, example_svg
from bench.scenarios.generate import generate
from bench.scenarios.solver import solve


def test_example_animation_is_well_formed_and_accessible():
    svg = example_svg()
    xml.dom.minidom.parseString(svg)                      # well-formed: works inline and as an <img>
    assert "prefers-reduced-motion" in svg                # motion can be switched off
    assert "prefers-color-scheme: dark" in svg            # follows dark mode
    assert 'role="img"' in svg and "aria-label" in svg
    assert "<script" not in svg                           # no JavaScript, so it renders in a README too
    assert svg.count("@keyframes") > 30


def test_animation_refuses_an_invalid_plan():
    scn, plan = json.load(open(EXAMPLE)), json.load(open(EXAMPLE_PLAN))
    with pytest.raises(AssertionError):
        animate_svg(scn, [dict(a, start=0) for a in plan])


def test_animation_works_for_a_generated_scenario_with_many_robots():
    scn = generate(n_tasks=20, n_robots=5, n_benches=2, seed=4)
    svg = animate_svg(scn, solve(scn, time_limit=20)["plan"])
    xml.dom.minidom.parseString(svg)
    assert "var(--rx)" in svg  # robots beyond the three validated colours are grey and labelled
