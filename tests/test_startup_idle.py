# -*- coding: utf-8 -*-
"""启动唤醒和首页遮挡处理的离线回归测试。"""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_idle_clock_recognizer_is_defined_and_reused_by_startup():
    main_ui = load("assets/resource/base/pipeline/main_ui.json")
    startup = load("assets/resource/base/pipeline/启动游戏.json")

    shared = main_ui["NavIdleMainClock"]
    wake = startup["启动_唤醒待机页面"]
    assert shared["recognition"] == wake["recognition"] == "OCR"
    assert shared["roi"] == wake["roi"] == [320, 140, 640, 440]
    assert shared["expected"] == wake["expected"]
    assert shared["expected"] == [r"^[0-2]?\d\s*[:：.]\s*[0-5]\d$"]


def test_startup_wakes_idle_page_before_starting_app_again():
    startup = load("assets/resource/base/pipeline/启动游戏.json")
    entry_next = startup["进入首页"]["next"]
    assert entry_next.index("启动_唤醒待机页面") < entry_next.index("[JumpBack]启动游戏")

    wake = startup["启动_唤醒待机页面"]
    assert wake["action"] == "Click"
    assert wake["target"] == [630, 350, 20, 20]
    assert wake["next"] == "进入首页"
    assert 1 <= wake["max_hit"] <= 3
    assert wake["post_delay"] >= 1500


def test_survey_needs_both_text_and_close_button_before_clicking():
    common = load("assets/resource/base/pipeline/通用.json")
    node = common["子任务_关闭调查问卷"]
    assert node["recognition"] == "And"
    text, close = node["all_of"]
    assert text["recognition"] == "OCR" and "问卷" in text["expected"]
    assert close["recognition"] == "TemplateMatch"
    assert node["action"] == "Click" and node["box_index"] == 1
    assert 0 < node["max_hit"] <= 3


def test_survey_is_dismissed_before_clicking_through_it():
    for filename, entries in {
        "启动游戏": ("进入首页", "开始游戏", "签到", "首页标志1"),
        "通用": ("子任务_进入首页",),
        "通用-出击选择": ("出击任务列表",),
        "创生微粒刷取": ("创生微粒刷取",),
        "每日免费礼包": ("Shopping", "Shop"),
        "限时贸易": ("限时贸易所购买", "Shop1"),
    }.items():
        data = load(f"assets/resource/base/pipeline/{filename}.json")
        for entry in entries:
            assert data[entry]["next"][0] == "[JumpBack]子任务_关闭调查问卷", entry


def test_home_check_falls_back_to_the_bottom_bar_without_restarting_itself():
    startup = load("assets/resource/base/pipeline/启动游戏.json")
    check = startup["首页标志1"]
    assert "首页标志1" not in check["next"]
    assert 0 < check["timeout"] <= 30000
    assert check["next"][-2:] == ["首页标志2", "首页_底栏交叉确认"]
    fallback = startup["首页_底栏交叉确认"]
    assert fallback["recognition"] == "And"
    assert fallback["all_of"] == ["NavMainSupplyStation", "NavMainSortie"]
    assert fallback["action"] == "DoNothing" and not fallback.get("next")


def test_home_entry_retries_are_bounded():
    for filename, entries in {
        "通用-出击选择": ("出击", "出击-选择", "出击-重新执行"),
        "每日免费礼包": ("Shop",),
        "限时贸易": ("Shop1",),
    }.items():
        data = load(f"assets/resource/base/pipeline/{filename}.json")
        for entry in entries:
            assert 1 < data[entry]["max_hit"] <= 5, entry


if __name__ == "__main__":
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print("STARTUP_IDLE_OK (%d tests)" % len(tests))
