# 02 摇一摇骰子：拿起板子晃一晃，点阵跳出 1~6，还带音效
# 原理：三轴加速度计（软 I2C，SCL=7 / SDA=6，地址 0x??）测到突变 => 掷一次骰子

import time
import math
import random
import basic
import controlBoard
from basic import DataStruct


def accel():
    return (controlBoard.GetAcceleration(0),
            controlBoard.GetAcceleration(1),
            controlBoard.GetAcceleration(2))


def norm(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def tick(ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()


def scroll(text, ms_budget=2500):
    gen = controlBoard.showString(DataStruct(text))
    end = time.ticks_add(time.ticks_ms(), ms_budget)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        try:
            next(gen)
        except StopIteration:
            return
        controlBoard.Update()


def run(seconds=60):
    # 先量一下静止基线，摇动时用相对变化判断，避免受摆放方向影响
    base = norm(accel())
    print('baseline', base)
    tick(300)
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()
        if abs(norm(accel()) - base) > 300:      # 阈值，太灵敏就调大
            n = random.randint(1, 6)
            print('roll', n)
            controlBoard.play('right.dat')
            scroll(str(n), 1200)
            tick(800)                            # 冷却，防止连摇
    controlBoard.clearPoints()


run()
