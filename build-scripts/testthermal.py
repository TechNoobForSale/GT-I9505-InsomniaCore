#!/usr/bin/env python3
"""Verify the integrated image independently of the Magisk module directory."""
from pathlib import Path
import hashlib
from repack import ROOT, split, validate, repack, check
from thermal import profile
from thermalboot import unpack, NAME, RC, TARGETS, CONF, HOOK, ANCHOR


def verify():
    dest = ROOT/'builds'
    base = (ROOT/'backups/lineage/ogboot/boot.emmc.win').read_bytes()
    check(base == (dest/'restore-sidecore-magisk16.img').read_bytes(), 'rollback altered')
    backup_kernel, original = split(base)
    before = unpack(original)
    im = (dest/NAME).read_bytes()
    check(hashlib.sha256(im).hexdigest() == (dest/(NAME+'.sha256')).read_text().split()[0],
          'checksum failure')
    kernel, ramdisk = split(im)
    validate(kernel)
    check(kernel == (dest/'s4oc1.zImage').read_bytes(), 'kernel mismatch')
    check(repack(im, backup_kernel, ramdisk=original) == base, 'cannot reconstruct original')
    after = unpack(ramdisk)
    check(after.keys()-before.keys() == {CONF}, 'unexpected file')
    check([k for k in before if before[k]!=after[k]] == [RC], 'additional changes')
    check(after[RC][1] == before[RC][1].replace(ANCHOR, ANCHOR+HOOK), 'incorrect hook')
    check(after[CONF][0][1:5] == [0o100444,0,0,1], 'config mode')
    data = after[CONF][1]
    for name in TARGETS:
        check(data == profile((ROOT/'backups/lineage'/name).read_bytes()), name)
    for num in range(7,11):
        block = data.decode().split('[tsens_tz_sensor%d]'%num)[1].split('[')[0]
        rows = [line.split()[1:] for line in block.splitlines() if line.strip()]
        check(rows[0] == ['2000'], 'sampling changed')
        triggers = list(zip(*rows[1:],strict=True))
        check([(int(t),int(v.split('+')[0])) for t,_,a,v in triggers if 'cpu' in a] ==
              [(95,1026000),(100,810000),(105,594000),(110,384000)], 'CPU ladder')
        check(triggers[-1] == ('120','115','shutdown','5000'), 'shutdown changed')
        if num == 7:
            check([v.split('+')[-1] for _,_,a,v in triggers if 'battery' in a] ==
                  list('0011223'), 'battery policy changed')
    print('PASS: original Magisk and USB files, CPU triggers, shutdown, battery and rollback')


if __name__ == '__main__':
    verify()
