#!/usr/bin/env python3
"""Generate an optional Magisk 16 overlay from the handset's own vendor files."""
from pathlib import Path
import hashlib,sys
SOURCE='f44722e478180ac0380e547bb1af7bd3df1d8da18169a93aba72d42e9f59318b'
def profile(raw):
    if hashlib.sha256(raw).hexdigest()!=SOURCE:
        raise ValueError('Expected GT-I9505 Release 06 thermald.conf or thermald-8064ab.conf')
    lines=raw.decode('ascii').splitlines()
    fields=('thresholds','thresholds_clr','actions','action_info')
    for num in range(7,11):
        start=lines.index('[tsens_tz_sensor%d]'%num)+2
        for offset,key in enumerate(fields):
            name,*values=lines[start+offset].split()
            if name!=key or len(values)!=8:
                raise ValueError('Unexpected thermal policy')
            # Keep all 95+ entries unchanged. Sensor 7 still manages charging.
            prefix={'thresholds':['70','85','90'],'thresholds_clr':['67','80','85'],
                    'actions':['battery']*3,'action_info':['0','0','1']}
            values=(prefix[key] if num==7 else [])+values[3:]
            lines[start+offset]=name.ljust(17)+'  '.join(values)
    return ('\n'.join(lines)+'\n').encode()
if __name__=='__main__':
    source=Path(sys.argv[1])
    out=Path(__file__).resolve().parents[1]/'builds/s4thermal95'
    files={f:profile((source/f).read_bytes()) for f in ('thermald.conf','thermald-8064ab.conf')}
    etc=out/'system/vendor/etc'
    etc.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        (etc/name).write_bytes(data)
    (out/'auto_mount').touch()
    (out/'module.prop').write_text('id=s4thermal95\nname=GT-I9505 experimental 95C CPU profile\nversion=1\nversionCode=1\nauthor=S4 Project\ndescription=Release 06 only. Verify daemon loading before testing.\n')
    print(out)
