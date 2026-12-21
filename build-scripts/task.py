import lzma,re,subprocess,hashlib,concurrent.futures as cf,pathlib
P=pathlib.Path
wanted=set('libreadline8 busybox-static bash make gcc-12 cpp-12 libc6 libc6-dev linux-libc-dev libgcc-12-dev libgcc-s1 libstdc++6 libisl23 libmpfr6 libmpc3 libgmp10 libzstd1 zlib1g binutils-x86-64-linux-gnu libbinutils libctf0 libctf-nobfd0 libsframe0 libjansson4 libtinfo6 libncurses6 libncurses5 libtinfo5 perl-base libcrypt1 libgprofng0 bc libfl2 libpthread-stubs0-dev'.split())
def get(s):
 d=dict(re.findall('^([A-Za-z0-9-]+): (.*)',s,re.M));p=P(d['Package']+'.deb')
 subprocess.run(['curl.exe','-fsSL','--retry','2','-o',str(p),'https://deb.debian.org/debian/'+d['Filename']])
 if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==d['SHA256']:return str(p)
 print('failed',p)
with cf.ThreadPoolExecutor(6) as pool:
 files=list(pool.map(get,[s for s in lzma.open('packages.xz','rt',encoding='utf8').read().split('\n\n') if s.split('\n')[0][9:] in wanted]))
P('packages.txt').write_text('\n'.join(filter(None,files)))
print(files)

