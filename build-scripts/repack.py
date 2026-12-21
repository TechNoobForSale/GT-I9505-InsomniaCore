#!/usr/bin/env python3
"""Offline repacker for the Magisk 16, GT-I9505 Release 06 TWRP image only."""
import gzip, hashlib, re, struct, sys, zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = 2048
SIZE = 10 * 1024 * 1024
TRAILER = b'SEANDROIDENFORCE' + b'\xff' * 4
ORIGINAL = '70ada12e4f31026f957ee08e72499c159628d11472d7e24b6206b205f4133b9d'
def check(ok, reason):
    if not ok:
        raise ValueError(reason)
def aligned(n):
    return (n + P - 1) & -P
def image_id(kernel, ramdisk):
    h = hashlib.sha1()
    for part in (kernel, ramdisk, b''):
        h.update(part)
        h.update(struct.pack('<I', len(part)))
    return h.digest()
def split(d):
    check(len(d) == SIZE and d[:8] == b'ANDROID!', 'unexpected partition')
    ks, _, rs, _, ss, _, _, page, dt = struct.unpack_from('<9I', d, 8)
    check(page == P and not ss and not dt, 'unexpected boot layout')
    o = P + aligned(ks)
    kernel, ramdisk = d[P:P+ks], d[o:o+rs]
    check(d[o+aligned(rs):].rstrip(b'\0') == TRAILER, 'unexpected footer')
    check(d[576:596] == image_id(kernel, ramdisk), 'boot ID mismatch')
    check(b'magisk' in gzip.decompress(ramdisk), 'Magisk ramdisk required')
    return kernel, ramdisk
def repack(d, kernel, *, ramdisk=None):
    _, old_ramdisk = split(d)
    if ramdisk is None:
        ramdisk = old_ramdisk
    header = bytearray(d[:P])
    struct.pack_into('<I', header, 8, len(kernel))
    struct.pack_into('<I', header, 16, len(ramdisk))
    header[576:596] = image_id(kernel, ramdisk)
    out = bytes(header) + kernel.ljust(aligned(len(kernel)), b'\0')
    out += ramdisk.ljust(aligned(len(ramdisk)), b'\0') + TRAILER
    check(len(out) <= SIZE, 'too large for boot')
    return out.ljust(SIZE,b'\0')
def validate(z):
    check(struct.unpack_from('<III', z, 36) == (0x016f2818, 0, len(z)), 'bad ARM zImage')
    v = zlib.decompress(z[z.index(b'\x1f\x8b\x08'):],31)
    banner = re.search(rb'Linux version [^\0]+', v).group()
    check(b'3.4.112-SIDEcore_2.17-only_for_BUFF+JDC-s4oc1 ' in banner, 'wrong kernel')
    cfg = zlib.decompress(v.split(b'IKCFG_ST',1)[1],31)
    check(cfg.splitlines() == (ROOT/'release06.config').read_bytes().splitlines(), 'config drift')
    for f, uv in [(1971000,1225000),(2133000,1250000),(2268000,1262500),(2349000,1275000)]:
        check(v.count(struct.pack('<7I',1,f,1,1,f//27000,14,uv)) == 1, 'missing OPP '+str(f))
    print(banner.decode().strip())
def main():
    src = Path(sys.argv[1])
    d = src.read_bytes()
    check(hashlib.sha256(d).hexdigest() == Path(str(src)+'.sha2').read_text().split()[0], 'TWRP checksum')
    stock, ram = split(d)
    check(hashlib.sha256(stock).hexdigest() == ORIGINAL, 'unexpected base kernel')
    check(repack(d, stock) == d, 'stock round-trip mismatch')
    kernel = (ROOT/'builds/s4oc1.zImage').read_bytes()
    validate(kernel)
    out = repack(d, kernel)
    check(split(out) == (kernel,ram), 'kernel or ramdisk changed')
    check(repack(out,stock) == d, 'reverse test failed')
    for name,data in [('s4oc1-magisk16.img',out),('restore-sidecore-magisk16.img',d)]:
        f=ROOT/'builds'/name
        f.write_bytes(data)
        line=hashlib.sha256(data).hexdigest()+'  '+name
        f.with_suffix('.img.sha256').write_text(line+'\n')
        print(line)
if __name__ == '__main__':
    main()
