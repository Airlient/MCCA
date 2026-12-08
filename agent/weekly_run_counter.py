"""Count completed weekly-boss runs; page transitions stay in Pipeline."""

import json
import logging

from maa.custom_action import CustomAction
from maa.custom_recognition import CustomRecognition

from stop_guard import ensure_running


log = logging.getLogger("laa.weekly_run_counter")
_session = {}


class WeeklyRunCounterAction(CustomAction):
    def run(self, context, argv):
        try:
            ensure_running(context)
            param = json.loads(getattr(argv, "custom_action_param", None) or "{}")
            operation = param.get("operation")
            if operation == "init":
                _session.clear()
                target = param.get("target")
                if target is not None and (type(target) is not int or not 0 <= target <= 10):
                    raise ValueError(f"周本挑战次数无效：{target!r}")
                _session.update(target=target, completed=0)
                if target is None:
                    log.info("周本挑战目标：打满本周报酬")
                elif target == 0:
                    log.info("周本挑战目标：只领取奖励")
                else:
                    log.info("周本挑战目标：%d 次", target)
                return True
            if operation == "complete" and "completed" in _session:
                _session["completed"] += 1
                if _session["target"] is None:
                    log.info("周本挑战已完成：%d 次，复核本周报酬", _session["completed"])
                else:
                    log.info("周本挑战已完成：%d/%d 次", _session["completed"], _session["target"])
                return True
            log.error("周本挑战计数未初始化或操作无效：%s", operation)
            return False
        except Exception:
            log.exception("周本挑战计数失败")
            return False


class WeeklyRunReached(CustomRecognition):
    def analyze(self, context, argv):
        if _session.get("target") and _session.get("completed", 0) >= _session["target"]:
            return CustomRecognition.AnalyzeResult(box=(0, 0, 1, 1), detail={})
        return None
