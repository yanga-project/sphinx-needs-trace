# sphinx-needs-trace

A Sphinx extension for projects that use [sphinx-needs](https://sphinx-needs.readthedocs.io). It shows in the report what is traced and what is missing:

- a table with the findings of the sphinx-needs schema rules,
- the totals per type: total, traced and missing,
- an interactive trace graph page with search and a view per trace item,
- a merge of the `needs.json` files of several builds of one product.

A **trace item** is one element of the trace chain: a requirement, a spec, an implementation, a test, a test result. sphinx-needs calls it a "need".

```{toctree}
:maxdepth: 2

usage
trace-graph
merge
decisions/0001-merge-first-then-check
```
