// SPDX-License-Identifier: BSD-2-Clause-Patent
// Gem (TB610FU, SM8475) slice-0 link stubs: zeroed/no-op definitions for optional
// sheng-platform display/GPU/UFS/sleep telemetry hooks referenced by the macOS 27.3
// (26C5035r) kernel and ArmCpu/NativeRamBlock archives until gem-specific peripheral
// drivers exist. Slice-0 has no display/GPU/UFS, so all hooks are inert.

typedef unsigned int u32;
typedef unsigned int boolean_t;

/* ArmCpu optional platform sleep/idle hooks & scheduler flags */
void (*arm64_platform_sleep_hook)(boolean_t boot_cpu) = 0;
boolean_t (*arm64_platform_idle_enter_hook)(void *cpu_id, boolean_t no_local_timer,
    boolean_t (*migrate_local_timers)(void)) = 0;
void (*arm64_platform_idle_resume_hook)(void *cpu_id) = 0;
int sheng_sched_has_active_gpu_render(void) { return 0; }
volatile u32 sheng_system_sleeping = 0;

/* Optional display / GPU bundle telemetry referenced by ArmCpu::psciIdleEnter + mac_vfs */
volatile u32 native_external_display_active = 0;
volatile u32 native_legacy_panel_off = 0;
volatile int native_gpu_addon_stage = 0;

/* Direct UFS store readv hook referenced by NativeRamBlock::directReadWrite */
int native_ufs_store_readv(void *reqs, unsigned int count) { (void)reqs; (void)count; return -1; }
