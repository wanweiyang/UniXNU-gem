# gem（TB610FU）UniXNU macOS 27.3 移植路线图（01-port-plan）

> 2026-12-28 进展：M2 UEFI→BDS→UniXNU 菜单已实机打通，见 [`02-uefi-bringup-2026-12-28.md`](02-uefi-bringup-2026-12-28.md)。以下计划保留作早期记录。


目标：在联想 ThinkBook Plus Gen 5 Hybrid Tab（TB610FU / gem / SM8475）上原生运行 macOS 27.3（26C5035r，XNU 12377 系）。

## 参考路线（按相关度排序）

| 仓库 | 机型 | 为什么参考 |
|---|---|---|
| `epiloguess/UniXNU-asphalt` | 联想 Y700 二代 TB320FC（SM8475） | 同 SoC + 同厂商；本仓库脚手架来源（host 侧完成，尚未上机验证） |
| `QPRS-6/liuqin-MacOS` | 小米平板 6 Pro（SM8475 / Adreno 730） | **唯一完整实机跑通 macOS 27.3 桌面**的 SM8475 路线：UFS/HFS 分区、NativeMetal V2、WiFi/蓝牙/音频/触摸 |
| `AFRIOR/uefi-liuqin` | 同上 | Mu-Silicium UEFI（`Platforms/Xiaomi/liuqinPkg`，SM8475 家族共享 glue 在 `Platforms/Nothing/pongPkg`） |
| `a414339491-source/xiaomi-pad6max-macos` | 小米平板 6 Max 14（yudi，SM8475） | 14 寸 SM8475 平板，显示/触摸/120Hz 参考 |
| `UniXNU/UniXNU` + `epiloguess/UniXNU-sm8475-common` | 框架 + SM8475 SoC 公共支持 | 构建驱动、DarwinBoot、profiles |

## 里程碑与闸门

| 阶段 | 内容 | 产出 / 通过标准 | 依赖 / 风险 |
|---|---|---|---|
| **M0 设备取证** | 平板开启 USB 调试；dump `/proc/device-tree`、CPU、内存、触摸/面板/UFS/WiFi | `docs/00-hardware-inventory.md` 全部 ⏳ 变 ✅ | 需老板在平板上点几下（见下） |
| **M1 设备仓库** | 用取证数据填实 `dts/gem.dts`（memory/reserved-memory/splash/ramoops）、`board.toml` 的 `REQUIRED_*` | `dtc` 编译通过；`scripts/package.sh --check` 通过 | 需要 UniXNU 主仓库（克隆中，见“网络”） |
| **M2 UEFI gemPkg** | 基于 `uefi-liuqin` 新建 `Platforms/Lenovo/gemPkg`（显示/USB/按键/内存/Dispcc）；对 gem 的 DTB 初始化 | `SILICIUM_UEFI.fd` 能在平板上出 UniXNU 菜单 | **最大未知数**：新 EDK2 平台包；无串口日志路径 |
| **M3 Slice 0 内核** | kernel 编译 + `fastboot boot` 内存启动，vc-text 出字，停在 `no root` | 屏幕看到 XNU 内核日志 | 构建需要 macOS + Xcode/iphoneos SDK + ~40 GiB（见下） |
| **M4 存储/显示/输入** | UFS（AsphaltUfs 或 liuqin ShengUfs + HFS 窗口）、display kext、触摸驱动 | 挂根卷、桌面出现、触摸可用 | 触摸 IC 未知；禁止写 userdata，需先定测试分区 |
| **M5 macOS 用户态 + GPU** | NativeMetal / Adreno 730、WiFi/蓝牙、音频 | 可日常使用的 macOS 27.3 | 复用 liuqin migration 产物 |

## 当前阻塞 / 环境限制

1. **平板未授权 adb**：解锁清空数据后 `dev.default` 重置为未授权（`adb devices` → `unauthorized`）。需在平板上：完成开机向导 → 设置→关于平板→连续点 ZUI 版本 7 次 → 开发者选项 → 打开「USB 调试」→ 弹窗「允许 USB 调试」。
2. **本机构建能力不足**：macOS 26.3 只有 Command Line Tools（无 `xcodebuild` / iphoneos SDK），8 GB 内存，磁盘可用仅 ~15 GiB；而 IPSW ≈15 GB + 构建产物需 30-40 GiB。→ 计划走 **GitHub Actions macOS runner**（`UniXNU` 自带 macOS build workflow；`gh` 已登录 `wanweiyang`）。
3. **网络被限速**：GitHub git clone 约 25 KB/s 且 6 分钟后断流（UniXNU 主仓库 27 MB 未拉完）。→ 用 tarball / sparse checkout 分次取，或直接在 GitHub 侧 fork + Actions 构建，少在本地拉大仓库。

## 下一步（按顺序）

1. 老板在平板上完成上述 4 步（完成向导 + 开启 USB 调试 + 允许授权）。
2. 我执行 M0 取证脚本，回填 `docs/00-hardware-inventory.md`。
3. 填实 `dts/gem.dts` + `board.toml`（M1），拿到 UniXNU 后跑 `package.sh --check`。
4. 起 `uefi-gem`（M2）：先 diff `liuqinPkg` / `pongPkg` / `asphaltPkg`，列出 gemPkg 最小驱动集合，找 gem 的串口/日志出口。
5. fork UniXNU 并在 GitHub Actions 上做第一次 macOS-runner 编译（M3）。
