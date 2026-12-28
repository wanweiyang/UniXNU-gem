# TB610FU（gem）macOS 27.3 移植进展与恢复记录

更新时间：2026-12-28 12:20（Asia/Shanghai）

## 目标设备与项目结论

- 设备：**Lenovo ThinkBook Plus Gen 5 Hybrid Tab，型号 TB610FU，代号 gem，fastboot product `gem_row_wifi`**。
- 硬件：**SM8475 / 骁龙 8+ Gen 1，12GB + 256GB UFS，14 英寸 2880×1800**；序列号 `HA20869R`。
- 起始状态：Bootloader `unlocked: yes`；`current-slot: a`；`slot-unbootable:a:yes`；`slot-successful:a:no`；`slot-unbootable:b:no`；`slot-successful:b:no`。
- **OPPO Pad Mini 项目不能用于 gem**：它只支持 OPD2515 / SM8845P，boot 镜像、设备树、UEFI 和分区全部不兼容。
- **UniXNU-gem** 是当前目标的设备仓库（`wanweiyang/UniXNU-gem`，克隆于 `a4e75e719889afee6b598c181e2e729097bd51d2`）；它是从 `UniXNU-asphalt`（Y700 Gen2 / TB320FC）改写的移植脚手架，尚无真机验证记录。UEFI 侧的 `wanweiyang/uefi-liuqin` 已包含 `Platforms/Lenovo/gemPkg`，并有成功的 `build-firmware` CI 运行 `52132278601`。
- 参考的 `UniXNU/UniXNU` 主仓库：`44ed3bf26dbbb74b9711cd4b975dabee67ca78bf`；macOS 27.3 profile 为 `macos-27.3-26C5035r`。

## 已下载并校验的 macOS 构建

来源：`wanweiyang/UniXNU-gem` GitHub Actions run **52151810351**，artifact **images-macos-4k**（artifact id 17993152696，创建于 2026-12-27T18:32:46Z）。

- Artifact ZIP SHA-256（与 GitHub 返回的 digest 一致）：`142c9d24eb781c0b298196b3dc593594ee59db9d986ddb666a60f8b5f62bc79d`
- `configuration`: `gem_macos_4k_defconfig`
- `os_profile`: `macos-27.3-26C5035r`
- Device package revision：`a4e75e719889afee6b598c181e2e729097bd51d2`
- `boot.img`：43,966,464 字节，SHA-256 `8b95c0a48e97bb8b6fe42c9ca8902b414278d75b29f321013431bdc14319bc87`
- `package.manifest.json`：SHA-256 `1d2e19dcc72bf7ffb5e56f7e53caf1a9196deb2ee6975216cfa254cf3b2d2358`
- `kernel_command_line`: `-v vc-text=1 serial=0 debug=0x14e cpus=1 kt_fixed_zones=240 -no_slto_panic disable-watchdogd=1 timebase-hz=19200000`
- 已复制到：`images/gem-macos-4k/boot.img`、`images/gem-macos-4k/package.manifest.json`、`images/gem-macos-4k/SHA256SUMS.txt`。
- **注意：该镜像只经过下载/哈希/ZIP 校验，尚未在任何硬件上启动验证。**

## 设备状态变化与当前状态（重要）

1. 起始可通过 ADB 读取 Android 属性（当时记录见原始对话和 `evidence/`），也可进入原厂 fastboot；`fastboot getvar all` 的原始输出保存在 `evidence/fastboot-getvar-all-before-switch.txt`。
2. 为测试另一槽，执行了 `fastboot --set-active=b`（只改启动槽选择）并 `fastboot reboot`。重启后设备未再显示 Android/fastboot，而变为 **Qualcomm EDL 9008**（USB `05c6:9008`，Sahara 序列 `EFC1EC59`）。`slot a` 原本就是 `unbootable`，b 槽也未能引导，故设备停在 EDL。
3. EDL 中尝试官方 `prog_firehose_ddr.elf`（5 个 Lenovo 版本）和 TB320FC loader，两个开源客户端均在 Sahara 得到 `0x29`，loader 被拒；这还不是写盘错误。
4. 关键突破：官方包 `image/xbl_s_devprg_ns.melf` 可作为该 boot ROM 接受的下一阶段二进制。QDL 用它成功进入 Firehose，并只读取得 4 KiB `devinfo`（保存在 `evidence/devinfo-after-switch-b.bin`）。完整 GPT 列表在 `evidence/qdl-devinfo-read.log`（QDL 日志）。**这一步没有写入闪存。**
5. 之后一次 QDL 按分区名读取 `misc` 时，因名称解析探测不存在的 UFS LUN 导致 NAK，设备留在错误中间态。随后用 PyUSB 做了 USB 端口 reset，设备从 USB 掉线。现在屏幕黑、USB 不存在。截至 12:24，用户报告已充约 10–15 分钟，并保持连接、长按电源 30 秒、松开 5 秒、短按电源一次、等 20 秒后，屏幕仍黑且主机仍无 USB。**12:27 用户补充：原装充电器插入后也没有任何充电标识。** 这可能是深度放电/电源保护锁，也可能是 USB reset 后硬件未恢复；在没有 USB 设备的情况下软件无法继续。**已执行过的写入类操作只有 `fastboot set_active b` 这一项槽位选择变更；尚未写入任何 boot/GPT/分区数据。**
6. 12:47 用户再次用**同一根之前成功识别的数据线、同一台 Mac 的同一端口**插入；屏幕仍全黑、无充电图标。`ioreg` 的 `IOUSBHostDevice` 无平板；但 `AppleUSB20XHCIARMPort usb-drd1-port-hs@01100000` 的 `kPortStatConnectCount` 随用户插拔从 342 增至 348，随后静置 24 秒稳定不增（枚举失败计数 141 不变，地址失败 27 不变）。12:51 再次检查，连接/失败计数仍为 348/141/27，且该端口 `kPortStatPowerStateTime` 的 suspended 时间继续增长，说明 Mac 侧端口处于挂起、没有 USB 设备枚举。这仅说明 Mac 检测到线缆物理接入，不能证明平板已经上电到能枚举；需要在同一线/端口继续充电观察。

## 下一步（设备恢复 USB 后）

0. 先直接运行只读脚本 `recovery/inspect_boot_state.sh`，其通过工作区里的 `recovery/tools/qdl`（已改为 `@rpath` 加载随附 libusb，可脱离 `/tmp` 运行）上传 `xbl_s_devprg_ns.melf`，并**只在数值地址**读取 `misc`、`devinfo` 和 6 个 LUN 的主/备 GPT 到 `recovery/current-read/`。随后运行 `python3 recovery/analyze_state.py` 与官方 GPT 对比。脚本没有写入操作；任何后续修复先要查看 `current-read/qdl.log` 与对比结果并由用户确认。详见 `inspect_boot_state.sh` 顶部注释。
1. 后台等待 USB 重新出现；用 QDL `xbl_s_devprg_ns.melf` 走一次**纯数值地址**的读取，避免按名字探测：
   - LUN4 `0/89357+256` → `misc`
   - LUN4 的当前主/备 GPT（从 `evidence/qdl-devinfo-read.log` 的 LUN、sector 范围）→ 与 `evidence/fw/gpt/gpt_main*.bin`、`gpt_backup*.bin` 对比
   - 必要时 LUN4 `4/524504+1` → 再次核对 `devinfo`
2. 用 `misc` 里的 Android bootloader_control/BCB 或当前 GPT 属性位的**实际差异**判断 `set_active b` 改了什么，再精确恢复原状态；不要使用 bkerler 的通用 `setactiveslot`（它写死的属性值与本机官方 GPT 不符）。
3. 恢复出可用 fastboot 后，执行 `fastboot --set-active=a`（若必要）和 `fastboot getvar current-slot` 确认 a。
4. 在确认型号/当前槽无误后，做**纯内存** `fastboot boot images/gem-macos-4k/boot.img`，观察是否出现 UniXNU/macOS 内核日志。不要先 flash boot 分区。
5. 长期仍是 gem 新平台移植：当前成功产物只是 slice 0/初期启动候选，UEFI、显示、输入、UFS、GPU、macOS 用户态都未真机验证。

## 本地工具与原始下载位置（/tmp，非持久）

- `/tmp/gem-edl-build/qdl-master/build/qdl`：从源码构建的 QDL，依赖 `/tmp/gem-libusb/lib/libusb-1.0.0.dylib`；运行时需要 `DYLD_LIBRARY_PATH=/tmp/gem-libusb/lib`。
- `/tmp/gem-edl-build/fw/image/xbl_s_devprg_ns.melf`：已复制到 `recovery/evidence/fw/image/`。
- `/tmp/gem-edl-build/fw/gpt/`：官方 gpt_main/backup 文件，已复制到 `recovery/evidence/fw/gpt/`。
- `/tmp/gem-edl-build/fw/image/prog_firehose_ddr.elf` 与 `xbl_s.melf` 等仅用于只读尝试；前者被 Sahara 拒绝，后者尚未尝试。不要再把 `prog_firehose_ddr.elf` 发到 Sahara 当作可用 loader。
- `/tmp/gem-images-macos-4k.zip` 与解包目录 `/tmp/gem-artifact/`：完整原始 artifact 仍在临时目录。

## 13:33–14:24 实机恢复实验（有持久写入，均校验/可回滚）

13:33 用户重新强制进 9008。设备回来了，并可用 `xbl_s_devprg_ns.melf` 重进 Firehose。只读结果：

- `misc` 顶部为 `bootonce-bootloader`，`0x8000` 另有 5 个非零字节；完整 1 MiB 没有槽位 suffix。
- `devinfo` 非零字段：`0x90=1`、`0x8a0=1`、`0x8a8=0x642cba00`。
- 当前(槽B)GPT 与官方17.1.079模板相比：LUN0/1/2/4 共 54+4+4+1 个 `_a/_b` 条目的 type GUID / flags 被改；另有 `userdata` last LBA 不同（本机扩容到约223 GiB）以及所有 unique GUID 不同（不能整条复制官方 GPT）。修复脚本只碰 `_a/_b` 的 type+flags、重新计算 entries/header CRC，并保留 unique GUID、边界、userdata。

已写入并逐字节读回匹配的实验（均在 EDL/Firehose，由用户确认后执行）：

1. **第一版 A 槽修复**（`slot-a-repair/`）：`_a` 用回官方模板 type GUID，并将 flags 设回官方模板值（boot flags/base 全0）。本来当前(槽B) flags：boot A=0x82000000000000、boot B=0x3f000000000000，其它条目 A=base|0x00400000000000、B=base|0x0004000000000000。写回 8 个 GPT 块（LUN0/1/2/4主备，回读全匹配）→ Firehose reset → 60 秒内仍回 05c6:9008。
2. **第二版 A 槽候选**（`slot-a-original-flags/`）：保留正确 A 槽 type GUID，但 flags 使用“修复前（槽B状态）的原始值”（等于原样恢复 flags，而不是模板全0）。写 8 块并回读全匹配 → reset → 仍 60 秒内回 9008。
3. **清 misc 启动命令**：只把 `misc` 首扇区前32字节清零，回读匹配 → reset 仍回 9008。
4. **清整个 misc**：写 1 MiB 全零，回读匹配 → reset 仍回 9008（所以 `0x8000` 或 bootonce 不是唯一原因）。
5. **devinfo 0x90 单字节测试**：在2版 GPT+misc全零基础上，`devinfo[0x90]`1→0，回读匹配 → reset 仍回 9008；**已恢复 `devinfo` 原值 `0x90=1` 并回读匹配**（`devinfo-probe/`）。

当前持久状态（14:24）：GPT = `slot-a-original-flags`（A 槽 type GUID + 修复前原 flags）；`misc` = 全零；`devinfo` = 原值；设备仍为 05c6:9008，且 Firehose 会话仍在（最后一次操作是写回原 devinfo 并读回，没有 reset）。全量修复前 GPT 备份在 `backups/pre-slot-a-repair/`；原 misc 全量在 `backups/pre-slot-a-repair/misc-before-repair.bin`；原 devinfo 在 `after-fastboot-key-probe/devinfo.bin`。**至今没有写任何 boot/system/userdata 分区。**

结论：GPT 槽位 flags/type、misc bootonce、devinfo 0x90 都不是恢复 fastboot 的充分条件（或至少不只是它们）。仍需找出槽B→A 的实际持久状态，或做整段原厂引导分区(QFIL/所有 xbl/abl等)恢复。不能凭猜测继续改 devinfo 其他字节。

## 15:00–15:21 官方固件恢复（重大进展）

- 已完整下载并验证官方 `TB610FU_ROW_OPEN_USER_Q00002.0_V_ZUI_17.1.079_ST_250513.zip`：5,383,329,982 字节，SHA-256 `7b16c50e517d8c12966786cace86719424df7d3929f2e4d758258b7e5fef9d25`，ZIP CRC 228 条目全过。解压到 `factory/image/`（约 9.5 GB）。
- 旧版 `15.1.383_ST_240621` 包的 `rawprogram*.xml`/`patch*.xml` 是明文 XML（17.1 包的 `.x` 是 16 字节对齐+80 字节开销的密文，不能直接解）；旧 XML 的 LUN/起始扇区与当前 GPT 完全对应。对照后确认 17.1 与 15.1 的 A 槽 bootloader/boot 镜像大部分布局相同，但 `super_2..7.img` 大小/布局已变，**不能直接把 17.1 super 塞进旧 XML**。
- 使用旧明文 XML 过滤出 **39 个官方 17.1 引导链/A 槽启动分区**（跳过所有 GPT、userdata、super、persist、misc、devinfo；移除 QDL 要求 `--allow-fusing` 的 `secdata` 安全分区），以 QDL + `xbl_s_devprg_ns.melf` 写入设备：
  - 文件：`factory/bootchain/rawprogram1.xml`、`rawprogram4_efused.xml`、`rawprogram_unsparse0.xml`（后者仅保留 `vbmeta_system_a`）
  - 日志：`write-official-bootchain/qdl.log`，结果 **flashed 39 partitions, 722.2 MiB, 25.1 s**；包括 xbl_a、xbl_config_a、multiimg*_a、apdp、uefi_a、aop*_a、tz_a、hyp_a、modem_a、bluetooth_a、abl_a、dsp_a、keymaster_a、boot_a、devcfg_a、qupfw_a、vbmeta_a、dtbo_a、uefisecapp_a、imagefv_a、shrm_a、vm-bootsys_a（5 段）、cpucp_a、featenabler_a、vendor_boot_a、qweslicstore_a、recovery_a、xbl_ramdump_a、toolsfv、logfs、storsec、rtice、vbmeta_system_a；**未写 userdata/super/persist/misc/devinfo/secdata 或 GPT**。
- 写入后 reset，90 秒内 USB 全无（此前是 10–20 秒立刻回 9008）。用户确认屏幕先有开机画面，随后出现“the bootloader is unlocked and software…”警告并循环重启。15:20 主机在 fastboot 枚举到 `HA20869R`，只读确认：`is-userspace:no`、`current-slot:a`、`unlocked:yes`、`slot-unbootable:a:yes`、`slot-successful:a:no`、`slot-unbootable:b:yes`、`build.display.id` 仍为 15.1.4069 TEST。执行 `fastboot --set-active=a` 成功；随后 `slot-unbootable:a:no`、retry-count:a=7、b:yes。再 `fastboot reboot` 45 秒以上没有回到 fastboot/ADB，屏幕仍循环解锁警告（新 17.1 boot/vbmeta 与旧 15.1 `super` 系统分区不匹配）。fastboot 全量变量保存在 `/tmp/fastboot-after-repair-all.txt`。

## 15:20 起：下载与 15.1.383 明文 XML 完全匹配的全量包

- 后台脚本 `download_firmware_15.py` → `firmware-15.1.383/`，URL `https://mirrors.lolinet.com/firmware/lenowow/2024/ThinkBook_Plus_Gen_5_Tab/TB610FU/TB610FU_ROW_OPEN_USER_Q00048.0_T_ZUI_15.1.383_ST_240621.zip`，内容长度 `4,555,144,835` 字节，136 个 32 MiB 分块、12 并发、完成后 SHA256+ZIP CRC 校验，日志 `firmware-15.1.383/download.log`。
- 原因：15.1.383 的 `rawprogram*.xml`/`patch*.xml` 是明文，且新旧镜像差异（super_2..7、tz、NON-HLOS）与旧 XML 完全匹配；该包有全套 super/system 与 boot。恢复方案：下载完成后，用这包明文 XML+对应镜像在 EDL/Firehose 下按官方 Rescue 顺序整套恢复（含 super、userdata、GPT/patch 等），然后 reset。需要让当前循环重启的设备再进 EDL（长按电源+音量减强制关机 → 只按住音量加插 USB 约 10–15 秒）或等待它自动回 fastboot 后使用 fastboot。
- 当前用户设备状态（15:21 后）：官方 17.1 引导链已写入并执行 `set-active=a`，但重启回到“bootloader unlocked”警告循环；USB 暂无目标 fastboot/ADB。无法直接从 USB 操作时需用户按键让其回 EDL。

## 16:10 续接，优先恢复 Android，保留用户数据

- 用户选择允许写匹配系统和启动镜像，保留 userdata。禁止按旧计划直接全刷、擦除 userdata/metadata 或重锁。15.1.383 下载完成，ZIP CRC 通过，未采用该版降级。
- `fastboot-live.txt`：HA20869R / gem_row_wifi，原厂 fastboot，A、B 都 unbootable，retry=0，当前 A，snapshot-update-status=none，super=0x300000000。历史 build.display.id 不能单独证明系统实际版本。
- 采用已写入的 17.1.079 引导链。由 `assemble_super17.py` 按同包 super_1.img 中的 Android LP 元数据直接构建 12 GiB raw super，不依赖旧 XML。已检查 geometry、header、tables SHA256、各副本一致性、六个线性 extent 对应文件大小、AVB 尾部及分区名、七个文件 ZIP CRC。详见 `assemble17.log`。其中 metadata 指 super 内部的布局信息，与独立的 metadata 分区不同。
- 指定序列号用 fastboot -S 512M flash super，记录 `flash-super17.log`。raw 输入开头的 Invalid sparse file format 是格式探测提示，后续 fastboot 自动分成 18 段传输。以最终结果为准。
- 首轮第 17/18 段发送时 USB 超时 e00002ed，用户拔插一次后恢复 fastboot。通过 sparse17.py 重新校验 CRC 后按实际 extent 生成 sparse，间隙为 DONT_CARE，用 -S 256M 重刷 super。flash-super17-retry.log 确认 39/39 段均 OKAY、217.079 s，未做设备端逐字节回读。
- activate17.log：set-active=a 成功，current-slot=a、unbootable:a=no、retry=7，已 reboot。此轮没有写 userdata、metadata、GPT、B 槽引导分区。
- 正常启动仍循环，fastboot-after17.txt 显示 A 的 7 次重试耗尽，unbootable=yes。直接 reboot recovery 回到 fastboot；再次 set-active=a 后 reboot recovery 成功。16:28 用户确认进入原厂 Recovery 菜单，USB 18d1:d001 TB610FU，ADB HA20869R unauthorized，尚不能读日志。未证实数据可解密。请保留现场，优先获取菜单与报错信息。
- 本次生成的 /private/tmp/gem17-* 临时镜像已清理。需要重建时在 recovery 下依次运行 python3 assemble_super17.py | tee assemble17.log 和 python3 sparse17.py | tee sparse17.log，逐步检查 READY。不建议无新证据重复刷机。

## 17:02 后续：确认 fastboot 并清除数据

- 用户发来解锁警告画面，Mac 同时识别 HA20869R fastboot。只读 getvar 确认 product=gem_row_wifi、slot A/B unbootable、snapshot none。
- 用户此前明确表示不需要保留数据。经 fastboot -w 清除：userdata erase + F2FS format 成功，metadata 擦除成功。cache 不存在，fastboot 报 wipe task partition not found: cache。recovery/fastboot-wipe.log 留存结果。此操作会导致原数据不可恢复。
- set-active=a 成功，A unbootable=no，随后 reboot OKAY。重启约 35 秒后 Mac 尚未枚举平板 USB，当前尚未验证是否进入 Android 或仍循环。下次继续先查看设备画面/USB，不重复 wipe。

## 17:27–17:42：准备完整原厂 Android 恢复包

- 用户明确目标是先恢复 Android，再实现 macOS 与双系统。17:27 平板进入 EDL，识别为 QUSB_BULK_CID，PID 0x9008，序列标识 EFC1EC59。fastboot 到 EDL 和 OEM EDL 命令均不受设备支持。
- 从已通过 CRC 校验的联想 15.1.383 官方包准备 A 槽 Android 镜像，目录为 recovery/firmware-15.1.383/android-restore/，包含 boot、vbmeta、dtbo、vendor_boot、recovery、vbmeta_system、metadata 和 super_1..7。
- 重要更正：原有 recovery/firmware-15.1.383/super-old-full.img 在 XML 指定位置与官方 super_4..7 分卷不匹配，不可使用。make_super_sparse.py 按官方 XML 偏移重新组装 super-15.1.383.sparse。提取时已校验七个分卷的来源 CRC，结果记录于 super-sparse.log。展开容量 12 GiB，sparse 文件 7,957,527,836 字节，共 960 块。
- QDL 预演通过 14 个写入项，显示写入 7.7 GiB，耗时 1 分 21 秒。预演通过不代表设备已刷写。
- 曾有一次只读 QDL 操作进入 Firehose 后读取失败，下一次遇到 Sahara 长度不匹配，软件 reset 也没有得到响应。随后确认不必依赖 EDL，可直接用 fastboot 恢复。

## 18:03–18:12：经 fastboot 恢复 Android，用户确认已启动

- 18:03 设备回到 bootloader fastboot。确认序列号 HA20869R、型号 gem_row_wifi、is-userspace:no、当前槽 A。
- 使用已校验的官方 15.1.383 镜像恢复 A 槽。super 刷写 31/31 块均返回 OKAY，用时 227.684 秒，日志在 recovery/firmware-15.1.383/android-restore/fastboot-super.log。随后 boot_a、vbmeta_a、dtbo_a、vendor_boot_a、recovery_a、vbmeta_system_a 和 metadata 均写入成功。重新激活 A 槽并重启，完整日志在 fastboot-bootparts.log。
- 本次使用官方 Android 15.1.383，保留原有 GPT 和 17.1 bootloader。未写入 GPT、userdata 镜像、devinfo、secdata 或 B 槽启动分区。用户此前已表示不需要保留数据；此前 fastboot -w 已清除 userdata 和 metadata。
- 重启后 Mac 枚举到 Lenovo ThinkBook Plus G5 Hybrid Tab。ADB 主机端因 macOS USB interface/smartsocket 权限错误无法启动，未读到 sys.boot_completed。用户已明确确认 Android 进入系统。
- 下一阶段先确认 Android 稳定，再进入 bootloader fastboot，使用 fastboot boot images/gem-macos-4k/boot.img 做临时 macOS 启动测试。尚未分区安装 macOS，也未改持久启动配置。现有 macOS 构建只完成 artifact 校验，尚无 gem 真机启动验证。待临时启动和硬件 bring-up 结果明确后，再为 gem 移植 OnePlus 安装器与启动菜单方案，实现双系统。

## 18:36–18:55：macOS 27.3 首轮真机启动验证（进行中）

- 用户授权开始 gem macOS 移植安装。ADB 基线已读到 sys.boot_completed=1，Android 15.1.383、槽 _a、运行约 29 分钟。启动前 fastboot 确认 A 槽 successful=yes、unbootable=no。详细日志在 recovery/macos-bringup/。
- 原始 gem boot.img SHA256 仍是 8b95c0a48e97bb8b6fe42c9ca8902b414278d75b29f321013431bdc14319bc87。该镜像只含早期 slice0，UFS/GPU/用户态尚未启用，并非完整 macOS 安装器。
- fastboot boot 传输 OKAY，但 Booting 返回 unknown command，确认本机 bootloader 不支持该临时启动命令。日志 fastboot-boot-first.txt。
- 尝试 recovery_a 入口：写入 42 MiB 原始 gem 镜像并 reboot recovery，设备回到 fastboot。原厂 recovery_a 已立即还原（经官方 ZIP CRC 核验），A 槽因尝试被标记 unbootable，set-active=a 后恢复 Android。日志 recovery-boot-first.txt、restore-stock-recovery.txt。
- 尝试普通 boot_a 入口：写入原始 gem 镜像并 reboot，也回到 fastboot；随后写回 15.1.383 原厂 boot_a 并激活 A 槽、重启。用户确认再次进入 Android 并允许 ADB。日志 boot-a-first.txt、restore-stock-boot-a.txt。
- 从原厂 uefi.elf 提取出本机内嵌 MemoryMap（uefi-source/stock-17-memory-map.txt），证实 UEFI FD 区为 0xA7000000+0x400000；它不能单独证明现有 gem 的 0xA7100000+0x300000 选择是故障原因。当前 gem 仍有参考板内存图、SMMU/显示初始化待验证。
- 发现 UEFI 配置默认 gzip，原 UniXNU 打包选择 none。制作只改变 BootShim+FD 压缩的对照镜像 boot-gem-gzip-probe.img，原 DTB/UNXNFAT1 ramdisk/全零占位签名块均保留；解压后 UEFI 字节完全相同。脚本 repack_gzip_probe.py，报告 boot-gem-gzip-probe.json。SHA256 4d874dd64c8d702d373f30b479e5c7a93688e80232cc073f840f9f3036266db0，41,369,600 字节。
- 18:53 左右将 gzip 对照镜像写入 boot_a 并重启。与 raw 镜像不同，短时观察窗口未回到 fastboot，USB 尚无平板，正在等待用户屏幕观察。这不构成 UEFI/XNU 启动成功证明。
- 当前现场：boot_a 是 gzip 实验镜像；recovery_a 已还原原厂；GPT/super/vendor_boot/dtbo/vbmeta 未在本轮改写；尚未安装 macOS 分区或双系统。若需恢复 Android，进入 fastboot 后刷回 firmware-15.1.383/android-restore/boot.img 到 boot_a，再 set-active=a、reboot。不要把当前状态当成 Android 已回退。
- 用户随后发来现场照片：屏幕停在 Lenovo / Powered by Android 启动画面，上半部有粉色块、Logo 周围彩色横条，底部一行字符明显乱码。照片说明设备已离开 fastboot 并显示出启动画面，但不能据此判断显示内容由 Android、BootShim 还是内核绘制，也不能判断 Android 已启动或 macOS 已启动。18:58 主机侧 ADB server 首次因沙箱 socket 权限被拒；授权 USB 检查后 adb devices 列表为空，当前没有 ADB 证据。照片已留在用户消息，未复制原图。
- 用户报告画面持续不变后，19:00 fastboot 已枚举 HA20869R。按恢复脚本先验证 product=gem_row_wifi，再把已通过官方 ZIP CRC 校验、此前已成功启动 Android 的 15.1.383 boot.img 刷回 boot_a；set-active=a 和 reboot 均 OKAY。未改其他分区。19:01 ADB 已枚举同一设备但状态 unauthorized，表明 Android 的 ADB 服务已起来，尚待平板屏幕端授权；未能经 ADB 读取 boot_completed。
- 用户随后授权 USB 调试。ADB 只读属性确认 sys.boot_completed=1、Android 13、15.1.383、slot _a、uptime 约 1 分钟。dumpsys power 显示 Awake、SystemReady/BootCompleted=true；dumpsys display 显示内屏 1800x2880、ON；前台窗口为 Settings。通过 ADB 截屏得到全黑帧，故 OS 已完整启动，但 Android 屏幕呈现仍待确认；当前没有再写分区或重启。

## 19:12–19:43：继续 macOS 27 移植，FD_BASE=0xA7000000 对照试验（失败并已恢复 Android）

- 19:12 用户要求继续开始搞 macOS 27；当前 Android 15.1.383 正常（ADB 授权、boot_completed=1、slot _a）。原始 gem macOS boot.img 校验仍为 `8b95c0a4…9bc87`。
- 新发现证据：原厂 `factory/image/uefi.elf` ELF LOAD segment 的 **paddr/vaddr = 0xA7000000，filesz=0x2a0000**；而 `uefi-liuqin/Resources/Configs/gem.toml` 仍沿用 liuqin 的 `uefi_fd base=0xA7100000,size=0x300000`。`MemoryMapLib.c` 已按 gem stock uefi map 更新，列出 `UEFI FD 0xA7000000+0x400000` / `UEFI FD Reserved 0xA7400000+0x200000`、`Display Reserved 0xB8000000+0x2B00000` 等。
- 19:16 生成 `recovery/macos-bringup/boot-gem-gzip-baseA700.img`（SHA256 `e3d124175ed3f0f2f365a571fecf33ad06a73a55825b3565aa4764bd0e3710c2`，41,369,600 bytes），脚本 `repack_baseA700_probe.py`。相对原 gzip probe 只改 BootShim 三处 FD_BASE 常量：qword@0x08、两个 `movz x5,#0xa710` 指令 @0x44/@0x64 -> `#0xa7000000`。FD/gzip 其余字节、DTB、ramdisk、signature 未动。离线校验/反汇编确认无误。
- 19:18 通过 `adb -s HA20869R reboot bootloader` 进入 fastboot（A 槽 successful=yes, unbootable=no, retry=6），`fastboot flash boot_a boot-gem-gzip-baseA700.img` OKAY 后 reboot。用户屏幕结果：**只有正常的 Lenovo logo + Powered by Android，没有彩色花屏**，但 60s/90s/多分钟均无 USB（ADB/fastboot/9008）；等待约 10min 后仍无 fastboot/ADB（`/tmp/a700-return.txt`=none）。用户按 电源+音量下 也只到解锁告知页；后多次按键仍未进 fastboot。**结论：A700 版相对 A710 gzip 更早停住，未得到进展，A710 gzip 的“花屏/文字”至少表明其曾走得更远；不能据此确定具体失败阶段。**
- 随后请用户按已验证的 EDL 组合重新进 9008，QDL 看到 05c6:9008 EFC1EC59；Firehose 用 melf `write 4/108422+24576 firmware-15.1.383/android-restore/boot.img`，日志 `flashed "…/boot.img" successfully (96.0 MiB)`，但**紧接着读回 96MiB 报 `failed to read sector data`，回读文件空，写后校验未完成**。QDL reset 因设备已失灵状态失败。用户物理断电后主机重新看到 9008，但 QDL 新 session `SAHARA request length not matching`；再一次冷重启进入干净 9008 后，**QDL `sha256 4/108422+24576` 返回 3CE9E6B20B83FF4E625D79E086B63E8D38DA5D9464905756AD905A1196BBA713，等于 stock boot.img SHA256** —— 证明 96MiB 写入已经完整生效。随后 qdl reset 成功，约37s ADB 出现 HA20869R（先 unauthorized；用户授权后19:43确认 boot_completed=1、build 15.1.383、slot _a）。日志：`recovery/restore-a700/qdl-restore.log`、`qdl-sha-boot_a-2.log`、`qdl-reset-clean.log`。
- 19:44 只读检查 Android 显示：物理面板原始 1800×2880（mBaseDisplayInfo rotation0），当前 UI 旋转 1 后 override real 2880×1800、installOrientation ROTATION_270；`dumpsys power` 屏 OFF/Dozing。说明 Android 可用；UEFI 的 PcmFrameBufferWidth=1800/Height=2880 是按物理模式，不一定错，未证实。
- 现状（19:44）：**boot_a 已恢复为原厂 15.1.383，Android 运行正常、ADB 授权**；其余分区未在本轮改写（上轮 Android restore 状态保持）。macOS 试验失败，无持久 macOS 安装。下一步方向：回到 A710 gzip（比 A700 有更多输出）并取完整照片/日志；研究 UEFI Framebuffer 几何/调试输出、FD 基址（A710 是 liuqin 习俗，A700 反而更差）、内存 map 与显示代码；可以尝试二进制 patch 或重编 UEFI，不应继续盲改。

## 19:50–20:00：A710 gzip 复现与诊断 BootShimProbe（关键突破）

- 19:50 为研究又刷回 verifed `boot-gem-gzip-probe.img`（SHA256 4d874dd6…66db0）到 boot_a 并重启，用户确认再次出现彩色花屏/乱码。**这是 A710 gzip 的第2次可复现。** 等待约 15+分钟后设备自动回到 fastboot（ha20869r）。此前19:00那次是这样；这证明失败后多分钟会回fastboot。
- 阅读参考仓库调研（`recovery/macos-bringup/screen-artifact-research.md`）：Y700 的绿色条是 `DarwinBoot/Entry.S` 故意handoff标记（1/16绿色）；上游 0.13.0 “无绿色条”只是删标记。上游#200/#185/#263/#900是真运行态花屏（DPU光標/GPU watchdog/VBIF等），与 UEFI 早阶段无关。
- 发现 UEFI 源码内置诊断 BootShimProbe.S 与 SEC 色带调试系统：
  - BootShimProbe 可以在进入FD前 **把 Display Reserved 顶部 4MiB 刷白并停留N秒**，证明 BootShim 执行；SEC 清空 Display Reserved 后画彩色进度条。
  - 用 Apple clang + NDK llvm-objcopy 离线编译 BootShimProbe.S（FD_BASE=0xA7100000,FD_SIZE=0x300000,HOLD=20s,FB_BASE=0xB8000000,FB_FILL=0x400000,PROBE_RESET=0）。shim 272 bytes，_Payload=0x110；gzip(shim+原FD)+原DTB+原ramdisk+签名。脚本`repack_shimprobe.py`，输出`boot-gem-shim-probe.img`，SHA256 `5e5580742075fa27274829dccb725b7612470b8e472c0b6ea6ff689e3a53c693`，41,369,600 bytes。
- 19:58 经 Android reboot bootloader → fastboot flash boot_a `boot-gem-shim-probe.img` OKAY → reboot。用户观察：**先看到屏幕顶部白带，约20秒后出现“彩条”**。这一结果（待照片细读）证明：**BootShimProbe 确实执行了（白带为其白色标记），20秒后已把控制权交给 SEC；之前所見的花屏/彩条很可能是 SEC 故意画的进度色带，而不是 Image 坏或像素错乱的纯粹乱码。** 这是首次得到可验证的BootShim→SEC实机证据。
  - 当前boot_a是诊断shimprobe镜像，设备处于SEC彩色阶段（等待拍照/读色带）。`Sec.c` SecBand index0..19画左半屏、20..39右半屏，Y=1200+70*(index%20),50行高; 颜色0绿 1黄 2蓝 3品红 4橙 5白 6红 7青 8绿 9黄 10蓝 11品红 12红 20青 21黄 22蓝 23品红 24橙 25白 26红 27绿。SecLogHex在底部2200起每60行写stage+8-hex值和状态码。若卡住/失败会SecBand(32红)等600秒（SecHold(600)）。下一步：让用户发照片/报色带/hex文字，对表判断停在哪一步（初步期待找：是否到 index10 蓝=DecompressFirstFv、11品红=LoadDxeCore、12红=load失败等）。恢复Android：需回fastboot刷原厂boot_a（`restore_android_boot.py`），当前还没恢复。

## 20:00–20:07：照片确认 BootShim 与 SEC 实际执行，已恢复原厂 boot_a

- 用户发来 two photos（保存在 `recovery/macos-bringup/photos/2026-12-28-simprobe-*.jpg`）。第一张：屏幕顶部（照片需逆时针转90°看为顶部）出现宽白带，匹配 BootShimProbe 的 FB_BASE=0xB8000000/FB_FILL=0x400000 白色标记。第二张：白带消失后出现 8 条彩色横带；按 BGRA 解码，屏幕颜色自上而下为 黄绿、青、蓝、品红、橙、白、红、绿。
- 这与 `uefi-liuqin/Silicon/Silicium/SiliciumPkg/Sec/Sec.c` 的 **SecEntry 20..27 色带序列**完全对应（20 BAND_CYAN→BGRA 黄绿，21 BAND_YELLOW→青，22蓝色，23品红，24橙，25白，26红，27绿）。`SecBand` 源码注释本应 20..39 画在右半屏、每段 X=900..1800，但照片里的彩条横跨整屏（且底部 SecLogHex 文本呈现异样/难读）。说明 UEFI 的显示几何/stride 假设（1800×2880）与实机扫描/ABL framebuffer 方向或步长存在不一致的强烈信号；也可能是拍摄时仅到 SecEntry 尚未进入 SecMain（待确认）。**不可把彩带当损坏；它们是 UEFI 自己画的诊断信息。**
- 结论：BootShim 确实运行并交付控制给 SEC（白带是 BootShim 亲手写，之后 SEC 画色带）。之前 A710 gzip 的“彩色花屏”大部分是 SEC 诊断输出，不是黑屏/死机（但为何停在这一段/不继续需进一步判断）。
- 20:05 设备自动回 fastboot。已 fastboot flash boot_a 原厂 15.1.383 `boot.img`（98,304 KB）、--set-active=a、reboot；20:07 ADB 枚举 HA20869R 但 unauthorized，待用户点允许。当前 boot_a=Android 原厂，Android 正在启动；其余分区未动。
- 用户指出：boot_a 本来就是 A 槽存放内核+引导数据的槽，不应说“没放”。确实已多次写入：**boot.img = Android boot header v4 + gzip(BootShim+UEFI FD) + appended DTB（586,518B） + UNXNFAT1 ramdisk（40,221,392B） + 全零 AVB 占位**。UEFI FD 内含 UniXNU loader/DarwinBoot，payload ramdisk 为打包产物；本产物 manifest 同时列 142,704,640B kernel.macho 与 167,772,160B payload.img，但**未写任何 macOS 系统卷/数据分区**。所谓“未安装 macOS”仅指未完成完整安装，不等于 boot_a 没有内核/引导数据。

## 20:10–20:25：geometry fix 成功 — SEC 画面恢复正常，stage 0 可读

- 重编调查：`gemPkg/PORTING.md` 记录 gem 面板是 Dual Samsung wqxga 1440×1800×2=2880×1800，但 gem.dsc PCD 是 1800×2880；DTB touch 节点 elants_spi 的 `lcm_resolution=<2880 1800>`（大端）为第三证据。因此怀疑 UEFI/SEC 用错 stride。
- 完成本机 EDK2 CLANGPDB 重编：所有 UEFI 子模块用 codeload exact commit tarballs（git submodule HTTP2 失败）；Mu_Basecore 的 Brotli、MipiSysT、libfdt 等嵌套依赖补全；5 个 MuPatch 应用；BaseTools 编译成功。修改 3 文件于 `/tmp/padmacos-research/uefi-liuqin`: gem.dsc PCDWidth=2880/Height=1800；Sec.c 用 SEC_FB_WIDTH/HEIGHT 计算 stride, 半屏, Y0, LOG_Y0；Sec.inf +2 FixedPcd。patch 保存到 `patches/gem-framebuffer-2880x1800.patch`。重编命令环境在 /tmp/gem-build-uefi.sh；FD `/tmp/padmacos-research/uefi-liuqin/Build/gemPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd` SHA256 2721b485a793efb872175627ea324b8374a08814b9e37f73283923ade1a94e9f，3145728 bytes；disasm Sec.efi 确认 mov #0xb40/#0x708 进去。
- 20:17 生成并刷 `boot-gem-geomfix.img`（SHA dd95bd8a8dd4c2e62ba97fe4b51385990a948bfe4c3947d926e3f0aacb84de8e；原 BootShim+新FD gzip+原DTB/ramdisk）。首张新图仍有旧 BootShimProbe 白带残留，布局变化不大/难判。
- 20:23 刷 `boot-gem-shimprobe-geomfix.img`（SHA 31619d4293536a1b8728dbabfea47a94b50b25ad6251053c13caee4a1db089d2；BootShimProbe20s+新 FD）。用户连续照片：
  - `2026-12-28-geomfix-right-half-bands.jpg`：白带还在、彩条只在屏幕**右半屏上部**、8彩条按 20..27。与修改后的 SecBand X0=1440..2880 Y0=225+70i 完全吻合（旧版是全屏乱码）。
  - `2026-12-28-geomfix-stage0-readable.jpg`：左侧出现绿色带、左上清晰可读 **`00 00000000`**；右半仍 8 彩带。**hex 不再乱码**，说明进入 SecMain 且 Str0 状态=0。**geometry 修复成功（照片确证）。**
- 照片时间 20:24:51；之后（至20:25:36）主机没有 USB；是否停在 stage0（PlatformInitialize/ArmSmmuDetach）还是正在继续尚不确定（照片可能只是刚进stage0时拍的）。阶段0后执行 PlatformInitialize()→ArmSmmuDetach(MdpStreams[])→stage1；SMMU region 0x15000000+0x200000。待自动回fastboot后确认。
- 20:24 用户明确不满一次次让测试。已道歉并承诺：不再在证据不足时刷机/反复拍照；后台自动恢复 Android watcher running（/tmp/gem-auto-restore.log），等 fastboot 自动 flash stock boot_a；后续先在本地完成明确修复。

## 20:27–20:31：确认 stage0 后停住；绕过 PlatformInitialize 的 ArmSmmuDetach 重新编译

- 用户补答：**屏幕停在 `00 00000000` 后就没变，随后关机了**。结合 SecMain 顺序，stage0 之后依次 SecHold(2)→PlatformInitialize()→SecBand(1)，唯一实际工作是 `ArmSmmuDetach(MdpStreams…)`。所以卡点在 `PlatformInitialize` 的 SMMU detach（`Silicon/Qualcomm/QcomPkg/Library/ArmSmmuDetachLib`，SMMU region 0x15000000+0x200000 来自 MemoryMapLib）或其前后，高度怀疑。
- 在 gem 的 `Platforms/Lenovo/gemPkg/Library/PlatformSecLib/PlatformSec.c` 注释掉唯一的 `ArmSmmuDetach (MdpStreams, ARRAY_SIZE (MdpStreams));`，留 `(VOID)MdpStreams;`。重新跑 `/tmp/gem-build-uefi.sh`：**成功**，FD SHA256 `5804f52115e36f1baa153c9d87743e2b1d6a852983afb62329bd28b3286007f4`，3145728 bytes，输出 `Build/gemPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd`。
- 新镜像 `recovery/macos-bringup/boot-gem-geomfix-smmuskip.img`，41,369,600 bytes，SHA256 `7336ecd5573b4c49b0b6b33c40ac9e19a9222e42e41b87dc53ac97ce394ce607`，用原 BootShim + 新FD(gzip) + 原DTB/ramdisk。**还未刷机**（用户20:29左右已关机，不再让他连续测）。
- 已停掉自动恢复 watcher（原本等 fastboot 就恢复 stock），以免抢在下一试验前。当前设备关机；下次用户方便时需先开机插USB进入 fastboot，再刷该 smmuskip 镜像验证是否越过 stage0→stage1。之后若通过需从屏幕读 stage1/2...；不要再一轮轮要求用户拍照，只在有明确里程碑时请他看一次。
- 当前修改保存 `recovery/macos-bringup/patches/gem-geomfix-and-smmuskip.patch`（基于 uefi-liuqin d03b514 + 外部 codeload submodule 文件，无 .git 历史记录）。当前桌面无摄像头（ioreg 无设备），不能用主机摄像头自动看屏。

## 20:37–20:45：smmuskip 后到达 ArmCpuDxe 异常；根因为 GemIntfProbeDxe 读未映射 0xAE360AC；已禁用 probe、EDL 刷入 no-probe

- 20:33 左右刷 `boot-gem-geomfix-smmuskip.img`（SHA 7336ecd5…ce607，FD 5804f521…007f4）。用户先看到 00 00000000（与之前一样）后关机；随后发来异常照片：`ASSERT [ArmCpuDxe] CpuExceptionHandlerLib.c(438)`，寄存器 **ELR=0xFF1C98C4, LR=0xFF1C90F8, FAR=0xAE360AC, X19=0xAE360AC, SP=0xA764BBA0, ESR=0x96000006 (EC0x25 IL1 ISS6) Data abort translation fault second level**。照片存 `photos/2026-12-28-geomfix-smmuskip-exception*.jpg`。这说明 00→之后并不是坏：smmuskip 已使固件走到 DXE；stage0 后“停住”可能是用户关机早/或 skip 后前进。
- 自动模块定位：用 ELR 模块内偏移必 ≡0x8C4 mod0x1000 枚举 map，再要求指令引 [x19] 且偏移=0：
  - **GemIntfProbeDxe** 基址0xFF1C8000，偏移0x18C4 为 MmioRead32 内 `ldr w0,[x19]`；源码 `INTF1_BASE=0x0AE36000`, `INTF_FRAME_COUNT=0xAC` → 地址正是 **0xAE360AC**，完全匹配。该驱动是开发者只读 DPU tear probe（GemIntfProbeDxe.c），并非启动必需。
  - BootManagerMenuApp 有另一候选 0xFF1BC000 的 `ldr x10,[x19]`（UefiDevicePathLibCatPrint），但源码语义不如 GemIntfProbe 精准。
- 处理：在 gem.dsc 注释 `GemDxeProbeDxe.inf` 与 `GemIntfProbeDxe.inf`；gem.fdf 注释 GemDxeProbeDxe；Include/DXE.inc 注释 GemIntfProbeDxe。重编成功：**FD SHA 34b237f95f74b089fe2ef6ea5ddd84265273c10a6a370dc9a27b1814ff5aef18**，3145728B；FVMAIN剩200字节几乎满（后续改动需腾空间）。新镜像 `boot-gem-geomfix-smmuskip-noprobe.img`，41,369,600B，**SHA256 cc2a97ec92b31191bbe6bdef05ba3bc7334419f9cd8d91a4333721a02d3f8973**。
- 用户把设备进 EDL：20:44 QDL 列表05c6:9008 EFC1EC59；用 `qdl write '4/108422+10100' boot-gem-geomfix-smmuskip-noprobe.img` Firehose 日志 **flashed successfully (39.5MiB)**，`qdl reset` 成功；20:44:43 主机无 fastboot/ADB。当前 boot_a=no-probe geometry+smmuskip 镜像。用户取消了我关于屏幕的询问；未确认是否到启动菜单或是否有新异常。不要擅自 restore（若需Android：可回fastboot刷原厂boot.img，或EDL写4/108422+24576）。
- 保留改动 patch：等本轮后 git diff 存为 `patches/gem-geomfix-smmuskip-noprobe.patch`。

## 20:47–20:50：标准 BdsDxe 修复 — 成功进入 UniXNU 启动菜单（里程碑）

- 用户发来 no-probe 启动日志照片 `photos/2026-12-28-dxe-bdsarch-missing-log.jpg`：DXE 已正确加载 PCD/SimpleFb/Runtime/ArmCpu/… 等，但出现 **`BdsArch Protocol not present!!`**、已发现但未加载 ConPlatformDxe/ConSplitterDxe/GraphicsConsoleDxe/BootGraphicsResourceTableDxe，随后 `ASSERT_EFI_ERROR (Status = Not Found)` / `ASSERT [DxeCore] DxeMain.c(581)`。原因：gem FDF 的 DXE.inc 只包含 QcomBds（vendor BDS），没有标准 MdeModulePkg/Universal/BdsDxe（它才是 gEfiBdsArchProtocolGuid 的提供者）。
- 修改：`gemPkg/Include/DXE.inc` 加 `INF MdeModulePkg/Universal/BdsDxe/BdsDxe.inf`；`gemPkg/Include/APRIORI.inc` 同步加。重编成功：**FD SHA256 31bd5db2fb37270e370b3cec81622030a6291da7900b2469befa2718d6d7b8d7**，3145728B。新镜像 `boot-gem-geomfix-smmuskip-noprobe-bdsfix.img`，41,390,080B，**SHA256 3e49a6f2e347504dbf886d54b2d97000283abba1335523b970778a875a594c2b**。
- 20:48 用户给设备进 EDL 9008，QDL Firehose `write 4/108422+10105` 成功（39.5MiB），reset OK。20:48:29 后用户确认：**进入启动菜单 / UniXNU 画面了！** → 证明 geometry→SMMU skip→disable probes→标准BdsDxe 的整条修复链成功，BDS 已启动。
- 菜单配置：`board.toml` payload.title=`macOS (native, EL1) ThinkBook Plus Gen 5 Tab`，timeout=10，default index0；按键 音量上/下=上下，**电源键=Enter**。下一项应是选默认项启动 macOS/DarwinBoot。当前 boot_a=bdsfix 镜像，设备在菜单。没有再刷/再拍照前等待用户。保存 patch `patches/gem-geomfix-smmuskip-noprobe-bdsfix.patch`。
