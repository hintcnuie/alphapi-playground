#!/usr/bin/env python3
"""把一句话变成板子能播的语音文件（.dat 其实就是 WAV）。

现场逆向结论：板载 `*.dat` 全是标准 RIFF/WAVE、PCM、**22050 Hz / 8 bit / 单声道**
（少数立体声），玩完的语音包也是同一套格式。所以只要把音频压成这个规格，
起个 .dat 名字丢进板子，`controlBoard.play('xxx.dat')` 就能念出来。

用法：
    python tools/make_voice.py "你好，我是 AlphaPi"  hello
    python tools/make_voice.py "太棒了！"  great --voice Flo --upload
    python tools/make_voice.py --list-voices
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

RATE = 22050


def list_voices() -> None:
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "zh_CN" in line or "zh-CN" in line:
            print(line.strip())


def synth(text: str, out_path: str, voice: str = "Tingting") -> str:
    if not shutil.which("say"):
        sys.exit("没有 say 命令（这个脚本要在 macOS 上跑）")
    if not shutil.which("ffmpeg"):
        sys.exit("没有 ffmpeg，先 brew install ffmpeg")

    with tempfile.TemporaryDirectory() as tmp:
        aiff = os.path.join(tmp, "raw.aiff")
        pcm = os.path.join(tmp, "raw.pcm")
        subprocess.run(["say", "-v", voice, "-o", aiff, text], check=True)
        # 先要裸 PCM：单声道 / 22050 Hz / 8 bit 无符号
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", aiff,
                "-ac", "1", "-ar", str(RATE),
                "-f", "u8", pcm,
            ],
            check=True,
        )
        body = open(pcm, "rb").read()

    # 再手工拼出厂同款 WAV 头：fmt 块体长 0x12（16 字节标准 + 2 字节 cbSize），
    # 出厂文件都是这个怪长度，照抄最稳，避免协处理器解析器挑食。
    import struct

    data_len = len(body)
    header = b"RIFF" + struct.pack("<I", 36 + 2 + data_len) + b"WAVE"
    header += b"fmt " + struct.pack("<I", 0x12)
    header += struct.pack("<HHIIHH", 1, 1, RATE, RATE, 1, 8) + b"\x00\x00"
    header += b"data" + struct.pack("<I", data_len)
    with open(out_path, "wb") as fh:
        fh.write(header + body)
    size = os.path.getsize(out_path)
    print(f"生成 {out_path}（{size} 字节 ≈ {size / RATE:.1f} 秒）")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 AlphaPi 语音文件")
    ap.add_argument("text", nargs="?", help="要念的话")
    ap.add_argument("name", nargs="?", help="输出名（不带 .dat）")
    ap.add_argument("--voice", default="Tingting", help="say 的音色，默认 Tingting")
    ap.add_argument("--upload", action="store_true", help="生成后直接传到板子")
    ap.add_argument("--list-voices", action="store_true")
    args = ap.parse_args()

    if args.list_voices:
        list_voices()
        return
    if not args.text or not args.name:
        ap.error("需要 文字 和 名字 两个参数")

    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "voice")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, args.name + ".dat")
    synth(args.text, out_path, args.voice)

    if args.upload:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from alp import Board

        b = Board()
        try:
            b.enter_repl()
            b.put(out_path, args.name + ".dat")
        finally:
            b.close()


if __name__ == "__main__":
    main()
