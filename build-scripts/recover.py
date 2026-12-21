import base64,sys,hashlib,zlib,re,struct
from pathlib import Path
name=sys.argv[1]
log=Path(name+'.log').read_bytes()
raw=base64.b64decode(b''.join(log.split(b'STARTIMAGE')[1].split(b'ENDIMAGE')[0].split()),validate=True)
if raw[36:40]!=bytes.fromhex('18286f01'):raise ValueError('bad zImage header')
for m in re.finditer(b'\x1f\x8b\x08',raw):
 try:v=zlib.decompress(raw[m.start():],31)
 except zlib.error:continue
 if b'Linux version 3.4.112' in v:break
else:raise ValueError('kernel missing')
print(re.search(b'Linux version [^\x00]+',v).group(),len(raw),hashlib.sha256(raw).hexdigest())
Path('../'+name+'.zImage').write_bytes(raw)
Path('../'+name+'.config').write_bytes(zlib.decompress(v.split(b'IKCFG_ST')[1],31))

