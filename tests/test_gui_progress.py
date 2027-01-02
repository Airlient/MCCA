"""Regression checks for MFA progress events and the release version convention."""
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.path.insert(0, str(ROOT / "tools"))

import arena_pipeline as arena
from build_windows import check_release_version, next_version
import daily_stamina_pipeline as daily
from gui_log import gui_log
import weekly_run_counter as weekly


START = "Node.Action.Starting"
FAILED = "Node.Action.Failed"
BLOCKED = "Node.PipelineNode.Failed"


def test_focus_messages():
    interface = json.loads((ROOT / "assets/interface.json").read_text(encoding="utf8"))
    nodes = {}
    for path in (ROOT / "assets/resource/base/pipeline").glob("*.json"):
        nodes.update(json.loads(path.read_text(encoding="utf-8-sig")))
    messages = {name: node["focus"] for name, node in nodes.items()
                if isinstance(node, dict) and isinstance(node.get("focus"), dict)}
    assert nodes["MCCA_运行提示"]["action"] == "DoNothing"
    assert "next" not in nodes["MCCA_运行提示"]
    for task in interface["task"]:
        assert START in messages[task["entry"]], task["entry"]
    codes = {}
    for name, focus in messages.items():
        # A failed recognition is a normal event as Maa tries each candidate.
        assert focus and set(focus) <= {START, FAILED, BLOCKED}, name
        for event, msg in focus.items():
            code = re.match(r"^【[^】]+ ([A-Z]\d{2})】.+", msg)
            assert code and "\n" not in msg, (name, msg)
            assert codes.setdefault(code[1], name) == name, (name, msg)
            if event in (FAILED, BLOCKED):
                assert "{name}" in msg, name
    for name in ("竞技场_等待结算", "竞技场_结算轮询", "基建_拜访下一位好友", "周本_左滑找碎星虚影"):
        assert START not in messages.get(name, {}), name
    for name in ("基建_收取资源", "每日任务_领取1", "每日任务_领取3", "通行证_一键领取", "开始战斗"):
        assert {START, FAILED, BLOCKED} == set(messages[name]), name
        assert "已领取" not in messages[name][START]
    assert "已无待领" in messages["每日任务_日常无待领"][START]
    assert "已回到首页" in messages["领取奖励_核对完成"][START]
    assert "刷取完成" not in messages["创生微粒_任务完成"][START]


class LogContext:
    def __init__(self):
        self.messages = []
        self.tasker = SimpleNamespace(controller=Mock())

    def run_action(self, entry, *, pipeline_override):
        node, = pipeline_override.values()
        assert entry in pipeline_override
        assert node["action"] == "DoNothing" and "next" not in node
        assert node["pre_delay"] == node["post_delay"] == 0
        self.messages.append(node["focus"][START])


def arg(operation, **extra):
    return SimpleNamespace(custom_action_param=json.dumps(dict(operation=operation, **extra)))


def test_action_messages():
    ctx = LogContext()
    with patch.dict(weekly._session, {}, clear=True):
        counter = weekly.WeeklyRunCounterAction()
        for options, expected in (({}, "打满"), ({"target": 0}, "只领取"), ({"target": 2}, "挑战 2 次")):
            assert counter.run(ctx, arg("init", **options))
            assert expected in ctx.messages[-1]
        assert counter.run(ctx, arg("complete"))
        assert "1/2" in ctx.messages[-1]

    state = dict(engine=Mock(), challenged=0, succeeded=0, failed=0, row=2,
                 top={"power": 9002, "points": 26}, simulations=3, pending_result="failure")
    with patch.dict(arena._SESSION, state, clear=True):
        action = arena.ArenaPipelineAction()
        assert action.run(ctx, arg("click_challenge"))
        assert "第 2 位，战力 9002，积分 26，剩余次数 3" in ctx.messages[-1]
        assert action.run(ctx, arg("mark_challenge"))
        assert "第 1 局战败，累计 0 胜 1 负" in ctx.messages[-1]
        arena._SESSION["pending_result"] = "success"
        assert action.run(ctx, arg("mark_challenge"))
        assert "第 2 局胜利，累计 1 胜 1 负" in ctx.messages[-1]

    sweep = daily.DailyStaminaAction
    with (
        patch.dict(daily._SESSION, {"cost": 12}, clear=True),
        patch.object(sweep, "_read_sweep_before", return_value=119),
        patch.object(sweep, "_click_count") as clicks,
        patch.object(daily, "_ocr_digits", side_effect=[11, 107, 11]),
        patch.object(daily.time, "sleep"),
    ):
        assert sweep._verify_sweep_count(ctx)
        clicks.assert_not_called()
        assert "9 次，当前体力 119，预计剩余 11" in ctx.messages[-1]
        assert sweep._verify_sweep_count(ctx)
        clicks.assert_called_once_with(ctx, daily.SWEEP_PLUS_POINT, 8)
        assert "增加 8 次" in ctx.messages[-2]


def test_unavailable_log_is_nonfatal():
    gui_log(None, "测试 Z01", "无客户端")
    ctx = LogContext()
    ctx.run_action = Mock(side_effect=RuntimeError("unavailable"))
    with patch.dict(weekly._session, {}, clear=True):
        assert weekly.WeeklyRunCounterAction().run(ctx, arg("init", target=2))
        assert weekly._session["target"] == 2
        ctx.run_action.assert_called_once()


def test_release_number():
    check_release_version(json.loads((ROOT / "package.json").read_text(encoding="utf8"))["version"])
    assert next_version("1.7.18") == "1.8.0"
    assert next_version("1.8.8") == "1.8.9"
    assert next_version("v1.8.9") == "1.9.0"
    assert next_version("1.9.9") == "1.10.0"
    check_release_version("v1.10.0")
    try:
        check_release_version("v1.8.10")
    except ValueError as exc:
        assert "v1.9.0" in str(exc)
    else:
        raise AssertionError("Two-digit patch number accepted")


if __name__ == "__main__":
    test_focus_messages()
    test_action_messages()
    test_unavailable_log_is_nonfatal()
    test_release_number()
    print("GUI progress and version checks passed")
