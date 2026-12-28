# gem UEFI 启动链路打通实录 — 2026-12-28

设备：Lenovo ThinkBook Plus Gen 5 Hybrid Tab **TB610FU**（`gem` / `gem_row_wifi`，SM8475，12 GB / 256 GB，A/B 槽，bootloader unlocked）。

**已验证结果（真机）：**从 `boot_a` 刷入的 macOS bring-up 镜像可以走完
**BootShim → SEC → DXE → 标准 BdsDxe → BDS → UniXNU 启动菜单**。
用户确认屏幕出现了 UniXNU 启动菜单。

**未验证 / 未做：**选择菜单项后的 DarwinBoot/XNU 引导尚未确认；没有 XNU 启动成功证据；
没有 macOS 根卷/安装；UFS 没有写入；Android 当前尚未恢复。不要把本记录当成“macOS 已启动/已安装”。

- 最终 `boot_a` 镜像：`boot-gem-geomfix-smmuskip-noprobe-bdsfix.img`
  - 41,390,080 bytes
  - SHA-256 `3e49a6f2e347504dbf886d54b2d97000283abba1335523b970778a875a594c2b`
  - FD SHA-256 `31bd5db2fb37270e370b3cec81622030a6291da7900b2469befa2718d6d7b8d7`
- 固件源码提交：`wanweiyang/uefi-liuqin` main **`7cc31c5e55ad02dbc6669501c28eed99b8da79d4`**
  https://github.com/wanweiyang/uefi-liuqin/commit/7cc31c5e55ad02dbc6669501c28eed99b8da79d4
- 证据照片/日志/补丁/脚本：本目录 `bringup-2026-12-28/`。
- 完整对话（10:56–21:00 的真人消息与助手可见回复）、8 张用户原图与事件数据：
  [`bringup-2026-12-28/conversation/README.md`](bringup-2026-12-28/conversation/README.md)。

## 一句话复盘：四个真实卡点

| # | 现象 | 根因 | 修复 |
|---|---|---|---|
| 1 | SEC 色带横跨整屏、底部 hex 乱码 | `gem.dsc` 的 framebuffer 仍用 liuqin 的 1800×2880；gem 实为 2880×1800 方向。`Sec.c` 还硬编码 stride=1800 | PCD 改 2880×1800；`Sec.c` 的 stride/半屏/hex 布局改用 `PcdFrameBufferWidth/Height` |
| 2 | 正常几何后，屏幕停在 `00 00000000` | `SecMain` 在 stage0 与 stage1 之间只调用 `PlatformInitialize()` → `ArmSmmuDetach(MdpStreams…)`，此板会卡住 | 暂在 `PlatformSecLib/PlatformSec.c` **绕过 `ArmSmmuDetach`**；这是 bring-up 临时措施，需后续实现正确 detach |
| 3 | DXE 跑到 ArmCpuDxe 异常画面：`FAR=X19=0xAE360AC`，ELR=0xFF1C98C4，ESR=0x96000006（EL1 数据 abort，二级页表 translation fault） | 用 map + 反汇编反推出 ELR 位于 `GemIntfProbeDxe` 的 `MmioRead32`；源码硬编码 `INTF1_BASE=0xAE36000` 并读 `+0xAC`（DPU tear probe）→ 未映射地址 | 从 gem DSC/FDF 移除诊断驱动 `GemIntfProbeDxe` 及旧 1800 宽度的 `GemDxeProbeDxe` |
| 4 | DxeCore 日志 `BdsArch Protocol not present!!`，`ASSERT [DxeCore] DxeMain.c(581)`，之后停在日志而不是菜单 | gem FDF `Include/DXE.inc` 只有 vendor `QcomBds`，**缺标准 `BdsDxe`**（它才生产 `gEfiBdsArchProtocolGuid`） | `Include/DXE.inc` 与 `Include/APRIORI.inc` 加入 `MdeModulePkg/Universal/BdsDxe/BdsDxe.inf` |

修复链完成后：**进入 UniXNU 启动菜单**。

## 过程与证据

### 0. 装在哪里：boot_a 不是空的

这台机器 `fastboot boot` 返回 `unknown command`（ABL 不支持临时启动），所有 bring-up 都用
`boot_a`。测试镜像的结构（原产物 `images/gem-macos-4k/boot.img`，SHA `8b95c0a4…bc87`）：

- Android boot v4 头（4K page）
- gzip(`BootShim` 0xc0 B + `SILICIUM_UEFI.fd` 0x300000 B) + 末尾 DTB（586,518 B）
- `UNXNFAT1` 打包 payload ramdisk（40,221,392 B）
- 全零 AVB 签名占位

即：`boot_a` 里早就放了**引导镜像/内核载荷**；之前“未安装 macOS”仅指没有持久 macOS 系统盘。
每次失败后的恢复都是 fastboot 或 EDL 写回原厂 15.1.383 `boot.img`。

### 1. gzip 与诊断 BootShim：证明 BootShim 确实执行

- `kernel_compression=none` 的原始构建会很快回 fastboot；把它改为 gzip( BootShim+FD ) 后能看到
  SEC 的诊断颜色。最终构建当然用 gzip。
- 源码自带 `BootShim/BootShimProbe.S`：进入 FD 前先把 framebuffer 顶部 4 MiB 涂白并停留
  20 秒，然后才拷贝 FD 并跳转。我们用主机 clang 编译并在真机看到：
  - 顶部白带 ≈20 秒：**BootShim 执行**
  - 白带消失变成 8 条彩带：**进入 SEC**、SEC 的 `SecEntry` 20→27 阶段色带开始工作

照片：`bringup-2026-12-28/photos/2026-12-28-simprobe-white-band.jpg`、
`.../2026-12-28-simprobe-sec-bands-upright.jpg`。

### 2. 修正 display geometry（最重要的一步）

**证据：**
- gem 文档 `Platforms/Lenovo/gemPkg/PORTING.md` 记述面板为 Dual Samsung wqxga
  `1440×1800 ×2 = 2880×1800@60`；但 `gem.dsc` 的 PCD 是 **1800×2880**（照抄 liuqin）。
- gem DTB 的 `/soc/spi@990000/elants_spi@0/lcm_resolution = <2880 1800>`（大端）。
- 旧照片里 `SecBand` 本应只画右半屏（20..39），实际横跨整屏，hex 字全乱码。
- 修改后照片：彩条只占右半屏上部，左上有绿色 stage0 色条，并清晰显示 **`00 00000000`**。

**改动：**`gem.dsc` 将 `PcdFrameBufferWidth/Height` 改为 2880/1800。为了让 UEFI 自己的 SEC
诊断也能正确排版，`Silicon/Silicium/SiliciumPkg/Sec/Sec.c` 不再硬编码 1800：用
`PcdFrameBufferWidth/Height` 计算 stride、左右半屏、色带 Y0、hex 日志 Y0；`Sec.inf` 的
`[FixedPcd]` 加入这两个 PCD。

照片：`2026-12-28-geomfix-right-half-bands.jpg`、
`2026-12-28-geomfix-stage0-readable.jpg`。

> 注：`A7000000` 基址尝试与 `A7100000` 的最终方案相比只得到 Lenovo logo、更早停住，已弃用；
> 最终保留 A7100000。详见 STATUS 日志。

### 3. stage0 后卡住：SMMU detach

- 正常几何下，stage0 显示 `00 00000000` 后不再进入 stage1。`SecMain` 的顺序是
  `SecBand(0)→SecLogHex(0)→SecHold(2)→PlatformInitialize()→SecBand(1)→SecLogHex(1)`。
- 当时 `PlatformInitialize()` 唯一工作是 `ArmSmmuDetach(MdpStreams[])`
  （`ArmSmmuDetachLib`，SMMU base 0x15000000、size 0x200000）。
- 跳过它后 UEFI 继续走到 DXE。**这是临时绕过；原 detach 需要按 gem 的 SMMU/stream 映射后恢复。**

改动：`Platforms/Lenovo/gemPkg/Library/PlatformSecLib/PlatformSec.c`。

### 4. DXE 异常：GemIntfProbeDxe 读未映射寄存器

跳过 SMMU detach 后，屏幕出现 ArmCpuDxe 异常寄存器/栈转储（见
`2026-12-28-geomfix-smmuskip-exception.jpg`、`...exception2.jpg`）：

```
ASSERT [ArmCpuDxe] CpuExceptionHandlerLib.c(438): ((BOOLEAN)(0==1))
X19  = 0x000000000AE360AC      # 也等于 FAR
ELR  = 0x00000000FF1C98C4
LR   = 0x00000000FF1C90F8
SP   = 0x00000000A764BBA0      # UEFI stack
ESR  = 0x96000006
ESR: EC 0x25 IL 0x1 ISS 0x6
Data abort: Translation fault, second level
```

用本次 EDK2 的 `.map` + PE 反汇编定位（模块基址页对齐）：
- **`GemIntfProbeDxe`** 载入基址假定 0xFF1C8000 → ELR 偏移 0x18C4 在 `MmioRead32` 内，
  指令是 `ldr w0,[x19]`；X19=0xAE360AC。
- 源码 `Drivers/GemIntfProbeDxe/GemIntfProbeDxe.c`：`INTF1_BASE = 0x0AE36000`，
  `INTF_FRAME_COUNT = 0xAC`，`SafeRead` 直接 `MmioRead32(INTF1_BASE+Offset)`。
  0xAE36000+0xAC = **0xAE360AC**，恰好是 FAR。该 DPU INTF_1 地址未映射 → data abort。
- 它是开发阶段的只读 DPU tear probe，不是启动链必需。

处理：gem DSC 中注释掉 `GemIntfProbeDxe.inf`、`GemDxeProbeDxe.inf`；`gem.fdf` 注释
GemDxeProbeDxe；`Include/DXE.inc` 注释 GemIntfProbeDxe。再编后 DXE 不再在该处崩。

### 5. BdsArch 缺失：标准 BdsDxe 加入 FDF

删除 probe 后，下一个清晰屏幕日志（`2026-12-28-dxe-bdsarch-missing-log.jpg`）显示
大量驱动加载：CapsuleRuntimeDxe、RealTimeClock、UniXNUDxe、SetupBrowser、PcdDxe、
SimpleFbDxe、RuntimeDxe、ArmCpuDxe 等；然后：

```
BdsArch Protocol not present!!
Driver 51CCF399-… was discovered but not loaded!!
…
ASSERT_EFI_ERROR (Status = Not Found)
ASSERT [DxeCore] DxeMain.c(581): ...
```

原因：`Platforms/Lenovo/gemPkg/Include/DXE.inc` 只有
`Binaries/liuqin/Modules/QcomBds/QcomBds.inf`，没有标准
`MdeModulePkg/Universal/BdsDxe/BdsDxe.inf`。`SiliciumPkg.dsc.inc` 已经编译 BdsDxe，
但 gem 的 FDF include 没把它放进 FV。

修复：把 `INF MdeModulePkg/Universal/BdsDxe/BdsDxe.inf` 加入 gem 的
`Include/DXE.inc`（同时在 `Include/APRIORI.inc` 加入，照其它平台）。重编后刷入，
**出现 UniXNU 启动菜单**（用户实机确认；无单独的菜单照片）。

## 复现

### 1) 编译 UEFI

源码：`uefi-liuqin` @ `7cc31c5e55ad02dbc6669501c28eed99b8da79d4`；`UniXNU` 主仓与
`UniXNU-gem` 采用已锁定的提交。本次在 macOS 26.6.2 arm64 上用 Apple clang + NDK
LLVM（clang/lld-link/llvm-objcopy/llvm-nm/llvm-lib）以 CLANGPDB 编译，未用 Xcode。

- 需要的 `uefi-liuqin` submodule：`Mu_Basecore`、`Common/Mu`、
  `Common/Mu_OEM_Sample`、`Silicium-ACPI`、openssl、`Binaries/liuqin`；
  UniXNU 所需组件：`drivers/ArmDTPlatform`、`ArmCpu`、`kits/XnuPrelink`、
  `drivers/DarwinBoot`、`GopFramebuffer`、`AppleKeyStoreState`、`SoftwareAES`。
  此次因 GitHub git 子模块网络失败，用 codeload 的**固定 commit tarball**解压到对应目录。
  还需补 Mu_Basecore 内嵌 `BrotliCompress/brotli`、`MipiSysTLib/mipisyst`、`BaseFdtLib/libfdt` 等。
- 应用 `Resources/MuPatches/{AsmMacroLib,Auth-Service,Boot-Manager,Timer,Usb-Bus}.patch`
  到 `Mu_Basecore`。
- 先编译 `Mu_Basecore/BaseTools/Source/C`（`make -j8`）；本机输出 `GenFw` 等工具。
- 完整环境/调用见 `bringup-2026-12-28/scripts/build-uefi-env.sh`
  （其中路径为本次 `/tmp` 绝对路径，照环境调整；`CLANG_BIN` 指向含
  `clang/lld-link/llvm-objcopy/...` 的目录与 `llvm-objcopy`）。
- 关键编译参数：
  `-p Platforms/Lenovo/gemPkg/gem.dsc -a AARCH64 -b DEBUG -t CLANGPDB -n 8
   -D FD_BASE=0xa7100000 -D FD_SIZE=0x300000 -D FD_BLOCKS=0x300
   -D ENABLE_SECUREBOOT=0 -D MEMORY_PROTECTION=TRUE -D SHIP_MODE=FALSE
   -D DEVICE_MODEL=gem -D UNIXNU=1 -D BUILDID_STRING=gem-el1-slice0`
- 输出 `Build/gemPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd`。最终构建的日志在
  `bringup-2026-12-28/logs/gem-uefi-build6.log`。
- FVMAIN 可用空间很小（最终构建余 560 bytes），再添加模块需要腾空间。

### 2) 打包 boot_a 镜像

原版 `images/gem-macos-4k/boot.img`（42 MiB 原始产物，SHA `8b95c0a4…bc87`） +
新 FD。用 `bringup-2026-12-28/scripts/pack_boot_image.py`：

```sh
python3 pack_boot_image.py --original boot.img --fd SILICIUM_UEFI.fd --out boot-bdsfix.img
```

- Python 3.9 的 zlib 复现出的字节完全等于真机成功镜像 SHA `3e49a6f2…a594c2b`。
- Python 3.11 会因为 zlib gzip 流字节不同得到另一个 SHA，但解压后的
  BootShim+FD/DTB 完全相同。要逐字节复现请用系统 Python 3.9。
- 脚本会校验并保留原 BootShim、DTB、ramdisk、零签名，只更新 kernel_size。

### 3) 写入/恢复

成功路径（本次）：Android 关机 → 用户进入 EDL 9008 → host `qdl` Firehose：
`write 4/108422+10105 boot-gem-…-bdsfix.img`（LUN4，扇区109k起始108422；镜像文件 10105 扇区），
日志 `flashed … successfully (39.5 MiB)`，再发 `reset`。也可以按常规 `fastboot flash boot_a`
（需要 fastboot 枚举）。写后日志和重编产物保存在 `docs/bringup-2026-12-28/logs/`。

恢复 Android：把官方 15.1.383 `boot.img`（SHA `3ce9e6b2…bba713`，由官方 ZIP CRC 校验）
写回 `boot_a`（fastboot，或 EDL Firehose `4/108422+24576` 扇区），`set-active=a`，
重启。不要改其它分区。

## 当前状态与下一步

- 当前 `boot_a` = 最终 bdsfix 镜像；设备停在 **UniXNU 启动菜单**状态（菜单 10 秒超时后
  默认启动，可人工选择；具体选中后的状态尚未收到新照片）。**Android 尚未恢复**。
- 下一步：在菜单选择默认项 **`macOS (native, EL1) ThinkBook Plus Gen 5 Tab`**
  （音量上/下=上下，电源键=Enter；10 秒超时自动默认项），观察 DarwinBoot/XNU 日志。
- 需要尽快处理：`ArmSmmuDetach` 的绕过是临时诊断；正式路径要验证并恢复正确的
  SMMU detach/stream 配置。然后再推进 UFS/root、显示驱动、macOS 安装分区。
- **未做 macOS 持久安装，未写 macOS 分区，未改 UFS。** 所有成功只到启动菜单。

## 附件索引

`bringup-2026-12-28/`
- `conversation/`：完整对话 `dialogue.md`、带工具调用的事件数据 `events.jsonl.gz`、
  8 张用户原始图片 `attachments/`、README/metadata。内部 reasoning、system prompt 不收录。
- `photos/`：截图（白带、SEC 色带、geometry 前后、异常寄存器、BdsArch 日志）。
- `patches/gem-geomfix-smmuskip-noprobe-bdsfix.patch`：对应 uefi-liuqin 6 个改动文件 diff
  （与提交 `7cc31c5` 内容一致；该提交还改了 PORTING.md 文档）。
- `scripts/build-uefi-env.sh`、`scripts/pack_boot_image.py`、`scripts/repack_*.py`。
- `logs/STATUS-through-2026-12-28.md`：实时工作记录全文（含更早的失败和恢复细节）。
- `logs/gem-uefi-build6.log`、`logs/qdl-write-bdsfix.log` 等原始日志。
- GitHub Release 资产（本目录外）：最终 boot 镜像、UEFI FD，以及完整 `macos-bringup` 归档
  （见仓库 Releases / `docs/ARTIFACTS.md`）。
