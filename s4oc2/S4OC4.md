# S4OC4: Insomniac-S4, the first public release

> **Superseded by [S4OC5](S4OC5.md):** the 2268 and 2349 MHz CPU steps below were replaced by 2187 and 2214 MHz after hardware testing. Everything else here still applies.
>
> **And by [S4OC7](S4OC7.md):** the GPU ladder below was replaced (487.5/500 removed, steps up to 733 MHz added, `gpu_oc` 0–12).

S4OC4 is S4OC3 plus two CPU steps, two GPU steps and the new kernel name. Everything else is unchanged from [S4OC2](README.md) and [S4OC3](S4OC3.md): the kernel boots at stock speeds, CPU and GPU overclocks are opt-in and independent, both reset on every boot, msm_thermal is at 95/100 °C and the thermald zips are the same. [s4oc4-kernel.patch](s4oc4-kernel.patch) is cumulative over 621f0149. Build it with `TAG=S4OC4 ./s4oc2/build.sh` (now the default).

## Name

`uname -r` is `3.4.112-Insomniac-S4`, and `/proc/version` reads `Linux version 3.4.112-Insomniac-S4 (insomniac@S4OC4) … Mon Dec 21 21:45:00 CET 2026`. The only config change from `release06.config` is `CONFIG_LOCALVERSION="-Insomniac-S4"` (was `-SIDEcore_2.17-only_for_BUFF+JDC`). The release suffix is gone. The release is identified by the build host, `S4OC4`. Nothing in the ROM's ramdisk refers to the kernel name.

## New CPU steps: 2268 and 2349 MHz

They are Krait PLL L values 0x54 and 0x57 (27 MHz × L), with L2 at 1134 MHz like the other OC rows. They sit behind the same `oc_unlock` switch as 1971/2052/2133.

The default voltage is slightly above the 2133 step: +25 mV for 2268 and +50 mV for 2349. These defaults are a starting point for tuning with the voltage editor (`vdd_levels`), not values tested on every chip. They are added only to PVS tables that already have a 2133 step.

| PVS | 2133 (table) | 2268 | 2349 | 2349 at runtime (+25 mV boost) |
|---|---|---|---|---|
| 0 | none | none | none | |
| 1 | none | none | none | |
| 2 | 1325 mV | 1350 | 1375 | 1400 mV |
| 3 | 1287.5 | 1312.5 | 1337.5 | 1362.5 |
| 4 | 1262.5 | 1287.5 | 1312.5 | 1337.5 |
| 5 | 1237.5 | 1262.5 | 1287.5 | 1312.5 |
| 6 | 1212.5 | 1237.5 | 1262.5 | 1287.5 |

### Voltage ceiling: 1.35 V → 1.40 V

The Krait core supplies (PM8921 S5/S6 and PM8821 S0/S1, through the SAW regulator), the acpuclock core vreg maximum and the voltage editor's clamp all move from 1.35 V to **1.40 V**. That is the top of the FTSMPS fine band, set in 12.5 mV steps. `saw-regulator.c` rounds any request above 1.40 V up to band 3, whose lowest set point is **1.50 V**. So 1.40 V is the highest voltage these supplies can deliver without a 100 mV jump. The editor still subtracts the runtime boost, so a table value can never end up above 1.40 V once applied.

On PVS2, 2349's default already sits at that ceiling, so it can only be lowered. The S4OC2 estimate (+37.5 mV per 81 MHz step) put these speeds above 1.40 V on an average PVS2 chip. The owner's chip runs 1890 MHz at −100 mV and 2052 MHz at −50 mV, so a good chip has the headroom. Whether 2268 and 2349 run on a given chip is silicon lottery.

The CPU frequency table has room: PVS2 to PVS6 now have 20 rows against a limit of 34 (`FREQ_TABLE_SIZE` 35 without `CONFIG_CPU_OVERCLOCK`; the kernel `BUG_ON`s if a table doesn't fit).

## New GPU steps: 538 and 564 MHz

`/sys/class/kgsl/kgsl-3d0/gpu_oc` now takes 0 to 6:

| Value | Top level | PLL15 (L / M / N) |
|---|---|---|
| 0 | 450 MHz (stock) | 900 MHz (0x21 / 1 / 3) |
| 1 | 487.5 MHz | 975 MHz (0x24 / 1 / 9) |
| 2 | 500 MHz | 1000 MHz (0x25 / 0x25 / 0x3E7) |
| 3 | 512.5 MHz | 1025 MHz (0x25 / 26 / 27) |
| 4 | 525 MHz | 1050 MHz (0x26 / 8 / 9) |
| 5 | **538 MHz** | **1076 MHz (0x27 / 23 / 27)** |
| 6 | **564 MHz** | **1128 MHz (0x29 / 7 / 9)** |

Both new rates are exact: 27 × (39 + 23/27) = 1076 and 27 × (41 + 7/9) = 1128. The mechanism is unchanged: the GPU is parked on 320 MHz (PLL2), PLL15 is retuned only while it is off, and the new top level keeps the stock VDD_DIG_HIGH vote of 1.15 V. No GPU voltage changes, so steps 5 and 6 depend on the chip. PLL15 at 1128 MHz is the furthest beyond any stock PLL15 rate that this kernel has tried. Check with [gpu_measure.sh](gpu_measure.sh) that the step locks at the measured rate before benchmarking it.

## Testing

1. `cat /proc/version` shows `Insomniac-S4`. `cpuinfo_max_freq` is 1890000, `oc_unlock` is 0 and `gpu_oc` is 0.
2. `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_frequencies` ends with `2268000 2349000` on PVS ≥ 2.
3. GPU: `echo 5 > /sys/class/kgsl/kgsl-3d0/gpu_oc`, then run `gpu_measure.sh`. It should read about 538000000, and about 564000000 at 6.
4. Stability: 3DMark per GPU step. For the CPU, single-core at 2268/2349 first, and all-core only on the charger, because all-core 2052 already sags the battery.

## Offline checks

* Two independent `TAG=S4OC4` builds gave identical bytes.
* The embedded config (`extract-ikconfig`) differs from `release06.config` only in `CONFIG_LOCALVERSION`.
* The compiled tables were read back from `vmlinux`. Every stock row (`use_for_scaling` 1 and 0) in all 21 PVS tables is identical to S4OC3. The OC rows are exactly the ones listed above. The GPU step table holds the seven L/M/N sets, and the gfx3d frequency table contains 538 and 564 MHz.
* The AnyKernel3 zip was run offline (its own magiskboot under qemu) against the owner's Release 06 + Magisk 16 boot image. It detected Magisk, kept the ramdisk, cmdline and header unchanged, and put in exactly this zImage. The result differs from `Insomniac-S4-S4OC4-boot.img` only in the four bytes after `SEANDROIDENFORCE`.

| Output | Bytes | SHA-256 |
|---|---:|---|
| Image | 17,355,964 | `46bbdfbc5a5b7b64197cbb6a1d59192393d7d8afb9b3a026cecc1facf81d1b5c` |
| zImage | 7,406,928 | `76f45f79e8afc9ede8a9bf7d712847215272db3572b4e6b35a62ff5ecf119c33` |
| Insomniac-S4-S4OC4-boot.img (owner's ramdisk, not for release) | 8,943,636 | `aac5d59fdd0d62b5c66b4fa56fe1a5d97a458f841c166f420a9bf33a4ff69452` |
| Insomniac-S4-GT-I9505-LOS15.1.zip | 8,648,830 | `cac786bdd46107e908bb07fedd6288eaff4f1cdbbc843abf062a1992234a75a3` (zip timestamps vary; `anykernel/mkzip.sh` rebuilds identical contents) |
