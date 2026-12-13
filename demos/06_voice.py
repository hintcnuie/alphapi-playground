# 06 会说话的板子：播自己合成的中文语音（本机 TTS Gateway 童声），点阵同步滚字
#
# 第一步：在家里的电脑上合成语音（默认走本机 TTS Gateway，真人童声）
#   python tools/make_voice.py "你好，我是AlphaPi小板子" hello --voice boy_hero --upload
#   python tools/make_voice.py "我们做朋友吧" friend --voice girl_real --upload
#   python tools/make_voice.py "太棒啦" great --voice boy_hero --upload
# 第二步：python tools/alp.py run demos/06_voice.py
#
# 板载 .dat 就是 WAV：22050 Hz / 8 bit 单声道 / 文件头 46 字节
# 所以时长 = (文件大小 - 46) / 22050 秒，用它来对齐滚字时间。

import os
import time
import controlBoard
from basic import DataStruct

RATE = 22050
HEAD = 46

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


def clip_ms(name):
    try:
        size = os.stat(name)[6]
    except OSError:
        print('缺语音文件:', name, '-> 先用 make_voice.py --upload 传上去')
        return 0
    if size <= HEAD:
        print('语音文件是空的:', name, '-> 重传一次')
        return 0
    return int((size - HEAD) * 1000 / RATE)


def say_and_show(text, voice_file):
    """一边放语音，一边在点阵上滚字；语音是异步的，靠 Update 心跳推着走。"""
    ms = clip_ms(voice_file)
    if ms:
        controlBoard.play(voice_file)
    else:
        ms = 1200
    gen = controlBoard.showString(DataStruct(text))
    end = time.ticks_add(time.ticks_ms(), ms + 200)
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
