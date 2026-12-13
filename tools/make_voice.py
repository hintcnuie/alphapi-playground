#!/usr/bin/env python3
"""把一句话变成板子能播的语音文件（.dat 其实就是 WAV）。

两条合成路：
  1) 本机 TTS Gateway（默认）—— http://127.0.0.1:8080 ，真人童声（boy_hero / girl_real …）
  2) macOS `say`（离线兜底）—— --engine say

现场逆向结论：板载 `*.dat` 全是标准 RIFF/WAVE、PCM、**22050 Hz / 8 bit / 单声道**
（少数立体声）。所以只要把音频压成这个规格，起个 .dat 名字丢进板子，
`controlBoard.play('xxx.dat')` 就能念出来。

用法：
    python tools/make_voice.py "你好，我是 AlphaPi"  hello
    python tools/make_voice.py "太棒了！"  great --voice girl_real --upload
    python tools/make_voice.py "慢一点说"  slow --speed 0.85
    python tools/make_voice.py --list-voices
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request

RATE = 22050
GATEWAY = os.environ.get("TTS_GATEWAY", "http://127.0.0.1:8080")


# ---------------------------------------------------------------- 合成


def list_voices() -> None:
    try:
        with urllib.request.urlopen(GATEWAY + "/voices", timeout=5) as r:
            data = json.load(r)
    except Exception as exc:  # noqa: BLE001
        print(f"连不上 TTS Gateway（{GATEWAY}）：{exc}")
        return
    for v in data.get("voices", []):
        flag = "" if v.get("enabled", True) else "  [停用]"
        print(f"{v.get('id'):12s} {v.get('desc', '')}{flag}")


def synth_gateway(text: str, out_wav: str, voice: str, speed: float) -> None:
    body = json.dumps(
        {"text": text, "voice": voice, "speed": speed}, ensure_ascii=False
    ).encode()
    req = urllib.request.Request(
        GATEWAY + "/tts", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        audio = r.read()
    if not audio.startswith(b"RIFF"):
        raise RuntimeError(f"网关返回的不是 WAV：{audio[:40]!r}")
    with open(out_wav, "wb") as fh:
        fh.write(audio)


def synth_say(text: str, out_wav: str, voice: str, speed: float) -> None:
    if not shutil.which("say"):
        sys.exit("没有 say 命令（离线兜底只能在 macOS 上用）")
    subprocess.run(["say", "-v", voice, "-o", out_wav, "--data-format=LEF32@22050", text],
                   check=True)


# ---------------------------------------------------------------- 转码


def to_board_wav(src: str, dst: str) -> str:
    """转成 22050 Hz / 8 bit 无符号 / 单声道，并拼出厂同款 46 字节头。"""
    if not shutil.which("ffmpeg"):
        sys.exit("没有 ffmpeg，先 brew install ffmpeg")
    with tempfile.TemporaryDirectory() as tmp:
        pcm = os.path.join(tmp, "raw.pcm")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", src,
             "-ac", "1", "-ar", str(RATE), "-f", "u8", pcm],
            check=True,
        )
        data = open(pcm, "rb").read()
    if not data:
        sys.exit("转码得到空音频，检查一下合成结果")

    # 出厂文件头：fmt 块体长 0x12（16 字节标准 + 2 字节 cbSize），照抄最稳
    header = b"RIFF" + struct.pack("<I", 36 + 2 + len(data)) + b"WAVE"
    header += b"fmt " + struct.pack("<I", 0x12)
    header += struct.pack("<HHIIHH", 1, 1, RATE, RATE, 1, 8) + b"\x00\x00"
    header += b"data" + struct.pack("<I", len(data))
    with open(dst, "wb") as fh:
        fh.write(header + data)

    # 自检：文件长度必须和头里声明的完全一致（上一版就栽在这里）
    size = os.path.getsize(dst)
    expect = 46 + len(data)
    if size != expect:
        sys.exit(f"自检失败：文件 {size} 字节，头里声明 {expect} 字节")
    print(f"生成 {dst}（{size} 字节 ≈ {len(data) / RATE:.2f} 秒，22050Hz/8bit/单声道）")
    return dst


def synth(text: str, out_path: str, voice: str, speed: float, engine: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.wav")
        (synth_gateway if engine == "gateway" else synth_say)(text, raw, voice, speed)
        return to_board_wav(raw, out_path)


# ---------------------------------------------------------------- 主流程


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 AlphaPi 语音文件")
    ap.add_argument("text", nargs="?", help="要念的话")
    ap.add_argument("name", nargs="?", help="输出名（不带 .dat）")
    ap.add_argument("--engine", choices=["gateway", "say"], default="gateway",
                    help="默认走本机 TTS Gateway，say 作为离线兜底")
    ap.add_argument("--voice", default=None,
                    help="网关音色（boy_hero/girl_real/…）或 say 音色；默认按引擎取")
    ap.add_argument("--speed", type=float, default=1.0, help="语速，0.5~2.0")
    ap.add_argument("--upload", action="store_true", help="生成后传到板子并校验")
    ap.add_argument("--list-voices", action="store_true")
    args = ap.parse_args()

    if args.list_voices:
        list_voices()
        return
    if not args.text or not args.name:
        ap.error("需要 文字 和 名字 两个参数")

    voice = args.voice or ("boy_hero" if args.engine == "gateway" else "Tingting")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(root, "voice")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, args.name + ".dat")
    synth(args.text, out_path, voice, args.speed, args.engine)

    if args.upload:
        sys.path.insert(0, os.path.join(root, "tools"))
        from alp import Board

        b = Board()
        try:
            b.enter_repl()
            ok = b.put(out_path, args.name + ".dat")
            print("上传校验通过 ✔" if ok else "上传校验失败 ✘ 再跑一次")
        finally:
            b.close()


if __name__ == "__main__":
    main()
