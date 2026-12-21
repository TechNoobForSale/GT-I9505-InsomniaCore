#!/bin/bash
set -eu
project="$(cd "$(dirname "$0")/.." && pwd)"
root="${S4_HOME:-$HOME/s4}"
export PATH="$root/tc/bin:$PATH"
export ARCH=arm CROSS_COMPILE=arm-linux-androideabi-
export KBUILD_BUILD_USER=s4 KBUILD_BUILD_HOST=local
export LC_ALL=C
mkdir -p "$project/builds"
cd "$root/src"
if patch --dry-run --batch -p1 -N < "$project/cpu.patch" >/dev/null; then
    patch --batch -p1 -N < "$project/cpu.patch"
else
    patch --dry-run --batch -p1 -R < "$project/cpu.patch" >/dev/null || exit 1
fi
printf '%s\n' '-s4oc1' > .scmversion
tr -d '\r' < "$project/release06.config" > .config
kmake() {
    make -j"${JOBS:-12}" LD=arm-linux-androideabi-ld.bfd HOSTCFLAGS="-O2 -fcommon -std=gnu11 -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types" "$@"
}
arm-linux-androideabi-gcc --version | head -1
kmake oldconfig </dev/null
kmake zImage
cp arch/arm/boot/zImage "$project/builds/s4oc1.zImage"
cp .config "$project/builds/s4oc1.config"
sha256sum "$project/builds/s4oc1.zImage"
