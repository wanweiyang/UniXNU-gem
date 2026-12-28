# Bring-up 镜像/构建产物清单（2026-12-28）

构建环境/历史见上一级报告。大镜像未提交到 git（仓库 .gitignore 约定），见 GitHub Release。

| 文件 | 字节 | SHA-256 | 阶段结论 |
|---|---:|---|---|
| `boot-gem-gzip-probe.img` | 41,369,600 | `4d874dd64c8d702d373f30b479e5c7a93688e80232cc073f840f9f3036266db0` | 已确认 gzip(BootShim+FD) 出现 SEC 诊断输出；是本次首个有效 gzip 对照 |
| `boot-gem-gzip-baseA700.img` | 41,369,600 | `e3d124175ed3f0f2f365a571fecf33ad06a73a55825b3565aa4764bd0e3710c2` | FD_BASE=0xA7000000 对照：仅 Lenovo logo，更早停住，已弃用 |
| `boot-gem-shim-probe.img` | 41,369,600 | `5e5580742075fa27274829dccb725b7612470b8e472c0b6ea6ff689e3a53c693` | BootShimProbe 20秒白带；用户确认白带→SEC彩条：证明 BootShim/SEC 实跑 |
| `boot-gem-geomfix.img` | 41,369,600 | `dd95bd8a8dd4c2e62ba97fe4b51385990a948bfe4c3947d926e3f0aacb84de8e` | 首次 geometry(2880×1800) 修复：显示仍受旧白带残留影响，未最终验证 |
| `boot-gem-shimprobe-geomfix.img` | 41,369,600 | `31619d4293536a1b8728dbabfea47a94b50b25ad6251053c13caee4a1db089d2` | Probe+geometry：照片确认右半屏彩条、00 00000000 清晰可读（geometry 修复成功） |
| `boot-gem-geomfix-smmuskip.img` | 41,369,600 | `7336ecd5573b4c49b0b6b33c40ac9e19a9222e42e41b87dc53ac97ce394ce607` | 绕过 ArmSmmuDetach：随后到 DXE 并暴露 GemIntfProbeDxe 0xAE360AC data abort |
| `boot-gem-geomfix-smmuskip-noprobe.img` | 41,369,600 | `cc2a97ec92b31191bbe6bdef05ba3bc7334419f9cd8d91a4333721a02d3f8973` | 禁用 GemIntfProbeDxe/GemDxeProbeDxe：到 DxeCore 日志 BdsArch Protocol not present |
| `boot-gem-geomfix-smmuskip-noprobe-bdsfix.img` | 41,390,080 | `3e49a6f2e347504dbf886d54b2d97000283abba1335523b970778a875a594c2b` | 最终成功：加标准 BdsDxe 后进入 UniXNU 启动菜单 |

## FD

| 文件 | 字节 | SHA-256 | 说明 |
|---|---:|---|---|
| SILICIUM_UEFI.fd | 3,145,728 | `2721b485a793efb872175627ea324b8374a08814b9e37f73283923ade1a94e9f` | 几何修复初版 (build2) |
| SILICIUM_UEFI.fd | 3,145,728 | `5804f52115e36f1baa153c9d87743e2b1d6a852983afb62329bd28b3286007f4` | + SMMU bypass (build3) |
| SILICIUM_UEFI.fd | 3,145,728 | `34b237f95f74b089fe2ef6ea5ddd84265273c10a6a370dc9a27b1814ff5aef18` | + noprobe (build5) |
| SILICIUM_UEFI.fd | 3,145,728 | `31bd5db2fb37270e370b3cec81622030a6291da7900b2469befa2718d6d7b8d7` | + BdsDxe 最终 (build6) |

所有 8 个阶段镜像与最终构建的 `SILICIUM_UEFI.fd` 在 GitHub Release 资产中。
最终 `boot.img` SHA-256 = `3e49a6f2e347504dbf886d54b2d97000283abba1335523b970778a875a594c2b`。


## GitHub Release

Tag: [`gem-uefi-bringup-2026-12-28`](https://github.com/wanweiyang/UniXNU-gem/releases/tag/gem-uefi-bringup-2026-12-28)

Release assets:
- `boot-gem-geomfix-smmuskip-noprobe-bdsfix.img` — 最终可刷入 boot_a 的成功镜像（`3e49a6f2…a594c2b`）
- `SILICIUM_UEFI-bdsfix.fd` — 最终 UEFI FD（`31bd5db2…7b8d7`，3,145,728 B）
- `gem-uefi-bringup-2026-12-28.tar.gz` — 全部阶段镜像、照片、补丁、脚本、日志、STATUS/HANDOFF 等完整材料
  （约 310 MiB，SHA-256 `e55f1b902c3b3473f593736656eb0bc58c32317785c01800da3bd6d111805638`）

## 完整对话

- `conversation/dialogue.md` — 主 session 的真人 user + 助手可见文字转录（10:56→21:00）。
- `conversation/events.jsonl.gz` — 同 session 的 user/assistant text/tool-call、tool 结果、goal 事件（不含内部 reasoning）。
- `conversation/attachments/` — 8 张用户原始图片。
- `conversation/README.md`、`conversation/metadata.json` — 范围、统计与快照说明。
