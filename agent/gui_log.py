"""Forward a single progress message from a custom action to MFA's running log."""

import logging


log = logging.getLogger("mcca.gui_log")


def gui_log(context, step: str, message: str) -> None:
    """Emit a local, input-free focus event without changing the task result.

    Use at milestones in actions, never inside recognition or polling. Pass
    known labels and numeric results, not raw OCR, account data or exceptions.
    """
    run_action = getattr(context, "run_action", None)
    if not callable(run_action):
        return
    entry = "MCCA_运行提示"
    try:
        run_action(entry, pipeline_override={
            entry: {
                "action": "DoNothing",
                "pre_delay": 0,
                "post_delay": 0,
                "focus": {"Node.Action.Starting": f"【{step}】{message}"},
            }
        })
    except Exception:
        log.debug("GUI progress unavailable for %s", step, exc_info=True)
