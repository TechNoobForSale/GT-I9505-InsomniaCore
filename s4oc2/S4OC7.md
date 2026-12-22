# S4OC7: GPU up to 733 MHz, CPU 2079/2106

S4OC7 is S4OC5 with a new GPU ladder and two extra CPU steps. It follows a private test build (S4OC6) that was never published. The kernel name, the stock boot lock, the 1.40 V CPU ceiling, the 1.15 V GPU rail and the thermal policy are unchanged. [s4oc7-kernel.patch](s4oc7-kernel.patch) is cumulative over 621f0149. Build it with `TAG=S4OC7 ./s4oc2/build.sh` (now the default). `/proc/version` reads `3.4.112-Insomniac-S4 (insomniac@S4OC7) … Tue Dec 22 01:45:00 CET 2026`.

## GPU: `gpu_oc` 0–12

The old 487.5 and 500 MHz steps are gone, and the ladder now starts at 512.5 MHz. Every rate is exact with the 27 MHz reference (PLL15 = 27 × (L + M/N), GPU = PLL15 / 2):

| gpu_oc | GPU | PLL15 | L / M / N | Status on the dev's phone |
|---|---|---|---|---|
| 0 | 450 (stock) | 900 | 0x21 / 1 / 3 | measured 450.002 |
| 1 | 512.5 | 1025 | 0x25 / 26 / 27 | measured 512.507 |
| 2 | 525 | 1050 | 0x26 / 8 / 9 | measured 525.006 |
| 3 | 538 | 1076 | 0x27 / 23 / 27 | |
| 4 | 564 | 1128 | 0x29 / 7 / 9 | Ice Storm passed |
| 5 | 577 | 1154 | 0x2A / 20 / 27 | |
| 6 | 590 | 1180 | 0x2B / 19 / 27 | |
| 7 | 616 | 1232 | 0x2D / 17 / 27 | |
| 8 | 629 | 1258 | 0x2E / 16 / 27 | |
| 9 | 655 | 1310 | 0x30 / 14 / 27 | Ice Storm passed |
| 10 | 681 | 1362 | 0x32 / 12 / 27 | untested |
| 11 | 707 | 1414 | 0x34 / 10 / 27 | untested |
| 12 | 733 | 1466 | 0x36 / 8 / 27 | untested |

All steps keep the stock VDD_DIG_HIGH vote of 1.15 V. PLL15 stays in its stock VCO band setting. Somewhere above 1310 MHz it may stop locking, and that shows up as an instant GPU hang the moment the step is selected. A reboot returns to 450.

3DMark Ice Storm Unlimited on the dev's phone (graphics, CPU at stock):

| GPU | Graphics score | Test 1 | Test 2 |
|---|---:|---:|---:|
| 450 (stock) | 13603 | 71.96 fps | 50.20 fps |
| 564 | 15356 (+12.9 %) | 80.82 | 56.88 |
| 655 | 16245 (+19.4 %) | 86.03 | 59.91 |

Up to 564 MHz about half of each clock gain turns into score. From 564 to 655 the clock rises 16 % but the score only 5.8 %, because RAM bandwidth (unchanged) becomes the limit.

## CPU: 2079 and 2106 MHz

2079 (L 0x4D) and 2106 (L 0x4E) fill the 27 MHz steps between 2052 and 2133, on PVS tables that have 2133. Their defaults are spaced evenly between those two (PVS2: 1287.5 / **1300** / **1312.5** / 1325 mV table). 2187 and 2214 stay. On the dev's chip, 2079 is the highest stable step and 2106 is marginal. 2133 passed lighter stress tests but corrupted memory and froze under Geekbench's AES (NEON) workload even at its full default voltage. That's why these intermediate steps exist.

## Offline checks

* Two independent `TAG=S4OC7` builds gave identical bytes. The embedded config differs from `release06.config` only in `CONFIG_LOCALVERSION`.
* Tables read back from `vmlinux`: every stock CPU row in all 21 PVS tables is identical to S4OC3. The OC rows are as listed. The GPU step table holds the 13 rates above with exact L/M/N, and the gfx3d frequency table contains every OC rate and no longer contains 487.5/500 MHz.
* The AnyKernel3 zip was run offline against the owner's Release 06 + Magisk 16 boot image. It detected Magisk, kept the ramdisk, cmdline and header, and put in exactly this zImage.

| Output | Bytes | SHA-256 |
|---|---:|---|
| Image | 17,356,156 | `01ecd0f4c52d6364ee36a319307d3a6a3cc4bfe3683be5e69dfadd1f6ace6011` |
| zImage | 7,407,000 | `80ee23d7ff703b15ad089f22d4b3adc645b6ad11e7c530d0ddd2ba67df49749a` |
| Insomniac-S4-S4OC7-boot.img (owner's ramdisk, not for release) | 8,943,636 | `a01ab46919da8d0cb4e85f7262913204faeb2a274190bb35b0a7b488b69a99de` |
| Insomniac-S4-GT-I9505-LOS15.1.zip | 8,648,865 | `5fb6d5cf7660e04a88cd2c5405b4e6fecf1c64ba4ed352df7c5fcba2943fa875` (zip timestamps vary; `anykernel/mkzip.sh` rebuilds identical contents) |
