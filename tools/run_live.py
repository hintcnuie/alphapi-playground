#!/usr/bin/env python3
"""像 run 一样把脚本送进板子，但输出是实时的（边跑边打印）。

用法： python tools/run_live.py demos/07_three_actions.py 120
"""
from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from alp import Board  # noqa: E402


def main() -> None:
    path = sys.argv[1]
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    code = open(path, "r", encoding="utf-8").read()
    b = Board()
    b.enter_repl()
    b.run_code(code, 0.3)          # 先把代码送进去，不阻塞等待
    deadline = time.time() + seconds
    try:
        while time.time() < deadline:
            chunk = b.read_for(0.4)
            if chunk:
                sys.stdout.write(chunk)
                sys.stdout.flush()
    except KeyboardInterrupt:
        pass
    finally:
        b.close()


if __name__ == "__main__":
    main()
