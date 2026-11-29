import json
import re
from typing import Any

import pytest

from sphinx_needs_trace.graph import graph_data_html, graph_elements, graph_settings, trace_model

LINK_TYPES = ["implements", "tests"]

# Trace items as a report holds them, cut to the fields the graph reads.
TRACE_ITEMS: dict[str, dict[str, Any]] = {
    "SWDD_LC-201": {"id": "SWDD_LC-201", "type": "spec", "title": "Switch the light", "implements": [], "tests": []},
    "SWDD_LC-202": {"id": "SWDD_LC-202", "type": "spec", "title": "Dim the light", "implements": [], "tests": []},
    "I_LC-201": {"id": "I_LC-201", "type": "impl", "title": "Light driver", "implements": ["SWDD_LC-201", "SWDD_LC-999"], "tests": []},
}

# The type settings of sphinx-test-reports: directive, type, title, prefix, colour, style.
TR_CASE = ["test-case", "testcase", "Test-Case", "TC_", "#999999", "rectangle"]
TR_SUITE = ["test-suite", "testsuite", "Test-Suite", "TS_", "#cccccc", "folder"]
TR_FILE = ["test-file", "testfile", "Test-File", "TF_", "#ffffff", "node"]


def url(trace_item_id: str) -> str:
    return f"index.html#{trace_item_id}"


def test_graph_has_a_node_per_trace_item_and_an_edge_per_link() -> None:
    # Arrange: I_LC-201 also links to SWDD_LC-999, which is not a trace item.

    # Act
    elements = graph_elements(TRACE_ITEMS, LINK_TYPES, url, {}, frozenset())

    # Assert
    nodes = [e["data"] for e in elements if "source" not in e["data"]]
    edges = [e["data"] for e in elements if "source" in e["data"]]
    assert sorted(n["id"] for n in nodes) == ["I_LC-201", "SWDD_LC-201", "SWDD_LC-202"]
    assert {n["id"]: n["title"] for n in nodes}["SWDD_LC-201"] == "Switch the light"
    assert edges == [{"id": "I_LC-201-implements-SWDD_LC-201", "source": "I_LC-201", "target": "SWDD_LC-201", "link": "implements"}]


def test_graph_nodes_link_to_their_entry() -> None:
    # Act
    elements = graph_elements(TRACE_ITEMS, LINK_TYPES, url, {}, frozenset())

    # Assert
    urls = {e["data"]["id"]: e["data"]["url"] for e in elements if "source" not in e["data"]}
    assert urls == {i: f"index.html#{i}" for i in TRACE_ITEMS}


def test_graph_data_cannot_end_its_script_tag() -> None:
    # Arrange
    items = {"SWDD_LC-201": {**TRACE_ITEMS["SWDD_LC-201"], "title": "</script><b>&"}}
    elements = graph_elements(items, LINK_TYPES, url, {}, frozenset())

    # Act
    html = graph_data_html(elements, {"result_type": "testcase"})

    # Assert
    assert html.startswith('<script type="application/json"')
    assert html.count("</script>") == 1 and html.endswith("</script>")
    match = re.fullmatch(r"<script[^>]*>(.*)</script>", html, re.DOTALL)
    assert match and json.loads(match.group(1)) == {"settings": {"result_type": "testcase"}, "elements": elements}


def test_graph_leaves_out_test_suites_and_files_with_their_links() -> None:
    # Arrange: a test result with the suite that contains it, linked with the default link type; also to another test result, which stays.
    items: dict[str, dict[str, Any]] = {
        **TRACE_ITEMS,
        "TR_1": {"id": "TR_1", "type": "testcase", "type_name": "Test-Case", "title": "case", "links": ["TR_SUITE", "TR_FILE", "TR_2"], "result": "passed"},
        "TR_2": {"id": "TR_2", "type": "testcase", "type_name": "Test-Case", "title": "other case", "result": "passed"},
        "TR_SUITE": {"id": "TR_SUITE", "type": "testsuite", "title": "suite", "links": ["TR_FILE"]},
        "TR_FILE": {"id": "TR_FILE", "type": "testfile", "title": "file"},
    }

    # Act
    elements = graph_elements(items, ["links", *LINK_TYPES], url, {}, trace_model([], TR_CASE, TR_SUITE, TR_FILE).left_out_types)

    # Assert
    data = {e["data"]["id"]: e["data"] for e in elements}
    assert "TR_SUITE" not in data and "TR_FILE" not in data
    assert (data["TR_1"]["type_name"], data["TR_1"]["result"]) == ("Test-Case", "passed")
    assert [e["data"]["target"] for e in elements if e["data"].get("link") == "links"] == ["TR_2"]


def test_graph_nodes_carry_the_rules_they_break() -> None:
    # Act
    elements = graph_elements(TRACE_ITEMS, LINK_TYPES, url, {"SWDD_LC-202": ["spec-is-tested"]}, frozenset())

    # Assert
    findings = {e["data"]["id"]: e["data"]["findings"] for e in elements if "source" not in e["data"]}
    assert findings == {"SWDD_LC-201": [], "SWDD_LC-202": ["spec-is-tested"], "I_LC-201": []}


def item(item_id: str, item_type: str, **links: list[str]) -> dict[str, Any]:
    return {"id": item_id, "type": item_type, "title": item_id, **links}


@pytest.mark.parametrize(
    ("need_types", "tr_types", "trace_items", "link_types", "expected"),
    [
        pytest.param(
            [{"directive": "req", "title": "Software Requirement", "color": "#BFD8D2"}, {"directive": "test", "title": "Test Case", "color": "#DCB239"}],
            [TR_CASE, TR_SUITE, TR_FILE],
            {
                "T_1": item("T_1", "test", tests=["R_1"], results=["TR_1"]),
                "R_1": item("R_1", "req"),
                "TR_1": item("TR_1", "testcase", links=["TR_SUITE"]),
                "TR_SUITE": item("TR_SUITE", "testsuite"),
            },
            ["tests", "results", "links"],
            {
                "types": [["req", "Software Requirement"], ["test", "Test Case"], ["testcase", "Test-Case"]],
                "colors": {"req": "#BFD8D2", "test": "#DCB239", "testcase": "#999999"},
                "result_type": "testcase",
                "down_links": ["results"],
            },
            id="with sphinx-test-reports",
        ),
        pytest.param(
            [{"directive": "story", "title": "User Story", "color": "#112233"}, {"directive": "check", "title": "Check"}],
            [None, None, None],
            {"C_1": item("C_1", "check", verifies=["U_1"]), "U_1": item("U_1", "story")},
            ["verifies"],
            {"types": [["story", "User Story"], ["check", "Check"]], "colors": {"story": "#112233"}, "result_type": None, "down_links": []},
            id="without sphinx-test-reports",
        ),
    ],
)
def test_graph_settings_come_from_the_configuration(
    need_types: list[dict[str, Any]], tr_types: list[list[str] | None], trace_items: dict[str, dict[str, Any]], link_types: list[str], expected: dict[str, Any]
) -> None:
    # Arrange
    model = trace_model(need_types, *tr_types)
    elements = graph_elements(trace_items, link_types, url, {}, model.left_out_types)

    # Act
    settings = graph_settings(model, elements)

    # Assert
    assert settings == expected


def test_a_link_with_a_target_that_is_no_test_result_points_up() -> None:
    # Arrange: "covers" points at a test result and at a requirement.
    model = trace_model([{"directive": "req", "title": "Requirement"}], TR_CASE, TR_SUITE, TR_FILE)
    trace_items = {"R_1": item("R_1", "req"), "R_2": item("R_2", "req", covers=["R_1", "TR_1"]), "TR_1": item("TR_1", "testcase")}
    elements = graph_elements(trace_items, ["covers"], url, {}, model.left_out_types)

    # Act
    settings = graph_settings(model, elements)

    # Assert
    assert settings["down_links"] == []
