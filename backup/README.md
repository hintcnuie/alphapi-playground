# 板载固件备份

## 这是什么

`alphapi-zero-factory-full-4MB-20261213.bin` 是 AlphaPi 主板（核桃编程 Zero/ZeroS 代，ESP32-C3）
**出厂的完整 4 MB SPI Flash 镜像**，用 `esptool read-flash 0 0x400000` 原样读回，
读取过程中 esptool 已做 MD5 校验，本机另存 SHA256 于 `SHA256SUMS.txt`。

镜像内含（按板载分区表解析）：

| 区域 | 起始地址 | 大小 | 内容 |
| --- | --- | --- | --- |
| bootloader | 0x000000 | 0x8000 | ESP32-C3 二级引导（ESP-IDF） |
| partition table | 0x008000 | 0x1000 | 分区表 |
| nvs | 0x009000 | 0x6000 | 非易失参数 |
| phy_init | 0x00F000 | 0x1000 | 射频校准数据（**每块板唯一，务必保留**） |
| factory (app) | 0x010000 | 0x150000 | MicroPython 1.19.1 固件 + 核桃 `ht_main` 程序 |
| vfs | 0x200000 | 0x200000 | 板载文件系统（littlefs：`basic.mpy`、`actuator.mpy`、`*.dat` 语音等） |

## 怎么恢复（出事就靠它）

```bash
# 1. 让板子进下载模式（本板 USB 没接自动复位电路，最可靠的方式是拔插一次 USB-C，
#    然后在 esptool 报 “Failed to connect” 时立刻重跑命令，或按住板载复位键）
export PATH="$HOME/miniconda3/envs/alphapi/bin:$PATH"

# 2. 整片写回，写完自动校验
esptool --port /dev/cu.usbmodemAlphaPi2 --chip esp32c3 \
        write-flash 0x0 alphapi-zero-factory-full-4MB-20261213.bin

# 3. 拔插一次 USB-C，板子回到出厂状态（开机是“You are Welcome”+ 红外触发的原始程序）
```

## 注意

* 仓库里**不包含**这个 .bin（4 MB 二进制，已写入 `.gitignore`），只在本机 `backup/` 保留。
  换机器/重装系统前请先把 `backup/` 整个目录另行拷贝一份。
* `phy_init` 区含本板射频校准数据，不要只刷 app 区就以为“恢复原厂”——
  要恢复就用整片镜像。
