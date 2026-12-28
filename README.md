# UniXNU-gem

UniXNU（UEFI 引导 + 补丁 XNU 内核，在非 Apple ARM64 设备上原生运行 macOS 27.3 / 26C5035r）针对
**联想 ThinkBook Plus Gen 5 Hybrid Tab（TB610FU，代号 `gem`，fastboot product `gem_row_wifi`，高通 SM8475 / 骁龙 8+ Gen 1）**
的设备仓库。

> 状态（2026-12-28）：**UEFI → UniXNU 启动菜单已在 TB610FU 真机打通**。从 `boot_a` 启动走过
> BootShim → SEC → DXE → 标准 BdsDxe → BDS 并显示 UniXNU 启动菜单；完整过程、证据照片、补丁和复现步骤见
> [`docs/02-uefi-bringup-2026-12-28.md`](docs/02-uefi-bringup-2026-12-28.md)。
> **macOS/XNU 内核启动和 macOS 安装尚未验证；没有写 macOS 分区。**
> 仓库其余设备字段仍以 `REQUIRED_*` 标注，未确认的子系统不要当成已验证。

## 已确认的设备事实（来自 fastboot / getprop）

| 项 | 值 |
|---|---|
| 型号 / 代号 | TB610FU / `gem`（fastboot `product: gem_row_wifi`） |
| SoC | SM8475（骁龙 8+ Gen 1，`ro.board.platform=taro`），Adreno 730 |
| 屏幕 | 14" 2880×1800 @60Hz（1440×1800×2 双 DSI；Android 用户态报 1800×2880）；MDP `ae00000` + DSI0 `ae94000`/PHY `ae94400`；背光 `panel0-backlight` |
| 触摸 / 笔 | **Elan SPI 触摸**（`spi0.0` @ `990000.spi`，驱动 `elants_spi`，`elan_ktf`；原始 X 0–2596 / Y 0–4071，10 指）+ `ElanPen` 手写笔 |
| 内存 / 存储 | 12 GB（hwboardid `SM8475_12+256_19`）/ 256 GB UFS（`1d84000.ufshc`；`userdata` 0x37B18CE000），A/B 双槽 |
| 无线 / 电源 | WiFi/BT **QCA6490**（`b0000000.qcom,cnss-qca6490`）；PMIC 套件 pmk8350/pm8350/pm8350b/pm8350c/pm8450 |
| 系统 | Android 13 / ZUI 15.1.4069 ROW（user build），内核 5.10.168-android12-9 GKI |
| Bootloader | 已解锁（`unlocked: yes`，slot a），`fastboot boot` 可用性待实测；fastbootd 不支持 `fetch` |
| 分区 | `boot_a/b` 96 MiB、`vendor_boot_a/b` 96 MiB、`dtbo_a/b` 24 MiB、`super` 12 GiB、`vbmeta` 64 KiB |

## 参考仓库

- `UniXNU/UniXNU` — 主仓库（构建驱动、DarwinBoot、组件、文档：https://unixnu.com/zh/porting/steps）
- `epiloguess/UniXNU-asphalt` — 联想 Y700 二代（TB320FC，SM8475）设备仓库（本仓库来源）
- `QPRS-6/liuqin-MacOS` / `AFRIOR/uefi-liuqin` — 小米平板 6 Pro（liuqin，SM8475）完整 macOS 27.3 实机验证路线 + Mu-Silicium UEFI 移植
- `a414339491-source/xiaomi-pad6max-macos` — 小米平板 6 Max 14（yudi，SM8475）移植
- `epiloguess/UniXNU-sm8475-common` — SM8475 公共 SoC 支持（`feeds.toml` 已固定到 commit）

## 目录

```text
board.toml          设备板级配置（draft，含 REQUIRED_* 待填项）
feeds.toml          SoC 源（sm8475-common）pin
configs/            gem_macos_defconfig / gem_macos_ufs_defconfig / userland.toml
dts/gem.dts         设备树骨架（需按实机 /proc/device-tree 填内存、预留区、CPU、外设）
porting.toml        移植记录（各子系统状态，全部 planned）
docs/               硬件清单、移植路线图
```

## 里程碑（详见 docs/01-port-plan.md）

- M0 设备取证：序列号/内存布局/DTB/触摸/面板/WiFi（需要平板重新开启 USB 调试）
- M1 设备仓库：填实 `board.toml` + `dts/gem.dts`，通过 `scripts/package.sh --check`
- M2 UEFI：`uefi-gem`（Mu-Silicium `Platforms/Lenovo/gemPkg`，基于 `uefi-liuqin` 派生）
- M3 内核：Slice 0（XNU at EL1，串口/vc-text 出字）→ `fastboot boot` 冒烟
- M4 存储/显示/输入：UFS root、GOP 显示、触摸
- M5 macOS 27.3 用户态 + GPU（NativeMetal / Adreno730）
