import ast
import re
import runpy
import sys
import zipfile
from pathlib import Path

import pytest
from poetry.core.masonry.api import build_wheel
from sphinx.cmd.build import build_main

from tests.conftest import PACKAGE, SAMPLE

ROOT = Path(__file__).parent.parent
ALLOWED_IMPORTS = {*sys.stdlib_module_names, "sphinx", "docutils", "sphinx_needs", "sphinx_needs_trace"}


def test_package_imports_only_the_standard_library_sphinx_docutils_and_sphinx_needs() -> None:
    imported: set[str] = set()
    for source in PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])

    assert imported - ALLOWED_IMPORTS == set()
    assert {"sphinx", "docutils", "sphinx_needs"} <= imported


def test_code_names_no_type_and_no_link_of_the_sample_project() -> None:
    # Arrange: the names of the sample project and of sphinx-test-reports, as a string in the code would name them.
    sample = runpy.run_path(str(SAMPLE / "conf.py"))
    names = [*(need_type["directive"] for need_type in sample["needs_types"]), *sample["needs_links"], "links", "testcase", "testsuite", "testfile"]
    sources = [*PACKAGE.rglob("*.py"), PACKAGE / "static/trace_graph.js", PACKAGE / "trace_graph_page.html"]
    assert len(sources) >= 6

    # Act
    named = {(source.name, name) for source in sources for name in names if re.search(rf"[\"'`]{name}[\"'`]", source.read_text(encoding="utf-8"))}

    # Assert
    assert named == set()


def test_wheel_has_the_cytoscape_copy_and_its_licence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)

    wheel = build_wheel(str(tmp_path))

    files = zipfile.ZipFile(tmp_path / wheel).namelist()
    for name in ["cytoscape.min.js", "cytoscape.LICENSE", "trace_graph.js", "trace_graph.css"]:
        assert f"sphinx_needs_trace/static/{name}" in files
    assert "sphinx_needs_trace/trace_graph_page.html" in files
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Cytoscape.js" in readme and "MIT" in readme and "cytoscape.LICENSE" in readme


def test_docs_describe_the_directives_and_the_merge(tmp_path: Path) -> None:
    assert build_main(["-q", "-b", "html", str(ROOT / "docs"), str(tmp_path)]) == 0

    text = "".join(page.read_text(encoding="utf-8") for page in tmp_path.rglob("*.html"))
    for name in [
        "sphinx_needs_trace",
        "traceability-findings",
        "traceability-totals",
        "trace-graph",
        ":platforms:",
        ":start:",
        "merge_trace_items",
        "needs_file",
        "Merge first, then check",
    ]:
        assert name in text
