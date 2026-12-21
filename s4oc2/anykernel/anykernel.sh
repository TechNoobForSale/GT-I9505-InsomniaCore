# AnyKernel3 Ramdisk Mod Script
# osm0sis @ xda-developers
# Insomniac-S4 (S4OC5) kernel-only installer for the Galaxy S4 GT-I9505 (jfltexx) on LineageOS 15.1.
# Only the kernel (zImage) is replaced. The ROM's ramdisk, cmdline and boot header,
# including Magisk, are left exactly as they are.

## AnyKernel setup
# begin properties
properties() { '
kernel.string=Insomniac-S4 S4OC5 for GT-I9505 by TechNoob (JDCTeam SIDEcore base) - opt-in CPU and GPU OC, boots stock
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=1
device.name1=jfltexx
device.name2=jflte
device.name3=i9505
device.name4=GT-I9505
device.name5=
supported.versions=8.1
supported.patchlevels=
'; } # end properties

# shell variables
block=/dev/block/platform/msm_sdcc.1/by-name/boot;
is_slot_device=0;
ramdisk_compression=auto;


## AnyKernel methods (DO NOT CHANGE)
# import patching functions/variables - see for reference
. tools/ak3-core.sh;


## Refuse other jf variants (the kernel is built with CONFIG_MACH_JF_EUR)
bl=$(getprop ro.boot.bootloader 2>/dev/null);
[ "$bl" ] || bl=$(getprop ro.bootloader 2>/dev/null);
[ "$bl" ] || bl=$(grep -o 'androidboot.bootloader=[^ ]*' /proc/cmdline 2>/dev/null | cut -d= -f2);
case "$bl" in
  I9505*) ui_print "Bootloader $bl (GT-I9505) OK";;
  "") ui_print "Bootloader version unknown, relying on the device check";;
  *) abort "Bootloader $bl is not a GT-I9505. This kernel is for the I9505 only. Aborting...";;
esac;


## AnyKernel boot install
# kernel only: split_boot/flash_boot never unpack or repack the ramdisk
split_boot;
flash_boot;
## end boot install
