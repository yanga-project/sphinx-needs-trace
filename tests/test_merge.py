import json
from pathlib import Path
from typing import Any

import pytest
from sphinx.cmd.build import build_main

from sphinx_needs_trace import merge_needs_files, merge_trace_items, needs_file
from tests.conftest import SAMPLE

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


def write_needs_json(path: Path, needs: dict[str, dict[str, Any]], field_types: dict[str, str]) -> Path:
    """Write a file as `needs_build_json` writes it, cut to the keys the merge reads."""
    version = {"needs": needs, "needs_schema": {"properties": {name: {"field_type": field_type} for name, field_type in field_types.items()}}}
    path.write_text(json.dumps({"current_version": "1.0", "versions": {"1.0": version}}), encoding="utf-8")
    return path


FIELD_TYPES = {"id": "core", "type": "core", "title": "core", "tests": "links", "tests_back": "backlinks"}


def test_two_files_merge_into_one_trace_item_with_all_links_and_build_names(tmp_path: Path) -> None:
    # Arrange: a build name may have a slash (platform and build type).
    files = {
        "test/Debug": write_needs_json(tmp_path / "a.json", {"SWDD_LC-101": trace_item(tests=["T_A"])}, FIELD_TYPES),
        "pc_terminal/Debug": write_needs_json(tmp_path / "b.json", {"SWDD_LC-101": trace_item(tests=["T_A", "T_B"])}, FIELD_TYPES),
    }

    # Act
    merged = merge_needs_files(files)

    # Assert
    needs = merged["versions"][merged["current_version"]]["needs"]
    assert list(needs) == ["SWDD_LC-101"]
    assert needs["SWDD_LC-101"]["tests"] == ["T_A", "T_B"]
    assert needs["SWDD_LC-101"]["platforms"] == ["pc_terminal/Debug", "test/Debug"]


def test_files_merge_without_the_back_link_fields(tmp_path: Path) -> None:
    # Arrange: the back links differ between the builds.
    files = {
        "pc": write_needs_json(tmp_path / "a.json", {"SWDD_LC-101": trace_item(tests_back=["T_A"])}, FIELD_TYPES),
        "test": write_needs_json(tmp_path / "b.json", {"SWDD_LC-101": trace_item(tests_back=[])}, FIELD_TYPES),
    }

    # Act
    merged = merge_needs_files(files)

    # Assert
    item = merged["versions"][""]["needs"]["SWDD_LC-101"]
    assert "tests_back" not in item
    assert "conflicting_fields" not in item


def test_files_merge_without_the_merge_fields_of_the_builds(tmp_path: Path) -> None:
    # Arrange: only the first build was made with the extension, which declares the two fields with an empty default.
    with_fields = {**FIELD_TYPES, "platforms": "extra", "conflicting_fields": "extra"}
    files = {
        "pc": write_needs_json(tmp_path / "a.json", {"SWDD_LC-101": trace_item(platforms=[], conflicting_fields=[])}, with_fields),
        "test": write_needs_json(tmp_path / "b.json", {"SWDD_LC-101": trace_item()}, FIELD_TYPES),
    }

    # Act
    merged = merge_needs_files(files)

    # Assert
    item = merged["versions"][""]["needs"]["SWDD_LC-101"]
    assert item["platforms"] == ["pc", "test"]
    assert "conflicting_fields" not in item


def test_files_merge_a_link_field_that_only_one_schema_names(tmp_path: Path) -> None:
    # Arrange: only the second build knows the link field `covers`.
    files = {
        "pc": write_needs_json(tmp_path / "a.json", {"SWDD_LC-101": trace_item()}, FIELD_TYPES),
        "test": write_needs_json(tmp_path / "b.json", {"SWDD_LC-101": trace_item(covers=["R_B", "R_A"])}, {**FIELD_TYPES, "covers": "links"}),
    }

    # Act
    merged = merge_needs_files(files)

    # Assert
    item = merged["versions"][""]["needs"]["SWDD_LC-101"]
    assert item["covers"] == ["R_A", "R_B"]
    assert "conflicting_fields" not in item


def test_no_files_merge_into_a_file_without_trace_items() -> None:
    assert merge_needs_files({}) == needs_file({})


@pytest.mark.parametrize(
    "content",
    [
        None,
        "not json",
        "[]",
        '{"current_version": "1.0", "versions": {}}',
        '{"current_version": "", "versions": {"": {"needs": {}}}}',
        '{"current_version": "", "versions": {"": {"needs": {"A": {"up": null}}, "needs_schema": {"properties": {"up": {"field_type": "links"}}}}}}',
    ],
    ids=["missing", "not JSON", "not an object", "no version", "no schema", "link field not a list"],
)
def test_unreadable_file_raises_an_error_that_names_it(tmp_path: Path, content: str | None) -> None:
    # Arrange
    path = tmp_path / "broken_needs.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    # Act and assert
    with pytest.raises(ValueError, match=r"broken_needs\.json"):
        merge_needs_files({"pc": path})


@pytest.mark.parametrize("from_files", [False, True])
def test_imported_spec_without_test_link_is_a_finding(tmp_path: Path, from_files: bool) -> None:
    # Arrange
    spec: dict[str, Any] = {"id": "S_X-001", "type": "spec", "title": "Untested spec", "content": "", "docname": "", "tests": [], "links": []}
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    if from_files:
        merged = merge_needs_files({"pc": write_needs_json(tmp_path / "pc.json", {spec["id"]: spec}, {"tests": "links", "links": "links"})})
    else:
        merged = needs_file(merge_trace_items({"pc": {spec["id"]: spec}}, ["tests", "links"]))
    (project_dir / "needs.json").write_text(json.dumps(merged), encoding="utf-8")
    (project_dir / "conf.py").write_text(CONF, encoding="utf-8")
    (project_dir / "index.rst").write_text("Merged\n======\n\n.. needimport:: needs.json\n", encoding="utf-8")

    # Act
    assert build_main(["-q", "-b", "html", str(project_dir), str(tmp_path / "out")]) == 0

    # Assert
    findings = json.loads((tmp_path / "out/schema_violations.json").read_text(encoding="utf-8"))["validation_warnings"]
    assert "S_X-001" in findings


def test_import_of_a_merged_file_knows_the_fields_the_merge_adds(tmp_path: Path) -> None:
    # Arrange: two builds have the same spec with another title; no conf.py declares a field.
    spec: dict[str, Any] = {"id": "S_X-001", "type": "spec", "title": "Untested spec", "content": "", "docname": "", "tests": []}
    files = {
        "pc": write_needs_json(tmp_path / "pc.json", {spec["id"]: spec}, {"tests": "links"}),
        "target": write_needs_json(tmp_path / "target.json", {spec["id"]: {**spec, "title": "Other title"}}, {"tests": "links"}),
    }
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "needs.json").write_text(json.dumps(merge_needs_files(files)), encoding="utf-8")
    (project_dir / "conf.py").write_text(CONF, encoding="utf-8")
    (project_dir / "index.rst").write_text("Merged\n======\n\n.. needimport:: needs.json\n\n.. traceability-findings::\n   :platforms:\n", encoding="utf-8")
    assert not any(name in conf for conf in [CONF, (SAMPLE / "conf.py").read_text(encoding="utf-8")] for name in ["needs_fields", "platforms", "conflicting_fields"])

    # Act
    assert build_main(["-q", "-b", "html", "-w", str(tmp_path / "warnings.txt"), str(project_dir), str(tmp_path / "out")]) == 0

    # Assert: the only warning is the finding.
    warnings = (tmp_path / "warnings.txt").read_text(encoding="utf-8")
    assert "Unknown keys" not in warnings
    assert warnings.count("WARNING") + warnings.count("ERROR") == 1
    assert "has schema violations" in warnings
    assert "pc, target" in (tmp_path / "out/index.html").read_text(encoding="utf-8")
