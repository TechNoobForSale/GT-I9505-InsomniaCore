#!/bin/bash
# Reproducible S4OC2 to S4OC7 zImage build. TAG=S4OC2, S4OC3, S4OC4, S4OC5 or S4OC7 (default).
# (S4OC6 was a private test build and is not reproduced here.)
# S4OC4 and later are Insomniac-S4 releases: uname -r 3.4.112-Insomniac-S4.
#
# Same layout and compiler wrapper as REPRODUCTION.md (codex/release06-build-audit),
# which rebuilds the stock Release 06 zImage byte for byte. The only differences are
# s4oc2-kernel.patch, the -S4OC2 release suffix and S4OC2's own pinned build metadata,
# so the running kernel is always identifiable and another builder gets the same bytes.
#
#   KSRC  clone of JDCTeam/platform_kernel_samsung_jf containing 621f0149
#   TC    B--B/Custom_Toolchains arm-linux-androideabi-4.9-Linaro-generic @ 01c16423
#   WORK  empty build directory (default: new temp dir)
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
KSRC=${KSRC:-$project/platform_kernel_samsung_jf}
TC=${TC:-$HOME/s4/tc}
WORK=${WORK:-$(mktemp -d "${TMPDIR:-/tmp}/s4oc2.XXXXXX")}
JOBS=${JOBS:-$(nproc)}
BASE=621f0149bd7277fe4ddc68bb2d13befc18589cc8
TAG=${TAG:-S4OC7}
case "$TAG" in
  S4OC2) STAMP='Mon Dec 21 17:45:00 CET 2026'; WDATE='Dec 21 2026'; WTIME='17:45:00'; RDSTAMP='2026-12-21 16:45:00 UTC' ;;
  S4OC3) STAMP='Mon Dec 21 18:45:00 CET 2026'; WDATE='Dec 21 2026'; WTIME='18:45:00'; RDSTAMP='2026-12-21 17:45:00 UTC' ;;
  S4OC4) STAMP='Mon Dec 21 21:45:00 CET 2026'; WDATE='Dec 21 2026'; WTIME='21:45:00'; RDSTAMP='2026-12-21 20:45:00 UTC' ;;
  S4OC5) STAMP='Mon Dec 21 23:45:00 CET 2026'; WDATE='Dec 21 2026'; WTIME='23:45:00'; RDSTAMP='2026-12-21 22:45:00 UTC' ;;
  S4OC7) STAMP='Tue Dec 22 01:45:00 CET 2026'; WDATE='Dec 22 2026'; WTIME='01:45:00'; RDSTAMP='2026-12-22 00:45:00 UTC' ;;
  *) echo "unknown TAG $TAG"; exit 1 ;;
esac
PATCH="$project/s4oc2/$(echo "$TAG" | tr A-Z a-z)-kernel.patch"

export PATH="$TC/bin:$PATH" ARCH=arm CROSS_COMPILE=arm-linux-androideabi-
export LC_ALL=C KBUILD_BUILD_USER=s4oc KBUILD_BUILD_HOST=claude
# S4OC4+ rename the kernel: CONFIG_LOCALVERSION "-Insomniac-S4" (the only config
# change), no release suffix, build user/host insomniac@<TAG>.
CONFIG_SED='s/^$/&/'
SCMVER="-$TAG"
if [ "$TAG" = S4OC4 ] || [ "$TAG" = S4OC5 ] || [ "$TAG" = S4OC7 ]; then
  CONFIG_SED='s/^CONFIG_LOCALVERSION=.*/CONFIG_LOCALVERSION="-Insomniac-S4"/'
  SCMVER=''
  export KBUILD_BUILD_USER=insomniac KBUILD_BUILD_HOST=$TAG
fi
export KBUILD_BUILD_TIMESTAMP="$STAMP"
export KBUILD_BUILD_VERSION=1
unset LD   # default linker = GNU gold 1.11, as in the stock build

echo "work dir: $WORK"
mkdir -p "$WORK/kernel/samsung/jf" "$WORK/out/target/product/jflte/obj/KERNEL_OBJ"
git -C "$KSRC" -c core.autocrlf=false archive "$BASE" | tar -xf - -C "$WORK/kernel/samsung/jf"
patch -d "$WORK/kernel/samsung/jf" -p1 --no-backup-if-mismatch < "$PATCH"
if [ -n "$SCMVER" ]; then printf '%s\n' "$SCMVER"; fi > "$WORK/kernel/samsung/jf/.scmversion"

cat > "$WORK/repro-cc" <<'END_CC'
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
    args+=(-Wno-builtin-macro-redefined '-D__DATE__="Dec 21 2026"' '-D__TIME__="17:45:00"')
  fi
  args+=("$arg")
done
exec arm-linux-androideabi-gcc "${args[@]}"
END_CC
sed -i "s/Dec 21 2026/$WDATE/; s/17:45:00/$WTIME/" "$WORK/repro-cc"
chmod +x "$WORK/repro-cc"

cd "$WORK/out/target/product/jflte/obj/KERNEL_OBJ"
ref=../../../../../../kernel/samsung/jf
tr -d '\r' < "$project/release06.config" | sed "$CONFIG_SED" > config.wanted
cp config.wanted .config
k() {
  make CC="$WORK/repro-cc" -f "$ref/Makefile" KBUILD_SRC="$ref" PWD="$ref" -j"$JOBS" \
    HOSTCFLAGS="-O2 -fcommon -std=gnu11 -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types" "$@"
}
k oldconfig </dev/null
cmp -s .config config.wanted || { echo "config drifted from release06.config"; exit 1; }
k usr/
KBUILD_BUILD_TIMESTAMP="$RDSTAMP" \
  bash "$ref/scripts/gen_initramfs_list.sh" -o usr/initramfs_data.cpio -d
k zImage
sha256sum arch/arm/boot/Image arch/arm/boot/zImage
echo "zImage: $PWD/arch/arm/boot/zImage"
