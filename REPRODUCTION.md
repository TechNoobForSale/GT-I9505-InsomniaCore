# Release 06 clean build comparison

This is an offline source check for JDCTeam Optimized LineageOS 15.1 Release 06 on the GT-I9505. It does not change the OC1 patch, ramdisk or phone. [The boot investigation](AUDIT.md) covers the separate OC1 failures.

**The clean build is byte-for-byte identical to the stock zImage.** I compared the actual 7,407,480 bytes with both the original ROM kernel and the kernel extracted from the rooted TWRP Boot backup. The uncompressed ARM Image also matches. This verifies the source and build recipe for the baseline. It does not validate any OC or thermal change. An identical baseline does not need a separate flash test.

## Reproduction inputs

* Unmodified JDCTeam/platform_kernel_samsung_jf commit `621f0149bd7277fe4ddc68bb2d13befc18589cc8`, exported from Git with LF on a case-sensitive filesystem
* B--B/Custom_Toolchains commit `01c1642341d3825eb0e3f50036e795353bf2bd48`, `arm-linux-androideabi-gcc` 4.9.4 and its default `arm-linux-androideabi-ld` (GNU gold 1.11)
* Exact [release06.config](release06.config), no `cpu.patch`, no thermal changes. The stock build metadata below is reproduced solely for binary comparison. Use distinct build metadata on experimental kernels.
* Original zImage SHA-256 `70ada12e4f31026f957ee08e72499c159628d11472d7e24b6206b205f4133b9d` from the ROM and the rooted backup

## Evidence

Gold puts `_GLOBAL_OFFSET_TABLE_` at 0xc0102a34, `asm_do_IRQ` at 0xc0102a40, and `store_scaling_max_freq` at 0xc0720494 as in the original. The first in-tree control matched the sequence of all 45,337 symbol names and the addresses of all 36,752 T/t symbols. All 16 built-in firmware payloads compared equal. However, 1,464 non-text symbol addresses differed. The ROM embeds `../../../../../../kernel/samsung/jf/init/main.c` where our first build embedded only `init/main.c`. The output directory depth is material to the comparison.

Separating the object tree reduced 1,454,530 different uncompressed bytes to 125,427. The remaining shift in the read-only data followed a single filename in the OProfile objects. Giving GCC the shorter spelling of the same source file reproduced **all 45,337 names and addresses in order**. That build differed in just 34 of 17,347,580 bytes.

| Uncompressed Image offset | Difference |
|---|---|
| 0xa37011–0xa37027 | Wi-Fi driver date and time. `drivers/net/wireless/bcmdhd/dhd_common.c` uses the compiler's date and time independently of the kernel banner |
| 0xf0ba85, 0xf0baf9, 0xf0bb75 | Final character of the built-in newc archive time fields. The original archive timestamp was 07:49:07 UTC, 11 seconds earlier than the banner |
| 0x108b3e8–0x108b3fb | 20-byte GNU build ID |

No kernel code, operating points, thermal policy or external Android ramdisk were edited. The link still warns about ARM EXIDX unwind sections. This warning alone does not establish a cause of the OC1 hangs.

Reproducing the original Wi-Fi build metadata and the separate built-in archive timestamp produced a matching GNU build ID and a fully identical zImage without editing the finished binary. The external Android ramdisk, which contains Magisk in the rooted backup, is separate from this built-in cpio.

| Output | Bytes | SHA-256 |
|---|---:|---|
| ARM Image | 17,347,580 | `696a45875b3ab480cf6ec0924b45fef9bfdc5723846504fb4cdf8ca79de3d22b` |
| zImage | 7,407,480 | `70ada12e4f31026f957ee08e72499c159628d11472d7e24b6206b205f4133b9d` |

For experimental builds use a distinct release suffix and actual build metadata so the running kernel can always be identified. Retain the stock clock and thermal defaults for diagnosis.

## Clean build recipe

Run from the root of this project in Linux with the pinned kernel clone in `platform_kernel_samsung_jf` and the compiler under `$HOME/s4/tc`. Keep source and objects on the Linux filesystem. The six-level relative path reproduces the source filenames embedded by GCC. The GUD makefile uses PWD to find its original build_tag.h. The build here passed a longer relative path for event_buffer.c to GCC. The wrapper checks that both filenames identify the same file before shortening only that argument. This procedure never modifies a tracked kernel source or a phone partition.

```bash
set -euo pipefail
project=$PWD
export PATH="$HOME/s4/tc/bin:$PATH" ARCH=arm CROSS_COMPILE=arm-linux-androideabi-
export LC_ALL=C KBUILD_BUILD_USER=side KBUILD_BUILD_HOST=JDCTeam
export KBUILD_BUILD_TIMESTAMP='Tue Sep 11 10:49:18 EEST 2018'
unset LD
src=$(mktemp -d "$HOME/s4/release06-split.XXXXXX")
echo "$src"
mkdir -p "$src/kernel/samsung/jf" "$src/out/target/product/jflte/obj/KERNEL_OBJ"
git -C "$project/platform_kernel_samsung_jf" -c safe.directory="$project/platform_kernel_samsung_jf" \
  -c core.autocrlf=false archive \
  621f0149bd7277fe4ddc68bb2d13befc18589cc8 | tar -xf - -C "$src/kernel/samsung/jf"
printf '%s\n' '-g621f014' > "$src/kernel/samsung/jf/.scmversion"
cd "$src/out/target/product/jflte/obj/KERNEL_OBJ"
ref=../../../../../../kernel/samsung/jf
tr -d '\r' < "$project/release06.config" > .config
export KBUILD_BUILD_VERSION=1
cat > "$src/repro-cc" <<'END_CC'
#!/bin/bash
set -eu
args=()
for arg in "$@"; do
  if [[ $arg == ../../../../../../kernel/samsung/jf/arch/arm/oprofile/../../../drivers/oprofile/event_buffer.c ]]; then
    canonical=../../../../../../kernel/samsung/jf/drivers/oprofile/event_buffer.c
    [[ $arg -ef $canonical ]]
    arg=$canonical
  fi
  if [[ $arg == */drivers/net/wireless/bcmdhd/dhd_common.c ]]; then
    args+=(-Wno-builtin-macro-redefined '-D__DATE__="Sep  3 2018"' '-D__TIME__="15:45:36"')
  fi
  args+=("$arg")
done
exec arm-linux-androideabi-gcc "${args[@]}"
END_CC
chmod +x "$src/repro-cc"
compile_s4_control() {
  make CC="$src/repro-cc" -f "$ref/Makefile" KBUILD_SRC="$ref" PWD="$ref" -j12 \
    HOSTCFLAGS="-O2 -fcommon -std=gnu11 -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types" "$@"
}
compile_s4_control oldconfig </dev/null
compile_s4_control usr/
KBUILD_BUILD_TIMESTAMP='2018-09-11 07:49:07 UTC' \
    bash "$ref/scripts/gen_initramfs_list.sh" -o usr/initramfs_data.cpio -d
compile_s4_control zImage
sha256sum .config arch/arm/boot/Image arch/arm/boot/zImage
printf '%s  %s\n' 70ada12e4f31026f957ee08e72499c159628d11472d7e24b6206b205f4133b9d arch/arm/boot/zImage | sha256sum -c -
```
