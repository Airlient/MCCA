from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_reward_mail_switch():
    interface = load("assets/interface.json")
    reward = load("assets/resource/base/pipeline/领取奖励.json")
    task = next(item for item in interface["task"] if item["entry"] == "领取奖励")
    option = interface["option"]["是否领取邮箱内容"]

    assert "是否领取邮箱内容" in task["option"]
    assert option["type"] == "switch" and option["default_case"] == "Yes"
    assert option["cases"][0]["pipeline_override"]["领取奖励_跳过邮箱"]["enabled"] is False
    assert option["cases"][1]["pipeline_override"]["领取奖励_跳过邮箱"]["enabled"] is True
    assert reward["领取奖励"]["next"].index("领取奖励_跳过邮箱") < reward["领取奖励"]["next"].index("邮件")
    assert reward["领取奖励_跳过邮箱"]["next"][:3] == ["每日任务", "无每日任务", "通行证"]


def test_close_emulator_switch_for_both_resources():
    interface = load("assets/interface.json")
    base = load("assets/resource/base/pipeline/关闭游戏.json")
    bilibili = load("assets/resource/bilibili/pipeline/shutdown.json")
    task = next(item for item in interface["task"] if item["entry"] == "关闭游戏")
    option = interface["option"]["关闭模拟器"]
    expected_next = ["关闭游戏_并关闭模拟器", "关闭游戏_仅关闭游戏"]

    assert "关闭模拟器" in task["option"]
    assert option["type"] == "switch" and option["default_case"] == "No"
    assert base["关闭游戏"]["next"] == expected_next
    assert bilibili["关闭游戏"]["next"] == expected_next
    assert base["关闭游戏_并关闭模拟器"]["custom_action"] == "shutdown_mumu"
    yes, no = option["cases"]
    assert yes["pipeline_override"]["关闭游戏_并关闭模拟器"]["enabled"] is True
    assert yes["pipeline_override"]["关闭游戏_仅关闭游戏"]["enabled"] is False
    assert no["pipeline_override"]["关闭游戏_并关闭模拟器"]["enabled"] is False
    assert no["pipeline_override"]["关闭游戏_仅关闭游戏"]["enabled"] is True


def test_activity_defaults_to_using_existing_tickets():
    exchange = load("assets/interface.json")["option"]["活动票兑换方式"]
    assert exchange["default_case"] == "仅用现有活动票"
    assert [case["name"] for case in exchange["cases"]] == [
        "消耗完当前体力", "自定次数", "仅用现有活动票",
    ]
    assert "option" not in exchange["cases"][-1]


def test_pvp_tasks_choose_distinct_game_modes():
    interface = load("assets/interface.json")
    tasks = {task["name"]: task for task in interface["task"]}
    assert "模拟军演" not in tasks
    assert tasks["竞技场"]["entry"] == "ArenaTask"
    assert tasks["竞技场"]["label"] == "镜像竞技"
    assert tasks["角斗场"]["label"] == "军演竞技"
    entries = [task["entry"] for task in tasks.values()]
    arena_index = entries.index("ArenaTask")
    assert entries[arena_index - 1:arena_index + 2] == ["限时贸易所购买", "ArenaTask", "基建"]
    repeat = interface["option"]["重复挑战方式"]
    assert repeat["default_case"] == "重复挑战直到次数归零"
    assert repeat["cases"][0]["name"] == "自定次数"
    assert "可挑战的最高战力" in tasks["竞技场"]["option"]
    arena = load("assets/resource/base/pipeline/模拟军演.json")
    assert arena["模拟军演"]["next"] == ["ArenaTask"]
    mirror = arena["竞技场_模式页进镜像竞技"]
    duel = load("assets/resource/base/pipeline/角斗场.json")
    assert mirror["recognition"]["param"]["expected"] == ["镜像竞技"]
    assert mirror["action"] == {"type": "Click"}
    angle_route = tasks["角斗场"]["pipeline_override"]["首页_出击"]["next"]
    assert angle_route == ["角斗场_打开模拟军演"]
    assert duel[angle_route[0]]["next"] == ["模拟军演_军演竞技"]
    exercise = duel["模拟军演_军演竞技"]
    assert exercise["recognition"]["param"]["expected"] == "军演竞技"
    assert exercise["next"] == ["角斗场_等待开启", "模拟军演_角斗场"]
    assert duel["角斗场_等待开启"]["action"] == "DoNothing"
    assert duel["角斗场_等待开启"]["next"] == ["通用-返回主页"]


if __name__ == "__main__":
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print(f"TASK_OPTION_FLOWS_OK ({len(tests)} tests)")
