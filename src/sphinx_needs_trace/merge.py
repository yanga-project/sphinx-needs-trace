"""Merges the trace items of several builds of one product into one set. Plain JSON code: it needs no Sphinx."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

# The fields the merge writes. A build that loads the extension has them, empty, in its needs.json.
MERGE_FIELDS = ("platforms", "conflicting_fields")


def merge_trace_items(builds: dict[str, dict[str, dict[str, Any]]], link_types: list[str]) -> dict[str, dict[str, Any]]:
    """
    Merge the trace items of the builds of one product, keyed by the name of the build (the platform).

    A trace item may exist in only some builds (a test case only on the test platform), so each ID is kept
    once and `platforms` says where it was found. Link lists are joined, any other field comes from the
    first build in sorted order and a field that differs is named in `conflicting_fields`.
    """
    merged: dict[str, dict[str, Any]] = {}
    for platform in sorted(builds):
        for item_id, item in builds[platform].items():
            merged.setdefault(item_id, {})[platform] = item
    return {item_id: _merge_one(by_platform, link_types) for item_id, by_platform in merged.items()}


def _merge_one(by_platform: dict[str, dict[str, Any]], link_types: list[str]) -> dict[str, Any]:
    items = list(by_platform.values())
    result = dict(items[0])
    for link_type in link_types:
        result[link_type] = sorted({target for item in items for target in item.get(link_type, [])})
    result["platforms"] = list(by_platform)
    fields = {name for item in items for name in item} - set(link_types)
    conflicting = sorted(name for name in fields if any(item.get(name) != items[0].get(name) for item in items))
    if conflicting:
        result["conflicting_fields"] = conflicting
    return result


def needs_file(needs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Wrap the merged set in the `needs.json` format that `needimport` reads."""
    return {"current_version": "", "versions": {"": {"needs": needs}}}


def merge_needs_files(files: Mapping[str, str | Path]) -> dict[str, Any]:
    """
    Merge the `needs.json` files of the builds of one product, keyed by the name of the build.

    For a caller that should not know the file format: the result is the content of the merged file.
    The back links are left out because sphinx-needs computes them again from the merged links.
    """
    builds: dict[str, dict[str, dict[str, Any]]] = {}
    link_types: set[str] = set()
    for build, path in files.items():
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            version = data["versions"][data["current_version"]]
            field_types = {name: field.get("field_type") for name, field in version["needs_schema"]["properties"].items()}
            builds[build] = {
                item_id: {name: value for name, value in item.items() if field_types.get(name) != "backlinks" and name not in MERGE_FIELDS}
                for item_id, item in version["needs"].items()
            }
            links = {name for name, field_type in field_types.items() if field_type == "links"}
            if any(not isinstance(item.get(name, []), list) for item in builds[build].values() for name in links):
                raise TypeError("a link field is not a list")
        except (OSError, ValueError, LookupError, TypeError, AttributeError) as error:
            raise ValueError(f"{path} is not a readable needs.json: {error!r}") from error
        link_types.update(links)
    return needs_file(merge_trace_items(builds, sorted(link_types)))
