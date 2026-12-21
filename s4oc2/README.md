# S4OC2: CPU overclock that boots stock, 95 °C thermal policy

Built and checked offline on 2026-12-21, then **flashed and verified on the phone the same day** (JDCTeam Release 06, PVS ≥ 2: boots at 1890000, `oc_unlock` 0, OC rows 1971/2052/2133 present, msm_thermal handed to thermald). 2052 MHz passes single-core on battery and all-core on the charger; all-core 2052 on battery can power the phone off through battery voltage sag (each Krait core has its own SMPS, the PMIC cuts out under the combined load). S4OC3 contains everything here unchanged; flash S4OC3 instead.

S4OC2 replaces the withdrawn OC1. It is JDCTeam/platform_kernel_samsung_jf `621f0149` (SIDEcore 2.17, Release 06 config, unchanged) plus [s4oc2-kernel.patch](s4oc2-kernel.patch). The boot image keeps the owner's Magisk 16 ramdisk byte for byte. Only the kernel is replaced.

## Rules it follows

* The phone boots locked at the stock 1890 MHz. Nothing in the kernel, the ROM scripts, thermald or SmartPack's normal frequency setter can raise it.
* The overclock needs one explicit switch, `/sys/devices/system/cpu/cpufreq/oc_unlock`, which defaults to 0 and resets to 0 on every reboot. Writes to `scaling_max_freq` never unlock anything. SmartPack writes `enable_oc` whenever it sets a maximum (`CPUFreq.java` lines 468 to 473 at `c886fc8`), so that name was avoided on purpose.
* All stock operating points, voltages and the Release 06 config are unchanged.
* thermald stays in place. Its thresholds move to 95 °C through a separate, reversible TWRP zip.

## Kernel changes

| File | Change |
|---|---|
| `acpuclock-8064.c` | Adds OC rows with `use_for_scaling = 2` to every bin 2 PVS table: 1971 (L 0x49), 2052 (L 0x4C) and 2133 MHz (L 0x4F), all with L2 at 1134 MHz. Each row's voltage is that PVS's own 1890 MHz voltage plus 37.5, 75 or 112.5 mV. A row is kept only if its runtime voltage, including the +25 mV boost on PVS1 to PVS6, stays at or below 1.35 V. The Krait core vreg maximum goes from 1.30 to 1.35 V. |
| `acpuclock-krait.c` | Computes the stock maximum from the `use_for_scaling == 1` rows and logs `S4OC: stock max 1890000 KHz, OC locked`. Clamps the hotplug saved rate to stock while locked. Voltage editor clamp is now 1.35 V minus boost (was 1.45 V, which the regulator could never apply). |
| `cpufreq.c` | Sets each policy's `cpuinfo.max_freq` to the stock maximum while locked, in `msm_cpufreq_init`, which also runs on every CPU online. Adds the global `oc_unlock` file. Writing 1 or 0 changes the ceiling on online CPUs and re-evaluates their policies. Offline CPUs pick the current ceiling up when they come back. |
| `board-8064-regulator.c` | SAW regulator maximum for PM8921 S5/S6 and PM8821 S0/S1 goes from 1.30 to 1.35 V. |
| `msm_thermal.c` | The first throttle step starts from the stock top, not from the OC rows. This fixes the 500 ms delay ChatGPT found. |
| `board-jf_eur.c` | Kernel thermal backstop: frequency limit from 70 to 95 °C, core offlining from 80 to 100 °C, hysteresis 10 °C. |

OC rows per PVS, as table values (add 25 mV at runtime on PVS1 to PVS6):

| PVS | 1890 stock | 1971 | 2052 | 2133 |
|---|---|---|---|---|
| 0 | 1287.5 mV | 1325 | none | none |
| 1 | 1250 | 1287.5 | 1325 | none |
| 2 | 1212.5 | 1250 | 1287.5 | 1325 |
| 3 | 1175 | 1212.5 | 1250 | 1287.5 |
| 4 | 1150 | 1187.5 | 1225 | 1262.5 |
| 5 | 1125 | 1162.5 | 1200 | 1237.5 |
| 6 | 1100 | 1137.5 | 1175 | 1212.5 |

The earlier 2268 and 2349 MHz targets were dropped. On PVS2 they would need roughly 1.41 V or more. Above 1.4 V the FTSMPS steps up to its 1.5 V band minimum. That is outside any sane ceiling for this chip.

**Update (S4OC4):** 2268 and 2349 MHz were added after all, at the owner's request, with default voltages just above 2133 (+25/+50 mV) and the ceiling raised to exactly 1.40 V, the top of the fine band. These defaults are below this estimate on purpose. Good chips have the headroom (the owner's runs 1890 at −100 mV), and anyone can tune the steps with the voltage editor. See [S4OC4.md](S4OC4.md).

## Why thermald needs its own zip

thermald writes `N` to `/sys/module/msm_thermal/parameters/enabled` at startup (ChatGPT's disassembly, AUDIT.md). In this tree `set_enabled` calls `disable_msm_thermal`, which stops the polling loop and clears its limit. From then on thermald's config is the only CPU throttle. The kernel's 95/100 °C values only cover the first seconds of boot and the case where thermald dies.

The stock config throttles at 85 °C (1674 MHz) and caps at 1890 MHz from 70 °C. `S4OC2-thermald-95C.zip` moves the stock ladder up by 10 °C and keeps every battery action and the 120 °C shutdown:

| Sensor | Stock | S4OC2 |
|---|---|---|
| 7 | 70: 1890, 85: 1674, 90: 1350, 95: 1026, 100: 810, 105: 594, 110: 384, 120: off | 70/85/90: battery only, 95: 1674, 100: 1350, 105: 1026, 110: 594, 120: off |
| 8 to 10 | same CPU ladder | 95: 1674, 100: 1350, 105: 1026, 110: 594, 115: 384, 120: off |

The zip edits `/system/vendor/etc/thermald.conf` and `thermald-8064ab.conf`. It keeps a one-time backup next to each file (`*.s4oc-orig`). `S4OC2-thermald-RESTORE.zip` puts the originals back.

## Flashing (TWRP 3.2.3)

1. Keep the ogboot TWRP backup (boot SHA-256 `1aa283ff…`) and the PC copy.
2. Install > Install Image > `S4OC2-boot.img` > Boot.
3. Install > `S4OC2-thermald-95C.zip` (needed for the 95 °C goal).
4. Reboot.

## Using the overclock in SmartPack

1. Tools > Custom Controls > add a Switch with the path `/sys/devices/system/cpu/cpufreq/oc_unlock`. SmartPack's switch writes 1 or 0 to the path and reads it back (`CustomControls.java`).
2. Turn the switch on **first**, then pick 1971, 2052 or 2133 MHz as the CPU maximum. A maximum chosen while locked is clamped to 1890 and not remembered.
3. Turning the switch off brings every core back to 1890 at once.
4. Leave apply-on-boot off for the switch and the CPU maximum until a step has passed testing.

From a root shell: `echo 1 > /sys/devices/system/cpu/cpufreq/oc_unlock`.

## Test plan

1. Boot to the home screen. `cat /proc/version` should show `-S4OC2 (s4oc@claude) … Mon Dec 21 17:45:00 CET 2026`.
2. `dmesg | grep -E "S4OC|SPEED BIN|ACPU PVS"`. The PVS decides which OC rows exist.
3. `cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq` should be 1890000 and `cat /sys/devices/system/cpu/cpufreq/oc_unlock` should be 0.
4. `cat /sys/module/msm_thermal/parameters/enabled` should be N once thermald runs. That confirms the hand-off.
5. Unlock and set 1971 MHz. After a minute, check that `scaling_max_freq` still reads 1971000. Run Insomniac single and multi-core plus a 15-minute stress test. Then repeat for 2052 and 2133.
6. If it freezes or reboots, the phone comes back locked at stock. Report the step and the PVS.

## Known behaviour

* thermald caches `cpuinfo_max_freq` (1890000) at startup. After a 95 °C event clears, it restores that value, so the maximum falls back to 1890 until you choose an OC step again. This is deliberate: the kernel never guesses intent from writes.
* If thermald restarts after an unlock, it caches the OC maximum instead.
* The scheduler's frequency-invariant load scale (`CONFIG_SCHED_FREQ_INPUT`) sees 1890 MHz at boot, as on stock. It only learns the higher maximum after an unlock.

## Recovery

* OC instability: reboot. The kernel always boots locked.
* Kernel does not boot: in TWRP, restore the ogboot backup (Boot only).
* Thermal policy: flash `S4OC2-thermald-RESTORE.zip`.

## Reproducing the image

[build.sh](build.sh) uses the layout and compiler wrapper from REPRODUCTION.md (branch `codex/release06-build-audit`), with S4OC2's own pinned metadata. Two independent builds in different directories produced the same bytes.

```sh
KSRC=/path/to/platform_kernel_samsung_jf TC=/path/to/bb-toolchain ./s4oc2/build.sh
python3 s4oc2/repack.py /path/to/ogboot/boot.emmc.win <work>/out/target/product/jflte/obj/KERNEL_OBJ/arch/arm/boot/zImage S4OC2-boot.img
```

| Output | Bytes | SHA-256 |
|---|---:|---|
| Image | 17,347,644 | `39b2eacdb3fe684832c0f0defe11ba1bed668565a5a26b18ca4a650ef550bce5` |
| zImage | 7,407,832 | `7d784aad8536c22b2e24660c5baac893278443e386b37945ce05691022bbee95` |
| S4OC2-boot.img (owner's ramdisk) | 8,945,684 | `09d616c30bc46cb69fe6c4b09982579adf2703e44bcaa5d2294d86263ac4aa41` |

`repack.py` copies the header, ramdisk and footer from the backup, replaces only the kernel, and recomputes the kernel size and the boot ID. The built kernel embeds a config identical to `release06.config`. All stock rows of the seven PVS tables are identical to the unmodified build.
