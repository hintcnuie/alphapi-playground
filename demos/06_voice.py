# 06 会说话的板子：播自己合成的中文语音，点阵同步滚字
#
# 前置：语音文件要先传到板子上（板载 .dat 就是 22050 Hz / 8 bit 单声道 WAV）
#   python tools/make_voice.py "你好，我是 AlphaPi 小板子" hello --upload
#   python tools/make_voice.py "我们做朋友吧" friend --upload
#   python tools/make_voice.py "太棒了" great --upload
# 然后：python tools/alp.py run demos/06_voice.py

import time
import basic
import controlBoard
from basic import DataStruct

# (点阵上滚的字, 板子里的语音文件)
LINES = [
    ('HELLO', 'hello.dat'),
    ('FRIEND', 'friend.dat'),
    ('GREAT', 'great.dat'),
]


def tick(ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()


def say_and_show(text, voice_file, ms=2600):
    """一边放语音，一边在点阵上滚字。语音是异步的，靠 Update 心跳推着走。"""
    controlBoard.play(voice_file)
    gen = controlBoard.showString(DataStruct(text))
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        try:
            next(gen)
        except StopIteration:
            pass
        controlBoard.Update()


def run(seconds=30):
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        for text, vf in LINES:
            say_and_show(text, vf)
            tick(300)
    controlBoard.clearPoints()


run()
