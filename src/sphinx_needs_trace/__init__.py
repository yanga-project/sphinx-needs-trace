"""
Traceability findings, totals, a trace graph and a merge of ``needs.json`` files for sphinx-needs.

``extensions.append("sphinx_needs_trace")`` registers the directives; the merge functions need no Sphinx build.
"""

from typing import Any

from sphinx.application import Sphinx
from sphinx_needs.api import add_field

from sphinx_needs_trace import findings, graph
from sphinx_needs_trace.merge import merge_needs_files, merge_trace_items, needs_file

__version__ = "0.0.0"

__all__ = ["merge_needs_files", "merge_trace_items", "needs_file", "setup"]


def setup(app: Sphinx) -> dict[str, Any]:
    # The fields the merge writes, so that a project that imports a merged file declares nothing. sphinx-needs clears its fields in its own setup.
    app.setup_extension("sphinx_needs")
    names: dict[str, Any] = {"type": "array", "items": {"type": "string"}}
    add_field("platforms", "Names of the builds that have the trace item", schema=names, default=[])
    add_field("conflicting_fields", "Names of the fields that differ between the builds", schema=names, default=[])
    app.add_node(findings.traceability_findings)
    app.add_directive("traceability-findings", findings.TraceabilityFindingsDirective)
    app.add_node(findings.traceability_totals)
    app.add_directive("traceability-totals", findings.TraceabilityTotalsDirective)
    app.connect("doctree-resolved", findings.fill_findings)
    app.connect("doctree-resolved", findings.fill_totals)
    app.connect("env-get-outdated", findings.pages_with_findings)
    app.add_node(graph.trace_graph_link)
    app.add_directive("trace-graph", graph.TraceGraphDirective)
    app.connect("doctree-resolved", graph.fill_links)
    app.connect("builder-inited", graph.add_static_files)
    app.connect("build-finished", graph.write_graph_page)
    return {"version": __version__, "parallel_read_safe": True, "parallel_write_safe": True}
