# TB610FU（gem）Android 恢复与 macOS 移植踩坑记录

> 本记录来自 Lenovo ThinkBook Plus Gen 5 Hybrid Tab（TB610FU，gem）的实际恢复。公开版本已移除序列号、个人路径和设备私有校准数据。操作前仍需核对机型、固件版本和分区布局。

## 结论摘要

- TB610FU 使用 SM8475。Y700 五代 macOS 项目针对 TB323FU / SM8850；一加平板 2 Pro 上游针对 SM8750。它们的预编译镜像、设备树、启动链和分区表不能直接刷到 gem。
- Android 恢复时，super、boot、vendor_boot、dtbo、vbmeta、recovery 应使用彼此匹配的官方版本。只恢复启动链或只替换 super，仍可能在解锁警告后循环重启。
- fastboot 能直接写入该设备支持的分区。本次通过 fastboot 写入 super 和 A 槽 Android 镜像后，Android 已成功启动，无需 EDL。
- gem 的 macOS 构建只通过产物校验，尚未完成真机启动验证。双系统安装器和启动菜单也还需为 gem 单独适配。

## 踩坑记录

### 1. 不要跨机型套用镜像

- TB610FU / gem 是 SM8475。
- Y700 五代 TB323FU / baldur 是 SM8850，使用 Adreno 840。
- 一加平板 2 Pro 项目针对 SM8750，使用 Adreno 830。
- 不同 SoC 和主板的设备树、引导链、显示、触控、GPU、电源和 UFS 配置都不同。不要把其他机型的整机镜像、boot、dtbo、vendor_boot 或分区 XML 直接刷到 TB610FU。
- 可参考通用 XNU、GPU 驱动、板级适配和安装器结构，但需重新做 gem 适配。

### 2. 改启动槽前先确认目标槽可启动

- 不要在未确认目标槽包含完整匹配系统、又没有恢复路径时切换活动槽。
- fastboot set_active 只改变槽位选择或尝试状态，不会补齐缺失的 Android 分区。
- slot-unbootable 和 retry-count 要结合实际启动镜像与系统分区判断。启动失败后 bootloader 会消耗重试次数，再把槽位标成不可启动。

### 3. EDL、Sahara loader 和 Firehose 不是一回事

- 本设备通过 Sahara 拒绝了通用 prog_firehose_ddr.elf，报错码 0x29。不要把被拒绝的 programmer 当成可用 loader。
- 官方包里的 xbl_s_devprg_ns.melf 可让设备进入 Firehose。loader 被接受只代表后续会话可能建立，不代表写入分区安全。
- 本设备不支持 fastboot reboot edl 和 fastboot oem edl。
- 初次进入 EDL 与已建立的 Firehose 会话不同。读取失败或 Sahara 状态不匹配后，重复运行 QDL 未必能恢复会话，可能需要重新建立 EDL/Sahara 状态。
- 识别 EDL 应核对 USB VID/PID，常见为 05C6:9008，并确认设备枚举。黑屏本身不能证明已进入 EDL。

### 4. QDL 按分区名探测可能访问不存在的 UFS LUN

- 本设备按名称读取 misc 时，工具会探测不存在的 LUN 并收到 NAK。
- 只读时优先使用已核对的数值 LUN/扇区范围，或明确带有扇区大小的 XML。
- 不要把别的设备的 LUN 编号、扇区大小或 GPT 偏移复制过来。
- QDL 进入 Firehose 后读取失败，可能与地址、扇区单位、LUN 或设备会话有关。先用小范围读和日志定位，不要立刻写盘。

### 5. GPT 槽位标志不是启动失败的唯一原因

- 本设备曾调整 A/B GPT 类型 GUID 与 flags、清除 misc、探测 devinfo 字节。写入回读匹配后 Android 仍无法启动。
- 不要整条复制模板 GPT。它可能覆盖 unique GUID、分区边界或设备扩容后的 userdata 末端。
- 若必须改 GPT，应根据本机 GPT 与同型号官方布局的差异精确修改，并保留设备自身 GUID 和容量边界。
- misc 中的 bootonce 命令或 devinfo 单个字节不能被假定为唯一故障原因。

### 6. Android 各启动分区和 super 必须匹配

- 本设备部署 17.1 引导链与 17.1 系统后仍循环重启。清除 userdata 后故障仍在，说明旧数据不是唯一原因。
- 最终通过 fastboot 写入同一官方 Android 15.1.383 的 A 槽 boot、vbmeta、dtbo、vendor_boot、recovery、vbmeta_system、metadata 与 super。保留 GPT 和原 17.1 bootloader 后，用户确认 Android 成功启动。
- 恢复 Android 时应尽量使用同一官方版本的互相匹配镜像。混用版本属于未验证方案，文件大小相同也不能证明兼容。
- 15.1.383 比此前装过的 17.1 Android 包旧。本次结果只证明此设备在保留 GPT 和 17.1 bootloader 时能启动这组 15.1.383 镜像，不代表厂商支持这两个版本的组合。

### 7. 大镜像传输和分卷校验

- 首次通过 fastboot 刷 17.1 super 时使用 512 MiB 分块，在第 17/18 块遇到 USB 读取失败。重新生成 sparse 镜像并改用 256 MiB 分块后，39/39 块成功。
- 15.1.383 super 按官方 XML 偏移重新组装，256 MiB 上限分成 31 块，全部成功。
- 一份本地 super-old-full.img 与官方分卷只有前几卷一致，后续卷不一致。只检查文件头或前几段不够，需核对每个分卷的精确偏移和内容。
- fastboot 成功只表示主机与 bootloader 报告写入成功，并非逐字节设备回读。关键场景仍需安排回读或启动验证。

### 8. 清数据和查看日志的边界

- 用户明确同意放弃数据后，执行 fastboot -w。userdata 清除并重新格式化成功，metadata 被擦除；设备无 cache 分区，因此提示 cache 不存在。
- fastboot -w 会删除用户数据，且无法修复不匹配的 boot、vbmeta、dtbo、vendor_boot 或 super。
- Recovery 日志里缺少语言 bitmap 并回退默认 locale 是 UI 资源提示，不等同于启动失败。要继续找真正的启动错误行。
- bootloader unlocked 警告通常是解锁状态提示，不是 fastboot 菜单。应同时检查 USB 枚举和 fastboot devices。
- macOS 上 ADB host 曾因 USB interface / smartsocket 权限错误无法启动，设备也曾显示 unauthorized。ADB 无输出不等于设备未启动。

## 本设备已验证的 Android 恢复步骤

1. 核对 fastboot 序列号、产品名、bootloader fastboot 状态和目标槽。
2. 从已校验的同机型官方包提取目标版本镜像，核对每个文件大小和 ZIP CRC。
3. 按官方 XML 的 sector size、start sector 和分卷大小组装 super，逐卷核对内容。
4. fastboot 写入 super，再写入配套 A 槽 boot、vbmeta、dtbo、vendor_boot、recovery、vbmeta_system 和 metadata。
5. 激活 A 槽并重启，确认实际进入 Android。
6. 本机恢复成功使用 Android 15.1.383 镜像，保留 GPT 和 17.1 bootloader，userdata 已清除。

## macOS 与双系统后续

- 先确认 Android 稳定，再进入 bootloader fastboot，用 fastboot boot 临时启动为 gem 构建的 macOS boot.img。临时启动不写入 boot 分区。
- 记录 XNU 是否启动、最后日志、显示、触控、UFS、GPU、电源等情况。未完成这些验证前，不开始持久安装或修改 GPT。
- Y700 五代与一加项目可参考板级支持、启动器和 Android/macOS 共存设计。gem 需要自己的设备树、驱动、安装器、分区方案和系统切换方案。
- 当前没有 gem 双系统安装器，也没有 gem 真机 macOS 成功启动记录。

## 本地复现记录

完整时间线、命令日志和固件校验信息保存在 recovery/STATUS.md 与 recovery/firmware-15.1.383/android-restore/。本地文件有更详细日志，不应未经脱敏直接公开。
