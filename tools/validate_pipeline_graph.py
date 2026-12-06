#!/usr/bin/env python3
"""Validate MCCA's merged pipeline graph and referenced image assets."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PIPELINES = ROOT / "assets" / "resource" / "base" / "pipeline"
IMAGES = ROOT / "assets" / "resource" / "base" / "image"
INTERFACE = ROOT / "assets" / "interface.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                yield item


def recognition(node: dict) -> tuple[str | None, dict]:
    reco = node.get("recognition")
    if isinstance(reco, dict):
        return reco.get("type"), reco.get("param") or {}
    return reco, node


def main() -> int:
    errors: list[str] = []
    nodes: dict[str, tuple[Path, dict]] = {}
    for path in sorted(PIPELINES.rglob("*.json")):
        try:
            data = load(path)
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
            continue
        for name, node in data.items():
            if name.startswith("$__"):
                continue
            if name in nodes:
                first = nodes[name][0].relative_to(ROOT)
                errors.append(
                    f"duplicate node {name!r}: {first} and {path.relative_to(ROOT)}"
                )
                continue
            nodes[name] = (path, node)

    for name, (path, node) in nodes.items():
        if not isinstance(node, dict):
            errors.append(f"{path.relative_to(ROOT)}:{name}: node must be an object")
            continue
        for field in ("next", "on_error"):
            for target in values(node.get(field)):
                target = target.removeprefix("[JumpBack]")
                if target and target not in nodes:
                    errors.append(
                        f"{path.relative_to(ROOT)}:{name}.{field} -> missing {target!r}"
                    )
        reco_type, params = recognition(node)
        if reco_type == "TemplateMatch":
            for template in values(params.get("template")):
                if template and not (IMAGES / template).is_file():
                    errors.append(
                        f"{path.relative_to(ROOT)}:{name}: missing image {template!r}"
                    )

    interface = load(INTERFACE)
    for task in interface.get("task", []):
        entry = task.get("entry")
        if entry not in nodes:
            errors.append(f"interface task {task.get('name')!r}: missing entry {entry!r}")
    option_definitions = interface.get("option", {})
    reachable_options: set[str] = set()
    pending_options = [
        name
        for task in interface.get("task", [])
        for name in task.get("option", [])
        if isinstance(name, str)
    ]
    while pending_options:
        option_name = pending_options.pop()
        if option_name in reachable_options:
            continue
        reachable_options.add(option_name)
        option = option_definitions.get(option_name) or {}
        for case in option.get("cases", []):
            pending_options.extend(
                name for name in case.get("option", []) if isinstance(name, str)
            )

    for option_name in sorted(reachable_options):
        option = option_definitions.get(option_name)
        if option is None:
            errors.append(f"interface references missing option {option_name!r}")
            continue
        for case in option.get("cases", []):
            override = case.get("pipeline_override") or {}
            for node_name in override:
                if node_name not in nodes:
                    errors.append(
                        f"interface option {option_name!r}: override missing node {node_name!r}"
                    )

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"Pipeline graph validation failed: {len(errors)} error(s)")
        return 1
    print(
        f"Pipeline graph validation passed: {len(nodes)} nodes, "
        f"{len(interface.get('task', []))} tasks, "
        f"{len(interface.get('option', {}))} options"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
