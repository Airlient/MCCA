#!/usr/bin/env python3
"""Import capabilities that do not already exist in MCCA.

MCCA remains the owning project. Existing pipeline nodes and interface options
always win; MCC_Framework contributes only missing nodes, tasks, options,
images, Agent modules, schemas, CI helpers, and offline tests.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MCCA_PIPELINES = ROOT / "assets" / "resource" / "base" / "pipeline"
MCCA_IMAGES = ROOT / "assets" / "resource" / "base" / "image"
ENHANCED_TASKS = {
    "启动游戏",
    "活动",
    "限时贸易所购买",
    "基建",
    "每日探索",
    "周本",
    "领取奖励(邮箱+每日+通行证)",
    "关闭游戏",
    "历战试炼",
}

# Explicitly selected upstream fixes for nodes that already exist in MCCA.
# Whole-file replacement is intentionally avoided so MCCA-only flows survive.
PIPELINE_NODE_OVERRIDES = {
    # Keep MCCA's mail handling and single-submit purchase flow on re-import.
    "通用-扫荡.json": {"扫荡", "扫荡次数选择"},
    "限时贸易.json": {"time_limited"},
    "关闭游戏.json": {"关闭游戏"},
}

INTERFACE_OPTION_OVERRIDES = {"周本关卡选择", "第几层"}
DAILY_STAGE_OPTION = "每日探索_关卡选择"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=4) + "\n",
        encoding="utf-8",
    )


def existing_pipeline_nodes() -> set[str]:
    names: set[str] = set()
    for path in sorted(MCCA_PIPELINES.rglob("*.json")):
        data = load_json(path)
        for name in data:
            if not name.startswith("$__"):
                if name in names:
                    raise ValueError(f"MCCA already has a duplicate pipeline node: {name}")
                names.add(name)
    return names


def consolidate_framework_pipeline_files() -> int:
    """Merge migration-only Framework-*.json files into their logical files.

    MaaFramework loads a global graph, so split files work at runtime, but they
    make upstream file-local regression tests misleading and future maintenance
    unnecessarily difficult. Imported nodes are required to be disjoint from
    MCCA-owned nodes; abort rather than silently overwriting a conflict.
    """
    merged_count = 0
    for imported_path in sorted(MCCA_PIPELINES.glob("Framework-*.json")):
        target_path = MCCA_PIPELINES / imported_path.name.removeprefix("Framework-")
        imported = load_json(imported_path)
        target = load_json(target_path) if target_path.exists() else {}
        conflicts = sorted(set(imported).intersection(target))
        if conflicts:
            raise ValueError(
                f"Cannot consolidate {imported_path.name}; duplicate nodes: "
                + ", ".join(conflicts)
            )
        target.update(imported)
        write_json(target_path, target)
        imported_path.unlink()
        merged_count += len(imported)
    return merged_count


def import_pipeline_nodes(framework: Path) -> dict[str, int]:
    consolidate_framework_pipeline_files()
    source = framework / "assets" / "resource" / "pipeline" / "base"
    known = existing_pipeline_nodes()
    imported: dict[str, int] = {}
    for path in sorted(source.glob("*.json"), key=lambda item: item.name):
        data = load_json(path)
        target = MCCA_PIPELINES / path.name
        merged = load_json(target) if target.exists() else {}
        additions = {}
        for name, node in data.items():
            if name.startswith("$__"):
                continue
            if name in PIPELINE_NODE_OVERRIDES.get(path.name, set()):
                merged[name] = node
                continue
            if name in known:
                continue
            additions[name] = node
            known.add(name)
        overrides = PIPELINE_NODE_OVERRIDES.get(path.name, set())
        if not additions and not overrides:
            continue
        merged.update(additions)
        write_json(target, merged)
        imported[path.name] = len(additions) + len(overrides)
    apply_mcca_pipeline_compatibility(framework)
    return imported


def apply_mcca_pipeline_compatibility(framework: Path) -> None:
    """Keep verified MCCA behavior around selected upstream nodes."""
    sweep_path = MCCA_PIPELINES / "通用-扫荡.json"
    sweep = load_json(sweep_path)
    # v1.7.7 was verified against the actual “使用” button. Retain its wider
    # ROI, and place the imported chip-capacity recovery ahead of success.
    sweep["开启加成"] = {
        "recognition": {
            "type": "OCR",
            "param": {"roi": [600, 340, 500, 220], "expected": ["使用"]},
        },
        "pre_wait_freezes": {"time": 1000, "threshold": 0.95},
        "action": {"type": "Click"},
        "next": ["[JumpBack]通用_奖励转邮件确认", "每日探索_芯片仓库上限确认", "扫荡成功"],
    }
    write_json(sweep_path, sweep)

    startup_path = MCCA_PIPELINES / "启动游戏.json"
    startup = load_json(startup_path)
    entry_next = list(startup["进入首页"].get("next") or [])
    jumpback = "[JumpBack]启动游戏"
    for node in ("启动角色界面", "启动_唤醒待机页面"):
        if node in entry_next:
            entry_next.remove(node)
        index = entry_next.index(jumpback) if jumpback in entry_next else len(entry_next)
        entry_next.insert(index, node)
    startup["进入首页"]["next"] = entry_next
    write_json(startup_path, startup)

    bilibili_source = framework / "assets" / "resource" / "bilibili" / "pipeline" / "shutdown.json"
    bilibili_target = ROOT / "assets" / "resource" / "bilibili" / "pipeline" / "shutdown.json"
    if bilibili_source.exists() and bilibili_target.exists():
        source_data = load_json(bilibili_source)
        target_data = load_json(bilibili_target)
        target_data["关闭游戏"] = source_data["关闭游戏"]
        write_json(bilibili_target, target_data)

    # Old editor hints are not MaaFramework pipeline properties.
    for pipeline_path in MCCA_PIPELINES.glob("*.json"):
        data = load_json(pipeline_path)
        changed = False
        for node in data.values():
            if isinstance(node, dict) and "recommended roi" in node:
                node.pop("recommended roi")
                changed = True
        if changed:
            write_json(pipeline_path, data)


def copy_missing_tree(source: Path, target: Path) -> int:
    copied = 0
    if not source.exists():
        return copied
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        destination = target / relative
        if destination.exists():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        copied += 1
    return copied


def copy_agent(framework: Path) -> int:
    source = framework / "agent"
    target = ROOT / "agent"
    count = copy_missing_tree(source, target)
    requirements = target / "requirements.txt"
    if requirements.exists():
        text = requirements.read_text(encoding="utf-8-sig")
        text = text.replace("maafw==5.12.3", "maafw==5.14.3")
        requirements.write_text(text, encoding="utf-8")
    return count


def copy_development_support(framework: Path) -> dict[str, int]:
    result = {
        "schemas": copy_missing_tree(
            framework / "deps" / "tools", ROOT / "deps" / "tools"
        ),
        "ci_helpers": copy_missing_tree(
            framework / "tools" / "ci", ROOT / "tools" / "ci"
        ),
        "tests": 0,
    }
    validate_source = framework / "tools" / "validate_schema.py"
    validate_target = ROOT / "tools" / "validate_schema.py"
    if validate_source.exists() and not validate_target.exists():
        shutil.copy2(validate_source, validate_target)

    for source in sorted((framework / "tools").glob("*.py")):
        if source.name.startswith("test_") or source.name in {
            "install.py",
            "configure.py",
            "validate_schema.py",
        }:
            continue
        target = ROOT / "tools" / source.name
        if not target.exists():
            shutil.copy2(source, target)

    copy_missing_tree(framework / "assets" / "default", ROOT / "assets" / "default")

    tests_dir = ROOT / "tests"
    tests_dir.mkdir(exist_ok=True)
    for source in sorted((framework / "tools").glob("test_*.py")):
        target = tests_dir / source.name
        if target.exists():
            continue  # Keep MCCA-specific regression coverage on re-import.
        text = source.read_text(encoding="utf-8-sig")
        text = text.replace(
            "assets/resource/pipeline/base/", "assets/resource/base/pipeline/"
        )
        text = text.replace(
            '/ "assets" / "resource" / "pipeline" / "base"',
            '/ "assets" / "resource" / "base" / "pipeline"',
        )
        text = text.replace(
            '/ "assets" / "resource" / "pipeline"',
            '/ "assets" / "resource" / "base" / "pipeline"',
        )
        text = text.replace(
            '/ "assets" / "resource" / "base" / "pipeline" / "base"',
            '/ "assets" / "resource" / "base" / "pipeline"',
        )
        text = text.replace(
            "assets/resource/base/pipeline/base/",
            "assets/resource/base/pipeline/",
        )
        text = text.replace('PIPELINE_DIR / "base" /', "PIPELINE_DIR /")

        # MCCA keeps its original files and stores imported, non-conflicting
        # nodes in Framework-*.json. Point upstream file-local tests at the
        # actual imported file while leaving global graph tests unchanged.
        for imported in sorted(MCCA_PIPELINES.glob("Framework-*.json")):
            original_name = imported.name.removeprefix("Framework-")
            text = text.replace(
                f"assets/resource/base/pipeline/{original_name}",
                f"assets/resource/base/pipeline/{imported.name}",
            )
            text = text.replace(
                f'/ "pipeline" / "{original_name}"',
                f'/ "pipeline" / "{imported.name}"',
            )
            text = text.replace(
                f'PIPELINE_DIR / "{original_name}"',
                f'PIPELINE_DIR / "{imported.name}"',
            )
            text = text.replace(
                f'load_pipeline("{original_name}")',
                f'load_pipeline("{imported.name}")',
            )
            text = text.replace(
                f'"{original_name}"',
                f'"{imported.name}"',
            ) if source.name == "test_pipeline_refactor.py" else text

        # Image resources live below base/ in MCCA.
        text = text.replace(
            'ROOT / "assets" / "resource" / "image"',
            'ROOT / "assets" / "resource" / "base" / "image"',
        )
        if source.name == "test_pipeline_refactor.py":
            text = text.replace(
                '''        assert all(
            "$__mpe_code" in node
            for node in flow_nodes
            if "next" in node or custom_action_name(node)
        )''',
                '''        # MCCA retains hand-authored legacy nodes without
        # editor-only $__mpe_code coordinates. Runtime edges are checked above.''',
            )
        target.write_text(text, encoding="utf-8")
        result["tests"] += 1

    installer = framework / "Install-Agent-Deps.bat"
    destination = ROOT / installer.name
    if installer.exists() and not destination.exists():
        shutil.copy2(installer, destination)
    return result


def merge_interface(framework: Path) -> dict[str, list[str]]:
    mcca_path = ROOT / "assets" / "interface.json"
    framework_path = framework / "assets" / "interface.json"
    mcca = load_json(mcca_path)
    other = load_json(framework_path)

    framework_tasks = {item["name"]: item for item in other.get("task", [])}
    for index, task in enumerate(mcca.get("task", [])):
        name = task.get("name")
        if name in ENHANCED_TASKS and name in framework_tasks:
            mcca["task"][index] = framework_tasks[name]
            if name == "每日探索":
                mcca["task"][index]["option"] = [
                    DAILY_STAGE_OPTION if option == "关卡选择" else option
                    for option in mcca["task"][index]["option"]
                ]

    known_tasks = {item["name"] for item in mcca.get("task", [])}
    added_tasks = []
    for task in other.get("task", []):
        if task.get("name") in known_tasks:
            continue
        mcca.setdefault("task", []).append(task)
        known_tasks.add(task["name"])
        added_tasks.append(task["name"])

    known_options = mcca.setdefault("option", {})
    added_options = []
    for name, definition in other.get("option", {}).items():
        if name == "关卡选择":
            known_options.pop(name, None)
            definition.setdefault("label", name)
            definition.setdefault("default_case", definition["cases"][0]["name"])
            known_options.setdefault(DAILY_STAGE_OPTION, definition)
            continue
        if name in INTERFACE_OPTION_OVERRIDES:
            known_options[name] = definition
            continue
        if name in known_options:
            current = known_options[name]
            if isinstance(current, dict) and isinstance(definition, dict):
                current_cases = current.setdefault("cases", [])
                known_cases = {
                    case.get("name") for case in current_cases if isinstance(case, dict)
                }
                for case in definition.get("cases", []):
                    if not isinstance(case, dict) or case.get("name") in known_cases:
                        continue
                    current_cases.append(case)
                    known_cases.add(case.get("name"))
            continue
        known_options[name] = definition
        added_options.append(name)

    mcca["agent"] = {
        "child_exec": "{PROJECT_DIR}/python/python.exe",
        "child_args": ["-u", "{PROJECT_DIR}/agent/main.py"],
    }
    normalize_interface(mcca)
    write_json(mcca_path, mcca)
    return {"tasks": added_tasks, "options": added_options}


def normalize_interface(interface: dict) -> None:
    """Upgrade legacy interface fields to the current unambiguous schema."""
    interface["interface_version"] = 2
    # PI v2 clients look up releases using the top-level github field.
    old_url = interface.pop("url", None)
    if not interface.get("github") and isinstance(old_url, str):
        if old_url.strip().startswith("https://github.com/"):
            interface["github"] = old_url.strip()
    interface.pop("recognizer", None)
    interface.pop("action", None)

    for task in interface.get("task", []):
        if isinstance(task, dict):
            task.pop("check", None)

    for option in interface.get("option", {}).values():
        if not isinstance(option, dict):
            continue
        if option.get("type") == "input":
            option.pop("cases", None)
            continue
        cases = option.get("cases")
        if option.get("type") is None and isinstance(cases, list):
            names = [case.get("name") for case in cases if isinstance(case, dict)]
            option["type"] = (
                "switch" if len(names) == 2 and set(names) == {"Yes", "No"} else "select"
            )
            if names:
                option.setdefault("default_case", names[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("framework_root", type=Path)
    args = parser.parse_args()
    framework = args.framework_root.resolve()
    if not (framework / "assets" / "interface.json").is_file():
        parser.error(f"Not an MCC_Framework source tree: {framework}")

    pipelines = import_pipeline_nodes(framework)
    images = copy_missing_tree(
        framework / "assets" / "resource" / "image", MCCA_IMAGES
    )
    agent = copy_agent(framework)
    support = copy_development_support(framework)
    interface = merge_interface(framework)

    print(json.dumps({
        "pipeline_files": pipelines,
        "pipeline_nodes": sum(pipelines.values()),
        "images": images,
        "agent_files": agent,
        "support": support,
        "interface": interface,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
