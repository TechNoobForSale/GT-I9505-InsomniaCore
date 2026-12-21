#!/sbin/sh
# S4OC2 thermald 95 degC profile installer (TWRP). Backs up the ROM's own
# file once as <file>.s4oc-orig, then overwrites the contents in place so
# owner, mode and SELinux label stay exactly as the ROM set them.
OUTFD=$2
ZIP=$3
ORIG=f44722e478180ac0380e547bb1af7bd3df1d8da18169a93aba72d42e9f59318b
ui_print() { echo "ui_print $1" >&$OUTFD; echo "ui_print" >&$OUTFD; }
ui_print "S4OC2: thermald CPU throttling from 95 C"
mount /system 2>/dev/null
mount -o rw,remount /system 2>/dev/null
if [ ! -d /system/vendor/etc ]; then ui_print "ERROR: /system not mounted"; exit 1; fi
rm -rf /tmp/s4oc2t; mkdir -p /tmp/s4oc2t
unzip -o "$ZIP" thermald-s4oc2-95.conf -d /tmp/s4oc2t >/dev/null || { ui_print "ERROR: unzip"; exit 1; }
done_any=0
for f in /system/vendor/etc/thermald.conf /system/vendor/etc/thermald-8064ab.conf; do
  [ -f "$f" ] || continue
  if [ ! -f "$f.s4oc-orig" ]; then
    if command -v sha256sum >/dev/null 2>&1; then
      h=$(sha256sum "$f" | cut -d' ' -f1)
      if [ "$h" != "$ORIG" ]; then
        ui_print "ERROR: $f is not the Release 06 original, nothing changed"
        exit 1
      fi
    fi
    cat "$f" > "$f.s4oc-orig" || { ui_print "ERROR: backup $f"; exit 1; }
  fi
  cat /tmp/s4oc2t/thermald-s4oc2-95.conf > "$f" || { ui_print "ERROR: write $f"; exit 1; }
  ui_print "  updated $f"
  done_any=1
done
sync
umount /system 2>/dev/null
[ $done_any = 1 ] || { ui_print "ERROR: no thermald config found"; exit 1; }
ui_print "Done. Reboot to apply. Restore zip puts the original back."
exit 0
