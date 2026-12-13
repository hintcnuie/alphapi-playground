# 01 打招呼：点阵滚字 + 幻彩灯
# 板上运行：python tools/alp.py run demos/01_hello.py
# 想开机自动跑：python tools/alp.py put demos/01_hello.py main.py

import time
import basic
import controlBoard
import actuator
from basic import DataStruct


def wait(ms):
    """等 ms 毫秒，期间不停给协处理器送心跳（Update），否则显示/放音会卡住。"""
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()


def scroll(text):
    """点阵滚动显示一串文字，一个字一个字滚过去。"""
    gen = controlBoard.showString(DataStruct(text))
    while True:
        try:
            next(gen)
        except StopIteration:
            return
        controlBoard.Update()


def run(seconds=30):
    actuator.InitNP(DataStruct('5'))
    words = ['HI', 'HELLO', '3-2', 'NICE']
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        for w in words:
            scroll(w)
            actuator.ShowRainbow()
            wait(400)
    controlBoard.clearPoints()


run()
