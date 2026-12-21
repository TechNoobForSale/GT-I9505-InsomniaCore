# GT-I9505 InsomniaCore

InsomniaCore is the home of **Insomniac-S4**, a kernel for the Galaxy S4 GT-I9505 (jfltexx, Snapdragon 600 APQ8064AB, Krait 300 + Adreno 320) on LineageOS 15.1 / Android 8.1. The base is the JDCTeam SIDEcore 2.17 kernel from JDCTeam Optimized LineageOS 15.1 Release 06. On top of that it adds an **opt-in CPU overclock** and an **opt-in GPU overclock that really changes the GPU clock**, both controllable from SmartPack.

**Current release: Insomniac-S4 S4OC5** (`uname -r` 3.4.112-Insomniac-S4). It is S4OC4, the first public release, with the CPU's 2268/2349 MHz steps replaced by 2187/2214 MHz. On hardware, 2268 and 2349 hung the phone the instant they were selected, even at 1.375 V, while 2133 passes 100 mV under its default (see [S4OC5](s4oc2/S4OC5.md)). Every S4OC3 GPU step was confirmed with the SoC's own clock counter, and 3DMark Ice Storm Unlimited at 2052 MHz CPU + 500 MHz GPU gains about 6 % in graphics. The steps above 2133 MHz (CPU) and 500 MHz (GPU) are silicon lottery: they are there for good chips, not promised for every chip.

## What it does

* **Boots at stock speeds, always.** CPU at 1890 MHz, GPU at 450 MHz. Nothing is overclocked until you turn it on, and every reboot returns to stock.
* **CPU overclock:** 1971, 2052, 2133, 2187 and 2214 MHz. 1971 to 2133 use that chip's own 1890 MHz voltage plus 37.5, 75 or 112.5 mV. 2187 and 2214 start 25 and 50 mV above 2133 and are meant to be tuned. Nothing goes above 1.40 V, the top of the CPU supplies' fine voltage band. Which steps exist depends on your chip's PVS bin (see [S4OC2](s4oc2/README.md), [S4OC4](s4oc2/S4OC4.md) and [S4OC5](s4oc2/S4OC5.md)). You enable them with one switch, `/sys/devices/system/cpu/cpufreq/oc_unlock`.
* **GPU overclock:** 487.5, 500, 512.5, 525, 538 and 564 MHz, selected with `/sys/class/kgsl/kgsl-3d0/gpu_oc` (0 to 6). The kernel retunes PLL15, the GPU's only fast clock source, at the stock 1.15 V. This is a real clock change, not a renamed table entry. Earlier "487 MHz" S4 kernels left PLL15 at 900 MHz on the AB chip, so their GPU kept running at 450 MHz. See [S4OC3](s4oc2/S4OC3.md) and [S4OC4](s4oc2/S4OC4.md).
* **The CPU and GPU switches are independent**, and both reset to 0 on every boot.
* **Throttling at 95 °C:** the kernel's msm_thermal is set to 95/100 °C. The ROM's thermald takes over thermal control at boot, though, so the separate thermald zip moves its thresholds up 10 °C. That zip is optional and reversible.
* Everything else is unchanged from Release 06: all stock frequencies and voltages, and the kernel config. There is no RAM overclock.

### Measured on a GT-I9505 (PVS ≥ 2, S4OC3)

| Test | Result |
|---|---|
| Boot | cpuinfo_max 1890000, `oc_unlock` 0, OC rows 1971/2052/2133 present |
| Insomniac Benchmark, CPU (single / multi) | stock 48 / 175 · 2052 MHz all cores 49 / 184 |
| GPU clock counter, steps 0–4 | 450.002 · 487.506 · 500.007 · 512.507 · 525.006 MHz |

3DMark Ice Storm Unlimited, stock (1890 / 450) vs CPU 2052 MHz + GPU 500 MHz (step 2):

| Score | Stock | 2052 / 500 | Gain |
|---|---:|---:|---:|
| Graphics score | 13603 | 14448 | +6.2 % |
| Graphics test 1 | 71.96 fps | 76.61 fps | +6.5 % |
| Graphics test 2 | 50.20 fps | 53.23 fps | +6.0 % |
| Physics (CPU) | 41.98 fps | 43.76 fps | +4.2 % |

The GPU clock rises 11.1 % and the graphics tests gain about 6 %. Memory bandwidth stays at stock, which is why the gain is smaller than the clock increase. The CPU's +8.6 % shows up as +4.2 % in physics, so its share of the graphics gain is small.

## Requirements

* Galaxy S4 **GT-I9505 only** (jfltexx). The installer refuses other bootloaders, because the kernel is built for the EUR board (`CONFIG_MACH_JF_EUR`).
* **LineageOS 15.1 (Android 8.1).** The installer checks this too.
* A custom recovery. Tested with TWRP 3.2.3.

The installer replaces **only the kernel**. Your ROM's ramdisk, boot command line and boot header stay exactly as they are, so Magisk or any other root in the boot image stays installed. The kernel has no loadable modules and no device tree, so nothing else on the system has to match. It was tested on JDCTeam Optimized LineageOS 15.1 Release 06. Other LineageOS 15.1 builds for the I9505 should work for the same reason, but they have not been tested yet. Reports are welcome.

## Install

1. In TWRP: **Backup > Boot**. This is your way back.
2. Install `Insomniac-S4-GT-I9505-LOS15.1.zip` from the [Releases](../../releases) page.
3. Optional, for the 95 °C throttle: install `S4OC2-thermald-95C.zip`. `S4OC2-thermald-RESTORE.zip` puts the ROM's thermald config back. The thermald zip only patches JDCTeam Release 06's own thermald config: on any other ROM it finds a different file, refuses and changes nothing.
4. Reboot.

Check it: `cat /proc/version` should contain `3.4.112-Insomniac-S4` and `(insomniac@S4OC5)`.

To uninstall, restore the Boot backup in TWRP, or flash your ROM's boot image.

## Using the overclock (SmartPack)

**CPU**
1. Tools > Custom Controls > add a **Switch** with the path `/sys/devices/system/cpu/cpufreq/oc_unlock`.
2. Turn the switch on **first**, then pick 1971, 2052, 2133, 2187 or 2214 MHz as the CPU maximum. A maximum you pick while the switch is off is clamped to 1890 MHz and not remembered.
3. Turning the switch off brings every core back to 1890 MHz.

**GPU**
1. Tools > Custom Controls > add a **Generic** control with the path `/sys/class/kgsl/kgsl-3d0/gpu_oc`, and enter a value from 0 to 6: 450 / 487.5 / 500 / 512.5 / 525 / 538 / 564 MHz.
2. Force-stop SmartPack once to refresh its GPU frequency list, because it reads the list only once per run.
3. There is only one PLL15, so the OC rate **replaces** 450 MHz as the top GPU level. The other levels stay: 320, 200, 128 and 27 MHz.

Leave apply-on-boot off until a step has proven stable for you. To prove the GPU clock is real, run [`s4oc2/gpu_measure.sh`](s4oc2/gpu_measure.sh) as root. It reads the hardware clock counter.

## Known limits

* **CPU:** all-core 2052 MHz or more can power the phone off on battery. That is battery voltage sag under the combined load, not a kernel crash: it passes on the charger. Single-core OC is fine on battery. CPU gains are modest because the L2 cache and the RAM keep their stock clocks. 2187 and 2214 MHz are for good chips: on PVS2, the 2214 default already sits at the 1.40 V ceiling, so it can only be lowered. Treat both as single-core or on-charger speeds. 2268 MHz and above hung the test phone instantly at any voltage up to 1.375 V, so they were removed.
* **GPU:** 487.5 and 500 MHz use PLL15 settings that stock Qualcomm code uses on sibling chips. 512.5, 525, 538 and 564 MHz go beyond any stock PLL15 rate. All steps run at the stock 1.15 V digital rail, which is the kernel's and the board's maximum. Treat steps 3 to 6 as experimental: silicon lottery.
* thermald stores the CPU maximum when it starts. After a 95 °C event clears, the CPU maximum falls back to 1890 MHz until you choose an OC step again.

## Source and building

* Kernel: [JDCTeam/platform_kernel_samsung_jf](https://github.com/JDCTeam/platform_kernel_samsung_jf) `621f0149` with [`s4oc2/s4oc4-kernel.patch`](s4oc2/s4oc4-kernel.patch) applied. The patch is cumulative and includes all S4OC2/S4OC3 changes. The config is [`release06.config`](release06.config), with only `CONFIG_LOCALVERSION` changed to `-Insomniac-S4` (build.sh does this).
* Toolchain: GCC 4.9.4 from [B--B/Custom_Toolchains](https://github.com/B--B/Custom_Toolchains) `01c16423`.
* `./s4oc2/build.sh` (default `TAG=S4OC5`) builds the zImage reproducibly. Two independent builds gave identical bytes. Then `./s4oc2/anykernel/mkzip.sh <zImage>` makes the flashable zip, using AnyKernel3 pinned to `ae28b9d`.
* Hashes and the offline checks are listed in [S4OC5.md](s4oc2/S4OC5.md), [S4OC4.md](s4oc2/S4OC4.md), [S4OC3.md](s4oc2/S4OC3.md) and [s4oc2/README.md](s4oc2/README.md).

## Documents

* [s4oc2/README.md](s4oc2/README.md): the CPU overclock design, the 95 °C thermal policy and the thermald zips.
* [s4oc2/S4OC3.md](s4oc2/S4OC3.md): the GPU overclock design and how a step change is applied.
* [s4oc2/S4OC4.md](s4oc2/S4OC4.md): the Insomniac-S4 release, the 1.40 V ceiling and GPU 538/564 MHz.
* [s4oc2/S4OC5.md](s4oc2/S4OC5.md): why 2268/2349 were replaced by 2187/2214.
* [s4oc2/GPU-OC-PLAN.md](s4oc2/GPU-OC-PLAN.md): the clock tree research and what other APQ8064 kernels did.
* [AUDIT.md](AUDIT.md), [MANAGERS.md](MANAGERS.md), [RELEASE06.md](RELEASE06.md): the boot, thermal and SmartPack investigation behind the design.

## History

An earlier attempt (OC1) froze at the boot animation. It was withdrawn and must not be flashed. [AUDIT.md](AUDIT.md) traces why: its CPU unlock could be triggered by any privileged write of an OC frequency during boot. S4OC2 replaced it with a kernel that boots locked and unlocks only through `oc_unlock`. S4OC3 adds the GPU overclock on top of S4OC2. S4OC4 adds the last CPU and GPU steps and renames the kernel Insomniac-S4. S4OC5 replaces 2268/2349 with 2187/2214 after hardware testing. The OC1 scripts (`build-scripts/`, `cpu.patch`) remain for reference only.

## Credits

* JDCTeam, for the kernel source and the Optimized LineageOS 15.1 ROM.
* B--B, for the GCC 4.9.4 toolchain.
* osm0sis, for AnyKernel3.
* TechNoob: project lead, hardware testing and SmartPack integration.
* Built with Claude (S4OC2 to S4OC5 kernel work) and ChatGPT/Codex (the byte-exact Release 06 build reproduction and the boot audit).

Use at your own risk. Overclocking can make the phone unstable and shorten its life.
