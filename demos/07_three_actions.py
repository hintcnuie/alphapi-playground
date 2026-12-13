# 07 三个动作，说三句话（点阵同步滚字）
#
# 这块板子上"读不到"的东西（都实测过，不用再试）：
#   * A/B/C 三个键：被协处理器私有化（出厂 ht_main.py 里 getStatus('1')=放录音、
#     getStatus('2')=录音），键事件不上报；GPIO10/1/3（含加上拉）恒为 0，
#     status_list 前九位、pa/pb/pc_last_status 按压时也都不变。
#   * 红外"挥手"：read_infrared_sensor 六个口，只有 2/6 恒为 1（空口上拉），
#     出厂代码用的 4 号口恒为 0，手掌捂住也不变；ADC 1/2 号脚读数与遮挡无关。
#   * sensor.Update()：会把加速度计总线搞崩（OSError ENODEV），千万别调。
#
# 所以换成三个"体感动作"，小学生一学就会：
#   摇一摇      -> hello.dat  （HELLO）
#   倾斜（保持） -> friend.dat （FRIEND）
#   翻个面      -> great.dat  （GREAT，屏幕朝下）
#
# 灵敏度关键：加速度别用 GetAcceleration()（一轴一次走串口，太慢，峰值会被漏掉），
# 直接读 controlBoard.status_list[9:12]——Update() 已刷新好的 x/y/z 缓存，接近 200 Hz。
#
# 前置：语音文件先在电脑上合成并上传
#   python tools/make_voice.py "你好，我是AlphaPi小板子" hello --voice boy_hero --upload
#   python tools/make_voice.py "我们做朋友吧" friend --voice girl_real --upload
#   python tools/make_voice.py "太棒啦" great --voice boy_hero --upload
# 运行：python tools/alp.py run demos/07_three_actions.py

import os
import time
import controlBoard
from basic import DataStruct

RATE = 22050
HEAD = 46

SHAKE_STEP = 600      # 摇一摇：一次采样的三轴变化量（调大更迟钝）

TRACKS = {
    'SHAKE': ('HELLO', 'hello.dat'),
    'TILT': ('FRIEND', 'friend.dat'),
    'FLIP': ('GREAT', 'great.dat'),
}
KEY_MAP = {'1': 'SHAKE', '2': 'TILT', '3': 'FLIP'}   # 兼容分支，本固件不生效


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
    print('TRIG', action, text)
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


def accel():
    """读 Update() 刷新好的加速度缓存（本地变量，快）。"""
    controlBoard.Update()
    sl = controlBoard.status_list
    return sl[9], sl[10], sl[11]


def baseline(n=10):
    xs = ys = zs = 0
    for _ in range(n):
        x, y, z = accel()
        xs += x
        ys += y
        zs += z
        time.sleep_ms(20)
    return xs // n, ys // n, zs // n


def key_hit():
    for code, action in KEY_MAP.items():
        try:
            if controlBoard.getStatus(DataStruct(code)):
                return action
        except Exception:
            pass
    return None


def pose_of(x, y, z):
    """按重力方向判断姿态：屏幕朝下 / 侧倾 / 正立（约 875 ≈ 1g）。"""
    if z > 600:
        return 'FLIP'
    if abs(x) > 420 or abs(y) > 420:
        return 'TILT'
    return 'UP'


def run(seconds=150):
    px, py, pz = accel()
    still_since = time.ticks_ms()
    last_pose = pose_of(px, py, pz)      # 以启动时的姿态为起点，开局不乱叫
    moving = 0
    print('基线', px, py, pz, last_pose)
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        x, y, z = accel()
        step = abs(x - px) + abs(y - py) + abs(z - pz)
        px, py, pz = x, y, z

        # 1) 摇一摇：看"变化有多快"，要连续两拍大幅抖动，慢慢翻转够不着
        if step > 600:
            moving += 1
        else:
            moving = 0
        if moving >= 2:
            play_one('SHAKE')
            moving = 0
            px, py, pz = accel()
            still_since = time.ticks_ms()
            continue

        # 2) 倾斜 / 翻面：看"停稳之后的姿态"，静止保持一会儿才算数
        if step < 90:
            if time.ticks_diff(time.ticks_ms(), still_since) > 300:
                p = pose_of(x, y, z)
                if p != last_pose:
                    print('POSE', p, x, y, z)
                    last_pose = p
                    if p != 'UP':
                        play_one(p)
                        px, py, pz = accel()
                        still_since = time.ticks_ms()
                        continue
        else:
            still_since = time.ticks_ms()

    controlBoard.clearPoints()


run()
