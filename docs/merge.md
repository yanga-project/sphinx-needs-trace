# Merge the trace items of several builds

When one product is built several times, for example once per platform, each build sees only its own trace items. `needimport` cannot import the same ID from several files. `merge_needs_files` merges the `needs.json` files of the builds into one file that `needimport` reads.

The merge functions are plain functions and need no Sphinx build.

## Example

Every build writes its `needs.json` (`needs_build_json = True` in `conf.py`). A script merges them:

```python
import json
from pathlib import Path

from sphinx_needs_trace import merge_needs_files

merged = merge_needs_files({"pc": "build/pc/needs.json", "target": "build/target/needs.json"})
Path("docs/merged_needs.json").write_text(json.dumps(merged), encoding="utf-8")
```

A second Sphinx project imports the merged file and shows the result:

```rst
.. needimport:: merged_needs.json

.. traceability-totals::

.. traceability-findings::
   :platforms:
```

The extension declares the two fields that the merge adds, `platforms` and `conflicting_fields`, as fields of sphinx-needs. The project must not declare them in `needs_fields`: sphinx-needs warns about a field that is declared twice (`needs.config`), and the declaration of the project replaces the one of the extension.

Finding the builds and running the second Sphinx build stay with the caller. The schema rules run on the merged trace items, see [Merge first, then check](decisions/0001-merge-first-then-check.md).

## `merge_needs_files(files)`

- `files`: the path of each build's `needs.json` under the name of the build, for example the platform: `{name: path}`. Each file must have its schema (`needs_schema`), which sphinx-needs 9.3 writes.

It returns the content of the merged file, ready to be written as JSON. It does not write a file.

- It reads the trace items of each file and merges them with `merge_trace_items`.
- The link fields are the ones that the schema of at least one file names.
- The back link fields are left out. sphinx-needs computes the back links again from the merged links.
- `platforms` and `conflicting_fields` of the builds are left out. A build that loads the extension has them, empty, in its `needs.json`.
- An empty `files` gives a file with no trace items.
- A path that is not a readable `needs.json` raises a `ValueError` that names the path.

## `merge_trace_items(builds, link_types)`

For a caller that has the trace items from somewhere else than a `needs.json` file.

- `builds`: the trace items of each build under a name, for example the platform: `{name: {id: trace item}}`. Leave the back link fields out: one that differs between builds would be named in `conflicting_fields`.
- `link_types`: the names of the link fields.

The result has each trace item once:

- Link lists are joined and sorted.
- `platforms` has the names of the builds that have the trace item, in sorted order.
- Any other field comes from the first build in alphabetical order.
- `conflicting_fields` names the fields that differ between the builds. It is absent when none differs.

## `needs_file(needs)`

It wraps the merged trace items in the `needs.json` format that `needimport` reads.
