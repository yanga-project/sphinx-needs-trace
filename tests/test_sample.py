import json
import re
import shutil
from pathlib import Path
from typing import Any

from sphinx.cmd.build import build_main

from sphinx_needs_trace.findings import NO_FINDINGS
from tests.conftest import PACKAGE, SAMPLE


def graph_data(sample_out: Path) -> dict[str, Any]:
    page = (sample_out / "trace_graph.html").read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" class="trace-graph-data">(.*?)</script>', page, re.DOTALL)
    assert match
    return json.loads(match.group(1))


def test_sample_project_has_nothing_of_its_own() -> None:
    assert sorted(path.name for path in SAMPLE.iterdir() if path.name != "__pycache__") == ["conf.py", "index.rst", "results.xml"]
    conf = (SAMPLE / "conf.py").read_text(encoding="utf-8")
    assert "sys.path" not in conf and "html_static_path" not in conf


def test_sample_report_shows_findings_totals_and_the_graph_link(sample_out: Path) -> None:
    page = re.sub(r"<[^>]+>", " ", (sample_out / "index.html").read_text(encoding="utf-8"))
    text = " ".join(page.split())

    assert "Trace items with findings" in text
    assert "S_002 Specification spec-is-tested warning" in text
    assert "Type Total Traced Missing Specification 2 1 1" in text
    html = (sample_out / "index.html").read_text(encoding="utf-8")
    assert '<a class="reference internal" href="#S_002">S_002</a>' in html
    assert 'href="trace_graph.html"' in html and 'href="trace_graph.html#start=Dim%20the%20light"' in html


def test_sample_build_warns_only_about_the_finding(sample_out: Path) -> None:
    warnings = [line for line in (sample_out / "warnings.txt").read_text(encoding="utf-8").splitlines() if "WARNING" in line]

    assert len(warnings) == 1 and "S_002" in warnings[0]


def test_graph_page_has_every_file_it_loads(sample_out: Path) -> None:
    page = (sample_out / "trace_graph.html").read_text(encoding="utf-8")

    loaded = re.findall(r'(?:src|href)="([^"]+)"', page)

    assert sorted(loaded) == ["_static/cytoscape.min.js", "_static/trace_graph.css", "_static/trace_graph.js", "index.html"]
    assert [name for name in loaded if not (sample_out / name).is_file()] == []
    assert not re.search(r"https?://|type=\"module\"", page)


def test_graph_page_data_comes_from_the_sample_configuration(sample_out: Path) -> None:
    data = graph_data(sample_out)

    nodes = {e["data"]["id"]: e["data"] for e in data["elements"] if "source" not in e["data"]}
    edges = {(e["data"]["source"], e["data"]["link"], e["data"]["target"]) for e in data["elements"] if "source" in e["data"]}
    assert {("I_001", "implements", "S_001"), ("T_001", "tests", "S_001"), ("S_001", "refines", "R_001")} <= edges
    assert sorted({node["type"] for node in nodes.values()}) == ["impl", "req", "spec", "test", "testcase"]
    assert nodes["S_002"]["findings"] == ["spec-is-tested"] and nodes["S_002"]["url"] == "index.html#S_002"
    assert sorted(node["result"] for node in nodes.values() if node["type"] == "testcase") == ["failed", "passed"]
    assert data["settings"]["types"] == [["req", "Requirement"], ["spec", "Specification"], ["impl", "Implementation"], ["test", "Test Case"], ["testcase", "Test-Case"]]
    assert data["settings"]["colors"]["req"] == "#BFD8D2"
    assert (data["settings"]["result_type"], data["settings"]["down_links"]) == ("testcase", ["results"])


def test_every_id_the_page_script_looks_up_is_one_element_of_the_page(sample_out: Path) -> None:
    script = (PACKAGE / "static/trace_graph.js").read_text(encoding="utf-8")
    page = (sample_out / "trace_graph.html").read_text(encoding="utf-8")

    looked_up = set(re.findall(r'(?:\bel|document\.getElementById)\("([^"]+)"\)', script))

    assert len(looked_up) > 10
    assert {name: page.count(f'id="{name}"') for name in looked_up} == dict.fromkeys(looked_up, 1)


def test_findings_are_current_after_a_second_build(tmp_path: Path) -> None:
    # Arrange: the page with the table does not change, the page with the trace items does.
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    (source / "index.rst").write_text("Report\n======\n\n.. traceability-findings::\n", encoding="utf-8")
    (source / "items.rst").write_text(":orphan:\n\nItems\n=====\n\n.. spec:: Switch the light\n   :id: S_001\n", encoding="utf-8")
    assert build_main(["-q", "-b", "html", str(source), str(tmp_path / "out")]) == 0
    assert "S_001" in (tmp_path / "out/index.html").read_text(encoding="utf-8")
    (source / "items.rst").write_text(":orphan:\n\nItems\n=====\n\n.. spec:: Dim the light\n   :id: S_002\n", encoding="utf-8")

    # Act
    assert build_main(["-q", "-b", "html", str(source), str(tmp_path / "out")]) == 0

    # Assert
    page = (tmp_path / "out/index.html").read_text(encoding="utf-8")
    assert "S_002" in page and "S_001" not in page


def test_project_without_findings_and_without_the_graph_directive(tmp_path: Path) -> None:
    # Arrange: the rule of the sample selects specs, and this project has none.
    source = tmp_path / "source"
    shutil.copytree(SAMPLE, source)
    (source / "index.rst").write_text("Report\n======\n\n.. traceability-findings::\n\n.. req:: Control the light\n   :id: R_001\n", encoding="utf-8")

    # Act
    assert build_main(["-q", "-b", "html", str(source), str(tmp_path / "out")]) == 0

    # Assert
    assert NO_FINDINGS in (tmp_path / "out/index.html").read_text(encoding="utf-8")
    assert not (tmp_path / "out/trace_graph.html").exists()
