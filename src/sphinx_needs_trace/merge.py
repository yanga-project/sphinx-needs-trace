"""Merges the trace items of several builds of one product into one set. Plain JSON code: it needs no Sphinx."""

from typing import Any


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
