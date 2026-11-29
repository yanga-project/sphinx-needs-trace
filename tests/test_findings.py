from docutils import nodes

from sphinx_needs_trace.findings import NO_FINDINGS, NOT_CHECKED, Finding, read_findings, render, selected_types, totals

# A findings file as sphinx-needs 9.3 writes it, cut to the fields the page reads.
REPORT = {
    "validation_warnings": {
        "SWDD_LC-200": [
            {
                "log_lvl": "warning",
                "type": "sn_schema_warning",
                "subtype": "network_contains_too_few",
                "details": {
                    "severity": "warning",
                    "need_path": "SWDD_LC-200 > tests (incoming)",
                    "schema_path": "spec-is-tested[3] > validate > network_back > tests > contains",
                    "validation_msg": "Too few valid incoming links of type 'tests' (0 < 1)",
                },
                "children": [],
            }
        ],
        "TEST_LC-001": [
            {
                "log_lvl": "error",
                "type": "sn_schema_violation",
                "subtype": "local_fail",
                "details": {
                    "severity": "violation",
                    "need_path": "TEST_LC-001",
                    "schema_path": "test-results-required[0] > local > properties > results > minItems",
                    "validation_msg": "[] has less than 1 item",
                },
                "children": [],
            }
        ],
    }
}


def test_findings_name_their_rule_and_come_most_severe_first() -> None:
    findings = read_findings(REPORT)

    assert findings == [
        Finding("TEST_LC-001", "test-results-required", "violation", "[] has less than 1 item"),
        Finding("SWDD_LC-200", "spec-is-tested", "warning", "Too few valid incoming links of type 'tests' (0 < 1)"),
    ]


def test_no_findings_renders_the_no_findings_line() -> None:
    rendered = render(read_findings({"validation_warnings": {}}), nodes.Text, lambda need: "")

    assert [node.astext() for node in rendered] == [NO_FINDINGS]


def test_missing_findings_file_renders_the_not_checked_line() -> None:
    rendered = render(None, nodes.Text, lambda need: "")

    assert [node.astext() for node in rendered] == [NOT_CHECKED]


def test_findings_render_a_count_per_rule_and_one_row_per_finding() -> None:
    counts, table = render(read_findings(REPORT), nodes.Text, lambda need: "Specification")

    assert [row.astext().split("\n\n") for row in counts.findall(nodes.row)][1:] == [["spec-is-tested", "1"], ["test-results-required", "1"]]
    assert len(list(table.findall(nodes.row))) == 1 + 2
    assert [t.next_node(nodes.title).astext() for t in (counts, table)] == ["Findings per rule", "Trace items with findings"]


def test_findings_with_platforms_have_a_platforms_column() -> None:
    # Arrange
    findings = read_findings(REPORT)

    # Act
    _, table = render(findings, nodes.Text, lambda need: "Specification", need_platforms=lambda need: "pc_terminal, test")

    # Assert
    rows = [[cell.strip() for cell in row.astext().split("\n\n")] for row in table.findall(nodes.row)]
    assert rows[0][:3] == ["Trace item", "Type", "Platforms"]
    assert rows[1][2] == "pc_terminal, test"


def test_totals_count_missing_as_items_with_a_finding() -> None:
    # Arrange
    trace_items = {"SPEC-1": "spec", "SPEC-2": "spec", "SPEC-3": "spec"}
    findings = [Finding("SPEC-3", "spec-is-tested", "warning", "no test"), Finding("SPEC-3", "spec-is-implemented", "warning", "no code")]

    # Act
    rows = totals([("spec", "Specification")], trace_items, findings)

    # Assert
    assert rows == [("Specification", 3, 2, 1)]


def test_totals_have_a_row_only_for_types_a_rule_selects() -> None:
    # Arrange
    trace_items = {"SPEC-1": "spec", "CUSTREQ-1": "custreq"}

    # Act
    rows = totals([("spec", "Specification")], trace_items, [])

    # Assert
    assert rows == [("Specification", 1, 1, 0)]


def test_selected_types_are_the_types_a_rule_selects_in_needs_types_order() -> None:
    # Arrange
    schema_definitions = {
        "schemas": [
            {"select": {"properties": {"type": {"const": "spec"}}}},
            {"select": {"properties": {"type": {"enum": ["test", "code"]}}}},
            {"select": {"properties": {"type": {"const": "interface"}, "tags": {"contains": {"const": "public"}}}}},
            {"select": {}},
        ]
    }
    need_types = [
        {"directive": "test", "title": "Test"},
        {"directive": "custreq", "title": "Customer Requirement"},
        {"directive": "spec", "title": "Specification"},
        {"directive": "interface", "title": "Interface"},
        {"directive": "code", "title": "Code"},
    ]

    # Act
    types = selected_types(schema_definitions, need_types)

    # Assert
    assert types == [("test", "Test"), ("spec", "Specification"), ("interface", "Interface"), ("code", "Code")]
