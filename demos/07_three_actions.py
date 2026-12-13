# 07 三种动作，说三句话（点阵同步滚字）
#
# 为什么不是按 A/B/C？
#   实测这块板子的 A/B/C 三个键被协处理器自己接管了（出厂 ht_main.py 里
#   getStatus('1')=放录音、getStatus('2')=录音），按键事件不会上报给跑我们代码的
#   ESP32，status_list 前九位和 pa/pb/pc_last_status 在按压时全是 0。
#   所以这里改用三个"身体动作"，小学生一学就会：
#     摇一摇   -> hello.dat  （HELLO）
#     挥挥手   -> friend.dat （FRIEND，红外被挡）
#     翻个面   -> great.dat  （GREAT，屏幕朝下）
#   如果哪天换到按键可用的固件，下面的 KEY_MAP 会自动生效。
#
# 前置：语音文件先在电脑上合成并上传
#   python tools/make_voice.py "你好，我是AlphaPi小板子" hello --voice boy_hero --upload
#   python tools/make_voice.py "我们做朋友吧" friend --voice girl_real --upload
#   python tools/make_voice.py "太棒啦" great --voice boy_hero --upload
# 运行：python tools/alp.py run demos/07_three_actions.py

import os
import time
import controlBoard
import sensor
from basic import DataStruct

RATE = 22050
HEAD = 46

# 动作 -> (点阵滚的字, 语音文件)
TRACKS = {
    'SHAKE': ('HELLO', 'hello.dat'),
    'WAVE': ('FRIEND', 'friend.dat'),
    'FLIP': ('GREAT', 'great.dat'),
}

# 兼容分支：万一固件把键事件上报了，'1'/'2'/'3' 当 A/B/C 用
KEY_MAP = {'1': 'SHAKE', '2': 'WAVE', '3': 'FLIP'}


def clip_ms(name):
    try:
        size = os.stat(name)[6]
    except OSError:
        print('缺语音文件:', name)
        return 0
    return int((size - HEAD) * 1000 / RATE) if size > HEAD else 0


def play_one(action):
    text, voice = TRACKS[action]
    ms = clip_ms(voice)
    if ms:
        controlBoard.play(voice)
    else:
        ms = 1200
    gen = controlBoard.showString(DataStruct(text))
    end = time.ticks_add(time.ticks_ms(), ms + 150)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        try:
            next(gen)
        except StopIteration:
            pass
        controlBoard.Update()


def ax(i):
    try:
        return controlBoard.GetAcceleration(i)
    except Exception:
        return controlBoard.GetAcceleration(DataStruct(str(i)))


def baseline(n=12):
    xs, ys, zs = [], [], []
    for _ in range(n):
        controlBoard.Update()
        xs.append(ax(0))
        ys.append(ax(1))
        zs.append(ax(2))
        time.sleep_ms(40)
    return sum(xs) // n, sum(ys) // n, sum(zs) // n


def key_hit():
    for code, action in KEY_MAP.items():
        try:
            if controlBoard.getStatus(DataStruct(code)):
                return action
        except Exception:
            pass
    return None


def run(seconds=60):
    bx, by, bz = baseline()
    print('基线', bx, by, bz)
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        controlBoard.Update()

        action = key_hit()
        if action:
            play_one(action)
            continue

        x, y, z = ax(0), ax(1), ax(2)

        # 翻个面：z 轴整个翻过去（相对基线反差很大）
        if z - bz > 900 or bz - z > 900:
            play_one('FLIP')
            bx, by, bz = baseline(6)
            continue

        # 摇一摇：三轴抖动加起来很大
        if abs(x - bx) + abs(y - by) + abs(z - bz) > 1100:
            play_one('SHAKE')
            bx, by, bz = baseline(6)
            continue

        # 挥挥手：红外被挡住
        try:
            if sensor.read_infrared_sensor(DataStruct('4')) == 1:
                play_one('WAVE')
                time.sleep_ms(800)
                bx, by, bz = baseline(6)
                continue
        except Exception:
            pass

    controlBoard.clearPoints()


run()
