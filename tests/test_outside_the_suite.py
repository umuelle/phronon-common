"""A project outside the Phronon suite (registry `in_suite`; Decision Room,
owner, 17 December 2026) uses the commons without naming the suite: not in
its /llms.txt, its structured data, its account pages or the hub's lists."""
from __future__ import annotations

import dataclasses
import json

from phronon_common import account_kit, machine_facing
from phronon_common.registry import SUITE_TOOLS, TEACHING_TOOLS, TOOLS, ToolPresentation

P = ToolPresentation(key="x", tagline="T", blurb="B.", audience="A", duration="D", how=("one",))


def _graph(script: str) -> list:
    return json.loads(script.replace("<\\/", "</"))["@graph"]


def test_a_suite_tool_names_phronon_and_an_outside_one_does_not():
    inside = TOOLS["peakseason"]
    outside = dataclasses.replace(inside, in_suite=False)
    assert "Phronon" in machine_facing.llms_txt(inside, P)
    assert "Phronon" not in machine_facing.llms_txt(outside, P)
    assert "Phronon" in machine_facing.jsonld_about(inside, P)
    assert "Phronon" not in machine_facing.jsonld_about(outside, P)
    assert all("publisher" not in node for node in _graph(machine_facing.jsonld_site(outside, P)))


def test_decision_room_is_a_teaching_tool_off_the_hub():
    assert "decision" in TEACHING_TOOLS and "decision" not in SUITE_TOOLS
    assert set(SUITE_TOOLS) == {k for k in TEACHING_TOOLS if k != "decision"}
    assert not account_kit.project_names_suite("Decision Room")
    assert account_kit.project_names_suite("Peak Season")
