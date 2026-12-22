# S4OC3: S4OC2 plus an opt-in Adreno 320 overclock

> The mechanism described here is unchanged in later releases; the step list is now the one in [S4OC7](S4OC7.md).

Built and checked offline on 2026-12-21, then **flashed and verified on the phone the same day**. Every step was measured with the hardware clock counter ([gpu_measure.sh](gpu_measure.sh)): 450.002, 487.506, 500.007, 512.507 and 525.006 MHz for steps 0 to 4, so all of them are real clocks, not table entries. 3DMark Ice Storm Unlimited at CPU 2052 MHz + GPU step 2 (500 MHz) completed cleanly: graphics score 13603 → 14448 (+6.2 %), test 1 71.96 → 76.61 fps, test 2 50.20 → 53.23 fps, physics 41.98 → 43.76 fps. Steps 3 and 4 have not been load-tested yet. Everything from [S4OC2](README.md) is unchanged: the CPU OC, the 95 °C thermal policy and the thermald zips. [s4oc3-kernel.patch](s4oc3-kernel.patch) is cumulative over 621f0149. Build it with `TAG=S4OC3 ./s4oc2/build.sh`.

## The switch

`/sys/class/kgsl/kgsl-3d0/gpu_oc` picks the top GPU level. It is 0 at every boot and is independent of the CPU `oc_unlock`.

| Value | Top level | PLL15 (L / M / N) | Precedent for that PLL15 setting |
|---|---|---|---|
| 0 | 450 MHz (stock) | 900 MHz (0x21 / 1 / 3) | stock APQ8064AB |
| 1 | 487.5 MHz | 975 MHz (0x24 / 1 / 9) | stock APQ8064 and APQ8064AA in this source |
| 2 | 500 MHz | 1000 MHz (0x25 / 0x25 / 0x3E7) | stock MSM8930AB values |
| 3 | 512.5 MHz | 1025 MHz (0x25 / 26 / 27) | none: beyond any stock PLL15 rate |
| 4 | 525 MHz | 1050 MHz (0x26 / 8 / 9) | none: beyond any stock PLL15 rate |

Every step keeps the stock `VDD_DIG_HIGH` vote of 1.15 V. The lower levels (320/200/128/27 MHz) don't change, and neither does the bus vote.

## How a change is applied

Writing the switch does the following, all under the kgsl device mutex:

1. If the core clock is on the top level (active or in NAP), the GPU is idled as kgsl does for level changes and parked at 320 MHz, which runs from PLL2.
2. `msm8064ab_gfx3d_oc_set()` (clock-8960.c) checks that PLL15 is neither prepared nor enabled. It then writes L/M/N while the PLL is off and sets `fmax[VDD_DIG_HIGH]` to the new top rate. If PLL15 is still in use it returns -EBUSY and changes nothing.
3. kgsl's level 0 gets the new frequency, and the core returns to it. The next PLL enable relocks at the new rate.

The four OC rows in the gfx3d table (pll15, M/N 1/2) are unreachable at boot, because `fmax[VDD_DIG_HIGH]` stays at 450 MHz until the switch is used.

## Using it

* **SmartPack:** Tools > Custom Controls > add a **Generic** control with the path `/sys/class/kgsl/kgsl-3d0/gpu_oc` and enter 0 to 4. Keep apply-on-boot off. SmartPack's GPU page then lists the new top frequency. Leave its GPU maximum at the top so `max_gpuclk` doesn't hold the GPU back.
* **Shell:** `echo 1 > /sys/class/kgsl/kgsl-3d0/gpu_oc`

## Known behaviour

* There is one PLL15, so the OC rate **replaces** 450 MHz as the top level instead of being added next to it. With the switch at 1 the list reads 487.5/320/200/128/27 MHz. The CPU rows can all be listed at once because each one is its own L value on the Krait PLLs; the GPU's only fast source is PLL15, and it can run at one rate at a time.
* SmartPack reads `gpu_available_frequencies` once per app process. After changing `gpu_oc`, force-stop SmartPack (Android Settings > Apps) to see the new list.
* `gpuclk` and SmartPack's overlay always report the table value. Only the debugfs counter (`gpu_measure.sh`) proves the real clock.

## Testing

1. `cat /sys/class/kgsl/kgsl-3d0/gpu_oc` should read 0 after boot, and `gpu_available_frequencies` should start with 450000000.
2. Write 1, then check `dmesg | grep "S4OC: GPU"` and confirm the frequency list now starts with 487500000.
3. Run [gpu_measure.sh](gpu_measure.sh) as root. It holds the GPU on its top level (`force_rail_on`, `force_clk_on`, `min_pwrlevel 0`) because the counter reads 0 while the clock is gated, prints the real clock from the hardware counter, then restores the previous settings. It must read about 487500000 at step 1.
4. Compare 3DMark (Slingshot or Ice Storm) at 0 and at each step. Watch for artifacts, driver resets (`dmesg | grep -i kgsl`) and freezes. A reboot always returns to 450 MHz.

## Known limits

* The TrustZone GPU governor received the boot-time frequency list once at init. It only returns up/down decisions, so the new top value doesn't change how it works. It just doesn't know the exact number.
* 1.15 V is a kernel cap: `board-8064-regulator.c` S3 max, and the vote in `set_vdd_dig_8960`. Raising it would overvolt the whole digital rail, and the signed RPM may not honour it. S4OC3 doesn't raise it.

## Reproducibility

Two independent `TAG=S4OC3` builds gave identical bytes. `TAG=S4OC2` with the updated script still reproduces S4OC2's zImage `7d784aad…`.

| Output | Bytes | SHA-256 |
|---|---:|---|
| Image | 17,347,772 | `727521edfddf6127af7ce3b77933d3b573c1728fb3f070d4091835c5d329813e` |
| zImage | 7,407,032 | `6896e0d33b663a78e90a964ff3e3a557158bca4ae28cfebf0948878d6fa8fee4` |
| S4OC3-boot.img (owner's ramdisk) | 8,943,636 | `15c5d43b40cb1c1e3cf7d78f843778f9dd51e309148c493203e4983612beccdb` |
| InsomniaCore-S4OC3-GT-I9505-LOS15.1.zip | 8,648,915 | `3dca2eaf80c4d391b81664ace0b0f541d3a3faf7bb525977c6d010a83c4c74d0` (zip timestamps vary; `anykernel/mkzip.sh` rebuilds identical contents) |

The zip installs only this zImage. Offline, its installer run against the owner's Release 06 + Magisk 16 boot image (AnyKernel3's own magiskboot under qemu) produced a boot image whose kernel equals the zImage and whose header, cmdline and ramdisk equal the original. The only byte difference from `S4OC3-boot.img` is the four `0xFF` bytes after `SEANDROIDENFORCE`, which Magisk's repacker writes as zeros; the bootloader only looks for the string.
