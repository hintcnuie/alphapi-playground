#!/usr/bin/env python3
"""AlphaPi 上板工具（替代 mpremote，本板固件不兼容 mpremote 的 raw REPL）。

用法：
    python tools/alp.py ls
    python tools/alp.py run demos/01_hello.py
    python tools/alp.py put demos/01_hello.py
    python tools/alp.py reset
    python tools/alp.py repl            # 直接进交互（Ctrl-] 退出）

原理：板子跑的是核桃定制 MicroPython 固件，main.py 会在开机后立刻进入
`ht_main.start()` 的主循环，占住 UART；mpremote 需要 raw REPL（Ctrl-A），
会把这套固件打崩（Guru Meditation）。所以这里只用普通 REPL：Ctrl-C 打断，
然后用 `exec(<多行源码>)` 送代码，用 base64 分块上传文件。
"""
from __future__ import annotations

import argparse
import base64
import glob
import os
import select
import sys
import termios
import time


BAUD = 115200


def find_port() -> str:
    ports = sorted(glob.glob("/dev/cu.usbmodemAlphaPi*"))
    if not ports:
        sys.exit("找不到 AlphaPi 串口（/dev/cu.usbmodemAlphaPi*），检查 USB-C 是否插好")
    return ports[0]


class Board:
    def __init__(self, port: str | None = None):
        self.port = port or find_port()
        self.fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = 0                      # iflag
        attrs[1] = 0                      # oflag
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[3] = 0                      # lflag（关回显，避免把输入读回来）
        attrs[4] = termios.B115200
        attrs[5] = termios.B115200
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)

    # ---------- 底层读写 ----------
    def read_for(self, seconds: float) -> str:
        buf = b""
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if r:
                try:
                    buf += os.read(self.fd, 65536)
                except BlockingIOError:
                    pass
        return buf.decode("utf-8", "replace")

    def write(self, data: bytes):
        os.write(self.fd, data)

    def write_paced(self, data: bytes, chunk: int = 32, delay: float = 0.012):
        """节流发送 + 顺手把回声读走。

        主板上的 USB-CDC 是协处理器做的桥，真正到 ESP32 的是一路 115200 的 UART，
        一次灌几 KB 必然丢字节（丢了就把固件打崩）。所以：小块发送、块间留空、
        同时把终端回声读掉，避免桥的两头互相堵。
        """
        import errno as _errno

        for i in range(0, len(data), chunk):
            try:
                os.write(self.fd, data[i : i + chunk])
            except OSError as e:
                if e.errno not in (_errno.EAGAIN, _errno.EWOULDBLOCK):
                    raise
            time.sleep(delay)
            # 丢弃回声，防止缓冲区堆死
            while True:
                r, _, _ = select.select([self.fd], [], [], 0)
                if not r:
                    break
                try:
                    os.read(self.fd, 4096)
                except BlockingIOError:
                    break

    # ---------- 会话控制 ----------
    def enter_repl(self):
        """Ctrl-C 打断 ht_main 主循环，回到 >>> 提示符。"""
        for _ in range(3):
            self.write(b"\x03")
            time.sleep(0.15)
        return self.read_for(0.6)

    def reset(self):
        self.write(b"\x04")          # Ctrl-D：软重启，回到 main.py
        return self.read_for(2.5)

    # ---------- 执行代码 ----------
    def run_code(self, code: str, wait: float = 1.5) -> str:
        """粘贴模式（Ctrl-E ... Ctrl-D）整段执行，比 exec(长字符串) 稳得多。"""
        self.write_paced(b"\x05")              # 进入粘贴模式
        time.sleep(0.05)
        self.write_paced(code.encode() + b"\r\n")
        time.sleep(0.05)
        self.write(b"\x04")                     # 结束并执行
        return self.read_for(wait)

    def exec_line(self, line: str, wait: float = 0.8) -> str:
        self.write_paced(line.encode() + b"\r")
        return self.read_for(wait)

    # ---------- 文件操作 ----------
    def ls(self) -> str:
        return self.exec_line(
            "import os;print([(n,os.stat(n)[6]) for n in sorted(os.listdir())])", 1.5
        )

    def remote_sum(self, remote: str) -> tuple[int, int] | None:
        """板上算文件字节数 + 校验和（sum of bytes），用来证明真的写全了。"""
        import re

        code = (
            "f=open(%r,'rb')\n"
            "n=0\n"
            "s=0\n"
            "while True:\n"
            "    b=f.read(4096)\n"
            "    if not b: break\n"
            "    n+=len(b)\n"
            "    s=(s+sum(b))&0xffffffff\n"
            "f.close()\n"
            "print('CHK',n,s)" % remote
        )
        resp = self.run_code(code, 2.0)
        m = re.search(r"CHK (\d+) (\d+)", resp)
        return (int(m.group(1)), int(m.group(2))) if m else None

    def put(
        self,
        local: str,
        remote: str | None = None,
        chunk: int = 384,
        attempts: int = 3,
    ) -> bool:
        """分块写入板上文件，写完必须校验字节数与校验和（不校验就会静默写空）。"""
        remote = remote or os.path.basename(local)
        raw = open(local, "rb").read()
        expect = (len(raw), sum(raw) & 0xFFFFFFFF)
        b64 = base64.b64encode(raw).decode()
        for attempt in range(1, attempts + 1):
            self.run_code(f"f=open({remote!r},'wb')", 0.6)
            for i in range(0, len(b64), chunk):
                part = b64[i : i + chunk]
                self.exec_line(
                    f"f.write(__import__('ubinascii').a2b_base64('{part}'))", 0.35
                )
            self.run_code("f.close()\nprint('closed')", 1.0)
            got = self.remote_sum(remote)
            if got == expect:
                print(f"put {remote}: {expect[0]} 字节，校验通过")
                return True
            print(f"put {remote}: 第 {attempt} 次校验不符（板上 {got}，应为 {expect}），重传")
        return False

    def get(self, remote: str, local: str) -> None:
        """按 512 字节分块 base64 取回。"""
        import re

        size = 0
        out = b""
        self.run_code(f"f=open({remote!r},'rb')", 0.6)
        while True:
            resp = self.run_code(
                "print('CHUNK', __import__('ubinascii').b2a_base64(f.read(384)).strip().decode())",
                1.2,
            )
            m = re.search(r"CHUNK ([A-Za-z0-9+/=]*)", resp)
            blob = m.group(1) if m else ""
            if not blob:
                break
            data = base64.b64decode(blob)
            out += data
            size += len(data)
            if len(data) < 384:
                break
        self.run_code("f.close()", 0.4)
        with open(local, "wb") as fh:
            fh.write(out)
        print(f"get {remote} -> {local} ({size} bytes)")

    def run_file(self, local: str, wait: float = 2.0) -> str:
        code = open(local, "r", encoding="utf-8").read()
        return self.run_code(code, wait)

    def close(self):
        os.close(self.fd)


def main() -> None:
    ap = argparse.ArgumentParser(description="AlphaPi 上板工具")
    ap.add_argument("cmd", choices=["ls", "run", "put", "get", "reset", "repl"])
    ap.add_argument("arg1", nargs="?")
    ap.add_argument("arg2", nargs="?")
    ap.add_argument("--wait", type=float, default=3.0, help="run 之后读多少秒输出")
    ap.add_argument("--port")
    args = ap.parse_args()

    if args.cmd == "repl":
        port = args.port or find_port()
        os.system(f"python -m serial.tools.miniterm {port} 115200")
        return

    b = Board(args.port)
    try:
        b.enter_repl()
        if args.cmd == "ls":
            print(b.ls())
        elif args.cmd == "run":
            print(b.run_file(args.arg1, wait=args.wait))
        elif args.cmd == "put":
            b.put(args.arg1, args.arg2)
        elif args.cmd == "get":
            b.get(args.arg1, args.arg2)
        elif args.cmd == "reset":
            b.reset()
            print("已软重启，板子回到 main.py 的程序")
    finally:
        b.close()


if __name__ == "__main__":
    main()
