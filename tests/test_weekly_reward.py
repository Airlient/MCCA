"""Regression checks for weekly claim ordering, navigation and reward limits."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPELINE_DIR = ROOT / "assets" / "resource" / "base" / "pipeline"
WEEKLY = PIPELINE_DIR / "周本.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def test_weekly_home_recovery_is_bounded_for_both_entry_points():
    weekly = _load(WEEKLY)
    for name in ("WeekInstance", "周本_次数初始化"):
        entry = weekly[name]
        assert 0 < entry["timeout"] <= 15000
        assert entry["next"] == [
            "[JumpBack]子任务_关闭调查问卷",
            "首页_出击",
            "[JumpBack]周本_恢复首页",
        ]
    recovery = weekly["周本_恢复首页"]
    assert 0 < recovery["max_hit"] <= 2
    assert recovery["next"] == "子任务_进入首页"


def test_seasonal_home_fallback_targets_sortie_and_preserves_reward_priority():
    common = _load(PIPELINE_DIR / "通用.json")
    anchors = _load(PIPELINE_DIR / "启动游戏.json")["首页_底栏交叉确认"]
    assert anchors["recognition"] == "And"
    assert set(anchors["all_of"]) == {"NavMainSupplyStation", "NavMainSortie"}
    sortie = common["首页_出击"]
    assert sortie["recognition"] == "Or"
    assert sortie["any_of"][0]["template"] == "StartUp/chuji.png"
    assert sortie["any_of"][1] == "首页_底栏交叉确认"
    for name in ("首页_出击", "活动探索-首页-出击"):
        assert common[name]["action"] == "Click"
        x, y, w, h = common[name]["target"]
        assert 1094 <= x < x + w <= 1270 and 539 <= y < y + h <= 714
    daily = _load(PIPELINE_DIR / "每日探索-体力药.json")["每日探索_扫荡后已回首页"]
    assert daily["any_of"] == ["首页_出击"] and daily["action"] == "DoNothing"
    rewards = _load(PIPELINE_DIR / "领取奖励.json")
    for parent, active in (("领取奖励", "邮件"), ("无邮件", "每日任务"), ("领取奖励_跳过邮箱", "每日任务")):
        choices = rewards[parent]["next"]
        assert choices.index(active) < choices.index("无" + active)
        assert "首页_底栏交叉确认" in rewards["无" + active]["any_of"]


def test_entry_finds_full_title_row_and_can_flip_both_ways():
    weekly = _load(WEEKLY)
    entry = weekly["活动探索"]
    target = weekly["活动探索_碎星虚影"]
    assert entry["recognition"]["param"]["expected"] == ["活动探索"]
    assert entry["next"] == ["活动探索_碎星虚影", "周本_左滑找碎星虚影"]
    assert target["recognition"]["param"]["roi"] == [20, 443, 1240, 100]
    assert target["action"] == {"type": "Click"}
    assert target["next"] == ["周本_奖励领取成功", "周本_BOSS选择页_已进入"]

    for name, leftward, tail in (
        ("周本_左滑找碎星虚影", True, ["周本_左滑找碎星虚影", "周本_右滑找碎星虚影"]),
        ("周本_右滑找碎星虚影", False, ["周本_右滑找碎星虚影"]),
    ):
        swipe = weekly[name]
        assert swipe["action"] == "Swipe"
        assert (swipe["end"][0][0] < swipe["begin"][0]) == leftward
        assert swipe["max_hit"] > 0
        assert swipe["next"] == ["活动探索_碎星虚影", *tail]


def test_claim_is_checked_before_entering_any_fight():
    weekly = _load(WEEKLY)
    roster = weekly["周本_BOSS选择页_已进入"]
    assert "诺斯虚影" in roster["expected"]
    assert roster["next"] == ["周本_报酬已满", "周本_领取已解锁奖励", "周本_领奖后_判定"]
    claim = weekly["周本_领取已解锁奖励"]
    assert claim["action"] == "Click" and "target" not in claim
    assert re.fullmatch(claim["expected"], "领取")
    assert not re.fullmatch(claim["expected"], "快速领取")
    x, y, w, h = claim["roi"]
    assert all(x <= cx < x + w for cx in (267, 642, 1016))
    assert y <= 567 < y + h
    assert claim["next"] == ["周本_奖励领取成功"]
    popup = weekly["周本_奖励领取成功"]
    assert popup["expected"] == "^获得物品$"
    assert popup["next"] == ["周本_BOSS选择页_已进入"]
    assert weekly["周本_领奖后_判定"]["next"] == [
        "周本_报酬已满", "周本_次数已达", "周本_碎星虚影_分派"
    ]


def test_reward_progress_gates_challenges_and_reopens_claims():
    weekly = _load(WEEKLY)
    full = weekly["周本_报酬已满"]
    remaining = weekly["周本_报酬未满"]
    assert full["roi"] == remaining["roi"] == [100, 623, 125, 36]
    assert full["next"] == ["通用-返回主页"]
    assert remaining["next"] == ["活动探索_戈里刻虚影", "周本_BOSS选择页_找戈里刻"]
    for text in ("0/600", "120/600", "320/600", "520/600", "599 / 600"):
        assert re.fullmatch(remaining["expected"], text)
        assert not re.fullmatch(full["expected"], text)
    for text in ("600/600", "600 / 600"):
        assert re.fullmatch(full["expected"], text)
        assert not re.fullmatch(remaining["expected"], text)
    for text in ("520/60", "620/600", "奖励", "4/24"):
        assert not re.fullmatch(remaining["expected"], text)
        assert not re.fullmatch(full["expected"], text)
    assert weekly["周本_次数分派"]["next"] == ["周本_报酬已满", "周本_挑战后返回关卡目录"]
    back = weekly["周本_挑战后返回关卡目录"]
    assert back["max_hit"] > 0
    assert back["next"] == ["周本_BOSS选择页_已进入"]


def test_fixed_counts_and_claim_only_remain_available():
    interface = _load(ROOT / "assets" / "interface.json")
    weekly = _load(WEEKLY)
    task = next(t for t in interface["task"] if t["name"] == "周本")
    assert "周本_领奖后处理" in task["option"]
    option = interface["option"]["周本_领奖后处理"]
    assert option["type"] == "select"
    assert option["default_case"] == "领取奖励并打满本周报酬"
    claim_only, fixed, automatic = option["cases"]
    assert claim_only["pipeline_override"]["周本_碎星虚影_分派"]["next"] == ["周本_领完即结束"]
    assert fixed["option"] == ["周本_挑战次数"]
    assert "option" not in claim_only and "option" not in automatic
    for continuing in (fixed, automatic):
        opts = continuing["pipeline_override"]
        assert opts["周本_碎星虚影_分派"]["next"] == ["周本_报酬未满"]
        assert opts["活动探索_第五关"]["next"] == ["活动探索_第五关开始"]
        assert opts["活动探索_虚影阿瑞斯"]["next"] == ["活动探索_开始"]
    count = interface["option"]["周本_挑战次数"]
    assert [case["name"] for case in count["cases"]] == [str(n) for n in range(1, 11)]
    assert weekly["周本_次数初始化"]["custom_action"] == "weekly_run_count"
    assert weekly["周本_次数已达"]["custom_recognition"] == "weekly_run_reached"
    for stage, result in enumerate(("周本_挑战完成_阿瑞斯", "周本_挑战完成_宙斯")):
        override = interface["option"]["周本关卡选择"]["cases"][stage]["pipeline_override"]
        assert result in override["活动探索_战斗结束3"]["next"]
        assert weekly[result]["custom_action_param"]["operation"] == "complete"
        assert weekly[result]["next"] == ["周本_次数分派"]


if __name__ == "__main__":
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print(f"WEEKLY_REWARD_OK ({len(tests)} tests)")
