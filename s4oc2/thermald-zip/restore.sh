#!/sbin/sh
# Puts back the ROM's original thermald config saved by the S4OC2 installer.
OUTFD=$2
ui_print() { echo "ui_print $1" >&$OUTFD; echo "ui_print" >&$OUTFD; }
ui_print "S4OC2: restore original thermald config"
mount /system 2>/dev/null
mount -o rw,remount /system 2>/dev/null
n=0
for f in /system/vendor/etc/thermald.conf /system/vendor/etc/thermald-8064ab.conf; do
  if [ -f "$f.s4oc-orig" ]; then
    cat "$f.s4oc-orig" > "$f" && rm -f "$f.s4oc-orig" && ui_print "  restored $f" && n=1
  fi
done
sync
umount /system 2>/dev/null
[ $n = 1 ] || ui_print "Nothing to restore (no .s4oc-orig backups found)"
exit 0
