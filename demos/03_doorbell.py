# 03 门铃：手在板子前面挥一下（红外传感器），点阵滚字 + 播报
# 用到的就是出厂程序里的红外逻辑：sensor.read_infrared_sensor 返回 1 表示被遮挡

import time
import basic
import controlBoard
import sensor
from basic import DataStruct


def tick(ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()


def scroll(text):
    gen = controlBoard.showString(DataStruct(text))
    while True:
        try:
            next(gen)
        except StopIteration:
            return
        controlBoard.Update()


def run(seconds=60):
    print('doorbell ready')
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()
        if sensor.read_infrared_sensor(DataStruct('4')) == 1:
            print('trigger')
            controlBoard.play('msg.dat')
            scroll('HELLO')
            scroll('WELCOME')
            tick(1500)      # 冷却
    controlBoard.clearPoints()


run()
