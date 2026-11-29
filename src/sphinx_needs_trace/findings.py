"""
The ``traceability-findings`` directive: the findings of the sphinx-needs schema rules as a table.

sphinx-needs writes its findings to ``schema_violations.json`` in the output folder when writing starts,
before any page is written, but has no directive that shows them. This directive places a node that is
filled from that file when its page is written, in every build. It never fails the build.
"""

import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.environment import BuildEnvironment
from sphinx.util.docutils import SphinxDirective
from sphinx.util.typing import OptionSpec
from sphinx_needs.api import get_needs_view

FINDINGS_FILE = "schema_violations.json"
SEVERITY_ORDER = ("violation", "warning", "info")
# Set in the metadata of a page that has one of the directives.
SHOWS_FINDINGS = "traceability_findings"
NO_FINDINGS = "No findings: every trace item of this report satisfies the traceability rules."
NOT_CHECKED = f"The traceability rules were not checked: this build has no {FINDINGS_FILE}."


@dataclass(frozen=True)
class Finding:
    need: str
    rule: str
    severity: str
    message: str


def rule_name(schema_path: str) -> str:
    """
    The rule of a finding.

    The findings file has no field for it, only ``schema_path``, whose first part is the rule's ``id``
    and its index (``spec-is-tested[3] > validate > ...``).
    """
    return re.sub(r"\[\d+\]$", "", schema_path.split(" > ")[0])


def read_findings(report: dict[str, Any]) -> list[Finding]:
    """The top-level findings of a findings file, most severe first."""
    findings = [
        Finding(
            need=need,
            rule=rule_name(warning["details"]["schema_path"]),
            severity=warning["details"]["severity"],
            message=warning["details"].get("user_msg") or warning["details"].get("validation_msg", ""),
        )
        for need, warnings in report.get("validation_warnings", {}).items()
        for warning in warnings
    ]
    return sorted(findings, key=lambda f: (SEVERITY_ORDER.index(f.severity) if f.severity in SEVERITY_ORDER else len(SEVERITY_ORDER), f.rule, f.need))


def _table(header: list[str], rows: list[list[nodes.Node]], caption: str = "") -> nodes.table:
    group = nodes.tgroup(cols=len(header))
    group += [nodes.colspec(colwidth=1) for _ in header]
    group += nodes.thead("", nodes.row("", *[nodes.entry("", nodes.paragraph(text=title)) for title in header]))
    group += nodes.tbody("", *[nodes.row("", *[nodes.entry("", cell) for cell in row]) for row in rows])
    return nodes.table("", *([nodes.title(text=caption)] if caption else []), group)


def render(
    findings: list[Finding] | None,
    need_link: Callable[[str], nodes.Node],
    need_type: Callable[[str], str],
    need_platforms: Callable[[str], str] | None = None,
) -> list[nodes.Node]:
    """The count per rule and the table of findings, or the "no findings" line. A Platforms column follows Type when ``need_platforms`` is given."""
    if findings is None:
        return [nodes.paragraph(text=NOT_CHECKED)]
    if not findings:
        return [nodes.paragraph(text=NO_FINDINGS)]
    counts = Counter(finding.rule for finding in findings)
    return [
        _table(["Rule", "Findings"], [[nodes.paragraph(text=rule), nodes.paragraph(text=str(count))] for rule, count in sorted(counts.items())], "Findings per rule"),
        _table(
            ["Trace item", "Type", *(["Platforms"] if need_platforms else []), "Rule", "Severity", "Message"],
            [
                [
                    nodes.paragraph("", "", need_link(finding.need)),
                    nodes.paragraph(text=need_type(finding.need)),
                    *([nodes.paragraph(text=need_platforms(finding.need))] if need_platforms else []),
                    nodes.paragraph(text=finding.rule),
                    nodes.paragraph(text=finding.severity),
                    nodes.paragraph(text=finding.message),
                ]
                for finding in findings
            ],
            "Trace items with findings",
        ),
    ]


def totals(types: list[tuple[str, str]], trace_items: dict[str, str], findings: list[Finding]) -> list[tuple[str, int, int, int]]:
    """Per type: (title, total, traced, missing). Missing counts the trace items with at least one finding."""
    with_finding = {finding.need for finding in findings}
    rows = []
    for type_name, title in types:
        ids = [item_id for item_id, item_type in trace_items.items() if item_type == type_name]
        missing = sum(item_id in with_finding for item_id in ids)
        rows.append((title, len(ids), len(ids) - missing, missing))
    return rows


def selected_types(schema_definitions: dict[str, Any], need_types: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """The (type, title) of every type a schema rule selects, in the order of ``needs_types``."""
    selected: set[str] = set()
    for schema in schema_definitions.get("schemas", []):
        type_select = schema.get("select", {}).get("properties", {}).get("type", {})
        selected.update([type_select["const"]] if "const" in type_select else type_select.get("enum", []))
    return [(t["directive"], t["title"]) for t in need_types if t["directive"] in selected]


class traceability_findings(nodes.General, nodes.Element):
    """Filled with the findings when its page is written."""


class TraceabilityFindingsDirective(SphinxDirective):
    option_spec: ClassVar[OptionSpec] = {"platforms": directives.flag}

    def run(self) -> list[nodes.Node]:
        self.env.metadata[self.env.docname][SHOWS_FINDINGS] = True
        return [traceability_findings(platforms="platforms" in self.options)]


class traceability_totals(nodes.General, nodes.Element):
    """Filled with the totals per trace item type when its page is written."""


class TraceabilityTotalsDirective(SphinxDirective):
    def run(self) -> list[nodes.Node]:
        self.env.metadata[self.env.docname][SHOWS_FINDINGS] = True
        return [traceability_totals()]


def pages_with_findings(app: Sphinx, env: BuildEnvironment, added: set[str], changed: set[str], removed: set[str]) -> list[str]:
    """A change on any page can change the findings, so a page that shows them is read again in every build."""
    return [docname for docname, metadata in env.metadata.items() if metadata.get(SHOWS_FINDINGS)]


def load_findings(app: Sphinx) -> list[Finding] | None:
    """The findings of this build; None when sphinx-needs wrote no findings file, so the rules did not run."""
    findings_file = Path(app.outdir) / FINDINGS_FILE
    return read_findings(json.loads(findings_file.read_text(encoding="utf-8"))) if findings_file.is_file() else None


def fill_totals(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    placeholders = list(doctree.findall(traceability_totals))
    if not placeholders:
        return
    findings = load_findings(app)
    if findings is None:
        table: nodes.Node = nodes.paragraph(text=NOT_CHECKED)
    else:
        trace_items = {need_id: need["type"] for need_id, need in get_needs_view(app).items()}
        rows = totals(selected_types(app.config.needs_schema_definitions, app.config.needs_types), trace_items, findings)
        table = _table(["Type", "Total", "Traced", "Missing"], [[nodes.paragraph(text=str(value)) for value in row] for row in rows])
    for placeholder in placeholders:
        placeholder.replace_self(table.deepcopy())


def fill_findings(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    placeholders = list(doctree.findall(traceability_findings))
    if not placeholders:
        return
    findings = load_findings(app)
    needs = get_needs_view(app)

    def need_link(need_id: str) -> nodes.Node:
        need = needs.get(need_id)
        if not need or not need["docname"]:
            return nodes.Text(need_id)
        uri = f"{app.builder.get_relative_uri(docname, need['docname'])}#{need_id}"
        return nodes.reference("", need_id, refuri=uri, internal=True)

    def need_type(need_id: str) -> str:
        need = needs.get(need_id)
        return need["type_name"] if need else ""

    def need_platforms(need_id: str) -> str:
        need = needs.get(need_id)
        # A project that merges no builds has no such field.
        return ", ".join(need.get("platforms") or []) if need else ""

    for placeholder in placeholders:
        rendered = render(findings, need_link, need_type, need_platforms if placeholder["platforms"] else None)
        for table in rendered:
            # A table with a caption needs an ID, or Sphinx warns when it numbers the tables.
            if isinstance(table, nodes.table):
                doctree.set_id(table)
        placeholder.replace_self(rendered)
