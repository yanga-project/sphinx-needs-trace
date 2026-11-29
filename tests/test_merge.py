import json
from pathlib import Path
from typing import Any

from sphinx.cmd.build import build_main

from sphinx_needs_trace import merge_trace_items, needs_file

LINK_TYPES = ["tests", "links"]

CONF = """
extensions = ["sphinx_needs", "sphinx_needs_trace"]
needs_types = [
    {"directive": "spec", "title": "Specification", "prefix": "S_", "color": "#FEDCD2", "style": "node"},
    {"directive": "test", "title": "Test Case", "prefix": "T_", "color": "#DCB239", "style": "node"},
]
needs_links = {"tests": {"incoming": "is tested by", "outgoing": "tests"}}
needs_schema_definitions = {
    "schemas": [
        {
            "id": "spec-is-tested",
            "select": {"properties": {"type": {"const": "spec"}}},
            "validate": {"network_back": {"tests": {"contains": {"local": {"properties": {"type": {"const": "test"}}}}, "minContains": 1}}},
        }
    ]
}
"""


def trace_item(title: str = "Control light", **links: list[str]) -> dict[str, Any]:
    return {"id": "SWDD_LC-101", "type": "swdd", "title": title, "tests": [], "links": [], **links}


def test_same_trace_item_in_two_builds_merges_links_and_platforms() -> None:
    # Arrange
    builds = {
        "test": {"SWDD_LC-101": trace_item(tests=["T_A"])},
        "pc_terminal": {"SWDD_LC-101": trace_item(tests=["T_A", "T_B"])},
    }

    # Act
    merged = merge_trace_items(builds, LINK_TYPES)

    # Assert
    assert list(merged) == ["SWDD_LC-101"]
    assert merged["SWDD_LC-101"]["tests"] == ["T_A", "T_B"]
    assert merged["SWDD_LC-101"]["platforms"] == ["pc_terminal", "test"]
    assert "conflicting_fields" not in merged["SWDD_LC-101"]


def test_trace_item_of_one_build_keeps_only_its_platform() -> None:
    # Arrange
    builds = {
        "test": {"SWDD_LC-101": trace_item(), "TEST_LC-001": {"id": "TEST_LC-001", "type": "testcase", "title": "t"}},
        "pc_terminal": {"SWDD_LC-101": trace_item()},
    }

    # Act
    merged = merge_trace_items(builds, LINK_TYPES)

    # Assert
    assert merged["TEST_LC-001"]["platforms"] == ["test"]
    assert merged["SWDD_LC-101"]["platforms"] == ["pc_terminal", "test"]


def test_differing_field_comes_from_first_platform_and_is_noted() -> None:
    # Arrange
    builds = {
        "test": {"SWDD_LC-101": trace_item(title="From test")},
        "pc_terminal": {"SWDD_LC-101": trace_item(title="From pc_terminal")},
    }

    # Act
    merged = merge_trace_items(builds, LINK_TYPES)

    # Assert
    assert merged["SWDD_LC-101"]["title"] == "From pc_terminal"
    assert merged["SWDD_LC-101"]["conflicting_fields"] == ["title"]


def test_needs_file_has_the_format_needimport_reads() -> None:
    # Arrange
    needs = {"SWDD_LC-101": trace_item()}

    # Act
    written = needs_file(needs)

    # Assert: the keys needs_build_json writes and needimport reads
    assert written["current_version"] == ""
    assert written["versions"][""]["needs"] == needs


def test_imported_spec_without_test_link_is_a_finding(tmp_path: Path) -> None:
    # Arrange
    spec: dict[str, Any] = {"id": "S_X-001", "type": "spec", "title": "Untested spec", "content": "", "docname": "", "tests": [], "links": []}
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "needs.json").write_text(json.dumps(needs_file(merge_trace_items({"pc": {spec["id"]: spec}}, ["tests", "links"]))), encoding="utf-8")
    (project_dir / "conf.py").write_text(CONF, encoding="utf-8")
    (project_dir / "index.rst").write_text("Merged\n======\n\n.. needimport:: needs.json\n", encoding="utf-8")

    # Act
    assert build_main(["-q", "-b", "html", str(project_dir), str(tmp_path / "out")]) == 0

    # Assert
    findings = json.loads((tmp_path / "out/schema_violations.json").read_text(encoding="utf-8"))["validation_warnings"]
    assert "S_X-001" in findings
