# gem / TB610FU 硬件清单（00-hardware-inventory）

状态图例：✅ 已确认 ｜ ⚠️ 部分确认（值待取证） ｜ ❌ 未知
原始数据保存在 `gem-port/dump/`（getprop、dumpsys input/display、platform_devices、fastboot_getvar、block_byname）。

## 1. 整机与系统

| 项 | 值 | 来源 |
|---|---|---|
| 型号 / 代号 | TB610FU / `gem`（fastboot `product: gem_row_wifi`，`ro.product.board=gem_row_wifi`） | getprop / fastboot |
| 序列号 | `HA20869R`（物理序列 `8SSP69A6PX9RHA19436001H`） | getprop / fastboot |
| 硬件 SKU | `hwboardid: SM8475_12+256_19`（12GB+256GB），`ro.boot.hardware.sku=CMIT_ID-LGSIT-2022`，`vendor.sku=cape`，hw-revision 10000 | fastboot / getprop |
| SoC | SM8475（`ro.soc.model=SM8475`，`soc_id=531`，`machine=CAPEP`，`ro.board.platform=taro`） | getprop / sysfs |
| CPU | 8 核（cpu0–cpu7）；SM8475 标准 1×X2 + 3×A710 + 4×A510（待 `cpu_capacity` 核对） | /proc/cpuinfo |
| 内存 | MemTotal 11,486,452 kB（≈10.95 GiB），CmaTotal 462,848 kB | /proc/meminfo |
| GPU | Adreno 730（`3d00000.qcom,kgsl-3d0`，SMMU `3da0000.qcom,kgsl-iommu`） | sysfs |
| 系统 | Android 13（SDK 33）/ ZUI 15.1.4069 ROW TEST 240611，安全补丁 2024-04-05，user build（`ro.debuggable=0`） | getprop |
| 内核 | 5.10.168-android12-9-gddda66ce8e89（GKI，clang 12.0.5，2024-04-23） | /proc/version |
| 相机（附） | 前：Chicony GC2607；后：LCE S5K3L6；后副：LCE GC5035 | getprop |
| 传感器 | 光感 Goodix gs6155；接近 ST VL53L5 | dumpsys display |

## 2. 显示 ✅

| 项 | 值 |
|---|---|
| 分辨率 / 方向 | 1800×2880（自然竖屏，`installOrientation ROTATION_270`），横屏 2880×1800；density 320（≈242 dpi）；devcheck 标注 14.03" |
| 刷新率 | 仅 1 个 mode：60.0 Hz（display 策略上限写 120，实际 mode 60） |
| HDR / 亮度 | HDR 类型 [1,2,3]（HDR10/HDR10+/Dolby Vision），maxLuminance 420 nits；圆角半径 40px |
| 帧缓冲 | DRM `card0-DSI-1`（另有 DP-1 / Virtual-1）；背光 `panel0-backlight` |
| 显示控制器 | `ae00000.qcom,mdss_mdp`；DSI ctrl0 `ae94000` / phy0 `ae94400`；DSI ctrl1 `ae96000` / phy1 `ae96400`；DP `ae90000` |
| 面板 IC / 驱动 | ⚠️ 未确认（需 stock DT 或 kernel config） |

## 3. 输入 ✅

| 项 | 值 |
|---|---|
| 触摸 IC / 总线 | **Elan SPI 触摸**：`spi0.0`（控制器 `990000.spi`），驱动 `elants_spi`，sysfs 节点 `elan_ktf`（spi_iap / spi_tp_reset / drv_version 等） |
| 触摸设备名 | `Elan Touchscreen ori-7`；原始坐标 X 0–2596、Y 0–4071，slot 0–9（10 指），resolution 12 |
| 手写笔 | `ElanPen`（Sources: TOUCHSCREEN｜STYLUS） |
| 按键 | `pmic_pwrkey`（电源）、`pmic_resin`（音量）、`gpio-keys` |
| 音频 | `waipio-qrd-snd-card`（复用 SM8450 waipio 声卡命名）；codec amp：`tasdevice-codec`（i2c 3-004c） |

## 4. 存储 / 连接 ✅

| 项 | 值 |
|---|---|
| UFS | `1d84000.ufshc`，apps-smmu `15000000.apps-smmu`；`userdata` 0x37B18CE000（≈223 GiB）；`super` 0x300000000（12 GiB）；A/B 双槽 |
| 关键分区 | boot_a/b 0x6000000、vendor_boot_a/b 0x6000000、dtbo_a/b 0x1800000、vbmeta 0x10000、metadata 0x1000000、recovery_a/b、uefi_a/b、abl/xbl/tz/hyp/aop/modem/dsp/bluetooth 等（完整 114 个，见 dump/block_byname.txt） |
| USB | `a600000.dwc3` / `a600000.ssusb`；redriver `ps8768-redriver`（i2c 4-0068）；repeater `eusb2-repeater`（4-004f）；`fsa4480`（4-0042/43） |
| WiFi / BT | **QCA6490**：`b0000000.qcom,cnss-qca6490`（WCN6855 系）；MAC Wi-Fi 74:be:f3:ac:74:0b / BT 74:be:f3:ac:74:0a |
| PCIe | `1c00000.qcom,pcie`、`1c08000.qcom,pcie`、`pcie1_msi@17110040` |
| 串口候选 | `894000.qcom,qup_uart`、`99c000.qcom,qup_uart`（调试 UART 出口待确认） |
| 定时器 / RSC | `17420000.timer`、`17a00000.rsc` |
| TZ log / IMEM | `146aa000.qcom,msm-imem`、`146aa720.tz-log` |

## 5. 电源 / PMIC ✅

- SPMI：`c42d000.qcom,spmi`；PMIC：`pmk8350`、`pm8350`、`pm8350b`（含 `hv-haptics@f000`）、`pm8350c`、`pm8450`
- 充电/电量计：`battery`、`usb`、`wireless`、`ucsi-source-psy-*`（PMIC GLINK UCSI1/2 + PM8450）
- 外挂 PMIC：PM8008i/j（`994000.i2c`，相机供电）、`fan53870-regulator`（7-002f）、`hybrid_ec`（5-005c）

## 6. 设备树（stock DT）

- `/proc/device-tree` 仅可列目录，属性文件被 SELinux 拒绝（shell 域 `Enforcing`，`ro.debuggable=0`，无 root）；**reg 值（DRAM bank 基址/大小、reserved-memory 大小、splash 地址）尚未取到**。
- 已从目录名拿到的 reserved-memory 共 50 项（见 `dump/reserved_memory_names.txt`），带地址者如：
  - `ramoops@0x9fe00000`（pstore），`hyp_region@80000000`，`xbl_dtlog@80600000`，`xbl_ramdump@80640000`，`aop_image@80800000`，`aop_cmd_db@80860000`，`aop_config@80880000`，`tme_crash_dump@808a0000`，`tme_log@808e0000`，`uefi_log@808e4000`，`smem@80900000`，`cpucp_fw@80b00000`，`cdsp_secure_heap@80c00000`，`video@85700000`，`adsp@85e00000`，`slpi@88000000`，`cdsp@89900000`，`ipa_fw@8b900000`，`ipa_gsi@8b910000`，`gpu_microcode@8b91a000`，`spss@8ba00000`，`spu_tz@8bb80000`，`spu_modem@8bbe0000`，`mpss@8bc00000`，`tz_stat@e8800000`，`tags@e8900000`，`qtee@e9b00000`，`cvp@9ee00000`，`camera@9f500000`，`xbl_sc@a6e00000`，`global_sync@a6f00000`，`qheebsp@e0000000`，`cpusys_vm@e0600000`，`hyp_reserved@e0a00000`，`trust_ui_vm@e0b00000`，`trust_ui_vm_qrtr@e55f3000`，`trust_ui_vm_vblk0_ring@e55fc000`，`trust_ui_vm_swiotlb@e5600000`
  - 无地址名：`splash_region`、`adsp_heap_region`、`audio_cma_region`、`camera_region` 外的 `cnss_wlan_region`、`demura_heap_region`、`linux,cma`、`mem_dump_region`、`non_secure_display_region`、`qseecom_region`、`qseecom_ta_region`、`sdsp_region`、`sp_region`、`user_contig_region`、`va_md_mem_region`
- `memory` 节点含 `ddr_device_type`（无 reg），另有 `ddr-regions/region0..2`、`sram@17D09400/scp-shmem@0`、`qcom,board-id`、`qcom,msm-id`、`cluster-device`、`hypervisor` 等节点。
- ⚠️ 取 DT 全文的可行路径（待选）：
  1. 官方固件包（ZUI 17.1.079 线刷包 ≈5.4 GB）中解 `boot.img` / `vendor_boot.img` / `dtbo.img`（本机网速约 330 KB/s，需数小时，适合后台跑或由老板提供文件）
  2. 构建/借用同 KMI（GKI 5.10 android12-9）的 boot.img 走 `fastboot boot` 拿 root 后 dump（实验性）
  3. 从 Lenovo 开源内核包拿 `arch/arm64/boot/dts/.../gem*.dts`（需找到下载地址）

## 7. 取证命令速查（adb 已授权，`HA20869R`）

```sh
adb -s HA20869R shell getprop > dump/getprop.txt
adb -s HA20869R shell dumpsys input > dump/dumpsys_input.txt
adb -s HA20869R shell dumpsys display > dump/dumpsys_display.txt
adb -s HA20869R shell 'ls /sys/bus/platform/devices' > dump/platform_devices.txt
adb -s HA20869R shell 'ls /proc/device-tree/reserved-memory' > dump/reserved_memory_names.txt
adb -s HA20869R reboot bootloader && fastboot getvar all > dump/fastboot_getvar.txt && fastboot reboot
```

## 9. 设备树取证结果（2026-12-27 晚，来自官方固件，替代 §6 的缺口）

来源：lolinet 镜像的官方固件 `TB610FU_ROW_OPEN_USER_Q00002.0_V_ZUI_17.1.079_ST_250513.zip`（5.38 GB），用 HTTP Range 只取了 3 个条目（≈31 MiB 压缩）存于 `gem-port/dump/fw/`：

| 文件 | 内容 |
|---|---|
| `..._boot.img` | boot v4：GKI 内核 46.85 MB + ramdisk 1.42 MB（无 DTB、无 cmdline） |
| `..._vendor_boot.img` | vendor_boot v4：vendor_ramdisk 11.04 MB；**尾部追加 14 个基础 DTB**（Cape/CapeP/Diwali/Waipio 等 SoC 级） |
| `..._dtbo.img` | DTBO 表 77 项，**全部是 overlay fragment**（按 board-id/msm-id/PMIC 选择） |

- 本机 DT = 基础 **`CapeP SoC`**（`base_capep_soc.dtb`，3129 节点，585796 B）+ overlay **第 16 号 `Cape QRD with PM8008`**；已用平板 `/proc/device-tree/reserved-memory` 节点名核对：基础 52 项 + overlay 的 `splash_region` = 设备实际 53 项（完全一致）。
- **splash_region**：`0xb8000000`，大小 `0x2b00000`（43 MiB），label `cont_splash_region`
- **ramoops**：`0x9fe00000`，大小 `0x400000`（4 MiB），`compatible="ramoops"`（在低 2GB 的 bank0 内，不在 6 GiB XNU 窗口内）
- **reserved-memory**：52 个固定项全部地址/大小已解出并写入 `UniXNU-gem/dts/gem.dts`（动态容器 audio_cma/cnss_wlan/qseecom 等无固定 reg 未列）
- **面板**：overlay16 的 `qcom,mdss_dsi_samsung_wqxga_video`（"Dual Samsung wqxga video mode dsi panel"，单边 1440×1800，双 DSI 合成 2880×1800@60，24bpp，video 模式，`bl_ctrl_i2c`，HDR 开启，phy-timings 0x00 22 08 08 19 23 09 08 09 02 04 00 1c 0d）
- **触摸**：overlay16 `fragment@65`：`elants_spi@0` 挂在 `qupv3_se4_spi`（SPI SE4，即 `990000.spi`）；`spilevel-gpio` pin 9、`tsctrl-gpio` pin 1、`qcom,display-panels` 指向上述面板；另有通用 `focaltech@0` 节点（参考板遗留，设备实际驱动是 `elants_spi`）
- **CPU**：8 核 `/cpus/cpu@0,100..700`，`qcom,kryo`，MPIDR reg 0x000/0x100…0x700（标准 SM8475）
- **DRAM bank**：基础 DT 的 `/memory` reg 是 `[0,0,0,0]` 占位（ABL 运行时填）；`/ddr-regions` 在 DTB 中为空节点（ABL 运行时补 3 个 region），故 bank 布局仍只能沿用 SM8475 12GB QRD 参考（5 bank）：`0x80000000+0x6a000000`、`0xed900000+0x12700000`、`0x800000000+0x39900000`、`0x840000000+0xc0000000`、`0x900000000+0x180000000`；XNU 窗口取最后一段 6 GiB。**需在 slice 0 上机确认**。
- 说明：`vendor_boot` 头里 `dtb_size=0` 但物理上在 ramdisk 之后追加了 14 个 DTB（Lenovo 的打包方式）；`dtbo.img` 尾部 `AVB0` 指纹为 `Lenovo/TB610FU/TB610FU:12/SKQ1.230401.001/S011893_250513_ROW:user/release-keys`。
