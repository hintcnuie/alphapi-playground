#!/usr/bin/env python3
"""板子卡住（串口读回 0 字节 / 只听不看）时的急救：抢 REPL 并把开机程序换成空转。

用法：先拔插一次 USB-C，插上后立刻运行
    python tools/recover.py
"""
from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from alp import Board  # noqa: E402


def main() -> None:
    b = Board()
    try:
        out = ""
        for _ in range(40):                 # 密集 Ctrl-C，尽量抢在开机演示跑起来之前
            b.write(b"\x03")
            time.sleep(0.08)
            out = b.read_for(0.12)
            if ">>>" in out:
                break
        if ">>>" not in out:
            print("没抢到 REPL，最后收到：", out[-200:])
            print("再拔插一次，插上后马上重跑本脚本。")
            return
        print("抢到 REPL")
        b.run_code(
            "f=open('main.py','w')\nf.write('pass')\nf.write(chr(10))\nf.close()\n"
            "import os\n"
            "try:\n    os.remove('demo07.py')\nexcept OSError:\n    pass\n"
            "print('SAFE ok')",
            2.0,
        )
        print("已换成空转开机程序（main.py = pass），演示脚本已删除。")
        print("要再装演示： python tools/install_demo.py")
    finally:
        b.close()


if __name__ == "__main__":
    main()
