"""Agent modules must stay importable without connecting to native AgentServer."""

from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"


def test_native_registration_is_centralized_in_main():
    decorated = []
    for path in AGENT.glob("*.py"):
        if path.name == "main.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if "AgentServer.custom_" in ast.unparse(decorator):
                    decorated.append(f"{path.name}:{node.name}")
    assert not decorated, decorated

    source = (AGENT / "main.py").read_text(encoding="utf-8-sig")
    for registration in (
        'custom_recognition("alien_shop_item")',
        'custom_action("取下一单")',
        'custom_action("arena_atomic")',
        'custom_action("weekly_run_count")',
    ):
        assert registration in source


if __name__ == "__main__":
    tests = [value for name, value in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print(f"AGENT_REGISTRATION_OK ({len(tests)} tests)")
