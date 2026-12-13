# 04 魔法水晶：把板子倾斜，幻彩灯整体变颜色，点阵显示当前"倾角等级"
# 重心靠哪边，灯就往哪个颜色走；适合讲"加速度计怎么知道方向"

import time
import math
import basic
import controlBoard
import actuator
from basic import DataStruct


def accel():
    return (controlBoard.GetAcceleration(0),
            controlBoard.GetAcceleration(1),
            controlBoard.GetAcceleration(2))


def colors(rgb):
    r = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    b = rgb & 0xFF
    n = len(actuator.np.buf) // 3
    for i in range(n):
        actuator.setPixelColor(i, DataStruct((r << 16) | (g << 8) | b))
    actuator.NP_write()


def run(seconds=60):
    actuator.InitNP(DataStruct('5'))
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    last = None
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        x, y, z = accel()
        # 把 -1g..+1g 的倾角映射成 0..255 的两个通道：左倾偏红、右倾偏蓝
        red = max(0, min(255, int((x + 1000) * 255 // 2000)))
        blue = 255 - red
        colors((red << 16) | blue)
        level = int(math.sqrt(x * x + y * y) / 200)     # 0..5 的粗略等级
        if level != last:
            controlBoard.clearPoints()
            controlBoard.showString(DataStruct(str(min(level, 9))))
            last = level
        controlBoard.Update()
    controlBoard.clearPoints()


run()
