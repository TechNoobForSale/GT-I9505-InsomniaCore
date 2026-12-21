#!/usr/bin/env python3
"""Offline checks for the custom image and optional thermal overlay."""
import hashlib
from pathlib import Path
from repack import ROOT, split, validate, repack
from thermal import profile

b=ROOT/'builds'
old=(b/'restore-sidecore-magisk16.img').read_bytes()
new=(b/'s4oc1-magisk16.img').read_bytes()
stock,ram=split(old)
kernel,ram2=split(new)
assert ram==ram2 and kernel!=stock and repack(new,stock)==old
validate(kernel)
for image in ('s4oc1-magisk16.img','restore-sidecore-magisk16.img'):
    assert hashlib.sha256((b/image).read_bytes()).hexdigest()==(b/(image+'.sha256')).read_text().split()[0]
for f in ('thermald.conf','thermald-8064ab.conf'):
    raw=(ROOT/'backups/lineage'/f).read_bytes()
    target=profile(raw)
    assert (b/'s4thermal95/system/vendor/etc'/f).read_bytes()==target
    def rows(data,n):
        block=data.decode().split('[tsens_tz_sensor%d]'%n)[1].split('[')[0]
        d={s.split()[0]:s.split()[1:] for s in block.splitlines() if s.strip()}
        return list(zip(*(d[k] for k in ('thresholds','thresholds_clr','actions','action_info')),strict=True))
    for n in range(7,11):
        before,after=rows(raw,n),rows(target,n)
        assert before[-5:]==after[-5:]
        assert min(int(t) for t,_,a,_ in after if 'cpu' in a)==95
        battery=lambda r:[(t,c,i.split('+')[-1]) for t,c,a,i in r if 'battery' in a]
        assert battery(before)==battery(after)
    assert raw.split(b'[pm8821_tz]')[1]==target.split(b'[pm8821_tz]')[1]
print('PASS: compiled OPPs, kernel config, rooted round trip, image hashes and both thermal profiles')
