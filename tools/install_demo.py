#!/usr/bin/env python3
"""把演示脚本装进板子，让它插上电就自己跑（不依赖电脑）。

用法：
    python tools/install_demo.py                    # 装 demos/07_three_actions.py
    python tools/install_demo.py demos/01_hello.py  # 装别的演示
    python tools/install_demo.py --restore          # 还原成核桃出厂程序

原理：板子上电先跑 boot.py（检查 testok、按键检测），再跑 main.py。
出厂 main.py 只有两行：`import ht_main` + `ht_main.start()`。
我们把它换成 `import demo07`，演示就成开机程序了。
出厂 main.py 早就在仓库的 board_original/ 里，随时能还原。
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from alp import Board  # noqa: E402

MAIN_STUB = """import demo07

demo07.run()
"""


def install(demo_rel: str = "demos/07_three_actions.py") -> None:
    demo = os.path.join(ROOT, demo_rel)
    if not os.path.exists(demo):
        sys.exit(f"找不到 {demo}")

    b = Board()
    try:
        b.enter_repl()
        if 'ALIVE' not in b.exec_line("print('ALIVE')", 1.5):
            sys.exit(
                "板子没应答：多半是开机演示正在跑（或已锁死）。\n"
                "第一次装/板子在跑演示时，请改成：\n"
                "  1) 拔插 USB-C\n"
                "  2) 立刻运行 python tools/deploy.py（它会抢 REPL 并一步装好）"
            )
        if not b.put(demo, "demo07.py"):
            sys.exit("演示脚本上传校验失败")
        # main.py 只有几行，直接用写文件的方式，省得 base64
        b.run_code("f=open('main.py','w')\nf.write('import demo07\\n')\nf.close()\nprint('main ok')", 1.5)
        got = b.remote_sum("main.py")
        print("main.py 已替换为 →", got)
        print("现在拔插一次 USB（或断电重上电），板子就会自己跑演示。")
        print("想变回核桃出厂程序： python tools/install_demo.py --restore")
    finally:
        b.close()


def restore() -> None:
    main_py = os.path.join(ROOT, "board_original", "main.py")
    if not os.path.exists(main_py):
        sys.exit("仓库里没有 board_original/main.py，无法还原")
    b = Board()
    try:
        b.enter_repl()
        if 'ALIVE' not in b.exec_line("print('ALIVE')", 1.5):
            sys.exit("板子没应答，先拔插 USB-C，再运行 python tools/recover.py 抢救")
        if not b.put(main_py, "main.py"):
            sys.exit("出厂 main.py 回写失败")
        b.run_code(
            "import os\ntry:\n    os.remove('demo07.py')\n    print('demo07 removed')\n"
            "except OSError:\n    print('no demo07')",
            1.5,
        )
        print("已还原成出厂程序，拔插 USB 后生效。")
    finally:
        b.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="把演示装成板子的开机程序")
    ap.add_argument("demo", nargs="?", default="demos/07_three_actions.py")
    ap.add_argument("--restore", action="store_true", help="还原核桃出厂程序")
    args = ap.parse_args()
    restore() if args.restore else install(args.demo)


if __name__ == "__main__":
    main()
