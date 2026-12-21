#!/bin/bash
# Build the Insomniac-S4 TWRP-flashable AnyKernel3 zip from a built zImage.
# usage: ./s4oc2/anykernel/mkzip.sh <path/to/zImage> [output.zip]
#
# AnyKernel3 is pinned to osm0sis/AnyKernel3 ae28b9d (2021-12-05), whose tools are
# Magisk v23.0 utilities. That release still targets old recoveries such as TWRP 3.2.3
# on kernel 3.4; newer AK3 ships much newer Magisk utilities that were never tested here.
set -euo pipefail
ZIMAGE=$(readlink -f "$1")
OUT=$(readlink -f "${2:-Insomniac-S4-S4OC4-GT-I9505-LOS15.1.zip}")
HERE=$(cd "$(dirname "$0")" && pwd)
AK3_COMMIT=ae28b9d
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

git clone -q https://github.com/osm0sis/AnyKernel3 "$TMP/ak3-git"
mkdir "$TMP/pkg"
git -C "$TMP/ak3-git" archive "$AK3_COMMIT" META-INF tools LICENSE | tar -x -C "$TMP/pkg"
cd "$TMP/pkg"
mkdir ramdisk patch modules
touch ramdisk/placeholder patch/placeholder modules/placeholder
cp "$HERE/anykernel.sh" anykernel.sh
cp "$ZIMAGE" zImage
rm -f "$OUT"
zip -r9 -X -q "$OUT" META-INF tools anykernel.sh zImage LICENSE ramdisk patch modules
sha256sum "$OUT"
