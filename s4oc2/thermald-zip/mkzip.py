#!/usr/bin/env python3
"""Build the two TWRP zips: mkzip.py CONF OUTDIR"""
import os, sys, zipfile
here = os.path.dirname(os.path.abspath(__file__))
conf, outdir = sys.argv[1], sys.argv[2]
def mk(name, script, extra):
    path = os.path.join(outdir, name)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(here, script), 'META-INF/com/google/android/update-binary')
        z.writestr('META-INF/com/google/android/updater-script', '# dummy, see update-binary\n')
        for arc, src in extra:
            z.write(src, arc)
    print(path)
mk('S4OC2-thermald-95C.zip', 'install.sh', [('thermald-s4oc2-95.conf', conf)])
mk('S4OC2-thermald-RESTORE.zip', 'restore.sh', [])
