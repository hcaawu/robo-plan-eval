"""Shared plumbing for agents: pick episodes from a suite, build episode blocks, write traces."""
import json
import os

from ..trace import episode_block


def load_items(suite, sizes=None, variants=None):
    manifest = json.load(open(os.path.join(suite, "manifest.json")))
    return [m for m in manifest if (not sizes or m["n_tasks"] in sizes) and (not variants or m["variant"] in variants)]


def episode_for(suite, item):
    scenario = json.load(open(os.path.join(suite, item["instance"], "scenario.json")))
    return episode_block(scenario, item["variant"], deadline=item["deadline"],
                         seed=scenario.get("params", {}).get("seed"),
                         episode_id=f"{item['instance']}__{item['variant']}")


def prompt_for(suite, item):
    return open(os.path.join(suite, item["prompt"])).read()


def trace_path(run_dir, label, item, k):
    return os.path.join(run_dir, "traces", label, f"{item['instance']}__{item['variant']}__{k}.json")


def write_trace(path, trace):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(trace, f, indent=1)
