"""Offline checks for the weekly-boss completion counter."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agent"))
from weekly_run_counter import (  # noqa: E402
    WeeklyRunCounterAction,
    WeeklyRunReached,
    _session,
)


def test():
    root = Path(__file__).resolve().parent.parent
    interface = json.loads((root / "assets/interface.json").read_text(encoding="utf-8"))
    pipeline = json.loads(
        (root / "assets/resource/base/pipeline/周本.json").read_text(encoding="utf-8")
    )
    init_node = "周本_次数初始化"
    count_cases = interface["option"]["周本_挑战次数"]["cases"]
    reward_cases = interface["option"]["周本_领奖后处理"]["cases"]
    context = SimpleNamespace(tasker=SimpleNamespace(running=True, stopping=False))
    action = WeeklyRunCounterAction()
    reached = WeeklyRunReached()

    def initialize(params):
        return action.run(context, SimpleNamespace(custom_action_param=json.dumps(params)))

    assert "周本_挑战次数" in reward_cases[1]["option"]
    assert [case["name"] for case in count_cases] == [str(n) for n in range(1, 11)]
    for count_case in count_cases:
        target = int(count_case["name"])
        params = count_case["pipeline_override"][init_node]["custom_action_param"]
        assert initialize(params)
        assert _session == {"target": target, "completed": 0}
        for completed in range(1, target + 1):
            assert reached.analyze(context, None) is None
            assert action.run(context, SimpleNamespace(custom_action_param='{"operation":"complete"}'))
            assert _session["completed"] == completed
        assert reached.analyze(context, None) is not None

    claim_only = reward_cases[0]["pipeline_override"]
    assert claim_only["周本_碎星虚影_分派"]["next"] == ["周本_领完即结束"]
    assert initialize(claim_only[init_node]["custom_action_param"])
    assert _session == {"target": 0, "completed": 0}

    assert initialize(pipeline[init_node]["custom_action_param"])
    for _ in range(2):
        assert action.run(context, SimpleNamespace(custom_action_param='{"operation":"complete"}'))
        assert reached.analyze(context, None) is None
    assert _session == {"target": None, "completed": 2}
    assert not initialize({"operation": "init", "target": 11})
    assert not _session
    print("WEEKLY_COUNTER_OK (all 10 run counts, claim only, and reward cap mode)")


if __name__ == "__main__":
    test()
