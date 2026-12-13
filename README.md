# alphapi-playground

核桃编程 AlphaPi（板内自报 `HW_NAME: ZERO`，ESP32-C3 + MicroPython 1.19.1）的**摸黑开发**记录。

这块板子是早先核桃编程课程附赠的 STEM 教学硬件，现在已经不在课程里用。仓库里放三样东西：

1. 现场探到的硬件/固件事实（`docs/`），
2. 一套能用的上板工具（`tools/alp.py`，因为 mpremote 在这套固件上用不了），
3. 几个给小学生看的小演示（`demos/`）。

## 硬件一眼看

| 项目 | 值 |
| --- | --- |
| 主控 | ESP32-C3（RISC-V，160 MHz，4 MB Flash，Wi-Fi + BLE 5） |
| 运行环境 | MicroPython 1.19.1（2023-07-18 构建） |
| USB | VID `0x2F4E` / 产品名 `AlphaPi`，背后是协处理器桥接（CDC + HID），串口 `/dev/cu.usbmodemAlphaPi2` |
| 板载外设 | 5×5 点阵、14 颗幻彩灯、喇叭 + 麦克风、三轴加速度计、A/B/C 按键、红外遮挡传感器 |
| 协处理器 | 走 UART1（GPIO8/9，460800），负责放音、录音、点阵 |

细节、引脚、API 速查、分区表都在 [`docs/01-设备探查报告.md`](docs/01-设备探查报告.md)；
从"什么是单片机"一路讲到 07 演示怎么跑起来（小学生可读），看 [`docs/02-小学生的上板说明书.md`](docs/02-小学生的上板说明书.md)；只想查 `alp.py` 的命令，直接看第 5 节；
**所有踩过的坑（现象→真因→解法）整理在 [`docs/03-调试踩坑记录.md`](docs/03-调试踩坑记录.md)**，
对应的 GitHub Issue 见 [Issues](https://github.com/hintcnuie/alphapi-playground/issues)。

## 开发规范（本仓库的硬规矩）

1. **所有代码只放在本目录**（`~/Documents-Local/dev/alphapi-playground/`），不往系统目录、别的项目里散落文件。
2. **Python 一律用独立 conda 环境 `alphapi`**，不装进 base，也不复用其它项目的环境：

   ```bash
   conda env create -f env/environment.yml      # 或 conda create -n alphapi python=3.11
   conda activate alphapi
   ```

   环境里只放"和板子通信"的主机侧工具（esptool / pyserial）；板子上的 MicroPython 代码不依赖任何 pip 包。
3. **先备份，再动手**。任何写 flash、改 `main.py`、动文件系统的操作之前，确认 `backup/` 里的整片镜像还在（见下节）。
4. **改板子要可回退**。演示脚本用 `alp.py run` 跑，不覆盖固件自带程序；确实要开机自启时，
   把脚本 put 成 `main.py`，并用 `board_original/main.py` 还原。
5. **串口通信必须节流**。协处理器桥只跑 115200，一次灌几 KB 会丢字节并把固件打崩，
   `tools/alp.py` 已经按 32 字节 / 12 ms 分块，别绕过它直接灌。

## 上板工具

```bash
conda activate alphapi

python tools/alp.py ls                  # 列板载文件
python tools/alp.py run demos/01_hello.py   # 直接跑，Ctrl-C 退出
python tools/alp.py put demos/02_dice.py    # 传到板上
python tools/alp.py get main.py board_original/main.py
python tools/alp.py reset               # 软重启，回到出厂程序
```

`alp.py` 的做法：Ctrl-C 打断 `ht_main` 主循环 → 用粘贴模式（Ctrl-E/Ctrl-D）整段送代码 →
执行完停在 `>>>`。不覆盖板上任何文件。

## 演示清单

| 文件 | 玩什么 | 用到的能力 |
| --- | --- | --- |
| `demos/01_hello.py` | 点阵滚动显示 HI / HELLO，配幻彩灯 | `showString` + `ShowRainbow` |
| `demos/02_dice.py` | 拿起板子摇一摇，点阵跳出 1~6 并配音效 | 加速度计阈值检测 |
| `demos/03_doorbell.py` | 手在板前挥一下，滚字 HELLO/WELCOME 并播报 | 红外传感器 |
| `demos/04_tilt.py` | 倾斜板子，幻彩灯整体变色 + 点阵显示倾角等级 | 加速度计 → RGB |
| `demos/05_keys.py` | 按 A/B/C，点阵显示按下的键名 | 按键状态 |
| `demos/06_voice.py` | 播自己合成的中文语音，点阵同步滚字 | 自制语音包 + `play()` |
| `demos/07_three_actions.py` | 摇一摇/挥挥手/翻个面，各说一句话 | 加速度计 + 红外 + 语音 |

两种跑法：

```bash
./run.sh demos/07_three_actions.py     # ① 电脑上跑（Ctrl-C 结束，板子不受影响）
python tools/install_demo.py            # ② 装进板子当开机程序，插上电就自己跑
python tools/install_demo.py --restore  #    玩完还原成核桃出厂程序
```

`run.sh` 会自动用 `alphapi` 这个 conda 环境的解释器，不用先 activate。

**07 的三个动作**（这块板子的按键和红外都读不到，只能用体感）：

| 动作 | 点阵 | 说什么 | 怎么判定 |
| --- | --- | --- | --- |
| 摇一摇 | `HELLO` | 你好，我是AlphaPi小板子 | 合加速度被甩出 550~1150（静止≈875） |
| 倾斜停住 | `FRIEND` | 我们做朋友吧 | 停稳后 \|x\| 或 \|y\| > 420 |
| 翻个面 | `FLIP` | 我翻了个身 | 停稳后 z > 600（屏幕朝下） |

摇和倾斜/翻面**天生分得开**：摇晃会带来重力之外的分量，合量冲高或失重；倾斜、翻面只是改变重力方向，合量不变。
做完记得摆回平放，脚本才认下一个动作。

调试时可以看实时输出：`python tools/run_live.py demos/07_three_actions.py 120`（会打印 `TRIG`/`POSE` 每次触发）。

## 按键 A/B/C 的一个实测结论

这块板子的 A/B/C **在应用层读不到**：出厂 `ht_main.py` 里 `getStatus('1')` 是"放录音"、`getStatus('2')` 是"录音"，
键事件被协处理器留在自己手里。实测直接读 GPIO10/1/3（含加上拉）恒为 0，`status_list` 前九位与
`pa/pb/pc_last_status` 按压时也没变化。要做"按键控制"，只能用摇一摇/红外挥手/翻转这类传感器动作代替
（见 `demos/07_three_actions.py`）。

## 自制语音（板子会说话）

板载 `*.dat` 就是 **22050 Hz / 8 bit / 单声道 WAV**，没有私有编码，所以可以让它念任意短句。
合成走**本机 TTS Gateway**（`http://127.0.0.1:8080`，IndexTTS 真人童声），不是机械朗读：

```bash
python tools/make_voice.py --list-voices                                  # 看有哪些音色
python tools/make_voice.py "你好，我是AlphaPi小板子" hello --voice boy_hero --upload
python tools/make_voice.py "太棒啦" great --voice girl_real --upload        # girl_real=真人小女孩
```

- `--speed 0.85` 放慢语速；`--engine say` 切成 macOS `say` 离线兜底（网关没开时用）。
- 脚本会自动转成 22050 Hz / 8 bit / 单声道，并拼出厂同款 46 字节 WAV 头。
- `--upload` 会**校验字节数和校验和**，不该再出现"文件在、却是空的"这种假上传。
- 代码里播放就一句：`controlBoard.play('hello.dat')`（异步，靠 `controlBoard.Update()` 推着走）。
  时长 = (文件大小 − 46) / 22050 秒，`demos/06_voice.py` 用它来对齐滚字节奏。

## 固件备份与恢复

- 出厂整片镜像：`backup/alphapi-zero-factory-full-4MB-20261213.bin`（4 MB，SHA256 见 `backup/SHA256SUMS.txt`）。
  已随仓库提交，换电脑 clone 下来就有，不怕本地误删。
- 恢复：

  ```bash
  esptool --port /dev/cu.usbmodemAlphaPi2 --chip esp32c3 \
          write-flash 0x0 backup/alphapi-zero-factory-full-4MB-20261213.bin
  ```

  写完拔插一次 USB-C 即可。更多说明见 [`backup/README.md`](backup/README.md)。

## 已知坑

- `sensor.Update()` **别调**：会把加速度计 I2C 总线搞死（之后所有 `Update()` 报 `OSError ENODEV`），
  只能 Ctrl-D 软重启恢复。红外挥手在这块板上因此也不可用（见上一节）。
- 读加速度别用 `GetAcceleration()`（一轴一次走串口，十几赫兹，摇动峰值会漏），
  直接读 `controlBoard.status_list[9:12]`（`Update()` 刷好的缓存，接近 200 Hz）。
- 上传文件后一定要校验字节数+校验和；不校验会出现"文件在、内容空"的假上传（`alp.py put` 已内置）。
- `mpremote` 不可用（会把这套固件打进 Guru Meditation），用 `tools/alp.py`。
- `esptool` 读/写 flash 后板子会停在下载模式且软件叫不回来；回写一次同字节 app 镜像或拔插 USB 即可。
- 别删文件系统里的 `testok`，`boot.py` 开机要检查它。
- 出厂程序里 `ctrl-D` 软重启会触发一次 panic（固件自身 bug），重启后能自愈，不影响使用。

## 版权

代码 MIT（见 `LICENSE`）。板载固件、`*.mpy` 运行时、`*.dat` 语音素材版权归核桃编程所有，
本仓库只做互操作与留存，不再分发。
