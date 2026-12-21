# S4OC5: 2187 and 2214 MHz replace 2268 and 2349

S4OC5 is S4OC4 with one change: the two top CPU steps are now **2187 MHz (L 0x51)** and **2214 MHz (L 0x52)**. They replace 2268 and 2349. The kernel name, the GPU steps (up to 564 MHz), the 1.40 V ceiling, the stock boot lock and the thermal policy are unchanged. [s4oc5-kernel.patch](s4oc5-kernel.patch) is cumulative over 621f0149. Build it with `TAG=S4OC5 ./s4oc2/build.sh` (now the default). `/proc/version` reads `3.4.112-Insomniac-S4 (insomniac@S4OC5) … Mon Dec 21 23:45:00 CET 2026`.

## Why

Hardware tests on the owner's GT-I9505 (PVS ≥ 2, runtime voltages include the +25 mV boost):

| Step | Real voltage | Result |
|---|---|---|
| 1971 / 2052 / 2133 | default −100 mV (2133: about 1.25 V) | stress test passed |
| 2268 | about 1.275, 1.325 and 1.375 V (its default) | hung the instant it was selected |
| 2349 | about 1.30 V | hung the instant it was selected |

Each hang blanked the display with green lines, then the phone rebooted. 2133 has at least 100 mV of margin, so a 135 MHz step that still fails with 125 mV more doesn't look like an ordinary voltage/frequency curve. The likelier limit is the Krait PLL or the core itself, somewhere between 2133 and 2268 MHz.

APQ8064's HFPLL description has no lock-status bit. `hfpll_enable()` in `acpuclock-krait.c` waits a fixed 60 µs and then switches the core to the PLL, without checking whether it locked. If the PLL can't reach the requested L value, the core runs on an unusable clock and stops immediately, leaving no log. That matches what the owner saw. A core that is simply undervolted would look the same, so this is the most likely explanation, not a proven one. For comparison, the highest public Snapdragon 600 frequency validation found is an HTC One at 2214 MHz on HWBOT.

## Steps and default voltages

2187 is 2133's voltage + 25 mV and 2214 is + 50 mV, on PVS tables that already have 2133 (PVS2 to PVS6). Tune them with the voltage editor.

| PVS | 2133 (table) | 2187 | 2214 | 2214 at runtime (+25 mV boost) |
|---|---|---|---|---|
| 2 | 1325 mV | 1350 | 1375 | 1400 mV |
| 3 | 1287.5 | 1312.5 | 1337.5 | 1362.5 |
| 4 | 1262.5 | 1287.5 | 1312.5 | 1337.5 |
| 5 | 1237.5 | 1262.5 | 1287.5 | 1312.5 |
| 6 | 1212.5 | 1237.5 | 1262.5 | 1287.5 |

Try 2187 first. If it hangs instantly at its default voltage, the chip's limit is at or below 2187 MHz, and 2214 won't work either.

## Offline checks

* Two independent `TAG=S4OC5` builds gave identical bytes. The embedded config differs from `release06.config` only in `CONFIG_LOCALVERSION`.
* Tables read back from `vmlinux`: every stock row in all 21 PVS tables is identical to S4OC3. The OC rows are exactly as listed above, and the GPU steps are unchanged from S4OC4.
* The AnyKernel3 zip was run offline against the owner's Release 06 + Magisk 16 boot image. It detected Magisk, kept the ramdisk, cmdline and header, and put in exactly this zImage.

| Output | Bytes | SHA-256 |
|---|---:|---|
| Image | 17,355,964 | `add1efcd197382f37a150ebc87c3aa25fe72e18bc12dd7eb5fa9e40659cbd4ca` |
| zImage | 7,406,920 | `224d1d86e53a4acfd8ed184bfba088142b7189804eb5c5006a3a3cf2159197c0` |
| Insomniac-S4-S4OC5-boot.img (owner's ramdisk, not for release) | 8,943,636 | `42b0b968a3b76a834998a3c93f4fe27c65b56e00b5ecd6e8c6adc459338f34a1` |
| Insomniac-S4-GT-I9505-LOS15.1.zip | 8,648,961 | `6d45cab33636a87272606ca8d6eea10a54af3b311c59b15063f1cf3a8a4069b4` (zip timestamps vary; `anykernel/mkzip.sh` rebuilds identical contents) |
