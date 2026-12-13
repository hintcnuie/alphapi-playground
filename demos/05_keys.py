# 05 按键抽查：按 A / B / C，点阵上会显示按下的键名
# 顺带验证按键映射：controlBoard.getStatus('1'|'2'|'3') 是否对应 A/B/C

import time
import basic
import controlBoard
from basic import DataStruct

NAMES = {1: 'A', 2: 'B', 3: 'C'}


def scroll(text):
    gen = controlBoard.showString(DataStruct(text))
    while True:
        try:
            next(gen)
        except StopIteration:
            return
        controlBoard.Update()


def run(seconds=60):
    print('press A / B / C ...')
    last = ''
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()
        pressed = ''.join(NAMES[i] for i in (1, 2, 3)
                          if controlBoard.getStatus(DataStruct(str(i))))
        if pressed != last:
            print('keys ->', pressed or '(none)')
            if pressed:
                controlBoard.play('du.dat')
                scroll(pressed)
            last = pressed
    controlBoard.clearPoints()


run()
