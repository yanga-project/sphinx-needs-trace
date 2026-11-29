# AI Agent Development Guide

`sphinx-needs-trace` is a Sphinx extension (`sphinx_needs_trace`) on top of sphinx-needs: the directives `traceability-findings`, `traceability-totals` and `trace-graph`, the standalone trace graph page, and the plain functions `merge_needs_files`, `merge_trace_items` and `needs_file`. The usage docs are in [docs/](docs/); the open work is in [docs/backlog/](docs/backlog/README.md).

## Terms

A **trace item** is one element of the trace chain (a requirement, a spec, an implementation, a test, a test result). sphinx-needs calls it a "need"; use that word only where sphinx-needs itself is named.

## Structure

```text
src/sphinx_needs_trace/
├── __init__.py   # setup() of the extension, the public functions
├── merge.py      # merge_needs_files, merge_trace_items, needs_file: no Sphinx
├── findings.py   # traceability-findings, traceability-totals
├── graph.py      # trace-graph and the graph page
├── trace_graph_page.html
└── static/       # page script, styles, the Cytoscape.js copy with its licence
tests/sample/     # a small Sphinx project that the tests build
```

## Rules

- The package imports only the standard library, Sphinx, docutils and sphinx-needs. A test checks it.
- The Python code and the page script name no need type and no link type. They read them from the Sphinx configuration (`needs_types`, `needs_links`, `tr_case`, `tr_suite`, `tr_file`). A test checks it.
- The graph page must open from `file://`: no module scripts, no script from another host.
- The page script has no test runner. A change to it needs a look at the built page of `tests/sample` in a browser.
- Tests are flat functions with `-> None`, parametrized for variants.
- Commits follow [conventional commits](https://www.conventionalcommits.org); python-semantic-release sets the version, never edit it by hand.

## Verification

```bash
pypeline run
```

It creates the virtual environment with uv, runs pre-commit, the tests and the docs build. A change is done when it exits with 0.
