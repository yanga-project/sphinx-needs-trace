"""
The ``trace-graph`` directive: a link to the trace graph of the report, a page of its own.

The graph shows the trace items of the build it runs in, with their links and their findings. The page is
written once per build, when the build is done and the findings exist. It has no settings: what the types
and links are, it reads from the configuration of sphinx-needs and sphinx-test-reports.
"""

import json
from collections.abc import Callable, Collection
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any, ClassVar
from urllib.parse import quote

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective
from sphinx.util.typing import OptionSpec
from sphinx_needs.api import get_needs_view

from sphinx_needs_trace.findings import load_findings

PAGE = "trace_graph.html"
PAGE_TEMPLATE = Path(__file__).with_name("trace_graph_page.html")
STATIC_DIR = Path(__file__).with_name("static")


@dataclass(frozen=True)
class TraceModel:
    """What the graph knows of the project's types."""

    #: (type, title, colour) in the order of the list on the page; the colour may be empty
    types: list[tuple[str, str, str]]
    #: The type of a test result; None without sphinx-test-reports
    result_type: str | None
    #: Report structure of sphinx-test-reports, not trace chain: test suites and test files
    left_out_types: frozenset[str]


def trace_model(need_types: list[dict[str, Any]], tr_case: list[str] | None, tr_suite: list[str] | None, tr_file: list[str] | None) -> TraceModel:
    """
    The types from ``needs_types`` and from the type settings of sphinx-test-reports, which are None when it is not loaded.

    sphinx-test-reports keeps its types out of ``needs_types``. A setting holds directive, type, title, prefix, colour and style.
    """
    types = [(need_type["directive"], need_type["title"], need_type.get("color") or "") for need_type in need_types]
    if tr_case:
        types.append((tr_case[1], tr_case[2], tr_case[4]))
    return TraceModel(types, tr_case[1] if tr_case else None, frozenset(setting[1] for setting in (tr_suite, tr_file) if setting))


def graph_elements(
    trace_items: dict[str, dict[str, Any]], link_types: list[str], url: Callable[[str], str], findings: dict[str, list[str]], left_out_types: Collection[str]
) -> list[dict[str, Any]]:
    """Cytoscape elements: a node per trace item, an edge per outgoing link to another trace item; without the left out types and their links."""
    items = {item_id: item for item_id, item in trace_items.items() if item["type"] not in left_out_types}
    elements: list[dict[str, Any]] = [
        {
            "data": {
                "id": item_id,
                "title": item["title"],
                "type": item["type"],
                "type_name": item.get("type_name", item["type"]),
                "platforms": list(item.get("platforms") or []),
                "result": item.get("result") or "",
                "findings": findings.get(item_id, []),
                "url": url(item_id),
            }
        }
        for item_id, item in items.items()
    ]
    elements += [
        {"data": {"id": f"{item_id}-{link}-{target}", "source": item_id, "target": target, "link": link}}
        for item_id, item in items.items()
        for link in link_types
        for target in item.get(link, [])
        if target in items
    ]
    return elements


def graph_settings(model: TraceModel, elements: list[dict[str, Any]]) -> dict[str, Any]:
    """
    What the page script needs to know of the trace model.

    A test result is linked from its test, so in the chain it sits below the test, although the link points at it:
    a link type whose targets are all test results points down.
    """
    type_of = {element["data"]["id"]: element["data"]["type"] for element in elements if "source" not in element["data"]}
    targets: dict[str, set[str]] = {}
    for element in elements:
        if "source" in element["data"]:
            targets.setdefault(element["data"]["link"], set()).add(type_of[element["data"]["target"]])
    return {
        "types": [[type_name, title] for type_name, title, _ in model.types],
        "colors": {type_name: color for type_name, _, color in model.types if color},
        "result_type": model.result_type,
        "down_links": sorted(link for link, target_types in targets.items() if target_types == {model.result_type}),
    }


def graph_data_html(elements: list[dict[str, Any]], settings: dict[str, Any]) -> str:
    """The settings and the elements as a JSON data block; a title with ``</script>`` cannot end it."""
    data = json.dumps({"settings": settings, "elements": elements}).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return f'<script type="application/json" class="trace-graph-data">{data}</script>'


class trace_graph_link(nodes.General, nodes.Element):
    """Replaced by the link when its page is written, because the way to the root depends on the builder."""


class TraceGraphDirective(SphinxDirective):
    """A link to the trace graph page; ``:start:`` names the trace item whose trace the page opens on, by ID or by title."""

    option_spec: ClassVar[OptionSpec] = {"start": directives.unchanged}

    def run(self) -> list[nodes.Node]:
        self.env.metadata[self.env.docname]["trace_graph"] = True
        return [trace_graph_link(start=f"#start={quote(self.options['start'])}" if self.options.get("start") else "")]


def fill_links(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    # The graph page is in the root of the output folder.
    to_root = "../" * app.builder.get_target_uri(docname).count("/")
    for placeholder in list(doctree.findall(trace_graph_link)):
        link = nodes.reference("", "Open the trace graph", refuri=f"{to_root}{PAGE}{placeholder['start']}", internal=True)
        placeholder.replace_self(nodes.paragraph("", "", link))


def add_static_files(app: Sphinx) -> None:
    """The files the graph page loads are copied to ``_static`` with the project's own static files."""
    if app.builder.format == "html":
        app.config.html_static_path.append(str(STATIC_DIR))


def write_graph_page(app: Sphinx, exception: Exception | None) -> None:
    if exception or app.builder.format != "html" or not any(meta.get("trace_graph") for meta in app.env.metadata.values()):
        return
    needs = get_needs_view(app)
    findings: dict[str, list[str]] = {}
    for finding in load_findings(app) or []:
        if finding.rule not in findings.setdefault(finding.need, []):
            findings[finding.need].append(finding.rule)

    def url(need_id: str) -> str:
        docname = needs[need_id]["docname"]
        return f"{app.builder.get_target_uri(docname)}#{need_id}" if docname else ""

    tr_case, tr_suite, tr_file = (getattr(app.config, name, None) for name in ("tr_case", "tr_suite", "tr_file"))
    model = trace_model(app.config.needs_types, tr_case, tr_suite, tr_file)
    elements = graph_elements(dict(needs.items()), list(app.config.needs_links), url, findings, model.left_out_types)
    page = (
        PAGE_TEMPLATE.read_text(encoding="utf-8")
        .replace("__TITLE__", escape(app.config.project))
        # The front page of the report; the graph page is in the root of the output folder.
        .replace("__BACK__", escape(app.builder.get_target_uri(app.config.root_doc) or "./"))
        .replace("__DATA__", graph_data_html(elements, graph_settings(model, elements)))
    )
    (Path(app.outdir) / PAGE).write_text(page, encoding="utf-8")
