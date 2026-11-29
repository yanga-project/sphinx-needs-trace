# Usage

## Turn the extension on

Install the package:

```bash
pip install sphinx-needs-trace
```

It needs Python 3.11 or newer and sphinx-needs 9.3 or newer.

Load the extension in `conf.py`, after sphinx-needs:

```python
extensions = ["sphinx_needs", "sphinx_needs_trace"]
```

This one name registers the three directives. The extension brings its own static files, so there is nothing to add to `html_static_path`.

The findings come from the schema rules of sphinx-needs (`needs_schema_definitions`). sphinx-needs checks them in every build and writes the result to `schema_violations.json` in the output folder. The directives read that file. A project without schema rules has no such file.

## `traceability-findings`

```rst
.. traceability-findings::
   :platforms:
```

It renders two tables:

- "Findings per rule": the number of findings of each rule.
- "Trace items with findings": one row per finding, with the trace item (a link to its entry), its type, the rule, the severity and the message.

The rule of a finding is the `id` of the schema rule.

Options:

- `:platforms:` adds the column "Platforms" with the `platforms` field of each trace item. Trace items have this field after a [merge](merge.md). The extension declares `platforms` and `conflicting_fields` as fields of sphinx-needs, so a project must not declare them in `needs_fields`.

Special cases:

- No findings: one line says that every trace item satisfies the rules.
- No `schema_violations.json`: one line says that the rules were not checked.

Findings never fail the build.

## `traceability-totals`

```rst
.. traceability-totals::
```

It renders a table with one row per type that at least one schema rule selects, in the order of `needs_types`, with three numbers:

- Total: the trace items of the type.
- Missing: the trace items with at least one finding.
- Traced: total minus missing.

It has no options.

## `trace-graph`

```rst
.. trace-graph::
   :start: R_001
```

It renders the link "Open the trace graph". When the build is done, the extension writes the page `trace_graph.html` into the root of the output folder. Only a build with a page that uses the directive writes it, and only the HTML builders do.

Options:

- `:start:` names the trace item whose trace the page opens on, by ID or by title. An ID wins. Among several trace items with that title, the first in `needs_types` order wins. Without the option the page opens on the start view.

[The trace graph page](trace-graph.md) describes the page.
