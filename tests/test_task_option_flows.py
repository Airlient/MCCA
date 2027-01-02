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
    assert reward["领取奖励_跳过邮箱"]["next"] == ["每日任务", "无每日任务", "[JumpBack]子任务_进入首页"]


def test_reward_paths_cannot_end_at_home_after_opening_notification_mail():
    reward = load("assets/resource/base/pipeline/领取奖励.json")
    assert reward["Awards"]["next"] == ["领取奖励"]
    assert reward["邮件"]["next"] == ["邮件_领取", "邮件_无附件"]
    assert reward["邮件_领取"]["next"][-2:] == ["邮件_领取", "邮件_无附件"]
    assert reward["邮件_无附件"]["any_of"][0]["only_rec"]
    for name in ("无邮件", "邮件_无附件"):
        assert reward[name]["next"] == ["每日任务", "无每日任务"]
    for name in ("每日任务", "无每日任务"):
        assert reward[name]["action"] == "Click"
        assert reward[name]["next"] == ["每日任务_领取0", "每日任务_领取1", "每日任务_领取2"]
    assert reward["每日任务_领取0"]["any_of"] == ["每日任务_周常页"]
    assert reward["每日任务_日常无待领"]["next"] == ["每日任务_领取3", "每日任务_周常已核对"]
    assert reward["每日任务_周常无待领"]["next"] == ["通行证", "通行证_下拉查找"]
    assert reward["通行证_下拉查找"]["any_of"] == ["首页_底栏交叉确认"]
    assert reward["通行证_下拉查找"]["next"] == ["通行证", "通行证_下拉查找"]
    assert reward["通行证_下拉查找"]["max_hit"] == 2
    # A completed run must verify every stage even if no rewards are available.
    seen, stack = set(), ["领取奖励"]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        following = [n for n in reward[node].get("next", []) if not n.startswith("[JumpBack]")]
        assert not reward[node].get("on_error")
        if not following:
            assert node == "领取奖励_核对完成"
        stack.extend(following)
    assert "领取奖励_核对完成" in seen
    assert reward["领取奖励_核对完成"]["any_of"] == ["首页_底栏交叉确认"]


def test_rewards_are_bounded_and_never_click_go_or_upgrade():
    reward = load("assets/resource/base/pipeline/领取奖励.json")
    for name in ("邮件_领取", "每日任务_领取1", "每日任务_领取3",
                 "通行证_领取日任务奖励", "通行证_领取周任务奖励", "通行证_领取月任务奖励", "通行证_一键领取"):
        node = reward[name]
        assert 0 < node["max_hit"] <= 16 and 0 < node["timeout"] <= 10000
        assert "[JumpBack]子任务_获得物品" in node["next"]
        assert "[JumpBack]通用_奖励转邮件确认" in node["next"]
        assert name in node["next"]
    assert reward["通行证_可领取任务"]["all_of"][0]["expected"] == "^领取奖励$"
    assert reward["通行证_一键领取"]["all_of"][2]["roi"][0] >= 1090
    assert reward["通行证_本期无待领"]["target"][0] < 140
    assert reward["通行证_等级无待领"]["next"] == ["领取奖励_核对完成"]
    for name, node in reward.items():
        if name.endswith("无待领"):
            assert node["inverse"] and node["recognition"] == "Or" and len(node["any_of"]) >= 2
        for sub in node.get("all_of", []) + node.get("any_of", []):
            # In 5.14.3 inverse only takes effect when the node runs independently.
            assert not isinstance(sub, dict) or not sub.get("inverse")


def test_mine_rechecks_icon_before_changing_staff():
    base = load("assets/resource/base/pipeline/基建.json")
    assert base["基地"]["next"] == ["基建_等待矿场就绪", "基地"]
    assert base["基建_等待矿场就绪"]["post_delay"] >= 1000
    harvest = base["基建_收取资源"]
    x, y, dw, dh = harvest["action"]["param"]["target_offset"]
    assert 15 <= x < x + 60 + dw <= 45 and 8 <= y < y + 38 + dh <= 30
    assert harvest["max_hit"] == 3
    assert harvest["next"][-2:] == ["基建_收取资源", "基建_矿场已无可收资源"]
    assert "基建_驻员状况" not in harvest["next"]
    gone = base["基建_矿场已无可收资源"]
    assert gone["inverse"] and gone["any_of"] == ["基建_收取资源"]
    assert gone["next"] == ["基建_矿场确认在基地"]
    assert base["基建_矿场确认在基地"]["any_of"] == ["基建_驻员状况"]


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
