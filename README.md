# Galaxy S4 GT-I9505 · SIDEcore s4oc1

## S4OC2 (Claude, this branch)

S4OC2 replaces OC1. It boots locked at the stock 1890 MHz, and OC needs the explicit `oc_unlock` switch (1971, 2052 or 2133 MHz depending on PVS, 1.35 V ceiling). It comes with a separate reversible 95 °C thermald zip. Built and checked offline, with a byte-reproducible build. **Not yet tested on the phone.** See [s4oc2/README.md](s4oc2/README.md) and the [GPU overclock plan](s4oc2/GPU-OC-PLAN.md).

**S4OC3** adds an opt-in GPU overclock on top of S4OC2. `/sys/class/kgsl/kgsl-3d0/gpu_oc` selects 450 (stock, boot default), 487.5, 500, 512.5 or 525 MHz by retuning PLL15 at the stock 1.15 V. Not yet tested on the phone. See [s4oc2/S4OC3.md](s4oc2/S4OC3.md).

**Withdrawn after two boot freezes. Do not flash either OC1 image.** See the [source and boot investigation](AUDIT.md) before making any more changes. The stock policy cap in OC1 can be raised by an ordinary privileged service restoring the advertised maximum. The specific cause of the freezes remains unconfirmed.

This is the JDCTeam Optimized LineageOS 15.1 Release 06 project for the GT-I9505, APQ8064AB speed bin 2 / PVS2. The original source revisions, failed experimental patch and build scripts remain available for analysis. No OC release has passed hardware validation.

## Offline investigation

The comparison uses local private files and writes no images.

```sh
python3 -B build-scripts/audit.py backups/lineage/ogboot/boot.emmc.win builds/S4OC1-CPU95-Magisk16.img
```

OC1-CPU95 combined a CPU patch with an attempted thermal bind mount. The shell still saw the original vendor policy during a failed boot. The separate kernel-only artifact contains the same CPU unlock logic. Neither artifact is a stock control. Leave the vendor daemon and protections in place.

## Reproducing the failed experiment offline

The commands below generate historical test artifacts only. The build script explicitly selects ld.bfd. The pinned compiler's default linker is gold. A clean stock control must omit the patch, forced linker, s4oc1 suffix and thermal changes.

Use a case-sensitive Linux filesystem for the source and compiler. On this workstation Debian already has both under /root/s4. For a fresh machine install build-essential, bc, libncurses-dev, libssl-dev, python3, git, patch, file, xz-utils and ca-certificates. Read the upstream toolchain provenance in build-scripts/setup.sh before running it.

```sh
bash build-scripts/setup.sh  # once on a fresh machine
bash build-scripts/build.sh
python3 build-scripts/repack.py /path/to/ogboot/boot.emmc.win
```

The repository stores the exact kernel changes in cpu.patch. setup.sh fetches the pinned public sources. The patch targets JDCTeam/platform_kernel_samsung_jf 621f0149bd7277fe4ddc68bb2d13befc18589cc8. The GCC 4.9.4 toolchain is B--B/Custom_Toolchains 01c1642341d3825eb0e3f50036e795353bf2bd48. The local kernel clone uses branch s4-smartpack. Only the WSL scripts above are needed. Earlier VM tooling is historical.

The repacker expects a raw 10 MiB TWRP Boot backup with adjacent .sha2, this ROM's original kernel and a Magisk 16 ramdisk. It checks the original Android boot ID, original kernel, compiled OPP records, embedded config, image size, footer, untouched compressed ramdisk and exact stock round trip. It writes two images under builds. Keep them private. No phone operations are automated. Using an old backup also restores the boot modifications present at backup time.

## CPU and thermal review

Read [AUDIT.md](AUDIT.md) for the actual boot sequence, exact daemon paths, thermal fallback behavior and voltage requests. [MANAGERS.md](MANAGERS.md) lists the SmartPack interfaces under review. Support remains unverified. The approved original OC targets are retained in [RELEASE06.md](RELEASE06.md) as historical requirements.

## Adreno 320 investigation

Observed 128/200/320/450 MHz. Relevant paths are arch/arm/mach-msm/board-8064-gpu.c, arch/arm/mach-msm/clock-8960.c and drivers/gpu/msm2/kgsl_pwrctrl.c. MM mux 1/2/3 maps to PLL2 800 MHz, PLL8 384 MHz and PLL15 programmed to 900 MHz on APQ8064AB. Static 975 MHz metadata is misleading. The 1 GHz PLL15 / 500 MHz GFX row belongs to 8930AB.

Run `python3 build-scripts/gpu.py` for arithmetic candidates only. At existing PLL rates, 480 MHz would require 3/5 on PLL2 or 8/15 on PLL15, above the 1/2 fraction seen in the stock table. Validate dual-edge M/N constraints and clock measurement first. An alternative 990 MHz PLL15 would need a separate validated transition and exact stock-rate restoration. No PLL changes are enabled. VDD_DIG_HIGH maps to the 450 MHz ceiling and an RPM vote for PM8921 S3 of 1150000 µV. That does not prove a separate RPM clock limit or adequate voltage for higher rates. max_gpuclk updates thermal_pwrlevel, so future work must keep the thermal ceiling independent from the requested GPU maximum.

## Scope

Build products, firmware archives, recovery logs, device IDs and boot backups stay local. The repo contains no root credentials or boot images. For future changes use the pinned sources, review the patch, build and run the offline checks again.
