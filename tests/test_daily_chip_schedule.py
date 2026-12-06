from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
INTERFACE = ROOT / "assets" / "interface.json"


def test_daily_explore_uses_one_stage_option_and_one_floor_node():
    interface = json.loads(INTERFACE.read_text(encoding="utf-8-sig"))
    options = interface["option"]
    task = next(task for task in interface["task"] if task["name"] == "每日探索")
    assert "关卡选择" not in options
    assert task["option"].count("每日探索_关卡选择") == 1
    stages = options["每日探索_关卡选择"]
    assert stages["default_case"] == "技能磨砺（技能书）"
    families = [case["name"].split("（", 1)[0] for case in stages["cases"]]
    assert len(families) == len(set(families)) == 15
    for case in stages["cases"]:
        assert "每日探索-第n层" not in case["pipeline_override"]
        floor = options[case["option"][0]]
        for layer in floor["cases"][1:]:
            assert layer["pipeline_override"] == {
                "每日探索_第几层": {"expected": layer["name"]}
            }


def test_all_chip_stages_return_to_home():
    interface = json.loads(INTERFACE.read_text(encoding="utf-8-sig"))
    cases = interface["option"]["每日探索_关卡选择"]["cases"]
    chip_cases = [item for item in cases if "嵌合（" in item["name"]]
    assert len(chip_cases) == 8
    assert all(
        item["pipeline_override"]["扫荡结束"]["next"] == ["进入首页"]
        for item in chip_cases
    )


if __name__ == "__main__":
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print(f"DAILY_CHIP_SCHEDULE_OK ({len(tests)} tests)")
