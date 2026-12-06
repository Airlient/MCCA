#!/usr/bin/env python3
"""Run every self-contained offline regression test with the current Python."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    failed: list[str] = []
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    for test in tests:
        print(f"\n=== {test.name} ===", flush=True)
        result = subprocess.run([sys.executable, str(test)], cwd=ROOT, env=env)
        if result.returncode:
            failed.append(test.name)

    print(f"\nOffline tests: {len(tests) - len(failed)} passed, {len(failed)} failed")
    if failed:
        print("Failed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
