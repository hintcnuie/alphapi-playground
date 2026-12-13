#!/usr/bin/env python3
"""重插 USB 后一键接管板子：抢 REPL → 把演示装成开机程序。

用法（先拔插 USB-C，插上后立刻运行）：
    python tools/deploy.py
    python tools/deploy.py demos/07_three_actions.py
"""
from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import serial  # noqa: E402

PORT = "/dev/cu.usbmodemAlphaPi2"


def grab(deadline=120.0):
    end = time.time() + deadline
    while time.time() < end:
        if not os.path.exists(PORT):
            time.sleep(0.3)
            continue
        try:
            s = serial.Serial(PORT, 115200, timeout=0.15)
        except Exception:
            time.sleep(0.4)
            continue
        buf = b""
        for _ in range(40):
            try:
                s.write(b"\x03")
                time.sleep(0.06)
                buf += s.read(200)
            except Exception:
                break
            if b">>>" in buf:
                return s
        s.close()
        time.sleep(0.4)
    return None


def paste(s, code, wait=1.5):
    s.write(b"\x05")
    time.sleep(0.05)
    for line in code.split("\n"):
        s.write(line.encode() + b"\r\n")
        time.sleep(0.015)
    s.write(b"\x04")
    time.sleep(wait)
    return s.read(4000)


def main() -> None:
    demo = sys.argv[1] if len(sys.argv) > 1 else "demos/07_three_actions.py"
    code = open(os.path.join(ROOT, demo), encoding="utf-8").read()

    print("等待板子…… 请现在拔插 USB-C")
    s = grab()
    if not s:
        sys.exit("没等到板子，重插一次再试")
    print("已抢到 REPL")

    paste(s, "f=open('main.py','w')\nf.write('pass')\nf.write(chr(10))\nf.close()\nprint('IDLE')")
    print("→ 先切成空转，避免开机演示抢跑")

    # 分块写演示脚本（USB-C 后面是 115200 的 UART，必须慢）
    payload = code.encode()
    import base64

    b64 = base64.b64encode(payload).decode()
    paste(s, "f=open('demo07.py','wb')\nprint('OPEN')", 0.8)
    for i in range(0, len(b64), 384):
        s.write(("f.write(__import__('ubinascii').a2b_base64('%s'))" % b64[i : i + 384]).encode() + b"\r")
        time.sleep(0.02)
    out = paste(s, "f.close()\nimport os\nprint('SZ', os.stat('demo07.py')[6])", 2.0)
    print(out[-200:])

    paste(s, "f=open('main.py','w')\nf.write('import demo07')\nf.write(chr(10))\nf.close()\nprint('READY')", 1.5)
    s.close()
    print("装好了：拔插一次 USB-C，板子就自己跑演示。")


if __name__ == "__main__":
    main()
