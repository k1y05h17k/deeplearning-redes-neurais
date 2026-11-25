"""Physical-leaf identifiers of PlantVillage (ADR-0005).

Reimplements the rule of the source's loading script at the pinned revision, which is neither
downloaded nor executed. The rule is kept as published, including its weak points, which
`profiling.py` measures: a single suggestion is accepted without checking the class, and an
unmapped image gets a `fallback_` id of its own, so its real leaf is unknown.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

FALLBACK_PREFIX = "fallback_"
LeafMap = Mapping[str, Sequence[str]]


def image_identifier(file_name: str) -> str:
    """Return the identifier the source derives from a file name."""
    name = file_name.replace("_final_masked", "")
    if "___" in name:
        name = name.split("___")[-1]
    name = name.split("copy")[0]
    for suffix in (".jpg", ".JPG", ".png", ".PNG"):
        name = name.replace(suffix, "")
    return name.strip()


def leaf_id(file_name: str, class_name: str, leaf_map: LeafMap) -> str:
    identifier = image_identifier(file_name)
    suggestions = leaf_map.get(identifier.lower(), ())
    if len(suggestions) == 1:
        return suggestions[0]
    for suggestion in suggestions:
        if class_name in suggestion:
            return suggestion
    return f"{FALLBACK_PREFIX}{identifier}"


def is_fallback(identifier: str) -> bool:
    return identifier.startswith(FALLBACK_PREFIX)
