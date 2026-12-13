# 07 三个动作，说三句话（点阵同步滚字）
#
# 这块板子上"读不到"的东西（都实测过，不用再试）：
#   * A/B/C 三个键：被协处理器私有化（出厂 ht_main.py 里 getStatus('1')=放录音、
#     getStatus('2')=录音），键事件不上报；GPIO10/1/3（含加上拉）恒为 0，
#     status_list 前九位、pa/pb/pc_last_status 按压时也都不变。
#   * 红外"挥手"：read_infrared_sensor 六个口，只有 2/6 恒为 1（空口上拉），
#     出厂代码用的 4 号口恒为 0，手掌捂住也不变。
#   * sensor.Update()：会把加速度计总线搞崩（OSError ENODEV），千万别调。
#   * Update() 别超过约 200 Hz：协处理器队列会溢出，连串口都不应答（只能拔插 USB 恢复）。
#
# 三个动作：
#   摇一摇        -> hello.dat  （HELLO，小男声：你好，我是AlphaPi小板子）
#   倾斜（停一下） -> friend.dat （FRIEND，小女孩：我们做朋友吧）
#   翻个面        -> flip.dat   （FLIP：我翻了个身）
#
# 判定思路：
#   摇 = 300 毫秒内出现很多次"大幅跳动"（看变化率，不看姿态）
#   倾斜/翻面 = 停稳 120 毫秒后的重力方向（屏幕朝下 z 变正、侧倾 x/y 变大）
#   两者互不抢：慢慢翻只有一两下大变化，够不到 8 次。

import os
import time
import controlBoard
from basic import DataStruct

RATE = 22050
HEAD = 46

SHAKE_MAG_HI = 1150   # 合加速度超过这个 = 被甩起来了（静止时约 875~950）
SHAKE_MAG_LO = 550    # 合加速度掉到这么低 = 手里失重感（摇到顶那一下）
POSE_STILL = 120      # 相邻采样变化小于这个算"停稳"
POSE_HOLD = 120       # 停稳持续多久就认这个姿态（毫秒）

TRACKS = {
    'SHAKE': ('HELLO', 'hello.dat'),
    'TILT': ('FRIEND', 'friend.dat'),
    'FLIP': ('FLIP', 'flip.dat'),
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
    try:
        controlBoard.stopPlay()      # 每段播完立刻收尾，别让协处理器挂着半截任务
    except Exception:
        pass


def accel():
    """读 Update() 刷新好的加速度缓存（本地变量，快）：x, y, z, 合量。"""
    controlBoard.Update()
    sl = controlBoard.status_list
    return sl[9], sl[10], sl[11], sl[12]


def pose_of(x, y, z):
    """按重力方向判断姿态：屏幕朝下 / 侧倾 / 正立（约 875 ≈ 1g）。"""
    if z > 600:
        return 'FLIP'
    if abs(x) > 420 or abs(y) > 420:
        return 'TILT'
    return 'UP'


def key_hit():
    for code, action in KEY_MAP.items():
        try:
            if controlBoard.getStatus(DataStruct(code)):
                return action
        except Exception:
            pass
    return None


def run(seconds=150):
    px, py, pz, pmag = accel()
    now = time.ticks_ms()
    still_since = now
    last_pose = pose_of(px, py, pz)      # 以启动时的姿态为起点，开局不乱叫
    peak_mag = pmag
    peak_step = 0
    moving = 0
    print('基线', px, py, pz, last_pose)
    end = time.ticks_add(now, seconds * 1000)

    while time.ticks_diff(end, time.ticks_ms()) > 0:
        time.sleep_ms(8)                 # 限速：协处理器扛得住，也够灵敏
        now = time.ticks_ms()
        x, y, z, mag = accel()
        step = abs(x - px) + abs(y - py) + abs(z - pz)
        px, py, pz = x, y, z
        if mag > peak_mag:
            peak_mag = mag
        if step > peak_step:
            peak_step = step

        # 1) 摇一摇：看"合加速度"有没有被甩出重力范围（倾斜/翻面只是换方向，合量不变）
        if mag > SHAKE_MAG_HI or mag < SHAKE_MAG_LO:
            moving += 1
        else:
            moving = 0
        if moving >= 2:
            moving = 0
            play_one('SHAKE')
            time.sleep_ms(350)
            px, py, pz, pmag = accel()
            still_since = time.ticks_ms()
            continue

        # 2) 倾斜 / 翻面：看停稳之后的姿态
        if step < POSE_STILL:
            if time.ticks_diff(now, still_since) > POSE_HOLD:
                p = pose_of(x, y, z)
                if p != last_pose:
                    print('POSE', p, x, y, z)
                    last_pose = p
                    if p != 'UP':
                        play_one(p)
                        time.sleep_ms(350)
                        px, py, pz, pmag = accel()
                        still_since = time.ticks_ms()
                        continue
        else:
            still_since = now

    print('最大合量', peak_mag, '最大单步', peak_step)
    try:
        controlBoard.stopPlay()      # 收尾：别把半截播放任务留给协处理器（会让它锁死）
    except Exception:
        pass
    controlBoard.clearPoints()


run()
