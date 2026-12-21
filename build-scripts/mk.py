from pathlib import Path as P
import tarfile,io,stat
out=open('matching.cpio','wb');dirs=set();idx=0
def add(n,d=b'',m=0o100755):
 global idx
 n=n.removeprefix('./').strip('/')
 if n in ('','.') or n in dirs:return
 if '/' in n:add(n.rsplit('/',1)[0],b'',0o40755)
 if stat.S_ISDIR(m):dirs.add(n)
 idx+=1
 name=n.encode()+b'\0'
 for part in [b'070701'+b''.join(('%08x'%i).encode() for i in [idx,m,0,0,1,1536652053,len(d),0,0,0,0,len(name),0])+name,d]:
  out.write(part);out.write(b'\0'*(-len(part)%4))
def load(t,prefix=''):
 for x in t:
  if prefix=='tc/' and x.size>25000000 and not (x.name.endswith('/cc1') or x.name=='arm-linux-androideabi/bin/as' or (x.name.startswith('bin/') and x.name.split('-')[-1] in 'ar as ld.bfd nm objcopy objdump ranlib strip'.split())):continue
  if x.name.startswith(('./usr/share/doc','./usr/share/man','share/')):continue
  if x.isfile() or x.islnk():add(prefix+x.name,t.extractfile(x).read(),0o100000|x.mode)
  if x.issym():add(prefix+x.name,x.linkname.encode(),0o120777)
for f in P('packages.txt').read_text().splitlines():
 a=P(f).read_bytes();i=a.index(b'data.tar.')+60;load(tarfile.open(fileobj=io.BytesIO(a[i:])))
for n in 'proc sys dev tmp usr/bin usr/lib etc root'.split():add(n,b'',0o40755)
for n in 'as ld nm objdump objcopy ar strip readelf'.split():add('usr/bin/'+n,('x86_64-linux-gnu-'+n).encode(),0o120777)
for n in ['cc','gcc']:add('usr/bin/'+n,b'gcc-12',0o120777)
add('bin/sh',b'bash',0o120777)
load(tarfile.open('generic.tar'),'tc/')
load(tarfile.open('../kernel-lf.tar'),'src/')
add('src/.config',P('../../release06.config').read_bytes().replace(b'\r',b''))
add('init',P('init.sh').read_bytes().replace(b'\r',b''))
add('TRAILER!!!');out.close()



