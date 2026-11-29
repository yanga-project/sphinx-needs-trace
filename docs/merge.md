# Merge the trace items of several builds

When one product is built several times, for example once per platform, each build sees only its own trace items. `needimport` cannot import the same ID from several files. The two functions merge the builds into one file that `needimport` reads.

Both are plain functions and need no Sphinx build:

```python
from sphinx_needs_trace import merge_trace_items, needs_file
```

## `merge_trace_items(builds, link_types)`

- `builds`: the trace items of each build under a name, for example the platform: `{name: {id: trace item}}`.
- `link_types`: the names of the link fields.

The result has each trace item once:

- Link lists are joined and sorted.
- `platforms` has the names of the builds that have the trace item, in sorted order.
- Any other field comes from the first build in alphabetical order.
- `conflicting_fields` names the fields that differ between the builds. It is absent when none differs.

## `needs_file(needs)`

It wraps the merged trace items in the `needs.json` format that `needimport` reads.

## Example

Every build writes its `needs.json` (`needs_build_json = True` in `conf.py`). A script merges them:

```python
import json
from pathlib import Path

from sphinx_needs_trace import merge_trace_items, needs_file

builds = {}
for platform in ["pc", "target"]:
    data = json.loads(Path(f"build/{platform}/needs.json").read_text(encoding="utf-8"))
    version = data["versions"][data["current_version"]]
    # Each needs.json names its link fields and its back link fields.
    fields = {name: field.get("field_type") for name, field in version["needs_schema"]["properties"].items()}
    builds[platform] = {
        item_id: {name: value for name, value in item.items() if fields.get(name) != "backlinks"}
        for item_id, item in version["needs"].items()
    }

link_types = sorted(name for name, field_type in fields.items() if field_type == "links")
merged = merge_trace_items(builds, link_types)
Path("docs/merged_needs.json").write_text(json.dumps(needs_file(merged)), encoding="utf-8")
```

A second Sphinx project imports the merged file and shows the result:

```rst
.. needimport:: merged_needs.json

.. traceability-totals::

.. traceability-findings::
   :platforms:
```

For the `platforms` field, this project declares it as a field of sphinx-needs:

```python
needs_fields = {"platforms": {"description": "Builds that have this trace item", "schema": {"type": "array", "items": {"type": "string"}}, "default": []}}
```

Notes:

- Leave the back link fields of each build out of `builds`, as the example does. sphinx-needs computes the back links again from the merged links, and a back link field that differs between builds would be named in `conflicting_fields`.
- Finding the builds and running the second Sphinx build stay with the caller.
- The schema rules run on the merged trace items, see [Merge first, then check](decisions/0001-merge-first-then-check.md).
