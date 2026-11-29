# sphinx-needs-trace

A Sphinx extension for projects that use [sphinx-needs](https://sphinx-needs.readthedocs.io): see in the report what is traced and what is missing.

- `traceability-findings`: the findings of the sphinx-needs schema rules as a table.
- `traceability-totals`: total, traced and missing per type.
- `trace-graph`: a link to an interactive trace graph page with search and a view per trace item.
- `merge_trace_items` and `needs_file`: merge the `needs.json` files of several builds of one product into one file that `needimport` reads.

A trace item is one element of the trace chain: a requirement, a spec, an implementation, a test, a test result. sphinx-needs calls it a "need".

## Installation

```bash
pip install sphinx-needs-trace
```

It needs Python 3.11 or newer and sphinx-needs 9.3 or newer.

## Usage

In `conf.py`:

```python
extensions = ["sphinx_needs", "sphinx_needs_trace"]
```

On a page:

```rst
.. traceability-totals::

.. traceability-findings::

.. trace-graph::
```

The [documentation](docs/index.md) describes the directives, the graph page and the merge functions.

## Third-party code

The package contains a copy of [Cytoscape.js](https://js.cytoscape.org) 3.35.0 (`src/sphinx_needs_trace/static/cytoscape.min.js`), which draws the trace graph. Cytoscape.js is under the MIT licence; its licence text is next to the copy in `cytoscape.LICENSE`.

## Development

```bash
pipx install pypeline-runner
pypeline run
```

`pypeline run` creates the virtual environment with uv, runs pre-commit, the tests and the docs build. uv and pipx are needed on macOS, Ubuntu and Windows; there are no other system dependencies.

## Licence

MIT, see [LICENSE](LICENSE).
