# Galaxy S4 GT-I9505 · SIDEcore s4oc1

Experimental CPU build for JDCTeam Optimized LineageOS 15.1 Release 06, APQ8064AB speed bin 2 / PVS2. The running phone's complete stock voltage table matches that bin. Compiled and inspected offline. No hardware stability claim.

## Integrated CPU95 image

For this phone use **S4OC1-CPU95-Magisk16.img**. This variant combines the s4oc1 kernel and the thermal policy in one Android boot image. The older s4oc1-magisk16.img has the unmodified thermal settings.

Place the rooted TWRP raw boot backup and its checksum sidecar under backups/lineage/ogboot/. Place original thermald.conf and thermald-8064ab.conf from the phone's /vendor/etc directory under backups/lineage/. Never commit them. After building the kernel run

```sh
python3 -B build-scripts/thermalboot.py backups/lineage/ogboot/boot.emmc.win backups/lineage
python3 -B build-scripts/testthermal.py
```

This preserves the Magisk 16 binaries, backup data, USB configuration and every existing ramdisk file except init.qcom.rc. A new read-only /s4oc-thermal95.conf is bind-mounted over both vendor paths just after mount_all in the fs stage. The Release 06 binary references /vendor/etc/thermald.conf and starts in class main. Both stock paths remain unchanged on disk. A failed mount leaves the original vendor file visible. Do not combine with another thermal overlay.

Under TWRP use Install → Install Image → the CPU95 image → Boot. Never wipe or install it to Recovery. Reboot without installing the TWRP app. The stock rooted backup restore-sidecore-magisk16.img goes to the same Boot partition to undo both changes. Keep it accessible in recovery. The rollback image is specific to this phone.

After boot check Magisk, SmartPack caps, CPU hotplug, thermal daemon and file consistency. The first CPU action at 95°C requests 1026 MHz with a 90°C clear threshold. Keep Apply on Boot disabled. No intentional heating is required for verification.

```sh
adb shell uname -r
adb shell "su -c 'magisk -v'"
adb shell pidof thermald
adb shell sha256sum /s4oc-thermal95.conf /vendor/etc/thermald.conf /vendor/etc/thermald-8064ab.conf
adb shell cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq
```

The three SHA-256 values must match (d4202bc0636fa06bf5d288bbd6fa959c7f4bd44534f577d8961f8e62960d2152). A matching file checks the mounted policy, not the daemon's behavior under load. Review thermal logs for parse errors. Restore the original image if the daemon is absent or the profile fails validation. Do not assume the high thermal threshold is safe for prolonged loads.

## Build in Debian on WSL 2 or native x86-64 Linux

Use a case-sensitive Linux filesystem for the source and compiler. On this workstation Debian already has both under /root/s4. For a fresh machine install build-essential, bc, libncurses-dev, libssl-dev, python3, git, patch, file, xz-utils and ca-certificates. Read the upstream toolchain provenance in build-scripts/setup.sh before running it.

```sh
bash build-scripts/setup.sh  # once on a fresh machine
bash build-scripts/build.sh
python3 build-scripts/repack.py /path/to/ogboot/boot.emmc.win
```

The repository stores the exact kernel changes in cpu.patch. setup.sh fetches the pinned public sources. The patch targets JDCTeam/platform_kernel_samsung_jf 621f0149bd7277fe4ddc68bb2d13befc18589cc8. The GCC 4.9.4 toolchain is B--B/Custom_Toolchains 01c1642341d3825eb0e3f50036e795353bf2bd48. The local kernel clone uses branch s4-smartpack. Only the WSL scripts above are needed. Earlier VM tooling is historical.

The repacker expects a raw 10 MiB TWRP Boot backup with adjacent .sha2, this ROM's original kernel and a Magisk 16 ramdisk. It checks the original Android boot ID, original kernel, compiled OPP records, embedded config, image size, footer, untouched compressed ramdisk and exact stock round trip. It writes two images under builds. Keep them private and keep the restore image on external storage before any phone test. Never flash to recovery. No phone operations are automated. Using an old backup also restores the boot modifications present at backup time.

## CPU controls

The standard per-CPU scaling_max_freq interface accepts four additional exact privileged requests. The boot cap stays at 1890 MHz even with the performance governor. All normal steps and GPU clocks remain intact. Hotplug re-entry is capped before policy restoration. Do not enable SmartPack apply-on-boot. Explicit policy restoration by an app can request an overclock again.

| MHz | HFPLL L | Base µV | With existing boost µV |
|---:|---:|---:|---:|
| 1890 | 70 | 1212500 | 1237500 |
| 1971 | 73 | 1225000 | 1250000 |
| 2133 | 79 | 1250000 | 1275000 |
| 2268 | 84 | 1262500 | 1287500 |
| 2349 | 87 | 1275000 | 1300000 |

These are unvalidated experimental voltages. The top point reaches the regulator ceiling with boost. The CPU patch leaves L2 at level 14. See MANAGERS.md for sysfs paths. Verify boot, root, sustained stock operation, hotplug and suspend before testing the lowest optional step alone. A benchmark run does not establish stability. Check governor, policy limits, actual rate, temperature, crashes, data integrity and reboot state. Avoid combining thermal changes with the initial test.

## Thermal inspection

The running Release 06 system reported msm_thermal enabled=N with vendor thermald running. The built-in fallback remains stock, including the 70°C frequency threshold and 80°C core threshold. The active files thermald.conf and thermald-8064ab.conf were identical. TSENS 7–10 request 1890 at 70°C, 1674 at 85°C, 1350 at 90°C, 1026 at 95°C and lower rates thereafter.

`python3 build-scripts/thermal.py backups/lineage` creates an optional Magisk 16 module directory from exact original vendor files. It moves only the CPU action onset to 95°C, preserves battery commands, later limits, PMIC and shutdown, and does not change the boot image. This delays intervention with two-second polling, which can increase overshoot. This legacy module is unnecessary for the CPU95 image. Neither method has been verified on hardware. Confirm daemon startup and parsing on hardware. Other protections may still intervene earlier.

## Adreno 320 investigation

Observed 128/200/320/450 MHz. Relevant paths are arch/arm/mach-msm/board-8064-gpu.c, arch/arm/mach-msm/clock-8960.c and drivers/gpu/msm2/kgsl_pwrctrl.c. MM mux 1/2/3 maps to PLL2 800 MHz, PLL8 384 MHz and PLL15 programmed to 900 MHz on APQ8064AB. Static 975 MHz metadata is misleading. The 1 GHz PLL15 / 500 MHz GFX row belongs to 8930AB.

Run `python3 build-scripts/gpu.py` for arithmetic candidates only. At existing PLL rates, 480 MHz would require 3/5 on PLL2 or 8/15 on PLL15, above the 1/2 fraction seen in the stock table. Validate dual-edge M/N constraints and clock measurement first. An alternative 990 MHz PLL15 would need a separate validated transition and exact stock-rate restoration. No PLL changes are enabled. VDD_DIG_HIGH maps to the 450 MHz ceiling and an RPM vote for PM8921 S3 of 1150000 µV. That does not prove a separate RPM clock limit or adequate voltage for higher rates. max_gpuclk updates thermal_pwrlevel, so future work must keep the thermal ceiling independent from the requested GPU maximum.

## Scope

Build products, firmware archives, recovery logs, device IDs and boot backups stay local. The repo contains no root credentials or boot images. For future changes use the pinned sources, review the patch, build and run the offline checks again.
